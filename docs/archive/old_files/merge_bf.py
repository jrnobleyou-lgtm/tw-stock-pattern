"""把 backfill-data 分支的官方月檔（bf/YYYYMM.csv.gz）轉成 data/hist_old/<年>.csv.gz（2016～2020）與 2021_pre.csv.gz（2021-01～05），
欄位跟現有 hist_old 一樣（date,code,market,open,high,low,close,volume）；收盤價空白（當天沒成交）的列丟掉。
用法：python3 merge_bf.py <bf 資料夾>"""
import csv, glob, gzip, json, os, sys, collections
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src = sys.argv[1]
by = collections.defaultdict(list)
RATIO = json.load(open(os.path.join(ROOT, "data", "hist_old", "seam_ratios.json")))      # 跟 merge_old.py 一樣：舊價乘上該檔接縫比例，才接得起來現有資料
for f in sorted(glob.glob(os.path.join(src, "*.csv.gz"))):
    for r in csv.DictReader(gzip.open(f, "rt", encoding="utf-8", newline="")):
        if r["close"] == "" or r["open"] == "" or float(r["close"]) <= 0:
            continue
        y = r["date"][:4]
        key = "2021_pre" if y == "2021" else y
        by[key].append([r["date"], r["code"], r["market"], *[round(float(r[k]) * RATIO.get(r["code"], 1.0), 4) for k in ("open", "high", "low", "close")], str(int(float(r["volume"] or 0)))])
for key, rows in sorted(by.items()):
    rows.sort(key=lambda x: (x[0], x[1]))
    with gzip.open(os.path.join(ROOT, "data", "hist_old", key + ".csv.gz"), "wt", encoding="utf-8", newline="") as fo:
        w = csv.writer(fo); w.writerow(["date", "code", "market", "open", "high", "low", "close", "volume"]); w.writerows(rows)
    print(key, len(rows))
