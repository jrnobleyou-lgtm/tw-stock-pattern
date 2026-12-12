# 主題：美股新聞系統（12/4 上線，排程自動跑）
濃縮前原文 `docs/archive/archive_topics_1210.md`；12/3 實測數字、驗證限制、原規劃 `docs/archive/archive_us_news_1203.md`。
- **鐵則（使用者 12/3）：美股的一切（標題、代號、判讀、來源、連結）不能印進公開紀錄、不能上傳成 artifact、不能寫進公開分支。** 美股新聞流程輸出一律 `> /dev/null 2>&1`，只看成功／失敗；內容只存 Cloudflare KV `state/us_news.json`，使用者登入管理者專區看（我登不進，驗證靠使用者截圖）。
- 程式：`scripts/us_news.py`（`prod`＝讀 KV 舊資料→只抓／翻譯／判讀新文章→舊的留 72 小時→單檔寫回；`mark_us`＝首／NG 標記；補抓模式見 us-lev-etf.md）、`scripts/us_news_preview.py`（本機預覽）、`data/us_news_sources.json`（20 個來源可啟停）、`data/us_alias.json`（公司對照）、測試 `scripts/tests/test_us_news.py`；小助手美股盤中 `botUsLive`。
- 排程：`.github/workflows/us_news.yml`（只有 workflow_dispatch，輸出全丟）；Worker `jobsAt` 每小時 **:10、:40** 觸發（Worker 每 10 分才醒，寫 :15 永遠對不上，12/4 踩過；測試在 `worker_check.js`）。約每天 48 次 KV 寫入。Worker OIDC `usnews` 身分只准讀寫 `state/us_news.json`。
- 判讀：沿用台股 `news.PROMPT` 只換 3 句＋補「在手訂單／backlog／RPO／訂單簿單獨出現＝持平」；**只有「全文」才判讀**，摘要／標題＝未判讀；公司自己發的稿標「官方公告」。個股消息頁只顯示有 AI 判讀的新聞（Worker `usNewsRoute` 過濾；使用者定不判讀「順帶提到」的文章）。
- 畫面（使用者定：**和台股一模一樣**）：同一檔 72 小時相似新聞用台股 `news.mark_dup` 規則標「首／NG／①②③」。Worker `/api/us-news?c=`（登入才給，格式同 `/api/news`），`loadNews` 美股左財報右新聞。**美股頁是 KV 裡的複製品，改 index.html 後要等 `us.yml` 重跑才生效**。
- 金鑰：GitHub `GEMINI_API_KEY`～`_4`（_4 備用），`news.py providers()` 依序輪替；`us_news.yml` 傳 1～4，台股 `news.yml` 只傳 1、2。
- **美股 AI 摘要**：`scripts/us_summary.py`（沿用 `summary.py` 的 parse／ask；專用 `GEMINI_API_KEY_5`；資料＝KV 近 72 小時有判讀新聞＋SEC 季財報→KV `state/us_sum.json`），接在 `us.yml` 最後一步（輸出全丟、失敗不擋）；Worker `/api/us-sum?c=`（登入才給）；前端 `sumGet`；測試 `test_us_summary.py`。即時產生與公司簡介見 us-sum-live.md。
## 待辦
- ①**公開紀錄刪除（使用者 12/4 說「等我回家」才教，不要主動提前做）**：12/3 的 run 47138687909、47142076014、47134934125、47130592254 可能含美股內容，要使用者在 GitHub → Actions → 該次執行 → 右上 ⋯ → Delete all logs（我的刪除會被自動模式擋）；教的時候一步一步、請他截圖確認。
- ②待使用者回報消息頁品質（判讀對不對、首／NG 是否合理、未判讀比例、新聞量是否太少）、摘要鈕內容、EPS 由舊到新、季營收 🌟；有問題再微調。③台美共用 Gemini 金鑰，429 變多看 `cron/newsfail` 或加金鑰。
- ④SEC 要真實聯絡信箱才可能通，使用者未決定；⑤只存標題、中文理由、短摘要翻譯、連結，不存全文，各媒體條款未逐一核對（非法律意見）。
- **12/12 失敗排查**：12/11 01:10 一次失敗（單次、之後全成功）；KV 當日寫入 623／1000 排除額度。原因無法確認（日誌依鐵則全丟）。已加 `kv_retry`（KV 讀寫暫時性錯誤重試 3 次），失敗時日誌只多一行 `FAIL stage= type= http=`（無美股內容）。再失敗先看那一行。
- **12/12 失敗防護**：`us_news.yml` 失敗會等 30 秒自動再跑一次；Worker `usNewsFailAlert`（每 10 分檢查）連續 2 次失敗發 Telegram（只含執行編號，每個編號一次）。
