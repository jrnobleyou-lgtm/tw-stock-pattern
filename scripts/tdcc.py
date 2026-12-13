"""集保戶股權分散表（11/29 使用者：籌碼分頁「集保大戶持股比例」）。
來源：集保結算所開放資料 https://opendata.tdcc.com.tw/getOD.ashx?id=1-5（只有「最新一週」全部證券，每週五資料、隔天週六公布，沒有歷史，所以每週存一份累積）。
欄位：資料日期,證券代號,持股分級(1～15＝依股數由小到大，16＝差異數調整，17＝合計),人數,股數,占集保庫存數比例%。
每週一檔 data/tdcc/YYYY-MM-DD.json：{代號:[p1,s1,p2,s2,…,p15,s15]}（人數、股數交錯，只存 1～15 級）。
用法：python3 scripts/tdcc.py      抓最新一週；檔案裡的「資料日期」已經存過就略過（不用抓的日期當檔名）。
build_all(n) 給 analyze.py：{代號:{"d":[日期],"h":[股東總人數],"p":[[15 級持股比例%]],"n":[最近兩週各級人數]}}（舊→新，近 n 週）。"""
import csv, glob, io, json, os, re, sys, time, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIR = os.path.join(ROOT, "data", "tdcc")
URL = "https://opendata.tdcc.com.tw/getOD.ashx?id=1-5"


def fetch_text(tries=3):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0"}), timeout=90) as r:
                return r.read().decode("utf-8-sig")
        except Exception as e:
            print("集保下載失敗", repr(e)[:80])
            time.sleep(5 + i * 5)
    return None


def parse(text):
    """回傳 (日期 YYYY-MM-DD, {代號: [p1,s1,...p15,s15]})；格式不對回傳 (None, {})。"""
    rd = csv.reader(io.StringIO(text))
    head = next(rd, [])
    try:
        i_d, i_c, i_l, i_p, i_s = (head.index(k) for k in ("資料日期", "證券代號", "持股分級", "人數", "股數"))
    except ValueError:
        return None, {}
    date, out = None, {}
    for r in rd:
        if len(r) <= max(i_d, i_c, i_l, i_p, i_s):
            continue
        c = r[i_c].strip()
        if not re.fullmatch(r"[0-9]{4,6}[A-Z]?", c):
            continue
        try:
            lv, p, s = int(r[i_l]), int(r[i_p]), int(r[i_s])
        except ValueError:
            continue
        if not 1 <= lv <= 15:
            continue
        date = date or r[i_d].strip()
        a = out.setdefault(c, [0] * 30)
        a[(lv - 1) * 2], a[(lv - 1) * 2 + 1] = p, s
    if not date or not re.fullmatch(r"\d{8}", date):
        return None, {}
    out = {c: a for c, a in out.items() if sum(a[1::2]) > 0}
    return "%s-%s-%s" % (date[:4], date[4:6], date[6:]), out


def save(date, data):
    os.makedirs(DIR, exist_ok=True)
    p = os.path.join(DIR, date + ".json")
    with open(p + ".tmp", "w") as f:
        json.dump(data, f, separators=(",", ":"))
    os.replace(p + ".tmp", p)


SITE_BIG = os.path.join(ROOT, "site", "tdcc_big.json")


def big_streak(vals):
    """千張大戶比例由舊到新的週資料 → 連續同方向的週數（12/13 使用者要求）。正＝連續增加、負＝連續減少；
    最後一週持平（差 <0.005）、只有 0～1 週資料＝0；中間遇到持平或方向改變就中斷。"""
    n, sgn = 0, 0
    for i in range(len(vals) - 1, 0, -1):
        d = round(vals[i] - vals[i - 1], 2)
        s = (d > 0) - (d < 0)
        if s == 0 or (sgn and s != sgn):
            break
        sgn = s
        n += 1
    return n * sgn


def write_big():
    """12/5 使用者：小助手「自選集保大戶」用。最近兩週「持股 1,000 張以上（第 15 級）」占集保庫存比例%。
    輸出 site/tdcc_big.json：{"d":[上週,本週],"s":{代號:[上週%,本週%,連續週數]}}（只放兩週都有資料的股票；前端直接讀，不用逐檔讀 f/）。
    連續週數（12/13）：正＝千張大戶連續增加幾週、負＝連續減少幾週（看全部已存的週，見 big_streak）。"""
    fs = sorted(glob.glob(os.path.join(DIR, "[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9].json")))[-52:]
    if len(fs) < 2:
        return 0
    ws = [json.load(open(p)) for p in fs]

    def big(a):
        return round(a[29] * 100.0 / (sum(a[1::2]) or 1), 2)
    out = {c: [big(ws[-2][c]), big(ws[-1][c]), big_streak([big(w[c]) for w in ws if c in w])] for c in ws[-1] if c in ws[-2]}
    res = {"d": [os.path.basename(p)[:10] for p in fs[-2:]], "s": out}
    with open(SITE_BIG + ".tmp", "w") as f:
        json.dump(res, f, separators=(",", ":"))
    os.replace(SITE_BIG + ".tmp", SITE_BIG)
    print("集保大戶比例：", res["d"], len(out), "檔")
    return 0


def run():
    txt = fetch_text()
    if not txt:
        print("集保：下載失敗")
        return 1
    date, data = parse(txt)
    if not date or len(data) < 1000:
        print("集保：格式不對或股票太少（%d），不存" % len(data))
        return 1
    if os.path.exists(os.path.join(DIR, date + ".json")):
        print("集保：", date, "已經有了，略過")
        return 0
    save(date, data)
    print("集保：已存", date, len(data), "檔")
    write_big()
    return 0


def build_all(n=52):
    fs = sorted(glob.glob(os.path.join(DIR, "[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9].json")))[-n:]
    weeks = [(os.path.basename(p)[:10], json.load(open(p))) for p in fs]
    codes = set()
    for _, d in weeks:
        codes.update(d)
    res = {}
    for c in codes:
        ds, hs, ps = [], [], []
        last2 = []
        for dt, d in weeks:
            a = d.get(c)
            if not a:
                continue
            tot = sum(a[1::2]) or 1
            ds.append(dt)
            hs.append(sum(a[0::2]))
            ps.append([round(a[k] * 100.0 / tot, 2) for k in range(1, 30, 2)])
            last2.append(a[0::2])
        if ds:
            res[c] = {"d": ds, "h": hs, "p": ps, "n": last2[-2:]}
    return res


if __name__ == "__main__":
    sys.exit(write_big() if "big" in sys.argv[1:] else run())
