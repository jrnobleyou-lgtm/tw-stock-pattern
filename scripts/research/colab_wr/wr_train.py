"""突破後勝率預測（研究，11/28 使用者要求，Colab 上跑；不上線、不影響網站）。
用法（Colab 或本機）：先 git clone 公開專案、`python3 scripts/build_prices.py`（約 25 秒，產生 data/prices_all.csv），再
  python3 scripts/research/colab_wr/wr_train.py [--out wr_out]
做法：訊號＝日收盤突破前 60 日最高（同一檔 10 天內只算第一次）；進場＝隔日開盤；
  標籤 win＝進場後 20 個交易日內「先漲到 +10%」且「沒有先跌破 -8%（以日最低價判斷）」；另記 ret20（第 20 日收盤報酬）。
特徵只用訊號當天以前的資料：盤整幅度、離 52 週高低點、均線關係與斜率、爆量倍數、當天漲幅／實體、ATR%、大盤（加權指數）60 日位置與 20 日報酬。
評估：時間切分（2021-06～2024-12 訓練、2025 起測試）；比較「全部訊號基準勝率」「只看盤整型」「模型前 10%」；輸出 AUC、各分位勝率、特徵重要度。
限制：只含目前還在的股票（下市股沒有）；2021 後多頭偏多。結論只當參考，要上線前先給使用者看。"""
import argparse, json, os, numpy as np, pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
ap = argparse.ArgumentParser(); ap.add_argument("--out", default="wr_out"); ap.add_argument("--split", default="2025-01-01"); a = ap.parse_args()
os.makedirs(a.out, exist_ok=True)
df = pd.read_csv(os.path.join(ROOT, "data", "prices_all.csv"), dtype={"code": str}); df["date"] = pd.to_datetime(df["date"]); df = df[df.close > 0]
for c in ("open", "high", "low", "close"): df[c] = df[c] * df["f"]
df = df.sort_values(["code", "date"])
tw = json.load(open(os.path.join(ROOT, "data", "index_TWII.json"), encoding="utf-8"))
try:                                       # data/index_TWII.json＝[[日期, 開, 高, 低, 收, 量, f], …]
    ix = pd.Series([float(r[4]) for r in tw], index=pd.to_datetime([r[0] for r in tw])).sort_index()
    mk60 = (ix / ix.rolling(60).max()); mk20 = ix.pct_change(20)
except Exception as e:
    print("大盤欄位讀不到，大盤特徵略過：", e); mk60 = mk20 = None
H, SL, TP = 20, 0.92, 1.10
out = []
for code, g in df.groupby("code"):
    if len(g) < 300: continue
    g = g.reset_index(drop=True); o, h, l, c, v = (g[k].values for k in ("open", "high", "low", "close", "volume"))
    s = pd.Series(c); hi60 = pd.Series(h).rolling(60).max().shift(1).values; lo60 = pd.Series(l).rolling(60).min().shift(1).values
    hi250 = pd.Series(h).rolling(250, min_periods=120).max().values; lo250 = pd.Series(l).rolling(250, min_periods=120).min().values
    ma5, ma20, ma60 = (s.rolling(n).mean().values for n in (5, 20, 60)); vm = pd.Series(v).rolling(20).mean().shift(1).values
    tr = np.maximum(h - l, np.maximum(abs(h - np.r_[c[0], c[:-1]]), abs(l - np.r_[c[0], c[:-1]]))); atr = pd.Series(tr).rolling(14).mean().values
    last = -99
    for i in range(250, len(g) - H - 1):
        if not (c[i] >= hi60[i]) or i - last < 10 or vm[i] <= 0: continue
        last = i; e = o[i + 1]
        if e <= 0 or e > c[i] * 1.12: continue                 # 隔天開盤直接跳太高（接近漲停）追不到，略過
        win = 0
        for t in range(i + 1, i + H + 1):
            if l[t] <= e * SL: break
            if h[t] >= e * TP: win = 1; break
        ap_ = atr[i] / c[i]; win2 = 0                             # 第二版標籤（控制波動）：停利＝2.5 倍 ATR%、停損＝1.5 倍 ATR%（ATR% 每檔自己的波動），20 天內先到停利算贏
        for t in range(i + 1, i + H + 1):
            if l[t] <= e * (1 - 1.5 * ap_): break
            if h[t] >= e * (1 + 2.5 * ap_): win2 = 1; break
        d = g.date[i]
        out.append({"code": code, "date": d, "win": win, "win2": win2, "ret20": c[i + H] / e - 1,
            "rng60": hi60[i] / lo60[i] - 1, "off_lo250": c[i] / lo250[i] - 1, "off_hi250": c[i] / hi250[i] - 1,
            "c_ma5": c[i] / ma5[i] - 1, "c_ma20": c[i] / ma20[i] - 1, "c_ma60": c[i] / ma60[i] - 1, "ma20_slope": ma20[i] / ma20[i - 5] - 1, "ma60_slope": ma60[i] / ma60[i - 10] - 1,
            "vol_x": v[i] / vm[i], "day_ret": c[i] / c[i - 1] - 1, "body": (c[i] - o[i]) / max(h[i] - l[i], 1e-9), "atr_pct": atr[i] / c[i],
            "mk60": float(mk60.asof(d)) if mk60 is not None else np.nan, "mk20": float(mk20.asof(d)) if mk20 is not None else np.nan})
