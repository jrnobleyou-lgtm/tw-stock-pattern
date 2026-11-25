"""週K趨勢回測第二版（研究用，11/25 Opus 顧問設計；及格線事先定好，跑完照數字判定，不再調參數）。先跑 build_prices.py。
大盤＝全市場等權平均（週收盤報酬，單週限 ±50%）；超額報酬＝個股報酬減同期大盤；進場＝隔週開盤。
實驗 A：每 4 週依趨勢分數（26 週報酬〔跳過最近 1 週〕排名×0.5＋收盤÷52 週高排名×0.5）分十組，看 12 週超額報酬。
  及格：最強減最弱組扣成本(0.6%)後 ≥2%、平均 IC≥0.03 且 t>2、5 年至少 4 年同向、最強組勝大盤比率 ≥55%。
實驗 B：「發動」事件（前 26 週幅度≤25%、波動收斂<0.7、創 26 週新高或距 52 週高 5% 內、量≥前 10 週均 2 倍、26 週相對強度前 30%、
  26 週均線不下彎、收盤>12 週均〔約日 60 均〕、大盤>40 週均）；持有到週收盤<10 週均或最長 26 週；對照＝同樣幅度≤25% 但沒放量創高。
  「走空」事件（創 52 週新低或離 52 週高回落≥35%、相對強度後 20%、26 週均連 4 週下彎、下跌週均量>上漲週均量、當週量≥前 10 週均 1.5 倍）；
  看 12 週落後大盤 ≥10% 的機率，對照＝相對強度後 20% 且 26 週均下彎但沒放量破底。
  及格：發動 中位超額差≥2%、t>2、2025～26 也成立；走空 左尾機率比對照高 ≥8 個百分點。"""
import os, numpy as np, pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
df = pd.read_csv(os.path.join(ROOT, "data", "prices_all.csv"), dtype={"code": str}); df["date"] = pd.to_datetime(df["date"]); df = df[df.close > 0]
for c in ("open", "high", "low", "close"): df[c] = df[c] * df["f"]
df["wk"] = df.date.dt.to_period("W-SUN")
g = df.groupby(["wk", "code"])
O = g.open.first().unstack(); H = g.high.max().unstack(); L = g.low.min().unstack(); C = g.close.last().unstack(); V = g.volume.sum().unstack()
cnt = C.notna().sum(); keep = cnt[cnt >= 60].index; O, H, L, C, V = [x[keep] for x in (O, H, L, C, V)]
wks = C.index; N = len(wks); year = np.array([p.year for p in wks])
ret = C.pct_change().clip(-.5, .5); mret = ret.mean(axis=1).fillna(0); idx = (1 + mret).cumprod()
mkt_up = idx > idx.rolling(40).mean()
def fwd(n):
    r = C.shift(-n) / O.shift(-1) - 1; return r, r.sub(r.mean(axis=1), axis=0)     # 超額＝減同週全市場平均
r12, x12 = fwd(12)
mom = C.shift(1) / C.shift(27) - 1; hi52 = H.rolling(52, min_periods=40).max(); prox = C / hi52
score = mom.rank(axis=1, pct=True) * .5 + prox.rank(axis=1, pct=True) * .5
def nw_t(x, lag=2):
    x = np.asarray(x, float); x = x[~np.isnan(x)]; n = len(x); m = x.mean(); e = x - m
    s = (e * e).sum() / n
    for k in range(1, lag + 1): s += 2 * (1 - k / (lag + 1)) * (e[k:] * e[:-k]).sum() / n
    return m / np.sqrt(s / n) if s > 0 else np.nan
# ---------- 實驗 A ----------
samp = [i for i in range(60, N - 13) if i % 4 == 0]
rows = []
for i in samp:
    s = score.iloc[i]; x = x12.iloc[i]; ok = s.notna() & x.notna()
    if ok.sum() < 300: continue
    s, x = s[ok], x[ok]; q = pd.qcut(s.rank(method="first"), 10, labels=False)
    dec = x.groupby(q).mean(); ic = s.rank().corr(x.rank())
    rows.append({"i": i, "year": year[i], "up": bool(mkt_up.iloc[i]), "top": dec[9], "bot": dec[0], "ic": ic, "topwin": (x[q == 9] > 0).mean(), "dec": dec.values})
