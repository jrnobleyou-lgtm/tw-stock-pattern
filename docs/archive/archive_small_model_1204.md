# 新聞小模型（影子模式）舊說明（12/4 使用者決定整個拿掉）
拿掉內容：`nlp_small.py`、news.yml 的下載／快取／套件步驟、news.py 的影子對帳、worker.js 設定頁「小模型對帳」卡片。私人專案 tw-stock-model Release nlp-v1 沒動。
12/4 v5.3 重練結果：954 篇、測試 191 篇，一致率 73.3%、下修召回 30%（3/10）未達 60%。

## 新聞小模型（影子模式，11/28 上線）與摘要
- `nlp_small.py`：小模型（roberta ONNX）也判，只記 `shadow`（`daily.json`／`meta.json`）。`news.yml` 用 `NLP_TOKEN` 下載私人專案 `tw-stock-model` Release `nlp-v1`。
- 門檻：7 天一致率 ≥73%、下修召回 ≥60% 才談分流。摘要試做 `scripts/research/summary_trial.py` 不上線。
- AI 摘要：`summary.py`→news-data `sum.json`→`/api/sum?c=`。月統計 `news_month.py`→`month/*.json`；設定頁 `newsMonthHtml()`。
