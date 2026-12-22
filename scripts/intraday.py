"""盤中更新：向網站的 /api/mis（Cloudflare 代抓證交所即時行情）取全市場現價，
組成「今天的暫時日 K」寫到 data/intraday.csv（不進版控），build_prices.py 會把它接在歷史後面一起分析。
若某檔昨收參考價 ≠ 昨天收盤（今天除權息），另寫 data/intraday_adjust.csv 讓還原價正確。
輸出 data/intraday_meta.json（資料時間、檔數）；沒有新資料就不產生檔案。"""
import csv, glob, json, os, sys, time, urllib.request, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.environ.get("SITE_URL", "").rstrip("/")
if not SITE:
    sys.exit("缺少 SITE_URL")
for f in ("intraday.csv", "intraday_adjust.csv", "intraday_meta.json"):
    p = os.path.join(ROOT, "data", f)
    if os.path.exists(p): os.remove(p)

groups = list(csv.DictReader(open(os.path.join(ROOT, "data", "groups_tw_all.csv"), encoding="utf-8")))
mk = {g["代號"]: (g.get("市場") or "") for g in groups}
last = {}                                   # 每檔歷史最後一筆（日期, 收盤）
for f in sorted(glob.glob(os.path.join(ROOT, "data", "hist", "*.csv")))[-2:]:
    for r in csv.DictReader(open(f, encoding="utf-8")):
        if r["code"] not in last or r["date"] >= last[r["code"]][0]:
            last[r["code"]] = (r["date"], float(r["close"]))
adj_have = set()
ap = os.path.join(ROOT, "data", "adjust.csv")
if os.path.exists(ap):
    adj_have = {(r["code"], r["exdate"]) for r in csv.DictReader(open(ap, encoding="utf-8"))}

from oidc import auth_headers
from intraday_carry import tw_today, load_prev, load_prev_ts, save_prev, order_codes, merge_carry, lock_price, use_backup, load_down, save_down, stale_first

T0 = time.time(); BUDGET = 360          # 12/16：單輪抓取最多 6 分鐘，來源不穩時抓到多少用多少
bad_chunks = 0                           # 連續失敗的批次數：到 4 就放棄這一輪

def dead():
    return bad_chunks >= 4 or time.time() - T0 > BUDGET

def fetch(chunk, tries=2):                # 12/18：重試 3→2 次（Worker 端自己還會重試，少打來源）
    global bad_chunks
    if dead():
        return []
    url = SITE + "/api/mis?ex_ch=" + "%7C".join(chunk)
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", **auth_headers()})
            t1 = time.time()
            with urllib.request.urlopen(req, timeout=20) as r:      # 12/18：單次逾時 25→20 秒
                out = json.loads(r.read().decode("utf-8")).get("msgArray") or []
                bad_chunks = 0
                print(f"  成功 {len(chunk)} 檔 {time.time() - t1:.1f} 秒")   # 12/18：記每批耗時，看來源不穩時逾時值夠不夠
                return out
        except Exception as e:
            print("  失敗", repr(e)[:80]); time.sleep(2 * (i + 1))
            if time.time() - T0 > BUDGET: break
    bad_chunks += 1
    return []

def num(x):
    try:
        v = float(str(x).replace(",", ""))
        return v if v > 0 else None
    except ValueError:
        return None

chs = [("tse_" if mk.get(g["代號"], "").upper().startswith("TWSE") else "otc_") + g["代號"].lower() + ".tw" for g in groups if g["代號"].isdigit() and len(g["代號"]) == 4]
rows, adjs, tmax, dmax = [], [], "", ""
fetched_ts = {}                         # 12/21 每檔這輪抓到的時間（備援補價比新舊用）
got = set()
locked = []
def take(m):
    global dmax, tmax
    code = m.get("c", "")
    d = str(m.get("d", ""))
    got.add(code)
    fetched_ts[code] = time.time()
    o, h, l, y = (num(m.get(k)) for k in ("o", "h", "l", "y"))
    z = num(m.get("z"))
    lp = lock_price(m)                                   # 12/18 漲停／跌停鎖死沒成交：用漲跌停價當現價與開盤價
    if lp:
        z = lp; o = o or lp
    bid = next((num(t) for t in str(m.get("b", "")).split("_") if num(t)), None)
    c = z if z else (bid or o)
    if len(d) != 8 or None in (o, c) or code not in last:
        return
    h = max(h or 0, o, c); l = min(l or 1e18, o, c)        # 最高／最低缺值（0）時用開盤、現價補
    date = f"{d[:4]}-{d[4:6]}-{d[6:]}"
    if date <= last[code][0]:
        return                                         # 官方資料已經有這天
    v = int((num(m.get("v")) or 0) * 1000)
    rows.append([date, code, "TWSE" if m.get("ex") == "tse" else "TPEX", o, h, l, c, v])
    if lp: locked.append(code)
    if date > dmax: dmax, tmax = date, ""
    if date == dmax: tmax = max(tmax, m.get("t", ""))
    if y and abs(y / last[code][1] - 1) > 4e-4 and (code, date) not in adj_have:
        adjs.append([code, date, round(y / last[code][1], 6)])
