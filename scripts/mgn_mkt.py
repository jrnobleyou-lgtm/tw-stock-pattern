"""大盤融資餘額（加權、櫃買）與整體融資維持率（證交所，只有上市）。12/2 使用者規格：指數頁多兩個按鈕。
來源（都是官方公開資料，由後端抓、前端只讀網站自己的 mgn.json）：
  · 加權融資餘額：證交所 MI_MARGN（selectType=MS）「融資金額(仟元)」今日餘額
  · 櫃買融資餘額：櫃買中心 margin/balance 的合計列「融資金(仟元)」今日餘額
  · 整體融資維持率：證交所 BFIJ3U_TREND（每次最多 60 個交易日，date＝最後一天）欄位 keepRate（百分比）。櫃買沒有這個資料。
資料每天約 21:30 之後才公布（不固定）；Worker 台灣 21:30、22:00、22:30、23:00 各叫一次 mgn.yml，抓到最新交易日就存，已經有就略過。
檔案：data/margin_mkt.json  {"TWII":{"YYYY-MM-DD":[融資餘額億,維持率或null]},"OTC":{"YYYY-MM-DD":[融資餘額億,null]}}
      site/mgn.json         {"u":更新時間,"t":{"TWII":{"d":[],"b":[],"k":[]},"OTC":{"d":[],"b":[]}}}（前端用）
抓不到就保留舊資料，不補零、不造假；維持率不是第三方估算值。追繳線（120%）寫在前端 MGN_CALL 參數，可調。
用法：python3 scripts/mgn_mkt.py update          抓最近幾個交易日（排程用）
      python3 scripts/mgn_mkt.py backfill 500    回補約 N 個交易日"""
import datetime as dt, json, os, re, sys, time, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data", "margin_mkt.json")
SITE = os.path.join(ROOT, "site", "mgn.json")
UA = {"User-Agent": "Mozilla/5.0"}
GAP = {"twse": 3.0, "tpex": 1.0}              # 每次請求間隔秒數（證交所有流量限制，12/2 連續 1.2 秒一次就被擋了，所以放慢）


FAILS = [0]


def get(url, tries=3):
    if FAILS[0] >= 6:                       # 連續失敗太多＝被擋了，這輪不再打（資料已存，下次續跑）
        return None
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40) as r:
                FAILS[0] = 0
                return json.loads(r.read().decode("utf-8"))
        except Exception as e:
            err = repr(e)[:70]
            time.sleep(3 + i * 4)
    FAILS[0] += 1
    print("失敗", url[-70:], err)
    return None


def num(s):
    try:
        return float(str(s).replace(",", ""))
    except Exception:
        return None


def twse_bal(d):
    """加權融資餘額（億）；d＝datetime.date。當天沒資料（休市／還沒公布）回傳 None。"""
    j = get(f"https://www.twse.com.tw/rwd/zh/marginTrading/MI_MARGN?date={d:%Y%m%d}&selectType=MS&response=json")
    time.sleep(GAP["twse"])
    if not j or j.get("stat") != "OK":
        return None
    for t in j.get("tables") or []:
        for r in t.get("data") or []:
            if r and "融資金額" in str(r[0]):
                v = num(r[5])
                return round(v / 1e5, 1) if v else None      # 仟元 → 億（1 億 = 100,000 仟元）
    return None


def otc_bal(d):
    """櫃買融資餘額（億）。"""
    j = get(f"https://www.tpex.org.tw/www/zh-tw/margin/balance?date={d:%Y/%m/%d}&response=json")
    time.sleep(GAP["tpex"])
    if not j:
        return None
    t = (j.get("tables") or [{}])[0]
    if str(t.get("date", "")).replace("/", "") != f"{d.year - 1911}{d:%m%d}":    # 休市日網站會回最近一個交易日，要擋掉
        return None
    for r in t.get("summary") or []:
        if len(r) > 6 and "融資金" in str(r[1]):
            v = num(r[6])
            return round(v / 1e5, 1) if v else None
    return None


def twse_keep(d):
    """回傳 {YYYY-MM-DD: 維持率}，d 之前最多 60 個交易日。"""
    j = get(f"https://www.twse.com.tw/rwd/zh/marginTrading/BFIJ3U_TREND?response=json&date={d:%Y%m%d}&days=60")
    time.sleep(GAP["twse"])
    out = {}
    if j and j.get("stat") == "OK":
        for x in j.get("data") or []:
            k = x.get("keepRate")
            ds = str(x.get("date", ""))
            if k and len(ds) == 8:
                out[f"{ds[:4]}-{ds[4:6]}-{ds[6:]}"] = float(k)
    return out


def load():
    if os.path.exists(DATA):
        return json.load(open(DATA, encoding="utf-8"))
    return {"TWII": {}, "OTC": {}}


def save(db):
    for k in db:
        db[k] = dict(sorted(db[k].items()))
    json.dump(db, open(DATA, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    out = {"u": dt.datetime.now(dt.timezone(dt.timedelta(hours=8))).strftime("%Y-%m-%d %H:%M"), "t": {}}
    for k, v in db.items():
        ds = list(v)
        out["t"][k] = {"d": ds, "b": [v[d][0] for d in ds], "k": [v[d][1] for d in ds]}
    json.dump(out, open(SITE, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))


def days_back(n):
    d, out = dt.date.today(), []
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d)
        d -= dt.timedelta(days=1)
    return out


def put(db, mk, ds, bal=None, keep=None):
    cur = db[mk].get(ds) or [None, None]
    if bal is not None:
        cur[0] = bal
    if keep is not None:
        cur[1] = keep
    if cur[0] is not None or cur[1] is not None:
        db[mk][ds] = cur


def run(n, backfill):
    db = load()
    have = set(db["TWII"]) if not backfill else set()
    got = 0
    for i, d in enumerate(days_back(n)):
        ds = d.isoformat()
        if not backfill and ds in db["TWII"] and ds in db["OTC"] and db["TWII"][ds][0] is not None and db["OTC"][ds][0] is not None:
            continue                                                    # 已經有（update 模式只補缺的）
        if backfill and ds in db["TWII"] and db["TWII"][ds][0] is not None and ds in db["OTC"]:
            continue                                                    # 回補可續跑
        a, b = twse_bal(d), otc_bal(d)
        if a is not None:
            put(db, "TWII", ds, bal=a)
        if b is not None:
            put(db, "OTC", ds, bal=b)
        got += (a is not None) + (b is not None)
        if backfill and i % 20 == 19:
            save(db)                                                    # 每 20 天存一次，被擋也不會白做；下次續跑
            print("回補到", ds, "加權", len(db["TWII"]), "櫃買", len(db["OTC"]), flush=True)
    # 維持率：每次 60 個交易日，往前每 85 個日曆天抓一段
    d, seg = dt.date.today(), (1 if not backfill else max(1, n // 55 + 1))
    for _ in range(seg):
        for ds, k in twse_keep(d).items():
            put(db, "TWII", ds, keep=k)
        d -= dt.timedelta(days=85)
    save(db)
    print("完成：加權", len(db["TWII"]), "天，櫃買", len(db["OTC"]), "天，最新", max(db["TWII"]) if db["TWII"] else None, flush=True)


if __name__ == "__main__":
    m = sys.argv[1] if len(sys.argv) > 1 else "update"
    if m == "backfill":
        run(int(sys.argv[2]) if len(sys.argv) > 2 else 500, True)
    else:
        run(8, False)
