# 交接文件（主檔，每次自動載入）
最後整理 12/22 深夜（「打底吃貨準放量」上線；研究室 V3.6 候選完成）；12/21 改動見 `recent-1221.md`；舊全文 `docs/archive/archive_topics_1217.md`、`archive_handoff_*.md`。

## 主題索引（檔案都在 `docs/topics/`；碰到才讀對應那份，不要整包讀）
| 要處理 | 先讀 |
|---|---|
| Worker API、KV 額度、資料來源（末段：來源網址放機密設定）、法人／集保、畫線備份、長歷史 | `data.md` |
| 型態、盤整、DMI、強勢、標籤、趨勢通道；畫線頸線／自訂頸線 | `patterns.md`、`draw-neck.md` |
| 網頁畫面、K 線視窗、籌碼分頁、按鈕、導覽；頁首第二排指數與 10 年 K；市場情緒 CNN 恐懼貪婪 | `frontend.md`、`global-idx.md`、`cnn-fng.md` |
| 新聞來源、重訊、目標價、月營收／EPS；AI 摘要、公司簡介、新聞主角 m、營收／EPS 星星；新聞判讀指令（v5.6）、Gemini 金鑰與額度 | `news-finance.md`、`news-ai-sum.md`、`news-label-lab.md` |
| 族群試算表、每週同步、美股、ETF；美股槓桿／反向 ETF、美股摘要即時產生、`us.yml` 蓋掉族群清單的坑；美股 ETF 專區、高收益債 OAS | `groups-us-etf.md`、`us-lev-etf.md`、`us-sum-live.md`、`us-etf-oas.md` |
| 美股新聞系統（**美股一切不可印進公開紀錄**） | `us-news.md` |
| AI 小助手（嫦伊／嫣紫）、使用統計、排名與「推薦只給硬數據」、MACD剛翻紅篩選、5日強勢族群 | `bot.md`、`bot-rank.md`、`macd-strong-groups.md` |
| 持股警示（Telegram）；日報／盤後籌碼版面、外資連買賣總結、大盤週月 KD 與箭頭 | `hold-alert.md`、`tg-report.md` |
| 法人買賣超篩選、防呆 Hook、手機不用左右滑；大盤融資餘額／維持率 | `chips-filter.md`、`margin-mkt.md` |
| 五國聰明錢儀表板（管理者專區） | `rotation.md`、早盤／盤中對照通知 `morning-notify.md` |
| 台指期「電金強弱（小時）」分頁、七種訊號＋盤中 Telegram、試跑看成績 | `txh-strength.md`、`txh-signal-v2.md`、`txh-signal-trial.md` |
| 打底吃貨準放量（觀察名單鈕＋每日 Telegram，`scripts/bwt.py`） | `bottom-watch.md` |
| 研究快照（唯讀 API）；AI 產業研究室（獨立私人網站） | `research-snapshot.md`、`research-design.md`、`research-lab.md` |
| 近期改動：12/21（證交所行情被擋與盤中備援補價、杯柄第 5 點與折線兩端、產業別進網站、收盤日報「較前一交易日」、指數 KD 箭頭）`recent-1221.md`；12/18（盤中抓取調整、Gemini 型號結論）`recent-1218.md`；12/10～12/13、12/16～12/17 | `recent-1210-1213.md`、`recent-1216-1217.md` |
## 1. 部署與分支
- 網址 `https://news-findstockpattern-swing-breakout.news-stockpatten.workers.dev/`；GitHub `jrnobleyou-lgtm/tw-stock-pattern`（公開）。`main`＝程式＋台股資料，`deploy`＝自動產生（只有 `site/`）。讀碼、推送一律以 `origin/main` 為準（工作分支可能含未上線改動）。
- 推 main 用乾淨工作樹：`git worktree add /tmp/mainwt origin/main`（**先確認成功再往下**，11/29 失敗過、commit 錯落工作分支），只 checkout 要上線的檔案、commit、`git push origin HEAD:main`；不要在工作分支 `pull --rebase`。
- **推 main 前先單獨 `touch /tmp/claude-push-main-ok`**（細則見 CLAUDE.md 防呆 Hook；指令失敗也會消耗標記，要重 touch；被擋請使用者回「可以推 main」）。
- Cloudflare Workers 專案 `news-findstockpattern-swing-breakout`，Production branch `deploy`，讀 `site/wrangler.jsonc`（KV `US`、Durable Object `QUOTA`）。
- 沒自動建置：API `POST /accounts/{acc}/builds/triggers/{trigger_uuid}/builds` 帶 `{"branch":"deploy"}`（trigger 查 `GET .../builds/workers/{script_tag}/triggers`；金鑰在雲端 network secret）。看門狗：Worker 每 10 分，建置比 deploy 舊 >4 分就補（`CF_BUILD_TOKEN`；KV `deploy/check`、`deploy/last`）。
- 推完比對線上與 deploy，**5～10 分鐘後再 curl 線上 grep 新程式碼一次**（曾被盤中循環舊版蓋掉）；使用者說「沒變」先查線上檔。
- 只改資料檔推 main 不一定觸發 update.yml（只含 `data/rev/**`、`data/eps_*.json`、`data/fin_meta.json`、margin、族群檔），其他要手動觸發。不能用：`gh run cancel`、`git push -f`（被擋）。
- 美股頁（存 KV）等 `us.yml` 跑完才更新：**台股改了共用版面，也要重跑一次 `us.yml`（先查當天 KV 寫入量）**；`us.yml` 同時只跑一個，新觸發取消排隊中的舊的；美股盤中不要手動跑。
## 2. 排程
- 觸發主力＝Worker cron `*/10`（`jobsAt()`，secret `GH_TOKEN` 呼叫 workflow_dispatch）；KV `cron/last` 最後觸發、`cron/newsfail` 新聞失敗。`intraday.yml`、`us.yml` 的 GitHub 排程已移除（會晚 7～9 小時）；`us_intraday.yml`、`update.yml` 仍留 GitHub 排程當備援（concurrency 擋重複）。
- 觸發失敗（非新聞）10 分後補（`cron/retry`，最多 3 次）；盤中 deploy 15 分沒更新→看門狗重啟循環（`intraday/stale`，最多 3 次；循環開始不到 40 分不重啟；今天已有成功結束的循環＝休市不重啟）。
| workflow／任務 | 台灣時間 | 內容 |
|---|---|---|
| `update.yml` | 上櫃 15:10–17:40、上市隔天 06:00–07:30 每 30 分；push main 也跑 | `daily_update.py`→`build_prices.py`→`inst.py`→`analyze.py all`→ETF→市場情緒→固定檢查（失敗不發布）→推 deploy |
| `intraday.yml` | 交易日 08:50 起單一長循環到 13:50 | `intraday_loop.sh`：每輪 `/api/mis`→重算→推 deploy；每輪先取 origin/main 的 index.html／worker.js／rotation.html／scripts；連 10 輪無今日資料且過 09:20＝休市 |
| `us.yml` | 週二～六 08:10 | `us_sync.py pull`→`us_fetch.py`→`us_fin.py`→情緒→`analyze.py us`→`make_us_page.py`→`us_sync.py push`→`us_gapcheck.py` |
| `us_intraday.yml` | Worker 平日 21:30／22:30／03:10 各叫一次 | 美股盤中每 5 分更新漲跌與強弱族群 |
| `news.yml` | Worker 平日 06:00–23:30 每 30 分＋01:00／03:30、週末每小時；GitHub 每小時備援 | 新聞＋重訊＋目標價 |
| `tdcc.yml` | Worker 週六 12:00 起每小時到週日 12:00 | 集保最新一週，抓到就 commit 並叫 update.yml |
| `mgn.yml` | Worker 平日 21:40 起每 30 分到 23:40 | 大盤融資（margin-mkt.md） |
| `txlive.yml` | Worker 每 10 分鐘（期貨交易時段，`txWin`） | 電金強弱即時訊號（txh-signal-v2.md） |
| 摘要 | 平日 19:00 | AI 摘要（同時 2 檔、最多 220 次） |
| `weekly-adjust.yml` | 週日 05:00 | 行情來源 核對除權息（只替換近 2 年） |
| 族群同步 `trig_01C1hrzzY2io3gRmGr7zX3ce` | 週六 15:15 | 照 `weekly-sync` 技能（使用者建，只有他能改） |
| 新聞日報 `trig_01Uhcg4uxGQoczg7zAGxg21B` | 每天 07:47 | Haiku，我能改；alert 第一行、第 5c 步 `/api/bot-daily` |
- **交易日 08:50–13:50 不推 main**（盤中循環會用 main 的檔案）；Hook 已自動擋（平日 08:50–13:50，含休市日），休市日或使用者明說要推，先單獨 `touch /tmp/claude-push-main-intraday-ok` 再照常推。
## 固定檢查（上線前）
- **美股步驟一律用 `bash scripts/quiet.sh 指令`（輸出丟掉只印成功／失敗）**，新增任何美股相關工作流程步驟都要照做（失敗只看得到「失敗」，要看原因得到本機用假資料重跑，或存 KV 看）。
- `python3 -m unittest discover -s scripts/tests`（含 Worker 管理者路由未登入檢查、新股欄位檢查、index.html 語法檢查）；發布前 `scripts/check_output.py`（股票數 ≥ 線上 95%、日期不比線上舊）不過不發布。
- `python3 scripts/analyze.py all` 後 `NODE_PATH=$(npm root -g) node scripts/ui_check.js`（約 5 分、放背景；`UI_LIVE=<網址>` 讀線上個股檔），pageerror 要 0。`update.yml` 發布前自動跑精簡版 `scripts/ui_quick.js`（約 1 分鐘，網頁錯誤要 0）。截圖用 Playwright（`NODE_PATH=$(npm root -g) node`）；量間距、送圖規則見 CLAUDE.md。
- 改 Telegram 日報版面：用 40 檔長訊息測分段（`kd_report_check.mjs`，見 tg-report.md）。
## 使用者已定、不要再提
- 不做：登入防猜密碼、美股新聞／月營收、NAAIM、CDS（12/13）；Haiku 不付費；Cloudflare 絕不付費（KV 每天寫 1000 次）；美股沒有的功能不要再問。
- 維持：權值股門檻、本週強勢（大型）5%、KD 條件、`SIGNAL_LIFE` 20、盤後大綱法人說明不改（12/17，不要再問 inst_seen）；GitHub 資料來源歷史不清；data.js 不再瘦身；Worker `GH_TOKEN` 不換細部金鑰；毛玻璃按鈕色已選琥珀金。
- 其他：「長榮」＝長榮航 2618；GPT 畫圖 zip 檔名與角色常對不上，看畫面對；**FinMind 對本雲端一律 402，不要再打**。
## 待辦（舊原文 `docs/archive/archive_handoff_1210.md`、`_1209`、`_1207`、`_1201`；12/17 前全文在 `archive_topics_1217.md`）
### ⚠️ 新對話第一件事（舊對話已設好 4 個鬧鐘；換到新對話就先 `list_triggers`→逐個 `delete_trigger`，再用 `send_later` 重設 0～3）
0. **12/23 10:40**：唯讀看研究室每日更新首次自動執行（私人 repo `research-daily.yml` 有無 schedule 觸發、成敗、KV 日期）。
1. **12/23 14:05**：驗收盤中備援加強（12/22 已上線）：今天 `intraday.yml` 日誌有無「主來源試探失敗，這輪直接改走備援」、「沿用上一輪 N 檔」是否比 12/22（多數輪次 300～1500）明顯變少；白話回報，要改先給看。
2. **12/23 18:10**：驗收「打底吃貨準放量」第一次 Telegram：線上 `/bwt.json` 的 `inst` 是否＝2026-12-23、`text` 正常；問使用者有沒有收到（獨立一則、在盤後籌碼後面）。沒發就查 `update.yml` 有無成功與 `bwtNotify`（`bottom-watch.md`）。
3. **12/29 10:00**：「電金強弱試跑結果」照 `txh-signal-trial.md`「看成績」做。
4. **研究室 V3.6 第四階段等使用者放行上線**：做完在私人 repo 測試分支，照 `research-lab.md`「上線」逐步做；沒說可以就不併、不部署。
5. 等使用者回覆：新股滿幾天才判型態（現在 40 天，`analyze.py` 的 `len(raw) < 40`，台美股共用）。12/22 已說明；他要縮短才改，先試算誤判。
- 沒鬧鐘的驗收：「當日走勢」分頁請使用者登入後截圖（`recent-1218.md`）；新股提醒下次補進新股時確認桃奈發通知（`groups-us-etf.md`）。
### 研究快照與研究室（12/22 都上線）
- 快照：`RESEARCH_KEY` 已設；12/22 台股、美股第一筆都寫入、外洩檢查使用者已看過。待：五國排程加一步（要他放行）。細節 `research-snapshot.md`。
- 研究室：V3.3 每日更新已定時；V3.6 審核候選未上線，見 `research-lab.md`。
- 新聞來源連續≥3 輪沒抓到會推 Telegram（一天一則；12/21 上線，尚未真實觸發過）。
### 工作教訓
- ①本專案公開、**工作分支也公開**：新資料來源網址放機密設定，程式／註解／文件不寫來源名稱（data.md 末段），推任何分支前先搜一次來源名稱與網址。②**交接檔、文件、commit 訊息一律不寫美股代號與名稱**（12/9 被擋兩次）。
- ③使用者 12/16：對話窗口是 100 萬 token（不是 40 萬），換對話看他給的百分比（他在約 27% 時就要求換）。④整理交接檔、刪已完成待辦、設檢查都要自己做完；他說的小細節要一次做齊。
- ⑤12/18：**走勢圖來源與過程不能公開**：行情來源名稱與網址只放 Worker 機密（`SRC_CHART`），程式／註解／文件／commit 不寫來源或看盤軟體名稱；新聞來源一律寫「引用新聞來源」；推之前先搜。使用者給看盤軟體截圖＝讓你知道有什麼功能，不是叫你照做。全文 `docs/archive/archive_handoff_1219.md`。
### 之後再說
- 新聞對到個股、籌碼＋型態預測、族群輪動預測等，原文 `docs/archive/archive_handoff_1207.md`。
