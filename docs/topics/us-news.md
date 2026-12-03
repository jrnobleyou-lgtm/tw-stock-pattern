# 主題：美股新聞系統（12/3 開始做第一階段，尚未部署，只在工作分支 `claude/festive-turing-5kbkvi`）
- **鐵則（使用者 12/3）：美股的一切（標題、代號、判讀、來源明細、連結）都不能印進公開紀錄或上傳成公開下載檔。** 主專案是公開的，Actions 紀錄與下載檔會被外人看到。美股新聞正式版只存 Cloudflare KV（管理者專區，單一檔案、每輪寫 1 次，約每天 48 次，要先查額度）；**不可放公開的 `news-data` 分支**（我 12/3 一度說錯）。
- 程式：`scripts/us_news.py`（抓取→公司配對→翻譯→去重→判讀→`us_news.json`）、`scripts/us_news_preview.py`（預覽頁）、設定 `data/us_news_sources.json`（每來源可啟停、優先度、抓取方式、全文／摘要／標題能力、授權註記）、
  - 對照表 `data/us_alias.json`（113 家，主要／相關公司，`amb`＝易混淆名稱）、測試 `scripts/tests/test_us_news.py`（23 項，全過）、流程 `.github/workflows/us_news_dev.yml`（只在工作分支 push 時跑、**不印任何內容、不上傳**；只看成功或失敗）。
- 判讀：完整沿用台股 `news.PROMPT`（v5.3），只換 3 句（選公司、代號格式、標題）；**只有「全文」才判讀**，摘要／標題一律「未判讀」（不當持平）；只收主要公司的判讀。公司自己發的新聞稿標「官方公告」。
- 來源（12/3 在 GitHub Actions 實測，20 個全抓到）：核心全文＝鉅亨網美股（有股票標籤）、CNBC 要聞／科技、MoneyDJ 國際頭條（沿用台股 `src_moneydj`／`fulltext`）；產業全文＝Tom's Hardware、Semiconductor Engineering、ServeTheHome、TechCrunch（排除評測、開箱、促銷）；
  - 雷達＝Bloomberg（文章頁 403，只用 RSS 標題＋摘要）、Reuters（Google 新聞標題）、FT、Benzinga（摘要只取前 300 字）、EE Times、Blocks & Files、The Register、The Next Platform；官方＝PR Newswire、NVIDIA、Fed（總體，不判讀）。**停用**：AP、GlobeNewswire、SEC（皆 403）。Bloomberg 沒有合法替代來源能還原內文，只當雷達。
  - 12/3 已加強：`us_prompt()` 補一句「在手訂單／backlog／RPO／訂單簿單獨出現＝持平」，測試 `test_backlog_is_flat_rule`。
- **待辦（做完一件寫一行）**：①12/3 跑過的公開紀錄／下載檔（run 47138687909、47142076014、47134934125、47130592254）我被自動模式擋住無法刪，**請使用者在 GitHub → Actions 該次執行 ⋯ → Delete all logs**，下載檔 3 天自動消失；
  - ②**正式版程式 12/3 已寫好（工作分支，未推 main、未啟用）**：`python3 scripts/us_news.py prod`（`run_prod`：讀 KV 舊資料、只抓／翻譯／判讀新文章、舊的保留 72 小時、單檔 `state/us_news.json`，只印 OK／FAIL）、
  - `.github/workflows/us_news.yml`（手動觸發、輸出全丟）、Worker：OIDC 新增 `usnews` 身分只准讀寫該一個檔、`jobsAt` 有每 30 分一行但被 `false &&` 停用。**還沒做**：管理者專區消息頁讀它（需新 API）、前端顯示、啟用排程（先查 KV 當天寫入量與 Gemini 金鑰；使用者還沒多開金鑰，要我教他）。
  - 原規劃：KV 單檔寫入（`us_sync`／`us-ingest`）、排程（Worker cron，同新聞）、管理者專區消息頁讀它、前端顯示（官方公告標記、同事件另見、未判讀、英文原文＋中文翻譯標示）；③Gemini 額度：使用者會多開 2 把金鑰；美股約每輪 30～40 次呼叫，台美共用金鑰輪替；④使用者要的「合法授權」：只存標題、中文理由、短摘要翻譯、連結，不存全文；各媒體條款未逐一核對（非法律意見）；⑤SEC 要真實聯絡信箱才可能通，使用者未決定。
- **12/3 晚（使用者定：美股消息介面要和台股一模一樣）**：正式版不再合併事件，改用台股 `news.mark_dup` 規則（`us_news.mark_us`：同檔 72 小時相似新聞，首次上修、之後改持平標 NG，每輪整批重算，結果在每則的 `mk[代號]`）。
  - Worker 新增 `/api/us-news?c=代號`（登入後才給，輸出和台股 `/api/news` 同格式），`site/index.html` 的 `loadNews` 美股也走它、符號／首／NG／理由共用台股畫法；來源說明依市場切換。未判讀＝不標符號。
  - 金鑰：GitHub 已有 `GEMINI_API_KEY_3`、`_4`（_4 備用，使用者 12/3 說額度不夠可直接啟用）；`news.py providers()` 與 `us_news.yml` 已認 _4。台股 `news.yml` 仍只傳 1、2。
  - 尚未做：用真實 KV 資料驗證畫面（要使用者登入看）、啟用排程（`jobsAt` 的 `false &&`）、推 main（等台股改動一起、先查 KV 當天寫入量）。
- 舊的實測數字與驗證限制：`docs/archive/archive_us_news_1203.md`（驗證不用公開紀錄，改本機假資料＋使用者登入看）。

- 小助手美股盤中修正（`docs/us_bot_live_fix.patch`）：使用者 12/3 說等新聞做完再說，還沒推；細節見 archive_us_news_1203.md。
- 12/4 使用者選 A（每天每 30 分一次）：`jobsAt` 已改成啟用，**只存在工作分支、未推 main**，等使用者看過第一輪內容說「可以推」再推（非盤中；先單獨 touch 標記）。不行再微調。