R = pd.DataFrame(out).dropna(subset=["rng60", "off_lo250"]); R.to_csv(os.path.join(a.out, "signals.csv"), index=False)
F = [x for x in R.columns if x not in ("code", "date", "win", "win2", "ret20")]
tr_, te_ = R[R.date < a.split], R[R.date >= a.split]
R = R.replace([np.inf, -np.inf], np.nan).dropna(subset=F)
tr_, te_ = R[R.date < a.split], R[R.date >= a.split]
print(f"訊號 {len(R)}（訓練 {len(tr_)}、測試 {len(te_)}）；全部基準勝率 訓練 {tr_.win.mean():.1%} 測試 {te_.win.mean():.1%}")
m = HistGradientBoostingClassifier(max_depth=4, learning_rate=0.05, max_iter=300, l2_regularization=1.0, random_state=0).fit(tr_[F], tr_.win)
p = m.predict_proba(te_[F])[:, 1]; te_ = te_.assign(p=p)
auc = roc_auc_score(te_.win, p); print(f"測試 AUC {auc:.3f}")
rep = {"n": len(R), "train": len(tr_), "test": len(te_), "base_win_test": float(te_.win.mean()), "auc": float(auc), "deciles": []}
te_["dec"] = pd.qcut(te_.p.rank(method="first"), 10, labels=False)
for k in range(9, -1, -1):
    d = te_[te_.dec == k]; rep["deciles"].append({"dec": k + 1, "n": len(d), "win": float(d.win.mean()), "ret20": float(d.ret20.mean())}); print(f"預測第 {k + 1} 分位（10＝最看好）：{len(d)} 筆，勝率 {d.win.mean():.1%}，20 日平均報酬 {d.ret20.mean():+.1%}")
cal = te_[te_.rng60 <= 0.35]; print(f"對照：只看盤整型（60 日幅度≤35%）{len(cal)} 筆，勝率 {cal.win.mean():.1%}"); rep["calm_win"] = float(cal.win.mean())
imp = []
rng = np.random.RandomState(0); b = te_[F].copy()
for f in F:                                                             # 置換重要度：把這個特徵打亂，AUC 掉多少
    x = b.copy(); x[f] = rng.permutation(x[f].values); imp.append((f, float(auc - roc_auc_score(te_.win, m.predict_proba(x)[:, 1]))))
rep["importance"] = sorted(imp, key=lambda z: -z[1]); print("特徵重要度（AUC 掉幅）：", ", ".join(f"{f} {v:.3f}" for f, v in rep["importance"][:8]))
for y, d in te_.groupby(te_.date.dt.year): print(f"{y}：{len(d)} 筆，基準勝率 {d.win.mean():.1%}，模型前 10% 勝率 {d[d.dec == 9].win.mean():.1%}")
json.dump(rep, open(os.path.join(a.out, "report.json"), "w"), ensure_ascii=False, indent=1)

# ── 第二版：控制波動。(1) 每個波動三等分（ATR%）內，模型前 30% 的勝率對比該組基準；(2) 用「ATR 倍數」標籤、並拿掉 atr_pct 特徵重練
te_["atr_grp"] = pd.qcut(te_.atr_pct, 3, labels=["低波動", "中波動", "高波動"])
print("\n【控制波動 1】同一波動組內，模型分數前 30% vs 該組全部（原標籤 win）")
for gname, d in te_.groupby("atr_grp", observed=True):
    top = d[d.p >= d.p.quantile(0.7)]; print(f"{gname}：{len(d)} 筆，基準勝率 {d.win.mean():.1%}，前 30% 勝率 {top.win.mean():.1%}，20 日報酬 基準 {d.ret20.mean():+.1%} → 前 30% {top.ret20.mean():+.1%}")
F2 = [f for f in F if f != "atr_pct"]
m2 = HistGradientBoostingClassifier(max_depth=4, learning_rate=0.05, max_iter=300, l2_regularization=1.0, random_state=0).fit(tr_[F2], tr_.win2)
p2 = m2.predict_proba(te_[F2])[:, 1]; te_["p2"] = p2; auc2 = roc_auc_score(te_.win2, p2)
print(f"\n【控制波動 2】ATR 倍數標籤（拿掉 atr_pct 特徵）：基準勝率 {te_.win2.mean():.1%}，AUC {auc2:.3f}")
te_["dec2"] = pd.qcut(te_.p2.rank(method="first"), 10, labels=False)
for k in (9, 8, 7, 0): d = te_[te_.dec2 == k]; print(f"預測第 {k + 1} 分位：{len(d)} 筆，勝率 {d.win2.mean():.1%}，20 日平均報酬 {d.ret20.mean():+.1%}")
rep["win2"] = {"base": float(te_.win2.mean()), "auc": float(auc2), "top10": float(te_[te_.dec2 == 9].win2.mean()), "bottom10": float(te_[te_.dec2 == 0].win2.mean())}
json.dump(rep, open(os.path.join(a.out, "report.json"), "w"), ensure_ascii=False, indent=1)
