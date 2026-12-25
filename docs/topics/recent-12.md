# 主題：12 月各項改動仍要記得的結論（12/10～12/24 合併，都已上 main）
盤中抓價見 `intraday-data.md`；更早原文 `docs/archive/archive_topics_1217.md`。
## 新增東西要照做
- `us_gapcheck.py`／`us_intraday.py`／`us_wm.py` 會逐檔印，單獨跑要自己丟輸出；`quiet.sh` 不包 `cftc_funds`／`sentiment`（非個股）。
- **新增 `/api/…` 管理者路由要加進 `scripts/tests/worker_auth_check.js` 的 `LOCKED`**。
- 資料落後警示 `dataLagAlerts`：台股／美股落後 ≥2 個平日→網頁紅字＋叫醒 Claude（12/25 起；停在同一天 24 小時內一次，叫不醒才發 Telegram；已扣掉休市日，只有颱風假可能誤報）。
- 防呆 Hook 盤中例外標記 30 分鐘過期（`test_guard_hook.py`）。舊腳本在 `docs/archive/old_files/`。
- 註解不要接在同一行程式後面（曾把後面程式吃掉）。拆 index.html、KV 寫入不必動（Opus）；載入速度 12/24 已改，見 `speed.md`。
## 畫面
- **指數圖**：加權／櫃買日 K 預設開融資＋KD＋MACD，週／月 K 關融資；**指標開關不能寫進 `savePrefs`**（會變成全部個股預設）。KD／MACD 標題列有 ↑↓→（對比前一根，差 <0.05 為 →；只有指數，`isIdx`）。
- 手機子頁（`html.sub`）隱藏指數列。首頁「小族群大漲／大跌」：平均 ±5% 才列（`SMO={"先進製程":2}`，加例外要使用者同意）；沒達門檻不出現不是壞掉。
- 頁首 ≥1200 寬：`header .fz` 絕對定位（`fitHdr`，900 以下略過）；美股道瓊／那指對調（`US_COLS`）。Playwright 加 cookie `adm=1` 可看管理者按鈕。
- 導覽鈕粉彩毛玻璃（`nav a#n-*`，台美共用）；手機 360 寬會排三行，使用者說不用處理。
- 電金強弱小時圖點旁邊空白＝資訊列與黃線都不顯示（`sel=-1`）。
- **打底吃貨與法人買賣超共 10 顆**用自己的表格 `.stt.ivt`，不走 `stockTable`；手機＝型態＋前 2 個＋「＋N」（`tgLine`），電腦多一欄（`tgTd`）；`.tgl` 是別處的樣式名，不可再用。
- 島型反轉停損線與「停損參考」已拿掉（後端欄位不動）。
- **畫線**：杯柄點 5 點（杯口左、杯底、杯口右、柄最低、柄右端），畫完各端可調；舊 4 點杯柄照舊。折線左右端可加長縮短（只日 K）。
## 當日走勢分頁（登入才有、只做台股）
- K 線視窗「當日走勢」（`data-mt="d"`；`dayTab()`／`drawDay()`）：昨收為中心、均價線、量柱；盤中每分鐘更新。Worker `/api/tw1m?c=&mk=TWSE|TPEX`（登入、不進 KV、30 秒快取、機密 `SRC_CHART`）。
- 均價是近似值；1 分量只有全日約一半，依全日總量放大，標「分量（估）」。版面要「跟市面看盤軟體不一樣」。
## 新聞與產業別
- 去重：`canon()` 先去掉 `utm_*／fbclid／gclid／mc_*` 與 `#` 再算 id（台股 `news.py`、美股 `us_news.py`）。
- Gemini 型號 12/18 實測：3.5-flash-lite 最穩（12/12、1.4 秒）；**使用者決定維持 3.5，新聞備援不加、小助手不升級**，`BLOCKED_MODELS`、`botGemini` 不動。
- 試算表「產業別」存 `data/groups_tw_all.csv` 的「業務」欄→`stocks[代號].biz`→餵給 AI 摘要。
- 美股批次摘要有公司簡介 `p`；`us.yml` 手動輸入 `sumforce=1` 強制重做。
## 集保與日報
- 大戶連續週數 `scripts/tdcc.py` `big_streak`（`site/tdcc_big.json` 第 3 欄；連 2 週以上才標、轉向從頭算）。測試 `test_tdcc_streak.py`。
- 收盤日報損益後的「較前一交易日 ±x」：只 Telegram 版；今天才買的股票會是整天漲跌（不判斷買進日）。
## 研究室分工（使用者 12/23 定；全文在研究室專案 `private-worker/README.md`）
- **小HaMan、GPT、Duet 是分開的 AI，不要混為一談。**
- 小HaMan：每天找公司新進展、每週日新題材雷達、退回補件；要做什麼都寫在信裡。
- GPT：研究室美編排版（他出設計、我寫程式、看過截圖才上線；不管投資網站）、每週補漏、2027-01-09 後接手 Duet 查證新題材。不用讀交接檔，工作一律給整段完整指令。
- Claude：核對來源、審核發布、兩個網站的程式與排程。
