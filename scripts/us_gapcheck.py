"""美股日K缺日檢查（只列清單，不改任何資料）。
讀 data/us/hist.csv：多數股票都有資料的日子視為交易日；
逐檔找出「第一天～最後一天之間缺了哪幾天」，以及「最後一天落後」的股票。
用法：python3 scripts/us_gapcheck.py [hist.csv]"""
import csv, os, sys, collections

def find_gaps(rows, min_share=0.5):
    """rows: [(date, code)]。回傳 (交易日清單, {代號: 缺的日子}, {代號: 最後一天})。"""
    by = collections.defaultdict(set)
    cnt = collections.Counter()
    for d, c in rows:
        by[c].add(d); cnt[d] += 1
    n = len(by)
    cal = sorted(d for d, k in cnt.items() if n and k >= n * min_share)
    gaps, last = {}, {}
    for c, ds in by.items():
        last[c] = max(ds)
        lo, hi = min(ds), max(ds)
        miss = [d for d in cal if lo <= d <= hi and d not in ds]
        if miss:
            gaps[c] = miss
    return cal, gaps, last

def main(path):
    if not os.path.exists(path):
        print("找不到", path); return 0
    rows = [(r["date"], r["code"]) for r in csv.DictReader(open(path, encoding="utf-8"))]
    cal, gaps, last = find_gaps(rows)
    if not cal:
        print("沒有資料"); return 0
    newest = cal[-1]
    stale = sorted(c for c, d in last.items() if d < newest)
    print(f"檢查 {len(last)} 檔、交易日 {len(cal)} 天（{cal[0]}～{newest}）")
    print(f"中間缺日：{len(gaps)} 檔；最後一天落後：{len(stale)} 檔")
    for c, m in sorted(gaps.items(), key=lambda x: -len(x[1]))[:60]:
        print(f"  缺 {c}: {len(m)} 天 {', '.join(m[:8])}{' …' if len(m) > 8 else ''}")
    if stale:
        print("  落後（最後一天不是", newest, "）：", ", ".join(f"{c}({last[c]})" for c in stale[:60]))
    return 0

if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "..", "data", "us", "hist.csv")))
