"""新上市櫃自動加入族群清單（12/17 使用者：不要等他填試算表，隔天才出現也沒關係）。
行情裡出現「不在 data/groups_tw_all.csv」的一般股票代號、而且不是資料一開始就有的（＝後來才新出現），就補一列：
主族群「新上市櫃（待分類）」、把握度 U；網站會顯示成「新股」。之後使用者在試算表填族群，每週同步（apply_groups.py 只更新試算表有的代號）會改過去，不會被洗掉。
不收：ETF（00 開頭）、存託憑證（91 開頭）、非 4 位數字代號。"""
import csv, glob, io, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GROUP = "新上市櫃（待分類）"
OK = re.compile(r"^(?!00|91)\d{4}$")


def find_new(hist_files, known):
    """hist_files：最近兩個月的歷史檔路徑；known：已在族群清單的代號。回傳 {代號: 市場}。"""
    first, mk, d0 = {}, {}, "9999"
    for f in hist_files:
        for r in csv.DictReader(open(f, encoding="utf-8")):
            d0 = min(d0, r["date"])
            first.setdefault(r["code"], r["date"])
            first[r["code"]] = min(first[r["code"]], r["date"])
            mk[r["code"]] = r["market"]
    return {c: mk[c] for c, d in first.items() if c not in known and OK.match(c) and d > d0}


LAST = []                                                         # 12/19 這一輪新補進去的（代號、名稱、市場），給 daily_update 寫提醒檔


def add_rows(path, new, names):
    raw = open(path, encoding="utf-8", newline="").read()
    rd = csv.DictReader(io.StringIO(raw))
    fields, rows = rd.fieldnames, list(rd)
    have = {r["代號"] for r in rows}
    added = []
    for c in sorted(new):
        if c in have or not names.get(c):
            continue                                              # 查不到名稱就先不加（下一輪再試）
        rows.append({"代號": c, "名稱": names[c], "官方產業別": "其他", "主族群": GROUP, "把握度": "U", "市場": new[c],
                     "備註": "自動加入（新上市櫃，待分類）"})
        added.append(f"{c} {names[c]}")
        LAST.append({"c": c, "n": names[c], "m": new[c]})
    if added:
        w = csv.DictWriter(open(path, "w", encoding="utf-8", newline=""), fieldnames=fields, restval="", lineterminator="\r\n" if "\r\n" in raw else "\n")
        w.writeheader()
        w.writerows(rows)
    return added


def run(names, hist_dir=None, path=None):
    hist_dir = hist_dir or os.path.join(ROOT, "data", "hist")
    path = path or os.path.join(ROOT, "data", "groups_tw_all.csv")
    known = {r["代號"] for r in csv.DictReader(open(path, encoding="utf-8"))}
    new = find_new(sorted(glob.glob(os.path.join(hist_dir, "*.csv")))[-2:], known)
    LAST.clear()
    return add_rows(path, new, names) if new else []
