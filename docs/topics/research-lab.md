# 主題：AI 產業研究室（獨立私人網站；12/22 上線）
- 網址 `https://ai-industry-research-private.news-stockpatten.workers.dev`。程式在**私人 repo** `jrnobleyou-lgtm/ai-industry-research` 的 `private-worker/`（用 `add_repo` 加入，先讀它的 README）。
- 架構：獨立 Worker＋獨立 KV、Google 登入只放行擁有者一人、推 main 即部署。不用 Access／R2（要綁付款方式，使用者不付費）。
- 使用者定：走獨立網站、我寫程式；原投資網站只在首頁放連結。美股內容只能在登入後。發布要帶 `User-Agent`。
- 晚間場、加題材步驟、雷達、線圖鈕見 `research-lab2.md`；分工見 `recent-12.md` 末段。
## V3.6 審核與發布（完整說明在私人 repo `private-worker/V36_OPERATIONS.md`，先讀它）
- 本人審核頁 `/review`、交易儲存（SQLite Durable Object）、匯入（候選檔／小HaMan／新聞線索）、發布版本與回復、題材篩選；總開關 `V36_MODE`（wrangler.toml）。原 94 筆不動。
- 不能在後台退回更早版本；出問題先關總開關，**不可刪 `ReviewStore`**。V3.4 分支不併（會未經審核直接寫進頁面）。
- **AI 審核（使用者 12/23 定：審完直接核准並發布，不必他按）**：入口 `/api/ai-review` 平常關閉，每批臨時設金鑰、審完移除（`CANDIDATE_KEY` 同樣用完移除）。過時就退回，拿不準才留給他。
- **每天 11:25 早上場 `trig_012zuBD7aRJJXUGbbki5Yne2`**（獨立對話；工具 `daily/ai_review.py`）：10:30 Apps Script 寄信叫小HaMan → 它回信 → 排程收信、匯入、審核、發布 → 有退回就寄「研究室拒收清單 日期」給小HaMan。審核頁也有「拒收清單」。
- 審核模型比較：12/23～12/25 原模型、12/26～12/28 Sonnet（12/26 09:04 已換）、12/29 比準確率與用量，鬧鐘見 `todo-1224.md`。
- **12/29 比較結果**：原模型、Sonnet 各抽 5 筆重開來源，10 筆都對；兩邊退回 0、工具錯誤 0。早場用量原模型 1.77（僅一筆紀錄）、Sonnet 0.64～1.00 美元。使用者決定維持 Sonnet，剩下筆數不用查。Sonnet 12/29 早場曾想改瀏覽器身分抓被擋的檔，被系統擋下。
- Sonnet 已知（對話編號 session_ 開頭）：12/26 晚 `01BBptVzP1ntJJH6pB7nj1Fr` 核准 4、0.77 美元；12/27 早 `01BBptVxErMBzG3bAkFwwjY6` 核准 4、0.64 美元、線索 15；12/28 早 `01BBptVzfP38R8gXDxoonRJZ` 未讀；退回都是 0。這些對話 `list_sessions` 列不到；核准內容看試算表「研究室_每日新題材」。
- 原模型成績（12/23～12/25）：早場 14 筆＝核准 13、留待審 1；晚場 9 筆＝核准 9；退回 0、審核工具錯誤 0。用量（牌價換算，不是帳單）：12/24 晚 1.27、12/25 早 1.77、12/25 晚 1.46 美元；12/23、12/24 早沒有單獨紀錄。
## 首頁更新
- `research-daily.yml` 由早上場 11:25 觸發（21:00 晚間場 12/27 停用）；GitHub 10:07 定時常晚到，只當備援。**一天最多寫 5 次，留 1 次給 21:00**；沒新日期時重跑不會多寫。
- 首頁日期自動「行情・研究・最後更新」（Worker 開頁時填，`stamp()`；不佔 KV 寫入）。
- 五國接入：`daily/update.py` 的 `WithFive`，只認同名族群；近 3 個交易日兩國以上啟動標「跨國共振」。資料由每晚五國排程寫入。
## 找線索
- **Tavily**（使用者要，試到 12/30 檢討）：`daily/find_leads.py`，在早上場第 1-2 步；只進審核頁「線索」，AI 不審。本月剩餘免費額度平均分給剩下天數；金鑰在雲端環境 network secret。
- 不用 Google 新聞 RSS、不用 Gemini 搜尋功能（條款不允許）、不付費。
- 沒做、建議先不做：原網站開一個要金鑰、唯讀的美股新聞出口給研究室。
