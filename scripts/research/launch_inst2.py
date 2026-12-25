"""法人買超占比到底有沒有用（12/25）：名單條件同 bwt.in_base＋科技電子，法人用 fm_inst.py 抓的定案數字。先跑 launch_feat.py、launch_ev.py 產生 fe.pkl、D.pkl。
用法（在放 pkl 的資料夾）：python3 scripts/research/launch_inst2.py <法人資料夾>
占比＝近 10 日（外資＋投信）淨買 ÷ 成交量。隔天開盤買；同一檔 20 個交易日內只算一次；「贏同日」＝減掉同一天名單內全部股票的平均（排除大盤漲跌）；區間用「週」整塊重抽 2000 次。"""
import csv, glob, json, os, pickle, sys, numpy as np, pandas as pd
sys.path.insert(0, "scripts"); import bwt
_, W = pickle.load(open("fe.pkl", "rb")); D = pd.read_pickle("D.pkl"); C0 = W["C"]; idx, cols = C0.index, C0.columns; O, H, L, C = (W[k].values for k in "OHLC"); n = len(idx)
main = {r["代號"]: r["主族群"] for r in csv.DictReader(open("data/groups_tw_all.csv", encoding="utf-8"))}
F, T = {}, {}
for p in glob.glob(sys.argv[1] + "/*.json"):
    c = os.path.basename(p)[:-5]
    with open(p) as f: x = json.load(f)
    F[c] = pd.Series({d: v[0] for d, v in x.items()}); T[c] = pd.Series({d: v[1] for d, v in x.items()})
F, T = (pd.DataFrame(x).reindex(index=idx) for x in (F, T)); ok = F.notna().any(axis=1); F, T = F[ok].fillna(0), T[ok].fillna(0)      # 有法人資料的交易日；某檔某天沒有＝當天沒買賣
v = W["V"].reindex(index=F.index, columns=F.columns).rolling(10).sum() / 1000; N, TT, FF = (F + T).rolling(10).sum() / v, T.rolling(10).sum() / v, F.rolling(10).sum() / v
z = D[(D["跌幅"] >= .30) & (D["波動(20日)"] >= bwt.VOLA) & D.code.map(main).isin(bwt.TECH) & D.code.isin(F.columns) & D.date.isin(N.index[9:])].copy()
for k, M in (("N", N), ("T", TT), ("F", FF)): z[k] = M.values[M.index.get_indexer(z.date), M.columns.get_indexer(z.code)]


def fwd(i, j, h): return C[i + h, j] / O[i + 1, j] - 1 if i + h < n and O[i + 1, j] > 0 else np.nan
def sim(i, j, stop=.10, hold=40):                # 同 launch_rule2.py：跌 10% 停損、漲過 15% 後跌破近 10 日低出場、最多 40 日，扣 0.5% 成本
    if i + 1 + hold >= n or not O[i + 1, j] > 0: return np.nan
    e = pk = O[i + 1, j]
    for t in range(i + 1, i + 1 + hold):
        if L[t, j] <= e * (1 - stop): return (min(O[t, j], e * (1 - stop)) / e - 1 if t > i + 1 else -stop) - .005
        pk = max(pk, H[t, j])
        if pk >= e * 1.15 and t > i + 3 and C[t, j] < np.nanmin(L[t - 10:t, j]): return C[t, j] / e - 1 - .005
    return C[i + hold, j] / e - 1 - .005


ij = list(zip(z.i, z.j)); z["r5"] = [fwd(i, j, 5) for i, j in ij]; z["r20"] = [fwd(i, j, 20) for i, j in ij]
z["m20"] = [np.nanmax(H[i + 1:i + 21, j]) / O[i + 1, j] - 1 if i + 20 < n and O[i + 1, j] > 0 else np.nan for i, j in ij]; z["sim"] = [sim(i, j) for i, j in ij]
for k in ("r5", "r20", "m20", "sim"): z["x" + k] = z[k] - z.groupby("date")[k].transform("mean")


def first(S):
    o, l = [], {}
    for ix, c, i in S.sort_values(["code", "i"])[["code", "i"]].itertuples():
        if c not in l or i - l[c] > 20: o.append(ix); l[c] = i
    return S.loc[o]


def ci(s, k, rng=np.random.default_rng(7)):
    s = s.dropna(subset=[k]); g = s.groupby(pd.to_datetime(s.date).dt.strftime("%G%V"))[k].agg(["sum", "count"]).values
    if len(g) < 5: return "—"
    p = rng.integers(0, len(g), (2000, len(g))); m = g[p, 0].sum(1) / g[p, 1].sum(1); return f"{np.quantile(m, .025):+.1%}～{np.quantile(m, .975):+.1%}"


G = [("名單全部", z.N > -9), ("法人賣 ≥5%", z.N <= -.05), ("法人 -5～0%", (z.N > -.05) & (z.N < 0)), ("法人 0～5%", (z.N >= 0) & (z.N < .05)), ("法人買 ≥3%", z.N >= .03), ("法人買 ≥5%", z.N >= .05), ("法人買 5～10%", (z.N >= .05) & (z.N < .1)), ("法人買 ≥10%", z.N >= .1), ("法人買 ≥15%", z.N >= .15),
     ("外資買 ≥5%", z.F >= .05), ("投信買 ≥2%", z["T"] >= .02), ("投信買 ≥5%", z["T"] >= .05), ("法人≥5%且投信≥2%", (z.N >= .05) & (z["T"] >= .02))]
print(f"法人 {F.shape[1]} 檔、{F.index[0]}～{F.index[-1]}；名單訊號 {len(z)} 筆、{z.code.nunique()} 檔、{z.date.nunique()} 天")
print("條件｜次數｜5日平均｜贏同日(95%區間)｜20日平均｜贏同日(95%區間)｜20日內碰到+20%｜照停損規則每筆｜贏同日(95%區間)")
for k, m in G:
    s = first(z[m].dropna(subset=["r5"])); print(k, len(s), f"{s.r5.mean():+.1%}", f"{s.xr5.mean():+.1%}", ci(s, "xr5"), f"{s.r20.mean():+.1%}", f"{s.xr20.mean():+.1%}", ci(s, "xr20"), f"{(s.m20.dropna() >= .2).mean():.0%}", f"{s.sim.mean():+.1%}", f"{s.xsim.mean():+.1%}", ci(s, "xsim"), sep="｜")
print("\n分季：20 日『贏同日』（次數）")
z["q"] = z.date.str[:4] + "Q" + ((z.date.str[5:7].astype(int) - 1) // 3 + 1).astype(str); qs = sorted(z.q.unique()); print("條件", *qs, sep="｜")
for k, m in G:
    s = first(z[m].dropna(subset=["r5"])); print(k, *[(lambda a: f"{a.xr20.mean():+.1%}({len(a)})" if len(a) else "—")(s[s.q == q].dropna(subset=["xr20"])) for q in qs], sep="｜")
z.to_pickle("z.pkl")
