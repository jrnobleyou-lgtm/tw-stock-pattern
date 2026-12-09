# 新聞判讀指令＋Gemini 金鑰輪替
濃縮前原文 `docs/archive/archive_topics_1210.md`；更早 `archive_news-label-lab_1203b.md`（v5 缺點、人工標準集舊計畫）、`_1204`（v2～v5 實驗表、Opus 盲判 100 篇）、`_1205`（換 v5.6）、`_1205b`（v5.8～v5.11 全文）。
目的：改好「上修／持平／下修」判讀指令，之後可用乾淨標籤重訓新聞小模型（小模型 12/4 已拿掉）。使用者定：**只用 3 類**，**不用信心／重要性分數**；換指令只影響之後新抓的新聞，**舊新聞不重標**。
## 線上現況：v5.6（12/4 換，台美一起）
- 直接寫在 `scripts/news.py` 的 `PROMPT`（開頭 v5.6）。v5.6 新規則：被主管機關處分或事故影響大量客戶＝下修；外國公司或盤勢文章回空陣列。標準答案＝Opus 盲判＋使用者親判。
- 12/5 v5.8～v5.11 離線實驗**結論：不換**（使用者親判 50 篇，公司＋方向一致率 v5.6 74%、v5.11 72%、v5.10 64%、v5.8 62%；v5.8 舊 45 篇 93% 是過擬合）。分流複判（兩版方向不同才送大模型）效益低。M1～M4 不驗。
## 實驗檔案（`scripts/research/news_ft/`，都在 main）
- `prompt_v2.py`～`prompt_v5.py`、`prompt_v58～v511.py`；v5.1～v5.6 沒存成檔，`relabel.py --prompt` 只有 v2～v5，要用線上版做實驗得先把 `news.PROMPT` 接進 `relabel.py`。
- `relabel.py --prompt v5 --n 600 --out relabel600_v5.json`（每批存檔、續跑、間隔 `news.GAP`、格式壞拆半重送）；`mk_sample.py --down 200 --up 200 --flat 200`（抽已標新聞＋抓內文，要 `pip install trafilatura`）。
- `sample.json`／`relabel*.json`／`gpt_*.md` 含新聞內文，gitignore；新容器要重抽（約 5 分鐘，抽樣會變）。
## 使用者定的判讀原則（法人思維）
- **下修**：遞延／缺料／掉單砍單、成本侵蝕毛利率、營收年減、虧損／轉虧／獲利衰退（含自結數）、財測或預估下調、欠款追討／破產聲請／停工、主管機關處分、事故影響大量客戶。
- **上修**：上調財測、追加量產單且排定交貨、稼動率或毛利率實際改善、實績優於原估；**年增創高單獨不算**；**月增斜率加速算上修**（至少兩期可比增速）；爆衝（單月月增 ≥30% 或年增 ≥150%）、轉虧為盈且切入 AI／新題材、AI 占比提高已反映在營收、營建股已預售且明載完工認列。
- **持平**：看好、宣傳、送樣驗證 MOU、個資外洩無營運影響、盤勢護盤、只有營收數字。月營收年增 159% 但月減 30%＝下修（十銓）；冷門推廣稿不重要。
## Gemini 金鑰與額度（踩過的坑）
- 免費 `gemini-3.5-flash-lite` **每天 500 次**（錯誤含 `PerDay`，約台灣 16:00 重置）；每分鐘限速另計。12/1 實驗用光額度、線上新聞被擋；`meta.quota_until` 真 429 擋 1 小時。
- **實驗用獨立金鑰**：雲端環境 network secret（host `generativelanguage.googleapis.com`）；用完請使用者在 Google AI Studio **新專案**再申請、`request_credential` 存入。
- **線上輪替**：`news.py providers()` 依序讀 GitHub secrets `GEMINI_API_KEY`、`_2`、`_3`（美股另有 `_4`、`_5`，見 us-news.md）；每日額度用完換下一把。`summary.py` 只認一把。測試 `test_news_fallback.py KeyRotationTest`。
