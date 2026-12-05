# 新聞判讀指令（v2～v5.3）＋Gemini 金鑰輪替
12/3 前原文 `docs/archive/archive_news-label-lab_1203b.md`（含 v5 缺點細節、人工標準集與全部重標的舊計畫全文）。
目的：改好「上修／持平／下修」判讀指令，之後用乾淨標籤重訓新聞小模型（`scripts/research/news_ft/train_ft.py`）。使用者定：**只用 3 類**，**不用信心／重要性分數**。

## 目前狀態（12/3）
- **線上已換 v5.3**：12/2 16:35 推 main `58f9495`，直接寫在 `scripts/news.py` 的 `PROMPT`（開頭「台股個股新聞判讀 v5.3」）；只影響之後新抓的新聞，**舊新聞不重標**（使用者定）。
- v5.1～v5.3 沒存成 `prompt_v5x.py`，`relabel.py --prompt` 的 choices 仍只有 v2～v5；要用 v5.3 做離線實驗得先把 `news.PROMPT` 接進 `relabel.py`。
- 12/4 08:00 提醒比較新舊指令比例（trigger id 與做法見 HANDOFF 待辦第 1 項）。12/3 20:00「全部重標」提醒已刪、不需要。

## 實驗檔案（`scripts/research/news_ft/`，都在 main）
- `prompt_v2.py`～`prompt_v5.py`；`relabel.py --prompt v5 --n 600 --out relabel600_v5.json`（每批存檔、續跑、間隔 `news.GAP`、格式壞拆半重送）；`mk_sample.py --down 200 --up 200 --flat 200`（抽已標新聞＋抓內文，要 `pip install trafilatura`）。
- `sample.json`／`relabel*.json`／給 GPT 的 `gpt_*.md` 含新聞內文，gitignore、只在舊雲端容器；新容器要重抽（約 5 分鐘，抽樣會因新資料變）。

## 使用者定的判讀原則（法人思維）
- **下修**：遞延／缺料／掉單砍單、成本侵蝕毛利率、營收年減、虧損／轉虧／獲利衰退（含自結數）、財測或預估下調、欠款追討／破產聲請／停工。
- **上修**：上調財測、追加量產單且排定交貨、稼動率或毛利率實際改善、實績優於原估；**年增創高單獨不算**；**月增斜率加速算上修**（至少兩期可比增速）。
- 看好、宣傳、送樣驗證 MOU、個資外洩無營運影響、盤勢護盤＝持平。

## 12/1 v2～v5 實驗結果表：已搬到 `docs/archive/archive_news-label-lab_1204.md`（v5 當時最好，之後 GPT 改寫成 v5.3）

## 12/3 人工標準集（Opus 盲判 100 篇）：v5.3 一致 81%；使用者定的 3 條規則與細節搬到 `docs/archive/archive_news-label-lab_1204.md`

## Gemini 金鑰與額度（踩過的坑）
- 免費 `gemini-3.5-flash-lite` **每天 500 次**（錯誤含 `PerDay`，約台灣 16:00 重置）；每分鐘限速另計。12/1 實驗用光過額度、線上新聞被擋；`meta.quota_until` 真 429 擋 1 小時。
- **實驗用獨立金鑰**：雲端環境 network secret（host `generativelanguage.googleapis.com`）12/1 已換成使用者新專案金鑰；用完請使用者在 Google AI Studio **新專案**再申請、`request_credential` 存入。
- **線上輪替**（`2f854239`）：`news.py providers()` 依序讀 GitHub secrets `GEMINI_API_KEY`、`GEMINI_API_KEY_2`、`_3`；每日額度用完直接換下一把。`summary.py` 還只認一把。測試 `test_news_fallback.py KeyRotationTest`。

## 12/4 換 v5.6（使用者同意，台美一起；細節 `docs/archive/archive_news-label-lab_1205.md`）
- 線上 `scripts/news.py` `PROMPT`（開頭 v5.6）；新規則：被主管機關處分或事故影響大量客戶＝下修；外國公司或盤勢文章回空陣列。標準答案＝Opus 盲判＋使用者親判。

## 12/5 v5.8～v5.11 離線實驗（全沒上線，線上仍 v5.6；全文 `docs/archive/archive_news-label-lab_1205b.md`，檔在 `scripts/research/news_ft/prompt_v58～v511.py`）
- **結論：不換**。使用者親判的 50 篇新文章，公司＋方向一致率：v5.6 74%、v5.11 72%、v5.10 64%、v5.8 62%（v5.8 在舊 45 篇的 93% 是過擬合）。v5.8 以前的測試 prompt 有兩段 5b（已修）。
- 使用者定義：只有營收數字＝持平；爆衝（單月月增 ≥30% 或年增 ≥150%）、轉虧為盈且切入 AI／新題材、AI 占比提高已反映在營收、營建股已預售且明載完工認列＝上修；月營收年增 159% 但月減 30%＝下修（十銓）；冷門推廣稿不重要。
- 離線分析：v5.6 vs v5.11 兩版都對 34、只 v5.6 對 3、只 v5.11 對 2、都錯 11；「兩版掛股同、方向不同才送大模型」只送 6 篇，涵蓋 v5.6 純方向錯 9 篇中的 3 篇，且含 3 篇原本對的 → 分流複判效益低。
- M1～M4（GPT 提過的測試清單）沒人知道，不驗。下市過濾已上線（見 news-finance.md）。