A = pd.DataFrame(rows); A["spread"] = A.top - A.bot
print("【實驗 A：趨勢分數十分位，12 週超額報酬，每 4 週取樣 %d 次】" % len(A))
print("各組平均超額報酬（弱→強）：", " ".join(f"{v*100:+.1f}" for v in np.mean(np.vstack(A.dec), axis=0)))
sp = A.spread.mean(); net = sp - 0.006
print(f"最強－最弱：{sp*100:+.2f}%（扣成本 {net*100:+.2f}%，t={nw_t(A.spread):.2f}）｜最強組超額 {A.top.mean()*100:+.2f}%｜平均 IC {A.ic.mean():+.3f}（t={nw_t(A.ic):.2f}）｜最強組勝大盤比率 {A.topwin.mean()*100:.0f}%")
print("按年 最強－最弱：", "  ".join(f"{y}:{d.spread.mean()*100:+.1f}%" for y, d in A.groupby("year")))
print("按大盤環境：", "  ".join(f"{'多頭' if k else '空頭'}:{d.spread.mean()*100:+.1f}%(n={len(d)})" for k, d in A.groupby("up")))
yrs_pos = sum(d.spread.mean() > 0 for _, d in A.groupby("year")); nyrs = A.year.nunique()
passA = net >= .02 and A.ic.mean() >= .03 and nw_t(A.ic) > 2 and yrs_pos >= 4 and A.topwin.mean() >= .55
print(f"→ 實驗 A {'及格' if passA else '不及格'}（扣成本差≥2%：{net>=.02}，IC≥0.03且t>2：{A.ic.mean()>=.03 and nw_t(A.ic)>2}，同向年數 {yrs_pos}/{nyrs}：{yrs_pos>=4}，勝大盤≥55%：{A.topwin.mean()>=.55}）")
# ---------- 實驗 B ----------
rng26 = H.rolling(26).max().shift(1) / L.rolling(26).min().shift(1) - 1
wr = C.pct_change(); vol_ratio = wr.rolling(10).std() / wr.rolling(52, min_periods=40).std()
newhi = (C >= H.rolling(26).max().shift(1)) | (C >= .95 * hi52)
volx = V >= 2 * V.rolling(10).mean().shift(1); volx15 = V >= 1.5 * V.rolling(10).mean().shift(1)
rs26 = (C / C.shift(26) - 1).rank(axis=1, pct=True)
ma10 = C.rolling(10).mean(); ma12 = C.rolling(12).mean(); ma26 = C.rolling(26).mean()
base = (rng26 <= .25)
launch = base & (vol_ratio <= .7) & newhi & volx & (rs26 >= .7) & (ma26 >= ma26.shift(4)) & (C > ma12) & mkt_up.values[:, None]
ctrl_l = base & ~(volx & newhi)
low52 = L.rolling(52, min_periods=40).min().shift(1)
upv = V.where(wr > 0).rolling(10, min_periods=3).mean(); dnv = V.where(wr < 0).rolling(10, min_periods=3).mean()
ma26dn = (ma26 < ma26.shift(1)).rolling(4).sum() == 4
bearish = ((C <= low52) | (C <= .65 * hi52)) & (rs26 <= .2) & ma26dn & (dnv > upv) & volx15
ctrl_b = (rs26 <= .2) & ma26dn & ~((C <= low52) & volx15)
def events(mask, hold12=False):
    out = []; Ca, Oa, Ma10, M = C.values, O.values, ma10.values, mask.fillna(False).values
    for j in range(M.shape[1]):
        last = -99
        for i in np.where(M[:, j])[0]:
            if i < 60 or i + 1 >= N or i - last < 13 or np.isnan(Oa[i + 1, j]): continue
            e = Oa[i + 1, j]; ex = None
            if hold12:
                if i + 13 < N: ex = i + 13
            else:
                for t in range(i + 1, min(i + 27, N)):
                    if Ca[t, j] < Ma10[t, j] or t == i + 26: ex = t; break
            if ex is None or np.isnan(Ca[ex, j]): continue
            last = i; out.append((i, j, Ca[ex, j] / e - 1, idx.iloc[ex] / idx.iloc[i] - 1, ex - i))
    d = pd.DataFrame(out, columns=["i", "j", "r", "m", "hold"]); d["x"] = d.r - d.m; d["year"] = year[d.i.values]; return d
def cmp(name, ev, co, tail=None):
    print(f"【{name}】事件 {len(ev)} 筆 vs 對照 {len(co)} 筆")
    for lab, d in (("事件", ev), ("對照", co)):
        print(f"  {lab}：平均超額 {d.x.mean()*100:+.1f}%｜中位超額 {d.x.median()*100:+.1f}%｜超額≥+30% {((d.x>=.3).mean()*100):.1f}%｜超額≤-10% {((d.x<=-.1).mean()*100):.1f}%｜平均持有 {d.hold.mean():.1f} 週")
    wm = lambda d: d.groupby("i").x.median()
    a, b = wm(ev), wm(co); both = a.index.intersection(b.index); dd = (a[both] - b[both]).values
    print(f"  按週配對 中位超額差 {np.median(dd)*100:+.1f}%（平均 {dd.mean()*100:+.1f}%，t={nw_t(dd,lag=2):.2f}，{len(dd)} 週）")
    for y in sorted(ev.year.unique()):
        e, c = ev[ev.year == y], co[co.year == y]
        if len(e) >= 5: print(f"  {y}：事件 {len(e)} 筆 中位超額 {e.x.median()*100:+.1f}%（對照 {c.x.median()*100:+.1f}%）｜≤-10% 事件 {(e.x<=-.1).mean()*100:.0f}% 對照 {(c.x<=-.1).mean()*100:.0f}%")
    return np.median(dd), nw_t(dd, lag=2)
evL, coL = events(launch), events(ctrl_l)
medd, tL = cmp("實驗 B 發動（持有到跌破 10 週均，最長 26 週）", evL, coL)
late = evL[evL.year >= 2025].x.median() - coL[coL.year >= 2025].x.median() if (evL.year >= 2025).sum() >= 5 else np.nan
print(f"→ 發動 {'及格' if medd >= .02 and tL > 2 and late >= .02 else '不及格'}（中位差≥2%：{medd>=.02}，t>2：{tL>2}，2025～26 差 {late*100:+.1f}%）")
evB, coB = events(bearish, True), events(ctrl_b, True)
cmp("實驗 B 走空（持有 12 週，看左尾）", evB, coB)
dtail = (evB.x <= -.1).mean() - (coB.x <= -.1).mean()
print(f"→ 走空 {'及格' if dtail >= .08 else '不及格'}（左尾機率 事件 {(evB.x<=-.1).mean()*100:.1f}% 對照 {(coB.x<=-.1).mean()*100:.1f}%，差 {dtail*100:+.1f} 個百分點，門檻 +8）")
