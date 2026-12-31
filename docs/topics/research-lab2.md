# 主題：AI 產業研究室（續，12/24 起；前面見 `research-lab.md`）
程式都在私人專案 main。美股公司名稱不寫在本檔。
## 新題材雷達（每週日）
- 使用者的 Apps Script「每週新題材雷達」每週日 15:00～15:30 寄信給小HaMan → 回信到他的 Gmail → 合進 `apps-script/README.md` 的 Duet 查證指令，給他整段貼 → Duet 查證並**聯想公司** → **我逐一打開來源核對**（12/23 Duet 漏了一家大客戶終止案子的壞消息）→ 他說加才加。
- Apps Script 用「上端」部署：改程式存檔就生效，不用再執行 `setup`。
## 加題材要改的地方
- 研究室專案：`private-worker/topic-model.mjs`、`private-worker/intake.mjs` 的 `TOPIC_RULES`、`daily/find_leads.py` 的 `SUBJECTS`／`TAGS`、`daily/scan_news.py`、`apps-script/weekly_radar.gs`、`apps-script/GPT_WEEKLY.md`、`daily/home.js` 的 `TOPIC_GROUP`（題材對應哪個市場族群，漏了首頁的公司數會少算）。
- 使用者自己改：Apps Script「小HaMan 研究橋接器」的 `HAMAN-DAILY.gs` 第 15 行題材清單（12/30 補 3 題材；同專案 `程式碼.gs` 是舊測試檔，不要動）、GPT 排程整段。**要等 main 部署好才改**，否則匯入會被擋。他可用 Chrome 的 Claude 擴充功能改，我寫好指令給他貼；雲端對話接不到他的瀏覽器。
- 步驟：推 main → 等 Worker 部署（查 `deployments`；原始碼中文是 \u 編碼，直接 grep 中文找不到）→ `ai_review.py import`／`fetch`／`submit` → 手動跑 `research-daily.yml` 重產頁面 → 新公司補進試算表「研究室_已有公司清單」。
- 題材清單也寫在 `apps-script/GPT_LOOKUP.md`，加題材時一起改。
- 只收台股、美股；其他市場上市的公司放不進去。
## 線圖鈕（使用者選 A 版放大）
- `daily/v36_page.py` 的 `chartLink`：台股連投資網站 `/#s-代號`、美股連 `/admin/#s-代號`（沒登入會停在登入後首頁）。94 家中 3 家沒有（2 家網站沒收錄列在 `CHART_NONE`、1 家未確認掛牌）。
- 改研究頁畫面要把 `UI_VERSION` 加一，步驟見 `research-home.md`。
## 匯入自動重試
- `ai_review.py` 的 `put()`：入口回 503「… off」（臨時金鑰還沒生效）每 3 秒重送、最多 8 次；其他錯誤不重送。
## 晚間場（使用者 12/24 定，目的是不要漏新聞）
- **12/27 使用者：審核改到早上，21:00 排程已停用（沒刪，要恢復就 `update_trigger` 開啟）**；20:05 派發信照寄，小HaMan 晚上回的信由隔天 11:25 那場一起收。
- 約 20:05 Apps Script 寄「研究室晚間派發」（同專案 `HAMAN-EVENING.gs`，備份在研究室專案 `apps-script/haman_evening.gs`）→ 小HaMan 回「研究室晚間研究」、代號結尾 `-PM` → 21:00 排程 `trig_01WGLJ1gsbWCoRuWr8GqJt8E`（獨立對話）更新首頁、審核、發布。
- 晚間派發信沿用 `HAMAN-DAILY.gs` 的內文再換句子：題材只要改一處；**改 `HAMAN-DAILY.gs` 其他句子時，被換的句子不見了晚間就會停止不寄**。
- Apps Script 專案只開了 `gmail.send`：寄信用 `Gmail.Users.Messages.send`，不能用 `MailApp`。
- 首頁：台美股沒換日期、只有五國換新日期也會重產（`daily/update.py`）；台股主流族群要官方資料到齊，隔天早上才更新。
- 早晚審核都會把核准與留待審的公司補進試算表「研究室_已有公司清單」；找線索改每週日跑。新建獨立排程不會自帶連接器與存放庫，要請他加。
## 題材規則
- 每週線索只收研究室題材的新進展；變壓器、核能、記憶體等舊題材排除（12/23 試跑匯入的舊題材線索還留在審核頁）。
- **新題材的新舊看「股市炒過沒有」，不看技術何時出現**；要會聯想延伸的公司，照實寫沾邊的理由。
- 雷達查證先維持他貼給 Duet；2027-01-09 後改 GPT，到時一起做成自動。
## 新題材給新聞排程讀（使用者 12/25 同意）
- 研究室 `/api/published`（機密 `EXPORT_KEY`，只給已發布的）→ 私人試算表「研究室_每日新題材」裡的 Apps Script 每晚 23:15 前後取 → 「每日新聞吸收」23:50 先看 I、J 欄、只讀還沒吸收的列，讀完在「已吸收」欄填日期。說明在私人專案 `V36_OPERATIONS.md`，程式 `apps-script/new_topics.gs`。
- 這份含美股，不可分享、不可和「研究室_已有公司清單」合併（GPT 會讀那份）。
## GPT 指定查詢（使用者 12/24 定）
- 他說「題材＋公司」或給圖 → 用研究室專案 `apps-script/GPT_LOOKUP.md` 填好整段給他貼 → GPT 寄信 → 他說「GPT 查好了」→ 我逐家核對、有新東西才更新、發布。
- **我自己查台股公司，網路搜尋和投資網站 `/api/news?c=代號` 兩邊都要查**（12/24 漏掉同亨、群聯，被他糾正）。
- 他給的公司名單，查不到公司說法也照他的意思放，標「需複核」寫明是題材帶動。PQC 題材 12/24 共 29 家（第 9 版），12/31 再加 25 家（第 25 版，其中 20 家標需複核）。
