"""台指期（TX）、電子期（TE）、金融期（TF）的 1 小時 K：用期交所每天公布的「期貨每筆成交資料」合成。
來源只保留最近約 30 個交易日，所以每天增量下載、累積存起來。
輸出：
  data/txh_raw.json  累積的小時 K：{"days":[已處理的成交日期], "TX":{"YYYYMMDD HH":[開,高,低,收,量,到期月]}, "TE":…, "TF":…}（保留近 150 天）
  site/txh.json      給網頁用的精簡版：{"gen","t":["MMDD HH",…],"tx":[[開,高,低,收],…],"te":[收…],"tf":[收…]}（最近 NBARS 根；時間軸＝大台有成交的小時；
                     電子期、金融期沒成交的小時沿用上一筆收盤價）
成交日期欄是日曆日（夜盤跨午夜時是下一個日曆日），小時用成交時間的「時」；每個產品每個小時只取到期月最近的月契約，週契約與價差單略過。
用法：fetch_txh.py（增量）／ fetch_txh.py --days 35（回補天數）"""
import datetime, io, json, os, subprocess, sys, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "txh_raw.json")
OUT = os.path.join(ROOT, "site", "txh.json")
URL = "https://www.taifex.com.tw/file/taifex/Dailydownload/DailydownloadCSV/Daily_{}.zip"
PRODS = ("TX", "TE", "TF")
KEEP_DAYS = 150
NBARS = 2000


def parse_lines(lines):
    """逐筆成交行 → {(產品,'YYYYMMDD HH'): [開,高,低,收,量,到期月]}。壞行略過。"""
    g = {}
    for l in lines:
        p = [x.strip() for x in l.split(",")]
        if len(p) < 6 or p[1] not in PRODS:
            continue
        d, c, m, t = p[0], p[1], p[2], p[3].zfill(6)
        if not (len(d) == 8 and d.isdigit() and len(m) == 6 and m.isdigit() and t.isdigit()):
            continue                                   # 週契約（含 W）、價差單（含 /）、壞資料
        try:
            pr, q = float(p[4]), int(p[5])
        except ValueError:
            continue
        g.setdefault((c, d + " " + t[:2]), []).append((t, m, pr, q))
    out = {}
    for k, v in g.items():
        mn = min(x[1] for x in v)
        v = sorted(x for x in v if x[1] == mn)
        pr = [x[2] for x in v]
        out[k] = [pr[0], max(pr), min(pr), pr[-1], sum(x[3] for x in v), mn]
    return out


def build_site(raw, nbars=NBARS):
    ax = sorted(raw["TX"])[-nbars:]
    res = {"gen": datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).strftime("%Y-%m-%d %H:%M"),
           "t": [k[4:8] + " " + k[9:] for k in ax], "tx": [raw["TX"][k][:4] for k in ax]}
    for c in ("TE", "TF"):
        pool = raw.get(c, {})
        prior = [pool[k][3] for k in sorted(pool) if k < (ax[0] if ax else "")]
        last = prior[-1] if prior else None
        s = []
        for k in ax:
            if k in pool:
                last = pool[k][3]
            s.append(last)
        res[c.lower()] = s
    return res


def fetch_day(ymd):
    """下載某一天的逐筆成交檔，只回傳 TX／TE／TF 的行；沒有這天（假日）或失敗回 None。"""
    zp = os.path.join("/tmp", f"txh_{ymd}.zip")
    for i in range(2):
        r = subprocess.run(["curl", "-sS", "--max-time", "180", "-A", "Mozilla/5.0", URL.format(ymd), "-o", zp], capture_output=True)
        try:
            z = zipfile.ZipFile(zp)
            txt = z.read(z.namelist()[0]).decode("cp950", "replace").splitlines()[1:]
            os.remove(zp)
            return [l for l in txt if l.split(",")[1].strip() in PRODS]
        except Exception:
            if r.returncode == 0:
                break                                  # 收到的不是 zip＝沒有這天，不重試
    if os.path.exists(zp):
        os.remove(zp)
    return None


def main():
    days_back = int(sys.argv[sys.argv.index("--days") + 1]) if "--days" in sys.argv else 35
    raw = json.load(open(RAW)) if os.path.exists(RAW) else {"days": [], **{c: {} for c in PRODS}}
    today = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).date()
    new = 0
    for i in range(days_back, -1, -1):
        d = today - datetime.timedelta(days=i)
        ymd = d.strftime("%Y_%m_%d")
        if d.weekday() >= 5 or ymd in raw["days"]:
            continue
        lines = fetch_day(ymd)
        if lines is None:
            continue
        for (c, k), v in parse_lines(lines).items():
            raw[c][k] = v                              # 同一小時重算覆蓋（當天檔可能分次更新）
        if i > 0:
            raw["days"].append(ymd)                    # 今天的檔可能還沒收完，明天再抓一次
        new += 1
    cut = (today - datetime.timedelta(days=KEEP_DAYS)).strftime("%Y%m%d")
    for c in PRODS:
        raw[c] = {k: v for k, v in raw[c].items() if k[:8] >= cut}
    raw["days"] = sorted(set(raw["days"]))[-KEEP_DAYS:]
    if not raw["TX"]:
        sys.exit("沒有任何台指期小時資料，不寫檔")
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(raw, open(RAW, "w"), separators=(",", ":"))
    json.dump(build_site(raw), open(OUT, "w"), separators=(",", ":"))
    print(f"新增 {new} 天；累積 {len(raw['days'])} 天、台指期 {len(raw['TX'])} 根小時K")


if __name__ == "__main__":
    main()
