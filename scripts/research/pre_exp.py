"""研究（11/29）：W／M 起點改成最近明顯高低點的影響。先 build_prices.py；回報形態種類／狀態變動檔數、起點平均縮短幾根。"""
import sys, json
sys.path.insert(0, 'scripts')
import patterns as PT, analyze as A
by, mk = A.load_prices('data/prices_all.csv'); alld = sorted({d for v in by.values() for d in v})
OK = ("confirmed", "near", "forming", "hist"); n = diffk = nw = 0; shorten = []; ex = []
for code, dd in by.items():
    raw = [dd[d] for d in sorted(dd)][-A.ANALYSIS_BARS:]
    if len(raw) < 60 or raw[-1]["d"] < alld[-5]: continue
    B = [{"d": b["d"], "o": b["o"] * b["f"], "h": b["h"] * b["f"], "l": b["l"] * b["f"], "c": b["c"] * b["f"], "v": b["v"]} for b in raw]; T = len(B) - 1
    PT.PRE_NEAR = False; a = [g for g in PT.detect_geometry(B, T) if g["status"] in OK]
    PT.PRE_NEAR = True; b = [g for g in PT.detect_geometry(B, T) if g["status"] in OK]
    n += 1
    if [(g["kind"], g["status"]) for g in a] != [(g["kind"], g["status"]) for g in b]:
        diffk += 1; ex.append(code)
    for ga in a:
        if ga["kind"] in ("雙重底", "雙重頂", "雙重底（不對稱）"):
            gb = next((g for g in b if g["kind"] == ga["kind"]), None)
            if gb:
                nw += 1; shorten.append(ga["pts"][0][0] - gb["pts"][0][0] if False else gb["pts"][0][0] - ga["pts"][0][0])
print("股票", n, "有 W／M 的", nw, "形態種類或狀態有變動的檔數", diffk, ex[:20], "起點平均往後移根數", sum(shorten) / max(1, len(shorten)))
