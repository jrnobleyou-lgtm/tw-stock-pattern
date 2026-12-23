# 主題：AI 產業研究室（續，12/24 起；前面見 `research-lab.md`）
程式都在私人專案 main（12/24 01:00 起雷達、GPT 說明、新題材、線圖鈕、重試都已併入，沒有待推的分支）。美股公司名稱不寫在本檔。
## 新題材雷達（每週日）
- 使用者的 Apps Script「每週新題材雷達」每週日 15:00～15:30 寄信給小HaMan → 回信到他的 Gmail → 合進 `apps-script/README.md` 的 Duet 查證指令，給他整段貼 → Duet 查證並**聯想公司** → **我逐一打開來源核對**（12/23 Duet 漏了一家大客戶終止案子的壞消息）→ 他說加才加。
- Apps Script 用「上端」部署：改程式存檔就生效，不用再執行 `setup`。
## 加題材要改的地方
- 研究室專案：`private-worker/topic-model.mjs`、`private-worker/intake.mjs` 的 `TOPIC_RULES`、`daily/find_leads.py` 的 `SUBJECTS`／`TAGS`、`daily/scan_news.py`、`apps-script/weekly_radar.gs`、`apps-script/GPT_WEEKLY.md`。
- 使用者自己改：Apps Script「小HaMan 研究橋接器」的 `HAMAN-DAILY.gs` 第 15 行題材清單（12/24 已加「AI代理測試」；同專案 `程式碼.gs` 是舊測試檔，不要動）、GPT 排程整段。**要等 main 部署好才改**，否則匯入會被擋。他可用 Chrome 的 Claude 擴充功能改，我寫好指令給他貼；雲端對話接不到他的瀏覽器。
- 步驟：推 main → 等 Worker 部署（查 `deployments`；原始碼中文是 \u 編碼，直接 grep 中文找不到）→ `ai_review.py import`／`fetch`／`submit` → 手動跑 `research-daily.yml` 重產頁面 → 新公司補進試算表「研究室_已有公司清單」（12/24 共 101 家）。
- 只收台股、美股；其他市場上市的公司放不進去。
## 線圖鈕（使用者選 A 版放大）
- `daily/v36_page.py` 的 `chartLink`：台股連投資網站 `/#s-代號`、美股連 `/admin/#s-代號`（沒登入會停在登入後首頁）。94 家中 3 家沒有（2 家網站沒收錄列在 `CHART_NONE`、1 家未確認掛牌）。
- **改研究頁畫面一定要把 `UI_VERSION` 加一**，否則每日更新以為沒變、不重產（12/24 踩過）。
## 匯入自動重試
- `ai_review.py` 的 `put()`：入口回 503「… off」（臨時金鑰還沒生效）每 3 秒重送、最多 8 次；其他錯誤不重送。
