"""週K突破回測（研究用，11/25 使用者要求）。用法：先 python3 scripts/build_prices.py，再 python3 scripts/research/wkbt.py
資料：data/prices_all.csv（還原價）。訊號＝週收盤突破前 26 週最高；進場＝隔週開盤；出場＝持有 4／8／12 週收盤，
或週最低價跌破進場價 8% 就停損（開盤跳空更低就以開盤價出）。同一檔 8 週內只算第一次。
分類：A 盤整型＝前 26 週高低幅度 ≤35%；B 低檔起漲＝幅度 >35% 且距 52 週低點 ≤40%；C 其他（已漲一段後突破）。
限制：只含目前還在的股票（下市股沒有），期間 2021-06 起多頭偏多。"""
import os, pandas as pd, numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
df = pd.read_csv(os.path.join(ROOT, "data", "prices_all.csv"), dtype={"code": str}); df["date"] = pd.to_datetime(df["date"]); df = df[df.close > 0]
for c in ("open", "high", "low", "close"): df[c] = df[c] * df["f"]
df["wk"] = df.date.dt.to_period("W-SUN")
w = df.groupby(["code", "wk"]).agg(o=("open", "first"), h=("high", "max"), l=("low", "min"), c=("close", "last"), v=("volume", "sum")).reset_index()
STOP = 0.92; rows = []
for code, g in w.groupby("code"):
    g = g.reset_index(drop=True)
    if len(g) < 60: continue
    c, h, l, o = g.c.values, g.h.values, g.l.values, g.o.values
    hi26 = pd.Series(g.h).rolling(26).max().shift(1).values; lo26 = pd.Series(g.l).rolling(26).min().shift(1).values; lo52 = pd.Series(g.l).rolling(52, min_periods=40).min().values
    vol = (g.v >= 1.5 * g.v.rolling(4).mean().shift(1)).values
    last = -99
    for i in range(52, len(g) - 13):
        if not (c[i] >= hi26[i]) or i - last < 8: continue
        last = i; rng = hi26[i] / lo26[i] - 1; off = c[i] / lo52[i] - 1
        cat = "A盤整型" if rng <= 0.35 else ("B低檔起漲" if off <= 0.40 else "C已漲一段")
        e = o[i + 1]; r = {"cat": cat, "year": g.wk[i].year, "vol": vol[i], "rng": rng, "off": off}
        for n in (4, 8, 12):
            ex = c[i + n]; sx = ex
            for t in range(i + 1, i + n + 1):
                if o[t] <= e * STOP and t > i + 1: sx = o[t]; break
                if l[t] <= e * STOP: sx = e * STOP; break
            r[f"r{n}"] = ex / e - 1; r[f"s{n}"] = sx / e - 1
        for sp in (0.88, 0.85):                      # 第三輪：12／15% 停損（12 週）
            sx = c[i + 12]
            for t in range(i + 1, i + 13):
                if o[t] <= e * sp and t > i + 1: sx = o[t]; break
                if l[t] <= e * sp: sx = e * sp; break
            r[f"s12_{int(round((1-sp)*100))}"] = sx / e - 1
        rows.append(r)
R = pd.DataFrame(rows)
def show(name, d):
    s = [f"{name:10s}", f"{len(d):5d}"]
    for n in (4, 8, 12):
        a, b = d[f"r{n}"], d[f"s{n}"]
        s.append(f"{n}週 勝{(a>0).mean()*100:.0f}% 均{a.mean()*100:+.1f}% 中{a.median()*100:+.1f}% ｜停損 勝{(b>0).mean()*100:.0f}% 均{b.mean()*100:+.1f}%")
    print("  ".join(s))
print("【按分類】"); show("全部突破", R)
for k, d in R.groupby("cat"): show(k, d)
print("【量增再細分】"); show("突破＋量增", R[R.vol]); show("突破無量增", R[~R.vol])
print("【按年份（全部突破）12 週均報酬／停損後】")
for y, d in R.groupby("year"): print(y, len(d), f"{d.r12.mean()*100:+.1f}%", f"{d.s12.mean()*100:+.1f}%", f"勝{(d.r12>0).mean()*100:.0f}%")

print("【第三輪：盤整幅度門檻（前 26 週高低幅度）× 停損，12 週】")
print("門檻      次數  勝率  均報酬 中位 ｜停損8%均 12%均 15%均（停損後勝率）")
for lo, hi in ((0, .25), (0, .35), (0, .50), (.25, .50), (.50, 9)):
    d = R[(R.rng > lo) & (R.rng <= hi)]
    print(f"{lo*100:.0f}～{hi*100:.0f}%".ljust(10), f"{len(d):5d}", f"{(d.r12>0).mean()*100:.0f}%", f"{d.r12.mean()*100:+.1f}%", f"{d.r12.median()*100:+.1f}%", "｜",
          *[f"{d[k].mean()*100:+.1f}%({(d[k]>0).mean()*100:.0f}%)" for k in ("s12", "s12_12", "s12_15")])
print("【盤整型（≤35%）按年份 12 週】")
for y, d in R[R.rng <= .35].groupby("year"): print(y, len(d), f"均{d.r12.mean()*100:+.1f}% 中{d.r12.median()*100:+.1f}% 勝{(d.r12>0).mean()*100:.0f}%")
