"""用官方單日資料（證交所＋櫃買）補歷史日K，每月存一個壓縮檔，可續跑。
用法：python3 backfill_official.py <起YYYY-MM-DD> <迄YYYY-MM-DD> [輸出資料夾]
輸出：<資料夾>/YYYYMM.csv.gz（date,code,name,market,open,high,low,close,volume；volume 單位＝股）
已存在的月份整月略過；證交所被擋會退避重試，仍失敗該月不存檔。
"""
import csv, gzip, json, os, re, sys, time, datetime, urllib.request, urllib.parse
UA = {"User-Agent": "Mozilla/5.0"}
CODE = re.compile(r"^\d{4}$")
SLEEP = float(os.environ.get("TWSE_SLEEP", "6"))
OUT = sys.argv[3] if len(sys.argv) > 3 else "bf"
os.makedirs(OUT, exist_ok=True)

def get(url, tries=4):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception:
            time.sleep(10 * (i + 1))
    return None

def num(s):
    try:
        return float(str(s).replace(",", "").strip())
    except ValueError:
        return None

def twse(d):
    j = get("https://www.twse.com.tw/rwd/zh/afterTrading/MI_INDEX?date=%s&type=ALLBUT0999&response=json" % d.strftime("%Y%m%d"))
    if j is None: return None
    rows = []
    if j.get("stat") == "OK":
        for t in j.get("tables", []):
            f = t.get("fields", [])
            if "證券代號" in f and "收盤價" in f:
                ix = {k: f.index(k) for k in ("證券代號", "證券名稱", "成交股數", "開盤價", "最高價", "最低價", "收盤價")}
                for r in t["data"]:
                    if CODE.match(r[ix["證券代號"]]):
                        rows.append([r[ix["證券代號"]], r[ix["證券名稱"]].strip(), "TWSE", num(r[ix["開盤價"]]), num(r[ix["最高價"]]), num(r[ix["最低價"]]), num(r[ix["收盤價"]]), num(r[ix["成交股數"]])])
    return {"ok": j.get("stat") == "OK", "rows": rows}

def tpex(d):
    j = get("https://www.tpex.org.tw/www/zh-tw/afterTrading/otc?date=%s&type=EW&response=json" % urllib.parse.quote(d.strftime("%Y/%m/%d"), safe=""))
    if j is None: return None
    rows = []
    if j.get("tables"):
        for r in j["tables"][0].get("data", []):
            if CODE.match(r[0]):
                rows.append([r[0], r[1].strip(), "TPEX", num(r[4]), num(r[5]), num(r[6]), num(r[2]), num(r[7])])
    return {"rows": rows}

def need(fn, d):
    for _ in range(6):
        r = fn(d)
        if r is not None: return r
        print("  被擋/失敗，退避 5 分鐘", fn.__name__, d, flush=True)
        time.sleep(300)
    raise SystemExit(f"放棄 {d}")

a = datetime.date.fromisoformat(sys.argv[1]); b = datetime.date.fromisoformat(sys.argv[2])
months = {}
d = a
while d <= b:
    if d.weekday() < 5: months.setdefault(d.strftime("%Y%m"), []).append(d)
    d += datetime.timedelta(1)
for ym, ds in sorted(months.items()):
    fn = os.path.join(OUT, ym + ".csv.gz")
    if os.path.exists(fn):
        print(ym, "已有，略過"); continue
    out, n = [], 0
    for d in ds:
        A = need(twse, d)
        time.sleep(SLEEP)
        if not A["ok"]: continue                     # 休市日
        B = need(tpex, d); time.sleep(0.5)
        n += 1
        for r in A["rows"] + B["rows"]:
            out.append([d.isoformat()] + r)
    with gzip.open(fn + ".tmp", "wt", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["date", "code", "name", "market", "open", "high", "low", "close", "volume"]); w.writerows(out)
    os.replace(fn + ".tmp", fn)
    print(ym, "交易日", n, "列", len(out), flush=True)