PREV_ROWS = load_prev(tw_today())
chs = order_codes(chs, PREV_ROWS)          # 12/17 上一輪沒抓到的先抓
todo = chs
skip_main = False
if load_down(tw_today()):                  # 12/22 上一輪主來源連續失敗：先小量試 2 批，都不通就整輪改走備援
    for i in (0, 100):
        for m in fetch(chs[i:i + 100], tries=1):
            take(m)
        if got: break
    skip_main = not got
    if skip_main: print("主來源試探失敗，這輪直接改走備援")
    else:
        bad_chunks = 0
        todo = [x for x in chs if x.split("_")[1].split(".")[0] not in got]
for rnd, size in enumerate(() if skip_main else (100, 50, 25)):   # 第一輪每批 100 檔；沒抓到的再用小批次補抓
    for i in range(0, len(todo), size):
        if dead():                                       # 12/18：預算用完或連壞 4 批就直接跳出，不再空睡（原本剩下約 90 批每批白睡 2 秒）
            break
        for m in fetch(todo[i:i + size]):
            take(m)
        time.sleep(2)
    if dead():
        todo = [x for x in chs if x.split("_")[1].split(".")[0] not in got]
        print(f"預算用完或來源連續失敗，停止抓取，還缺 {len(todo)} 檔")
        break
    todo = [x for x in chs if x.split("_")[1].split(".")[0] not in got]
    print(f"第 {rnd + 1} 輪後還缺 {len(todo)} 檔")
    if not todo: break
# 12/21 備援：主來源這輪仍沒抓到的股票，改向 /api/mis2（約延遲 20 分、網址在 Worker 機密設定）補價；上一輪那筆比備援新就不蓋
PREV_TS = load_prev_ts(tw_today())
for k, v in PREV_TS.items():
    fetched_ts.setdefault(k, v)
main_down = skip_main or dead()
save_down(main_down, tw_today())
bk_n, bk_fail, T1 = 0, 0, time.time()
BK_BUDGET = 300 if main_down else 150          # 12/22 主來源掛掉時，省下的時間留給備援補完
miss = stale_first([x for x in chs if x.split("_")[1].split(".")[0] not in got], PREV_TS)
for i in range(0, len(miss), 20):
    if bk_fail >= 5 or time.time() - T1 > BK_BUDGET:
        break
    try:
        req = urllib.request.Request(SITE + "/api/mis2?ex_ch=" + "%7C".join(miss[i:i + 20]), headers={"User-Agent": "Mozilla/5.0", **auth_headers()})
        with urllib.request.urlopen(req, timeout=25) as r:
            arr = json.loads(r.read().decode("utf-8")).get("msgArray") or []
        bk_fail = 0
    except Exception as e:
        bk_fail += 1; print("  備援失敗", repr(e)[:80]); continue
    for m in arr:
        c, bt = m.get("c", ""), float(m.get("bt") or 0)
        if bt and use_backup(c, bt, PREV_ROWS, PREV_TS):
            n0 = len(rows); take(m); fetched_ts[c] = bt
            bk_n += len(rows) - n0
print(f"備援補價 {bk_n} 檔（原本缺 {len(miss)} 檔）")
if not dmax and PREV_ROWS: dmax = tw_today()                  # 整輪都抓不到（來源掛了）：用上一輪的資料，網站不要變空
rows, carried = merge_carry(rows, PREV_ROWS) if dmax == tw_today() else (rows, 0)      # 12/17 這輪沒抓到的沿用上一輪的價，不要變成停牌
print("沿用上一輪", carried, "檔；漲跌停鎖死補價", len(set(locked)), "檔")
print("盤中資料：", len(rows), "檔；日期", dmax, "時間", tmax, "；今日除權息", len(adjs))
if len(rows) < 100:
    sys.exit("資料太少（可能休市或來源失敗），不更新")
with open(os.path.join(ROOT, "data", "intraday.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["date", "code", "market", "open", "high", "low", "close", "volume"]); w.writerows(rows)
with open(os.path.join(ROOT, "data", "intraday_adjust.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["code", "exdate", "k"]); w.writerows(adjs)
save_prev(rows, dmax, ts=fetched_ts)
json.dump({"date": dmax, "hms": tmax[:5], "n": len(rows), "carried": carried}, open(os.path.join(ROOT, "data", "intraday_meta.json"), "w"))
