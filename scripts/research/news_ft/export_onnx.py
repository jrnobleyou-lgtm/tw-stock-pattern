"""把微調好的模型轉成 int8 ONNX（約 100MB），並和原模型比對預測，打包成 model.tar.gz。
用法（Colab VM 上，train_ft.py --final 跑完後）：
  pip install onnx onnxruntime
  python -u export_onnx.py --model runs/model --data sample.json --out runs
輸出：out/model.tar.gz（model.int8.onnx、tokenizer.json 等、labels.json），並印 fp32 與 int8 的預測一致率。
"""
import argparse, json, os, tarfile, time
import numpy as np, torch
from transformers import AutoTokenizer, AutoModelForSequenceClassification

ap = argparse.ArgumentParser()
ap.add_argument("--model", default="runs/model")
ap.add_argument("--data", default="sample.json")
ap.add_argument("--out", default="runs")
ap.add_argument("--max_len", type=int, default=256)
ap.add_argument("--fp32", action="store_true")   # 11/28：int8 量化後與原模型一致率只有 59%，改打包 fp32 ONNX（約 400MB）
a = ap.parse_args()

tok = AutoTokenizer.from_pretrained(a.model)
m = AutoModelForSequenceClassification.from_pretrained(a.model).eval().float()
d = json.load(open(a.data, encoding="utf-8"))[:200]
texts = [x["title"] + "。" + x["text"][:600] for x in d]
enc = tok(texts, padding="max_length", truncation=True, max_length=a.max_len, return_tensors="pt")

fp = os.path.join(a.out, "model.fp32.onnx")
q = os.path.join(a.out, "model.int8.onnx")
ex = (enc["input_ids"][:2], enc["attention_mask"][:2])
torch.onnx.export(m, ex, fp, input_names=["input_ids", "attention_mask"], output_names=["logits"],
                  dynamic_axes={"input_ids": {0: "b", 1: "s"}, "attention_mask": {0: "b", 1: "s"}, "logits": {0: "b"}},
                  opset_version=17, dynamo=False)
from onnxruntime.quantization import quantize_dynamic, QuantType
if a.fp32:
    q = fp                                       # 不量化，直接用 fp32
else:
    quantize_dynamic(fp, q, weight_type=QuantType.QInt8)
print("ONNX 大小 MB", os.path.getsize(q) / 1e6, flush=True)

import onnxruntime as ort
so = ort.SessionOptions(); so.intra_op_num_threads = 4
sess = ort.InferenceSession(q, so, providers=["CPUExecutionProvider"])
p32, p8, t0 = [], [], time.time()
with torch.no_grad():
    for i in range(0, len(texts), 16):
        b = {k: v[i:i + 16] for k, v in enc.items()}
        p32 += m(**b).logits.argmax(-1).tolist()
        p8 += sess.run(None, {"input_ids": b["input_ids"].numpy(), "attention_mask": b["attention_mask"].numpy()})[0].argmax(-1).tolist()
print("原模型與 ONNX 預測一致率", float(np.mean(np.array(p32) == np.array(p8))), flush=True)
json.dump({"labels": [-1, 0, 1], "max_len": a.max_len, "text": "title。text[:600]"}, open(os.path.join(a.out, "labels.json"), "w"))
tar = os.path.join(a.out, "model.tar.gz")
with tarfile.open(tar, "w:gz") as t:
    t.add(q, "model.fp32.onnx" if a.fp32 else "model.int8.onnx"); t.add(os.path.join(a.out, "labels.json"), "labels.json")
    for f in os.listdir(a.model):
        if f.startswith(("tokenizer", "vocab", "special_tokens")):
            t.add(os.path.join(a.model, f), f)
print("打包完成", tar, os.path.getsize(tar) / 1e6, "MB", flush=True)
print("完成", flush=True)
