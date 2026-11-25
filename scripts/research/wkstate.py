"""週K趨勢狀態回測（研究用，11/25 使用者：週K要判斷趨勢發動／持續／走空）。先跑 build_prices.py。
每檔每週末判一個狀態（還原價週K，MA＝週收盤均線，「上彎」＝比 2 週前高）：
 走空：收盤＜MA10＜MA26，兩條都下彎
 發動：收盤＞MA26、MA10 上彎，且（本週收盤創前 26 週高，或 3 週內剛由下穿上 MA26），且前 4 週沒有「持續」
 持續：收盤＞MA10＞MA26，兩條都上彎（不是發動）
 轉弱：收盤＜MA10 但仍＞MA26 且 MA10＞MA26
 其他：盤整／打底
績效：隔週開盤進場、持有 4／8／12 週收盤。樣本是每週一筆（相鄰週重疊，勝率只供比較狀態間差異）。"""
import os, pandas as pd, numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
df = pd.read_csv(os.path.join(ROOT, "data", "prices_all.csv"), dtype={"code": str}); df["date"] = pd.to_datetime(df["date"]); df = df[df.close > 0]
for c in ("open", "high", "low", "close"): df[c] = df[c] * df["f"]
df["wk"] = df.date.dt.to_period("W-SUN")
w = df.groupby(["code", "wk"]).agg(o=("open", "first"), h=("high", "max"), l=("low", "min"), c=("close", "last")).reset_index()
out = []
for code, g in w.groupby("code"):
    g = g.reset_index(drop=True)
    if len(g) < 60: continue
    c = g.c; ma10 = c.rolling(10).mean(); ma26 = c.rolling(26).mean()
    u10 = ma10 > ma10.shift(2); u26 = ma26 > ma26.shift(2); d10 = ma10 < ma10.shift(2); d26 = ma26 < ma26.shift(2)
    bear = (c < ma10) & (ma10 < ma26) & d10 & d26
    bull = (c > ma10) & (ma10 > ma26) & u10 & u26
    hi = c >= g.h.rolling(26).max().shift(1)
    above = c > ma26
    xup = (above & ~above.shift(1, fill_value=False)).rolling(3).max().fillna(0) > 0
    trig = above & u10 & (hi | xup)
    recent_bull = bull.shift(1, fill_value=False).rolling(4).max().fillna(0) > 0
    launch = trig & ~recent_bull & ~bear
    cont = bull & ~launch
    weak = (c < ma10) & (c > ma26) & (ma10 > ma26) & ~bear & ~launch & ~cont
    st = np.select([bear, launch, cont, weak], ["走空", "發動", "持續", "轉弱"], "盤整")
    d = pd.DataFrame({"code": code, "i": range(len(g)), "year": [x.year for x in g.wk], "st": st})
    e = g.o.shift(-1)
    for n in (4, 8, 12): d[f"r{n}"] = c.shift(-n) / e - 1
    d["n4"] = pd.Series(st).shift(-4); d["n8"] = pd.Series(st).shift(-8)
    out.append(d.iloc[27:])
R = pd.concat(out).dropna(subset=["r12"])
def line(name, d):
    s = [f"{name:6s}", f"{len(d):7d}"]
    for n in (4, 8, 12):
        a = d[f"r{n}"]; s.append(f"{n}週 勝{(a>0).mean()*100:.0f}% 均{a.mean()*100:+.1f}% 中{a.median()*100:+.1f}%")
    print("  ".join(s))
print("【各狀態之後的表現（每週一筆）】"); line("全部", R)
order = ["發動", "持續", "轉弱", "盤整", "走空"]
for k in order: line(k, R[R.st == k])
print("【走空之後下跌的機率】12 週報酬 ≤-10%：", f"{(R[R.st=='走空'].r12<=-0.10).mean()*100:.0f}%", "｜≥+10%：", f"{(R[R.st=='走空'].r12>=0.10).mean()*100:.0f}%", "｜全部基準 ≤-10%：", f"{(R.r12<=-0.10).mean()*100:.0f}%", "≥+10%：", f"{(R.r12>=0.10).mean()*100:.0f}%")
print("【狀態延續：發動／走空之後 4、8 週還在什麼狀態】")
for k in ("發動", "持續", "走空"):
    d = R[R.st == k]; print(k, "4週後", d.n4.value_counts(normalize=True).round(2).to_dict(), "8週後", d.n8.value_counts(normalize=True).round(2).to_dict())
print("【按年份 12 週中位／勝率】")
for k in order:
    print(k, "  ".join(f"{y}:{d.r12.median()*100:+.1f}%/{(d.r12>0).mean()*100:.0f}%" for y, d in R[R.st == k].groupby("year")))
