"""美股盤中更新（11/23）：開盤期間每 5 分鐘抓 行情來源 報價，只更新線上 data.js 每檔的 close／pc／chg 與 usLive（美東時間），
首頁強弱族群由前端重算；型態、標籤不動。每輪只寫 1 筆 KV。休市日（抓不到今天的報價）自動結束。
用法：python3 us_intraday.py          （在 GitHub Actions 跑，身分用 OIDC；本機用 INGEST_KEY）"""
import datetime as dt, json, os, sys, time, urllib.request, urllib.parse
import sys as _s, os as _o; _s.path.insert(0, _o.path.dirname(_o.path.abspath(__file__))); from srcs import base as _src
from concurrent.futures import ThreadPoolExecutor
from zoneinfo import ZoneInfo

SITE = os.environ.get("SITE_URL", "https://news-findstockpattern-swing-breakout.news-stockpatten.workers.dev").rstrip("/")
API = SITE + "/api/us-ingest"
ET = ZoneInfo("America/New_York")
PERIOD = int(os.environ.get("US_LOOP_SEC", "300"))

def headers():
    h = {"User-Agent": "Mozilla/5.0"}
    if os.environ.get("INGEST_KEY"):
        h["X-Ingest-Key"] = os.environ["INGEST_KEY"]
    else:
        req = urllib.request.Request(os.environ["ACTIONS_ID_TOKEN_REQUEST_URL"] + "&audience=tw-stock-us",
                                     headers={"Authorization": "Bearer " + os.environ["ACTIONS_ID_TOKEN_REQUEST_TOKEN"]})
        h["Authorization"] = "Bearer " + json.loads(urllib.request.urlopen(req, timeout=30).read())["value"]
    return h

def kv_get(key):
    return urllib.request.urlopen(urllib.request.Request(API + "?key=" + key, headers=headers()), timeout=60).read()

def kv_put(key, data):
    for i in range(4):
        try:
            urllib.request.urlopen(urllib.request.Request(API + "?key=" + key, data=data, method="PUT",
                                   headers={**headers(), "Content-Type": "application/octet-stream"}), timeout=120).read()
            return
        except urllib.error.HTTPError as e:
            if e.code < 500 or i == 3: raise
            time.sleep(3 * (i + 1))

def spark(batch):
    syms = ",".join(c.replace(".", "-") for c in batch)
    for i in range(3):
        try:
            u = _src("SRC_SPARK") + "?symbols=%s&range=1d&interval=5m" % urllib.parse.quote(syms, safe=",-")
            return json.loads(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=30).read())
        except Exception:
            time.sleep(3 * (i + 1))
    return {}

def once():
    """回傳 (寫入檔數, 新報價比例)；沒寫就回 (0, 比例)"""
    b = kv_get("site/data.js").decode("utf-8")
    assert b.startswith("window.DATA=")
    D = json.loads(b[len("window.DATA="):].rstrip().rstrip(";"))
    codes = list(D["stocks"])
    batches = [codes[i:i + 20] for i in range(0, len(codes), 20)]
    with ThreadPoolExecutor(max_workers=4) as ex:
        res = list(ex.map(spark, batches))
    now = time.time(); today = dt.datetime.now(ET).date(); n = fresh = 0; last = 0
    for batch, r in zip(batches, res):
        for c in batch:
            q = r.get(c.replace(".", "-")); n += 1
            if not q or not q.get("close") or not q.get("timestamp"): continue
            ts = q["timestamp"][-1]
            if dt.datetime.fromtimestamp(ts, ET).date() != today or now - ts > 1800: continue
            px, pc = q["close"][-1], q.get("previousClose")
            if px is None or not pc: continue
            s = D["stocks"][c]; fresh += 1; last = max(last, ts)
            s["close"], s["pc"], s["chg"] = round(px, 2), round(pc, 2), round((px / pc - 1) * 100, 2)
    ratio = fresh / max(1, n)
    if ratio < 0.5: return 0, ratio
    D["usLive"] = {"date": today.isoformat(), "hms": dt.datetime.fromtimestamp(last, ET).strftime("%H:%M")}
    kv_put("site/data.js", ("window.DATA=" + json.dumps(D, ensure_ascii=False, separators=(",", ":")) + ";").encode("utf-8"))
    return 1, ratio

def main():
    start = time.time(); bad = 0; cyc = 0
    while True:
        e = dt.datetime.now(ET); m = e.hour * 60 + e.minute
        if e.weekday() >= 5 or m > 16 * 60 + 5:
            print("不在美股交易時段，結束"); return
        if m < 9 * 60 + 25:
            if m < 8 * 60 + 30: print("離開盤還早，結束"); return
            time.sleep(60); continue
        cyc += 1
        try:
            w, ratio = once(); print(f"第 {cyc} 輪 美東 {e:%H:%M} 新報價比例 {ratio:.0%} 寫入 {w}", flush=True)
        except Exception as ex:
            w, ratio = 0, 0; print("失敗", repr(ex)[:200], flush=True)
        bad = 0 if w else bad + 1
        if bad >= 8 and (time.time() - start) > 1800: print("連續沒有新報價，視為休市，結束"); return
        time.sleep(PERIOD)

main()
