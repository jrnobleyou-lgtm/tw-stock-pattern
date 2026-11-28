"""在 Colab 上微調中文模型判「上修／持平／下修」，5 折交叉驗證，和關鍵字規則、Gemini 標籤比較。
用法（VM 上）：python -u train_ft.py --data sample.json --out runs
結果：runs/results.json（每篇預測＋準確率），最後印「完成」。每行立刻印出（log 要即時）。
"""
import argparse, json, os, time, collections
import numpy as np
import torch
from sklearn.model_selection import StratifiedKFold
from transformers import AutoTokenizer, AutoModelForSequenceClassification

ap = argparse.ArgumentParser()
ap.add_argument("--data", default="sample.json")
ap.add_argument("--out", default="runs")
ap.add_argument("--model", default="hfl/chinese-roberta-wwm-ext")
ap.add_argument("--folds", type=int, default=5)
ap.add_argument("--epochs", type=int, default=4)
ap.add_argument("--max_len", type=int, default=256)
ap.add_argument("--bs", type=int, default=16)
ap.add_argument("--lr", type=float, default=3e-5)
ap.add_argument("--final", action="store_true")   # 用全部資料訓練一個要上線的模型並存到 out/model（此時一致率沒有意義，因為測試＝訓練）
ap.add_argument("--split", default="cv", choices=["cv", "time"])   # cv＝5 折隨機；time＝最早 80% 訓練、最近 20% 測試（更嚴格，避免轉載同一則新聞偷看答案）
a = ap.parse_args()
os.makedirs(a.out, exist_ok=True)

dev = "cuda" if torch.cuda.is_available() else "cpu"
BF = dev == "cuda" and torch.cuda.is_bf16_supported()      # A100／L4 用 bfloat16；T4 不支援，改 float16＋縮放
DT = torch.bfloat16 if BF else torch.float16
scaler = torch.amp.GradScaler("cuda", enabled=(dev == "cuda" and not BF))
print("計算格式", "bfloat16" if BF else ("float16" if dev == "cuda" else "float32"), flush=True)
d = json.load(open(a.data, encoding="utf-8"))
y = np.array([x["gemini"] + 1 for x in d])             # -1,0,1 → 0,1,2
texts = [x["title"] + "。" + x["text"][:600] for x in d]
print("裝置", dev, "筆數", len(d), "類別", dict(collections.Counter(y.tolist())), flush=True)

DN = ["衰退", "下修", "調降", "下滑", "減少", "虧損", "砍單", "轉虧", "年減"]
UP = ["成長", "調升", "上修", "創高", "創新高", "大增", "年增", "增加", "看好", "受惠", "目標價"]


def kw(x):
    t = x["title"] + x["text"]
    p = sum(t.count(w) for w in DN); q = sum(t.count(w) for w in UP)
    return 0 if (p >= 2 and p > q) else (2 if (q >= 3 and q > p) else 1)


kwp = np.array([kw(x) for x in d])
print("關鍵字規則一致率", float((kwp == y).mean()), flush=True)

tok = AutoTokenizer.from_pretrained(a.model)
enc = tok(texts, padding="max_length", truncation=True, max_length=a.max_len, return_tensors="pt")
ids, att = enc["input_ids"], enc["attention_mask"]
pred = np.zeros(len(y), int)
if a.final:
    folds = [(np.arange(len(d)), np.arange(len(d)))]
    print("最終模式：用全部", len(d), "篇訓練並存模型（一致率僅供參考，測試＝訓練）", flush=True)
elif a.split == "time":
    order = np.argsort([x.get("t", 0) for x in d])
    cut = int(len(d) * 0.8)
    folds = [(order[:cut], order[cut:])]
    print("時間切分：訓練最早", cut, "篇，測試最近", len(d) - cut, "篇", flush=True)
else:
    folds = list(StratifiedKFold(a.folds, shuffle=True, random_state=0).split(ids, y))
test_mask = np.zeros(len(y), bool)
t0 = time.time()
for f, (tr, te) in enumerate(folds):
    test_mask[te] = True
    torch.manual_seed(f)
    m = AutoModelForSequenceClassification.from_pretrained(a.model, num_labels=3).to(dev)
    opt = torch.optim.AdamW(m.parameters(), lr=a.lr, weight_decay=0.01)
    cnt = np.bincount(y[tr], minlength=3)
    w = torch.tensor(len(tr) / (3 * np.maximum(cnt, 1)), dtype=torch.float, device=dev)
    lossf = torch.nn.CrossEntropyLoss(weight=w)
    steps = a.epochs * ((len(tr) + a.bs - 1) // a.bs)
    sch = torch.optim.lr_scheduler.LinearLR(opt, 1.0, 0.0, total_iters=steps)
    for ep in range(a.epochs):
        m.train()
        perm = np.random.RandomState(ep + 10 * f).permutation(tr)
        tot = 0.0
        for i in range(0, len(perm), a.bs):
            b = perm[i:i + a.bs]
            with torch.autocast(dev, dtype=DT, enabled=(dev == "cuda")):
                o = m(input_ids=ids[b].to(dev), attention_mask=att[b].to(dev)).logits
            loss = lossf(o.float(), torch.tensor(y[b], device=dev))
            scaler.scale(loss).backward()
            scaler.unscale_(opt)
            torch.nn.utils.clip_grad_norm_(m.parameters(), 1.0)
            scaler.step(opt); scaler.update(); sch.step(); opt.zero_grad()
            tot += float(loss) * len(b)
        print(f"折{f + 1}/{a.folds} 第{ep + 1}輪 損失 {tot / len(tr):.3f}  已用 {time.time() - t0:.0f} 秒", flush=True)
    m.eval()
    with torch.no_grad():
        for i in range(0, len(te), 64):
            b = te[i:i + 64]
            with torch.autocast(dev, dtype=DT, enabled=(dev == "cuda")):
                o = m(input_ids=ids[b].to(dev), attention_mask=att[b].to(dev)).logits
            pred[b] = o.argmax(-1).cpu().numpy()
    print(f"折{f + 1} 準確 {float((pred[te] == y[te]).mean()):.3f}", flush=True)
    if a.final:
        m.save_pretrained(os.path.join(a.out, "model"))
        tok.save_pretrained(os.path.join(a.out, "model"))
        print("模型已存到", os.path.join(a.out, "model"), flush=True)
    del m, opt
    torch.cuda.empty_cache() if dev == "cuda" else None


def table(p):
    return {int(g) - 1: {int(q) - 1: int(((y == g) & (p == q) & test_mask).sum()) for q in (0, 1, 2)} for g in (0, 1, 2)}


res = {"model": a.model, "n": len(d), "split": a.split, "n_test": int(test_mask.sum()),
       "ft_acc": float((pred == y)[test_mask].mean()), "kw_acc": float((kwp == y)[test_mask].mean()),
       "ft_table": table(pred), "kw_table": table(kwp), "secs": time.time() - t0,
       "pred": [{"title": x["title"], "gemini": int(g) - 1, "ft": int(p) - 1, "kw": int(k) - 1}
                for x, g, p, k, m_ in zip(d, y, pred, kwp, test_mask) if m_]}
json.dump(res, open(os.path.join(a.out, "results.json"), "w", encoding="utf-8"), ensure_ascii=False)   # 先存檔再印結束
print("微調一致率", res["ft_acc"], "關鍵字一致率", res["kw_acc"], flush=True)
print("微調（列＝Gemini，欄＝模型）", res["ft_table"], flush=True)
print("完成", flush=True)
