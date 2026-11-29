"""個股三大法人買賣超（11/29 使用者：消息頁／籌碼分頁，像三竹）。
上市＝證交所 T86（ALLBUT0999 排除權證）、上櫃＝櫃買 3itrade_hedge_result；單位股→張。
外資＝外陸資＋外資自營商、投信、自營商（自行＋避險）。每天一個檔 data/inst/YYYY/MMDD.json：{代號:[外資,投信,自營]}（張，整數）。
用法：python3 scripts/inst.py            補近 N 天缺的（預設 12 個日曆天內的缺檔，最多 10 個）
      python3 scripts/inst.py backfill 45  回補近 45 個日曆天
build(code, n) 給 analyze.py 用：回傳 {"d":[日期...],"r":[[外,投,自]...]}（舊→新，近 n 個交易日）。
"""
import json, os, sys, time, datetime, urllib.request, glob

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIR = os.path.join(ROOT, "data", "inst")
UA = {"User-Agent": "Mozilla/5.0"}


def get(url, tries=3):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception:
            time.sleep(2 + i * 2)
    return None


def n(s):
    try:
        return int(str(s).replace(",", "").strip())
    except Exception:
        return 0


def lots(sh):
    return int(round(sh / 1000.0))


def fetch_twse(d):
    j = get("https://www.twse.com.tw/rwd/zh/fund/T86?date=%s&selectType=ALLBUT0999&response=json" % d.strftime("%Y%m%d"))
    if not j or j.get("stat") != "OK" or not j.get("data"):
        return None
    if j.get("date") and j["date"] != d.strftime("%Y%m%d"):
        return None
    out = {}
    for r in j["data"]:
        if len(r) < 19:
            continue
        out[r[0].strip()] = [lots(n(r[4]) + n(r[7])), lots(n(r[10])), lots(n(r[11]))]
    return out


def fetch_tpex(d):
    roc = "%d/%02d/%02d" % (d.year - 1911, d.month, d.day)
    j = get("https://www.tpex.org.tw/web/stock/3insti/daily_trade/3itrade_hedge_result.php?l=zh-tw&t=D&d=%s&o=json" % roc)
    try:
        t = j["tables"][0]
        if t.get("date") != roc or not t.get("data"):
            return None
    except Exception:
        return None
    out = {}
    for r in t["data"]:
        if len(r) < 24:
            continue
        out[r[0].strip()] = [lots(n(r[10])), lots(n(r[13])), lots(n(r[22]))]
    return out


def path(d):
    return os.path.join(DIR, str(d.year), d.strftime("%m%d") + ".json")


def fetch_day(d, wait=6):
    """抓一天（上市＋上櫃）；兩邊都有才存檔。回傳 True＝已存。上櫃公布得比上市早，上市沒有就等下一輪。"""
    a = fetch_twse(d)
    time.sleep(wait)
    b = fetch_tpex(d)
    time.sleep(wait)
    if not a or not b:
        return False
    a.update(b)
    os.makedirs(os.path.dirname(path(d)), exist_ok=True)
    with open(path(d), "w") as f:
        json.dump(a, f, ensure_ascii=False, separators=(",", ":"))
    return True


def have(d):
    return os.path.exists(path(d))


def run(days=12, cap=10):
    """補近 days 個日曆天內缺的平日（週末與休市日抓不到就略過；休市日每輪都會再問一次，所以同一天只問一次：記在 data/inst/_skip.json）。"""
    sk_p = os.path.join(DIR, "_skip.json")
    try:
        skip = json.load(open(sk_p))
    except Exception:
        skip = {}
    today = datetime.date.today()
    got = tried = 0
    for k in range(days, -1, -1):
        d = today - datetime.timedelta(days=k)
        if d.weekday() >= 5 or have(d) or skip.get(d.isoformat(), 0) >= 3:
            continue
        if tried >= cap:
            break
        tried += 1
        if fetch_day(d):
            got += 1
            print("法人", d, "已存")
        elif k >= 3:                                   # 超過 3 天還是沒有＝休市日，之後不再問
            skip[d.isoformat()] = skip.get(d.isoformat(), 0) + 1
            print("法人", d, "沒資料（休市？）")
    os.makedirs(DIR, exist_ok=True)
    json.dump(skip, open(sk_p, "w"))
    return got


def build_all(n=60):
    """回傳 {代號: {"d":[日期],"r":[[外,投,自],...]}}（近 n 個有資料的交易日，舊→新；該日沒這檔就補 [0,0,0]）。"""
    fs = sorted(glob.glob(os.path.join(DIR, "*", "[0-9][0-9][0-9][0-9].json")))[-n:]
    days = []
    for p in fs:
        y = os.path.basename(os.path.dirname(p))
        days.append(("%s-%s-%s" % (y, os.path.basename(p)[:2], os.path.basename(p)[2:4]), json.load(open(p))))
    res = {}
    codes = set()
    for _, dd in days:
        codes.update(dd)
    for c in codes:
        res[c] = {"d": [d for d, _ in days], "r": [dd.get(c, [0, 0, 0]) for _, dd in days]}
    return res


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "backfill":
        run(int(sys.argv[2]) if len(sys.argv) > 2 else 45, 100)
    else:
        run()
