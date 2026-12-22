# 主題：AI 產業研究室（獨立私人網站；12/22 上線）
- 網址 `https://ai-industry-research-private.news-stockpatten.workers.dev`。程式在**私人 repo** `jrnobleyou-lgtm/ai-industry-research` 的 `private-worker/`（新對話用 `add_repo` 加入；先讀它的 README）。
- 架構：獨立 Worker＋獨立 KV、Google 登入只放行擁有者一人、Cloudflare Workers Builds 連私人 repo 的 main（推 main 即部署）。不用 Access／R2（開通要綁付款方式，使用者不付費）。
- 使用者 12/22 定：走獨立網站、**我寫程式**、之後 GPT 照 README 維護。原投資網站只在首頁放連結。
- 目前內容：V3.2.0 固定版（94 筆，頁面日期 12/21），直接寫進 KV `published/current.html`。使用者已登入驗收成功；別的帳號被拒只有模擬測試。
- 6 個 Cloudflare 機密已設（含 `PUBLISH_KEY`）。每日更新定時已在 main 開啟（週二～六 10:07）。
## 12/22 下午進度
- V3.3 每日更新（GPT 寫）已併私人 repo main；14:16 手動跑成功。我查過 KV 頁面：94 筆在、有「待確認」、台美股 12/21。
- 使用者要**網站自己發現、搜尋、研究題材**（嫌現有美股新聞太少）。Opus 看過；V3.4 完整指令已給使用者貼 GPT：第一步只做美股，Tavily（免費每月 1000）＋標題來源詞頻＋Gemini 免費；不用 Google 新聞 RSS、不用 Gemini 搜尋功能（條款不允許）；第一步不接 SEC；不付費。GPT 先回來源清單與改法，使用者貼給我檢查。
- 使用者已加私人 repo 機密 `TAVILY_API_KEY`、`GEMINI_API_KEY`（未驗證能用）。
- 選項（未做，建議先不做）：原網站開一個要金鑰、唯讀的美股新聞出口給研究室。
- 發布要帶 `User-Agent`。美股內容只能在登入後。
## V3.6 第四階段（12/22 深夜已併 main、部署、開總開關）
- 私人 repo main；完整說明在 `private-worker/V36_OPERATIONS.md`（操作、上線、回復、排程），先讀它。
- 內容：本人審核頁 `/review`、交易儲存（免費版 SQLite Durable Object）、匯入（候選檔／小HaMan／新聞線索）、發布版本與回復、研究頁題材篩選；總開關 `V36_MODE`（wrangler.toml）。原 94 筆不動。
- 測試：Worker 31、每日更新與工具 14、舊引擎 67（2 略過）、真執行環境瀏覽器 79，全過。
- 上線已做：頁面重產（94 筆在）、未登入全擋；使用者 12/23 已發布第一筆，AI 審核後第 2 版上線。**剩**：手機 Safari；`CANDIDATE_KEY` 未設＝機器投遞關閉。
- 加入交易儲存後不能在後台退回更早版本；出問題先關總開關，不可刪 `ReviewStore`。
- **AI 審核（使用者 12/23 改定：AI 審完直接核准並發布，不必他按）**：入口 `/api/ai-review`，平常關閉，每批臨時設金鑰、審完移除；步驟與標準在 `V36_OPERATIONS.md`「AI 審核」。第一批 48 筆：47 筆通過、1 筆因內容過時退回。規則：過時就退回，拿不準才留給他。
- **每天 11:10 排程 `trig_012zuBD7aRJJXUGbbki5Yne2`**（獨立對話；工具 `daily/ai_review.py`）：審核→發布→有退回就寄「研究室拒收清單 日期」給小HaMan（信箱在排程指令內；第一封 12/23 已寄）。排程的 Gmail 連接器使用者已加好。審核頁有「拒收清單」（依日期）。新研究自動送進待審：等他問過 GPT／小HaMan。
- V3.4 分支不併（會未經審核直接寫進頁面）；其結果可當線索匯入。
- 置頂「待審核」鈕：陶土橘毛玻璃已在線上（12/23 00:18 重產頁面）。每天寫入上限改 3 次，12/23 已用 2 次，留 1 次給 10:07；頁面介面版本 4（標示「AI 審核」）由那次更新換上。
