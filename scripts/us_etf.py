"""美股 ETF 專區資料（12/13 使用者要求；美股資料一律不進公開紀錄：輸出請用 scripts/quiet.sh 包起來）。
清單來自使用者的試算表分頁（存 KV state/etf_us.csv，us_sync.py pull 會下載到 data/etf_us.csv；欄位 代號,名稱,分類）。
只做日 K、不做型態、未做配息還原。
指令：us_etf.py build   抓各檔近 2 年日 K → site/us/etf.json（清單）、site/us/etfk.json（K 線合併檔）
日期對照用 site/us/data.js 的 dates（要先跑過 analyze.py us）。抓到不到 7 成就不寫檔（沿用 KV 裡上次的）。"""
import concurrent.futures, csv, datetime, json, os, sys, time, urllib.request, urllib.error
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from srcs import base

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MIN_BARS = 20


def parse_bars(j):
    """chart API 回應 → [[日期, 開, 高, 低, 收, 量(股)], …]（略過缺值）"""
    r = ((j or {}).get("chart") or {}).get("result") or []
    if not r or not r[0].get("timestamp"):
        return []
    r = r[0]; off = r["meta"].get("gmtoffset", -18000); q = r["indicators"]["quote"][0]; out = []
    for i, t in enumerate(r["timestamp"]):
        o, h, l, c, v = q["open"][i], q["high"][i], q["low"][i], q["close"][i], q["volume"][i]
        if None in (o, h, l, c) or c <= 0:
            continue
        d = datetime.datetime.fromtimestamp(t + off, datetime.timezone.utc).date().isoformat()
        out.append([d, round(o, 4), round(h, 4), round(l, 4), round(c, 4), int(v or 0)])
    return out


def fetch_chart(code):
    url = f"{base('SRC_CHART')}{code.replace('.', '-')}?range=2y&interval=1d"
    for i in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=40) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            time.sleep(3 * (i + 1))
        except Exception:
            time.sleep(3 * (i + 1))
    return None


def build(entries, dates, fetch=fetch_chart, workers=6):
    """entries：[(代號, 名稱, 分類)]；dates：美股總表日期。回傳 (etf.json 內容, etfk.json 內容, 成功檔數)。"""
    di = {d: i for i, d in enumerate(dates)}
    def one(e):
        bars = [b for b in parse_bars(fetch(e[0])) if b[0] in di]
        return e, bars
    with concurrent.futures.ThreadPoolExecutor(workers) as ex:
        res = list(ex.map(one, entries))
    rows, K, cats = [], {}, []
    for (code, name, cls), bars in res:
        if len(bars) < MIN_BARS:
            continue
        b, pc = bars[-1], bars[-2][4]
        K[code] = [[di[x[0]], x[1], x[2], x[3], x[4], round(x[5] / 1000), 1.0] for x in bars]
        rows.append([code, name, "US", "", cls, b[4], round((b[4] / pc - 1) * 100, 2), pc, round(b[5] / 1000), b[0]])
    for _, _, cls in entries:
        if cls not in cats and any(r[4] == cls for r in rows):
            cats.append(cls)
    date = max((r[9] for r in rows), default="")
    return {"date": date, "cats": cats, "list": rows}, K, len(rows)


def read_entries(path):
    out, seen = [], set()
    for r in csv.DictReader(open(path, encoding="utf-8")):
        c = (r.get("代號") or "").strip().upper()
        if c and c not in seen:
            seen.add(c); out.append((c, (r.get("名稱") or c).strip(), (r.get("分類") or "其他").strip() or "其他"))
    return out


if __name__ == "__main__":
    if sys.argv[1:] != ["build"]:
        sys.exit(__doc__)
    pe = os.path.join(ROOT, "data", "etf_us.csv")
    if not os.path.exists(pe):
        sys.exit("沒有 ETF 清單（data/etf_us.csv）")
    entries = read_entries(pe)
    t = open(os.path.join(ROOT, "site", "us", "data.js"), encoding="utf-8").read()
    dates = json.loads(t[len("window.DATA="):-1])["dates"]
    E, K, n = build(entries, dates)
    if n < max(10, int(len(entries) * 0.7)):
        sys.exit(f"只抓到 {n}/{len(entries)} 檔，不寫檔")
    od = os.path.join(ROOT, "site", "us")
    json.dump(E, open(os.path.join(od, "etf.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    json.dump(K, open(os.path.join(od, "etfk.json"), "w"), separators=(",", ":"))
    print("ETF", n, "檔")
