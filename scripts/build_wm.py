"""10 年週K／月K（11/23 使用者）：日K 檔 site/s 只有最近約 520 根，更早的週K／月K 另存 site/m/<代號>.json，前端點週K／月K 才載入並接在前面。
資料：data/prices_all.csv（2021-06 起，含還原係數 f）＋ data/hist_old/ 2016～2021-05 的原始價（用 adjust_old.csv／adjust.csv 的除權息事件算 f，跟 build_prices.py 同法）。
格式 {"w":[[結束日yymmdd,開,高,低,收,量(張)],...],"m":[...],"e":[[除權息日yymmdd,k],...]}。開高低收是「原始價」（＝還原後價÷f），
f＝該根最後一天的還原係數＝所有「除權息日 > 該根結束日」的 k 連乘（前端用 e 算），還原價＝原始價×f（跟日K 一致）；
還原後的週／月高低是用每天還原後的價格整合的，所以還原價模式精確。週的開始日由前端用結束日推（該週星期一），月的開始日＝當月 1 日。
只存到「最新日期往前 600 天」為止（前端日K 視窗涵蓋之後的部分）。用法：python3 scripts/build_wm.py"""
import collections, csv, glob, gzip, json, os, sys, datetime
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "site", "m")
os.makedirs(OUT, exist_ok=True)
events = collections.defaultdict(list)
for fn in ("adjust_old.csv", "adjust_cap.csv", "adjust.csv"):
    p = os.path.join(ROOT, "data", fn)
    if os.path.exists(p):
        for r in csv.DictReader(open(p, encoding="utf-8")):
            events[r["code"]].append((r["exdate"], float(r["k"])))
rows = collections.defaultdict(list)          # code -> [(date, o,h,l,c,v,f)]
first_new = None
for r in csv.DictReader(open(os.path.join(ROOT, "data", "prices_all.csv"), encoding="utf-8")):
    first_new = first_new or r["date"]
    rows[r["code"]].append((r["date"], float(r["open"]), float(r["high"]), float(r["low"]), float(r["close"]), float(r["volume"]), float(r["f"])))
last_date = max(v[-1][0] for v in rows.values())
cut = (datetime.date.fromisoformat(last_date) - datetime.timedelta(days=600)).isoformat()
for f in sorted(glob.glob(os.path.join(ROOT, "data", "hist_old", "*.csv.gz"))):
    for r in csv.DictReader(gzip.open(f, "rt", encoding="utf-8", newline="")):
        if r["date"] >= first_new:
            continue
        rows[r["code"]].append((r["date"], float(r["open"]), float(r["high"]), float(r["low"]), float(r["close"]), float(r["volume"]), None))
def wk(d):
    t = datetime.date.fromisoformat(d); return (t - datetime.timedelta(days=t.weekday())).isoformat()
SD = os.path.join(ROOT, "site", "s")
keep = {x[:-5] for x in os.listdir(SD)} if os.path.isdir(SD) else None      # 只做網站上有的股票（下市的不做）
n = tot = 0
for code, L in rows.items():
    if keep is not None and code not in keep: continue
    L.sort(key=lambda x: x[0])
    evs = sorted(events.get(code, []), reverse=True)
    out = {"w": [], "m": []}
    for key, name in ((wk, "w"), (lambda d: d[:7], "m")):
        cur = None; b = None; stopped = False
        for d, o, h, l, c, v, f in L:
            if d >= cut: stopped = True; break
            if f is None:
                f = 1.0
                for ed, k in evs:
                    if d < ed: f *= k
            kk = key(d)
            if kk != cur:
                if b: out[name].append(b)
                cur = kk; b = [d, d, o * f, h * f, l * f, c * f, v, f]
            else:
                b[1] = d; b[3] = max(b[3], h * f); b[4] = min(b[4], l * f); b[5] = c * f; b[6] += v; b[7] = f
        if b and not stopped: out[name].append(b)      # 截止那天切到的最後一根是不完整的，丟掉（前端用日K 接）
        out[name] = [[int(x[1].replace("-", "")[2:]), round(x[2] / x[7], 2), round(x[3] / x[7], 2), round(x[4] / x[7], 2), round(x[5] / x[7], 2), round(x[6] / 1000)] for x in out[name]]
    if not out["w"]: continue
    out["e"] = [[int(ed.replace("-", "")[2:]), k] for ed, k in sorted(events.get(code, [])) if ed >= "2016-01-01"]
    json.dump(out, open(os.path.join(OUT, code + ".json"), "w"), separators=(",", ":"))
    n += 1; tot += len(out["w"]) + len(out["m"])
print("site/m", n, "檔；共", tot, "根；截止", cut)
