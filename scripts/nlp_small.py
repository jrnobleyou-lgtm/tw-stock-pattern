"""小模型（影子模式，11/28 起）：在 GitHub 排程上用一般處理器判斷「這篇文章對這家公司是上修／持平／下修」。
只拿來和 Gemini 對帳（算一致率），結果不顯示在網站、不寫進文章資料。任何一步失敗都回傳 None／空，不影響新聞流程。
模型：微調 hfl/chinese-roberta-wwm-ext 的 fp32 ONNX（model.fp32.onnx＋tokenizer.json＋labels.json），放在私人專案 Release，
由 news.yml 下載到 NLP_MODEL_DIR。訓練與匯出見 scripts/research/news_ft/、docs/colab_experiment.md。
"""
import json, os, time

LABELS = (-1, 0, 1)          # 模型輸出順序：下修、持平、上修
MAX_LEN = 256


def text_of(a):
    """訓練時的輸入格式：標題。內文前 600 字。"""
    return (a.get("title") or "") + "。" + (a.get("text") or "")[:600]


def softmax(v):
    m = max(v)
    e = [__import__("math").exp(x - m) for x in v]
    s = sum(e)
    return [x / s for x in e]


class Small:
    def __init__(self, d):
        import numpy as np, onnxruntime as ort
        from tokenizers import Tokenizer
        self.np = np
        lab = json.load(open(os.path.join(d, "labels.json"), encoding="utf-8"))
        if lab.get("labels") != list(LABELS):
            raise ValueError("labels.json 的標籤順序不是 -1、0、1")
        self.max_len = int(lab.get("max_len") or MAX_LEN)
        self.tk = Tokenizer.from_file(os.path.join(d, "tokenizer.json"))
        self.tk.enable_truncation(self.max_len)
        pad = self.tk.token_to_id("[PAD]")
        self.tk.enable_padding(length=self.max_len, pad_id=pad if pad is not None else 0)
        so = ort.SessionOptions()
        so.intra_op_num_threads = 4
        self.sess = ort.InferenceSession(os.path.join(d, "model.fp32.onnx"), so, providers=["CPUExecutionProvider"])
        self.secs = 0.0

    def predict(self, texts):
        """回傳 [(方向 -1/0/1, 機率), …]。"""
        np = self.np
        out = []
        t0 = time.time()
        for i in range(0, len(texts), 16):
            enc = self.tk.encode_batch(texts[i:i + 16])
            ids = np.array([e.ids for e in enc], dtype=np.int64)
            att = np.array([e.attention_mask for e in enc], dtype=np.int64)
            lg = self.sess.run(None, {"input_ids": ids, "attention_mask": att})[0]
            for row in lg.tolist():
                p = softmax(row)
                k = max(range(3), key=lambda j: p[j])
                out.append((LABELS[k], p[k]))
        self.secs += time.time() - t0
        return out


def load(d=None):
    """模型資料夾沒設、檔案不齊、套件沒裝或任何錯誤：回傳 (None, 原因)。"""
    d = d if d is not None else os.environ.get("NLP_MODEL_DIR", "")
    if not d:
        return None, "未設定模型資料夾"
    try:
        for f in ("model.fp32.onnx", "tokenizer.json", "labels.json"):
            if not os.path.exists(os.path.join(d, f)):
                return None, f"缺 {f}"
        return Small(d), ""
    except Exception as e:
        return None, f"載入失敗：{str(e)[:80]}"


def new_stat():
    return {"n": 0, "agree": 0, "hi_n": 0, "hi_agree": 0, "secs": 0.0, "tab": {"-1": {"-1": 0, "0": 0, "1": 0}, "0": {"-1": 0, "0": 0, "1": 0}, "1": {"-1": 0, "0": 0, "1": 0}}}


HI = 0.7                      # 把握度門檻：高於這個才算「小模型有把握」


def record(stat, gem, small, conf):
    """把一筆對帳結果記進當天統計（gem＝Gemini 的方向，small＝小模型的方向）。"""
    stat["n"] += 1
    stat["agree"] += gem == small
    if conf >= HI:
        stat["hi_n"] += 1
        stat["hi_agree"] += gem == small
    stat["tab"][str(gem)][str(small)] += 1
