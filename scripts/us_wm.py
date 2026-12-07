"""美股 10 年週K／月K ＋ 美股指數日K（11/24 使用者要）。
  python3 scripts/us_wm.py idx  → site/us/idx.json：標普500／那斯達克／道瓊／費半（SOXX）／三種期貨的 10 年日 K（每天跑，約 7 次請求）
  python3 scripts/us_wm.py wm   → data/us/wm/<0-127>.json：每檔個股 10 年週K／月K（每週六跑一次，約 5 分鐘）
個股格式與台股 site/m 相同：{"w":[[結束日yymmdd,開,高,低,收,成交值(千美元)],...],"m":[...],"e":[[除息／分割日yymmdd,k],...]}
開高低收是「原始價」（＝還原價÷f），f＝「除權息日 > 該根結束日」的 k 連乘（由 行情來源 每日 adjclose/close 的變化算出事件）。
只存到「最新日期往前 600 天」為止，更近的部分前端用日K 接。上傳到 Cloudflare 見 us_sync.py push-wm。"""
import csv, datetime, json, os, sys, threading, time, urllib.request, urllib.error
import sys as _s, os as _o; _s.path.insert(0, _o.path.dirname(_o.path.abspath(__file__))); from srcs import base as _src
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NPACK = 128
INDEXES = [("SPX", "^GSPC", "標普500"), ("IXIC", "^IXIC", "那斯達克"), ("DJI", "^DJI", "道瓊"), ("SOX", "^SOX", "費城半導體"), ("SOXX", "SOXX", "費半ETF（SOXX）"),
           ("ES", "ES=F", "標普期貨"), ("NQ", "NQ=F", "那指期貨"), ("YM", "YM=F", "道瓊期貨")]

def chart(sym):
    url = f"{_src('SRC_CHART')}{urllib.request.quote(sym.replace('.', '-'))}?range=10y&interval=1d&events=div%7Csplit&includeAdjustedClose=true"
    for i in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=40) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code == 429: raise
            if e.code == 404: return None
            time.sleep(3 * (i + 1))
        except Exception:
            time.sleep(3 * (i + 1))
    return None

def parse(j):
    r = (j or {}).get("chart", {}).get("result") or []
    if not r or not r[0].get("timestamp"): return []
    r = r[0]; off = r["meta"].get("gmtoffset", -18000); q = r["indicators"]["quote"][0]
    adj = (r["indicators"].get("adjclose") or [{}])[0].get("adjclose")
    out = []
    for i, t in enumerate(r["timestamp"]):
        o, h, l, c, v = q["open"][i], q["high"][i], q["low"][i], q["close"][i], q["volume"][i]
        if None in (o, h, l, c) or c <= 0: continue
        d = datetime.datetime.fromtimestamp(t + off, datetime.timezone.utc).date().isoformat()
        out.append((d, o, h, l, c, v or 0, (adj[i] / c) if adj and adj[i] else 1.0))
    return out

def shard(code, n):
    h = 0
    for ch in code: h = (h * 31 + ord(ch)) % 1000003
    return h % n

def wk(d):
    t = datetime.date.fromisoformat(d); return (t - datetime.timedelta(days=t.weekday())).isoformat()

def events_from_f(rows):
    """由每日 f 的變化找除息／分割事件：f(昨)＝f(今)×k。小於 0.01% 的視為雜訊略過。"""
    ev = []
    for i in range(1, len(rows)):
        a, b = rows[i - 1][6], rows[i][6]
        if a > 0 and b > 0 and abs(a / b - 1) > 1e-4: ev.append((rows[i][0], a / b))
    return ev

def build_one(rows, cut):
    ev = events_from_f(rows); evs = sorted(ev, reverse=True)
    out = {"w": [], "m": []}
    for key, name in ((wk, "w"), (lambda d: d[:7], "m")):
        cur = None; b = None; stopped = False
        for d, o, h, l, c, v, _f in rows:
            if d >= cut: stopped = True; break
            f = 1.0
            for ed, k in evs:
                if d < ed: f *= k
            kk = key(d)
            if kk != cur:
                if b: out[name].append(b)
                cur = kk; b = [d, d, o * f, h * f, l * f, c * f, v * c, f]
            else:
                b[1] = d; b[3] = max(b[3], h * f); b[4] = min(b[4], l * f); b[5] = c * f; b[6] += v * c; b[7] = f
        if b and not stopped: out[name].append(b)
        out[name] = [[int(x[1].replace("-", "")[2:]), round(x[2] / x[7], 4), round(x[3] / x[7], 4), round(x[4] / x[7], 4), round(x[5] / x[7], 4), round(x[6] / 1000)] for x in out[name]]
    out["e"] = [[int(ed.replace("-", "")[2:]), round(k, 6)] for ed, k in ev]
    return out

def main_idx():
    res = {}
    for key, sym, name in INDEXES:
        rows = parse(chart(sym))
        if len(rows) < 500: print("跳過", sym, len(rows)); continue
        res[key] = {"name": name, "sym": sym, "bars": [[d, round(o, 2), round(h, 2), round(l, 2), round(c, 2), int(v), 1.0] for d, o, h, l, c, v, _ in rows]}
    if not res: sys.exit("指數一檔都沒抓到")
    os.makedirs(os.path.join(ROOT, "site", "us"), exist_ok=True)
    json.dump(res, open(os.path.join(ROOT, "site", "us", "idx.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print("指數", {k: len(v["bars"]) for k, v in res.items()})

def main_wm():
    if os.environ.get("US_CODES"):
        codes = os.environ["US_CODES"].split(",")
    else:
        g = os.path.join(ROOT, "data", "groups_us_all.csv")
        if not os.path.exists(g): g = os.path.join(ROOT, "data", "groups_us.csv")
        codes = [r["代號"] for r in csv.DictReader(open(g, encoding="utf-8"))]
    out_dir = os.path.join(ROOT, "data", "us", "wm"); os.makedirs(out_dir, exist_ok=True)
    allrows = {}; lock = threading.Lock(); stop = threading.Event()
    def work(code):
        if stop.is_set(): return
        time.sleep(0.25)
        try: rows = parse(chart(code))
        except urllib.error.HTTPError: stop.set(); return
        if len(rows) >= 60:
            with lock: allrows[code] = rows
    with ThreadPoolExecutor(6) as ex: list(ex.map(work, codes))
    if stop.is_set(): sys.exit("遇到 429（行情來源 限流），這次不上傳")
    if len(allrows) < len(codes) * 0.9 and not os.environ.get("US_CODES"): sys.exit(f"只抓到 {len(allrows)}/{len(codes)} 檔，這次不上傳")
    last = max(r[-1][0] for r in allrows.values())
    cut = (datetime.date.fromisoformat(last) - datetime.timedelta(days=600)).isoformat()
    packs = [{} for _ in range(NPACK)]; n = 0
    for code in sorted(allrows):
        o = build_one(allrows[code], cut)
        if o["w"]: packs[shard(code, NPACK)][code] = o; n += 1
    for k, p in enumerate(packs):
        json.dump(p, open(os.path.join(out_dir, f"{k}.json"), "w", encoding="utf-8"), separators=(",", ":"))
    print("週月K", n, "檔；截止", cut, "；最新", last)

if __name__ == "__main__":
    {"idx": main_idx, "wm": main_wm}.get(sys.argv[1] if len(sys.argv) > 1 else "", lambda: sys.exit("用法：us_wm.py idx|wm"))()
