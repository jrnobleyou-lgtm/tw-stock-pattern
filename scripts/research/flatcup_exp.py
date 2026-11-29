"""研究（11/29）：全市場「平底杯」實驗。用法：先 build_prices.py，再 python3 scripts/research/flatcup_exp.py <輸出json>。
每檔各跑一次關閉／開啟平底杯的 detect_geometry（還原價、最近 520 根，同 analyze.py），回報：單獨偵測到幾檔、打架後留下幾檔、被誰擠掉、跟杯柄／圓弧底重疊幾檔。"""
import sys, json, collections
sys.path.insert(0, 'scripts')
import patterns as PT, analyze as A
by, mk = A.load_prices('data/prices_all.csv')
names = {}
alld = sorted({d for v in by.values() for d in v})
OK = ("confirmed", "near", "forming", "hist")
out = {}; stat = collections.Counter(); lost_to = collections.Counter()
for code, dd in by.items():
    raw = [dd[d] for d in sorted(dd)][-A.ANALYSIS_BARS:]
    if len(raw) < 60 or raw[-1]["d"] < alld[-5]:
        continue
    B = [{"d": b["d"], "o": b["o"] * b["f"], "h": b["h"] * b["f"], "l": b["l"] * b["f"], "c": b["c"] * b["f"], "v": b["v"]} for b in raw]
    T = len(B) - 1
    solo = PT.flat_cup(B, T)
    if not solo:
        continue
    stat["單獨偵測到"] += 1
    PT.FLAT_CUP = False; base = [g for g in PT.detect_geometry(B, T) if g["status"] in OK]
    PT.FLAT_CUP = True; new = [g for g in PT.detect_geometry(B, T) if g["status"] in OK]
    PT.FLAT_CUP = False
    kept = [g for g in new if g["kind"] == "平底杯"]
    bk = [g["kind"] for g in base]
    rec = {"狀態": solo[0]["status"], "杯深": solo[0]["depth"], "柄深": solo[0]["hdepth"], "杯底占比": solo[0]["base"], "原有": bk, "開啟後": [g["kind"] for g in new]}
    if kept:
        stat["打架後留下"] += 1
        if kept[0]["status"] in ("confirmed", "near"): stat["其中已突破或接近"] += 1
        lost = [k for k in bk if k not in rec["開啟後"]]
        if lost:
            stat["擠掉別的形態"] += 1
            for k in lost: lost_to["平底杯擠掉 " + k] += 1
    else:
        stat["被別的形態擠掉"] += 1
        winners = [k for k in rec["開啟後"] if any(k == b for b in bk)]
        for k in winners: lost_to["被擠掉，贏家 " + k] += 1
    if any("杯柄" in k for k in bk): stat["原本就有杯柄"] += 1
    out[code] = rec
json.dump(out, open(sys.argv[1], 'w'), ensure_ascii=False, indent=1)
print(dict(stat)); print(dict(lost_to)); print("2610:", out.get("2610"))
