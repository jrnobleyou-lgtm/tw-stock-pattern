"""實驗 B 重做（11/26，使用者同意）：趨勢排名「升到前 20%」「掉到後 20%」後，固定持有 12 週，看相對全市場等權平均的超額報酬。
趨勢分數同 trend_rank／wkcs.py（26 週報酬跳過最近 1 週排名×0.5＋收盤÷52 週高排名×0.5）；進場＝隔週開盤；同一檔 13 週內不重複。
發動＝本週分數排名 ≥80% 且 4 週前 <50%（由後半升到前 20%）；走空＝本週 ≤20% 且 4 週前 >50%。對照＝本週同樣在前 20%（或後 20%）但 4 週前也在（持續組）。
及格線（跑之前定好，不調參數）：
  發動：平均超額 ≥ +2 個百分點（扣成本 0.6% 後）、勝大盤比率 >55%、按週配對 t>2、2025～26 年平均超額也 >0。
  走空：平均超額 ≤ -2 個百分點、勝大盤比率 <45%（註：「比大盤高 2 點」對走空無意義，這裡反向解讀）、按週配對 t<-2。"""
import os, numpy as np, pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
df = pd.read_csv(os.path.join(ROOT, "data", "prices_all.csv"), dtype={"code": str}); df["date"] = pd.to_datetime(df["date"]); df = df[df.close > 0]
for c in ("open", "high", "low", "close"): df[c] = df[c] * df["f"]
df["wk"] = df.date.dt.to_period("W-SUN"); g = df.groupby(["wk", "code"])
O = g.open.first().unstack(); H = g.high.max().unstack(); C = g.close.last().unstack()
keep = C.notna().sum(); keep = keep[keep >= 60].index; O, H, C = O[keep], H[keep], C[keep]
N = len(C); year = np.array([p.year for p in C.index])
mret = C.pct_change().clip(-.5, .5).mean(axis=1).fillna(0); idx = (1 + mret).cumprod().values
mom = C.shift(1) / C.shift(27) - 1; prox = C / H.rolling(52, min_periods=40).max()
sc = mom.rank(axis=1, pct=True) * .5 + prox.rank(axis=1, pct=True) * .5
rk = sc.rank(axis=1, pct=True); prev = rk.shift(4)
def nw_t(x, lag=2):
    x = np.asarray(x, float); x = x[~np.isnan(x)]; n = len(x); m = x.mean(); e = x - m; s = (e * e).sum() / n
    for k in range(1, lag + 1): s += 2 * (1 - k / (lag + 1)) * (e[k:] * e[:-k]).sum() / n
    return m / np.sqrt(s / n) if s > 0 else np.nan
def events(mask):
    out = []; M = mask.fillna(False).values; Oa, Ca = O.values, C.values
    for j in range(M.shape[1]):
        last = -99
        for i in np.where(M[:, j])[0]:
            if i < 60 or i + 13 >= N or i - last < 13 or np.isnan(Oa[i + 1, j]) or np.isnan(Ca[i + 13, j]): continue
            last = i; out.append((i, Ca[i + 13, j] / Oa[i + 1, j] - 1 - (idx[i + 13] / idx[i + 1] - 1)))
    d = pd.DataFrame(out, columns=["i", "x"]); d["year"] = year[d.i.values]; return d
def show(name, d):
    wkm = d.groupby("i").x.mean()
    print(f"  {name}：{len(d)} 筆｜平均超額 {d.x.mean()*100:+.2f}%｜中位 {d.x.median()*100:+.2f}%｜勝大盤 {(d.x>0).mean()*100:.1f}%｜按週平均 t={nw_t(wkm):.2f}（{len(wkm)} 週）")
    print("     按年平均超額：" + "  ".join(f"{y}:{v*100:+.1f}%(n={n})" for (y, v), n in zip(d.groupby('year').x.mean().items(), d.groupby('year').size())))
    return wkm
L = events((rk >= .8) & (prev < .5)); LC = events((rk >= .8) & (prev >= .8))
S = events((rk <= .2) & (prev > .5)); SC = events((rk <= .2) & (prev <= .2))
print("【發動：排名由後半升到前 20%，持有 12 週，超額＝減全市場等權】"); wl = show("發動", L); show("對照（持續在前 20%）", LC)
print("【走空：排名由前半掉到後 20%】"); ws = show("走空", S); show("對照（持續在後 20%）", SC)
net = L.x.mean() - .006; late = L[L.year >= 2025].x.mean()
print(f"→ 發動 {'及格' if net>=.02 and (L.x>0).mean()>.55 and nw_t(wl)>2 and late>0 else '不及格'}（扣成本平均超額 {net*100:+.2f}% ≥2：{net>=.02}，勝大盤 {(L.x>0).mean()*100:.1f}% >55：{(L.x>0).mean()>.55}，t={nw_t(wl):.2f}>2：{nw_t(wl)>2}，2025～26 平均 {late*100:+.2f}% >0：{late>0}）")
print(f"→ 走空 {'及格' if S.x.mean()<=-.02 and (S.x>0).mean()<.45 and nw_t(ws)<-2 else '不及格'}（平均超額 {S.x.mean()*100:+.2f}% ≤-2：{S.x.mean()<=-.02}，勝大盤 {(S.x>0).mean()*100:.1f}% <45：{(S.x>0).mean()<.45}，t={nw_t(ws):.2f}<-2：{nw_t(ws)<-2}）")
