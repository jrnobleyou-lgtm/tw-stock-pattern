# 交接文件（主檔，每次自動載入）
最後整理 12/10（四次；後兩次只更新待辦與索引）：移出事項與濃縮前主檔全文 `docs/archive/archive_handoff_1210.md`，主題檔濃縮前原文 `archive_topics_1210.md`；更早 `archive_handoff_*.md`、`HANDOFF-2～4.md`。

## 主題索引（碰到才讀對應那份，不要整包讀）
| 要處理 | 先讀 |
|---|---|
| Worker API、KV 額度、資料來源、法人／集保、畫線備份、長歷史 | `docs/topics/data.md` |
| 型態、盤整、DMI、強勢、標籤、趨勢通道 | `docs/topics/patterns.md` |
| 網頁畫面、K 線視窗、籌碼分頁、按鈕、導覽 | `docs/topics/frontend.md` |
| 新聞來源、AI 節流、重訊、目標價、月營收／EPS | `docs/topics/news-finance.md` |
| 族群試算表、每週同步、美股、ETF | `docs/topics/groups-us-etf.md` |
| AI 小助手（嫦伊／嫣紫）、網站使用統計 | `docs/topics/bot.md` |
| 法人買賣超篩選、防呆 Hook、手機不用左右滑 | `docs/topics/chips-filter.md` |
| 新聞判讀指令（線上 v5.6）、Gemini 金鑰輪替與額度 | `docs/topics/news-label-lab.md` |
| 大盤融資餘額／維持率 | `docs/topics/margin-mkt.md` |
| 美股新聞系統（**美股一切不可印進公開紀錄**） | `docs/topics/us-news.md` |
| MACD剛翻紅篩選、小助手5日強勢族群 | `docs/topics/macd-strong-groups.md` |
| 小助手族群／全市場排名、問推薦只給硬數據 | `docs/topics/bot-rank.md` |
| 營收／EPS 歷史新高星星 | `docs/topics/stars-eps.md` |
| AI 摘要開放、公司簡介、新聞主角標記 m | `docs/topics/news-ai-sum.md` |
| 台股頁首第二排指數、費半夜盤、點開 10 年 K | `docs/topics/global-idx.md` |
| 持股警示（Telegram、收盤日報、盤後籌碼；只給站長） | `docs/topics/hold-alert.md` |
| 持股日報新聞（台股當天／美股／槓桿原股）、盤後籌碼版面 | `docs/topics/hold-fmt.md` |
| 美股槓桿／反向 ETF（「原股」鈕、新聞補抓、新增 ETF 要登記原股） | `docs/topics/us-lev-etf.md` |
| 畫線頸線、自訂頸線、站上／跌破自畫頸線 | `docs/topics/draw-neck.md` |
| 美股 AI 摘要即時產生、畫線清除鈕、`us.yml` 蓋掉族群清單的坑 | `docs/topics/us-sum-live.md` |
| 12/10 Opus 整體檢視後的改動（輸出外露修正、資料落後警示、報價限流、新增固定檢查）、之後可做的事 | `docs/topics/opus-review-1210.md` |
| 12/16 改動：五國儀表板紅升綠降／字體／置中、電金小時圖點空白隱藏資訊、持股盤後籌碼「外資連買／連賣總結」 | `docs/topics/chg-1216.md` |
| 市場情緒頁 CNN 恐懼貪婪；手機子頁隱藏指數列、首頁小族群大漲／大跌 | `docs/topics/cnn-fng.md`、`docs/topics/small-groups.md` |
| 大盤週月 KD（盤後籌碼／收盤日報最前面）、Telegram 日報引用框版面 | `docs/topics/kd-report.md` |
| 新聞重複修正（utm 追蹤參數）、美股頁首順序／置中、美股摘要公司簡介、台股新聞修正已上 main | `docs/topics/dup-news-1211.md` |
| 12/11 Telegram 日報新版面（週K收線標題、短行、色塊只第一行）、頁首設定組貼上＋指數置中、「也發到 Telegram」鈕、AI 個股看法消失的修正 | `docs/topics/hdr-tg-1211.md` |
| 12/13 使用者同意、還沒做完的四件事（停損線待推、美股 ETF 專區、高收益債 OAS 卡、集保連續週數；CDS 不做） | `docs/topics/plan-1213.md` |
| 五國聰明錢儀表板＝原五國資金輪動（管理者專區；五國前 100 名成交值占比、哪國先啟動、台股候選族群；12/14 已推 main、每晚 22:27 排程已建，待驗收第一次實跑與管理者頁導覽） | `docs/topics/rotation.md` |
| 台指期「電金強弱（小時）」分頁（12/15 上線）、其翻色提醒試跑（**12/29 小助手會推 ‼️ 提醒；使用者說「電金強弱試跑結果」就照此檔「看成績」做**） | `docs/topics/txh-strength.md`、`docs/topics/txh-signal-trial.md` |
| 電金強弱七種訊號＋盤中即時 Telegram（12/16 使用者要求；Opus 看過；12/16 15:30 已推 main，**待驗收**） | `docs/topics/txh-signal-v2.md` |
| 美股 ETF 專區（試算表清單→KV→每天 us.yml）、高收益債 OAS 卡與「歷史上的 OAS」（12/13 已推 main，待重跑 us.yml 驗收） | `docs/topics/us-etf-oas.md` |
## 1. 部署與分支
- 網址 `https://news-findstockpattern-swing-breakout.news-stockpatten.workers.dev/`；GitHub `jrnobleyou-lgtm/tw-stock-pattern`（公開）。`main`＝程式＋台股資料，`deploy`＝自動產生（只有 `site/`）。讀碼、推送一律以 `origin/main` 為準（工作分支可能含未上線改動）。
- 推 main 用乾淨工作樹：`git worktree add /tmp/mainwt origin/main`（**先確認成功再往下**，11/29 失敗過、commit 錯落工作分支），只 checkout 要上線的檔案、commit、`git push origin HEAD:main`；不要在工作分支 `pull --rebase`。
- **推 main 前先單獨 `touch /tmp/claude-push-main-ok`**（細則見 CLAUDE.md 防呆 Hook；指令失敗也會消耗標記，要重 touch；被擋請使用者回「可以推 main」）。
- Cloudflare Workers 專案 `news-findstockpattern-swing-breakout`，Production branch `deploy`，讀 `site/wrangler.jsonc`（KV `US`、Durable Object `QUOTA`）。
- 沒自動建置：API `POST /accounts/{acc}/builds/triggers/{trigger_uuid}/builds` 帶 `{"branch":"deploy"}`（trigger 查 `GET .../builds/workers/{script_tag}/triggers`；金鑰在雲端 network secret）。看門狗：Worker 每 10 分，建置比 deploy 舊 >4 分就補（`CF_BUILD_TOKEN`；KV `deploy/check`、`deploy/last`）。
- 推完比對線上與 deploy，**5～10 分鐘後再 curl 線上 grep 新程式碼一次**（曾被盤中循環舊版蓋掉）；使用者說「沒變」先查線上檔。
- 只改資料檔推 main 不一定觸發 update.yml（只含 `data/rev/**`、`data/eps_*.json`、`data/fin_meta.json`、margin、族群檔），其他要手動觸發。美股頁（存 KV）等 `us.yml` 跑完才更新；`us.yml` 同時只跑一個，新觸發取消排隊中的舊的。不能用：`gh run cancel`、`git push -f`（被擋）。
## 2. 排程
- 觸發主力＝Worker cron `*/10`（`jobsAt()`，secret `GH_TOKEN` 呼叫 workflow_dispatch）；KV `cron/last` 最後觸發、`cron/newsfail` 新聞失敗。`intraday.yml`、`us.yml` 的 GitHub 排程已移除（會晚 7～9 小時）；`us_intraday.yml`、`update.yml` 仍留 GitHub 排程當備援（concurrency 擋重複）。
- 觸發失敗（非新聞）10 分後補（`cron/retry`，最多 3 次）；盤中 deploy 15 分沒更新→看門狗重啟循環（`intraday/stale`，最多 3 次；今天已有成功結束的循環＝休市不重啟）。
| workflow／任務 | 台灣時間 | 內容 |
|---|---|---|
| `update.yml` | 上櫃 15:10–17:40、上市隔天 06:00–07:30 每 30 分；push main 也跑 | `daily_update.py`→`build_prices.py`→`inst.py`→`analyze.py all`→ETF→市場情緒→固定檢查（失敗不發布）→推 deploy |
| `intraday.yml` | 交易日 08:50 起單一長循環到 13:50 | `intraday_loop.sh`：每輪 `/api/mis`→重算→推 deploy；每輪先取 origin/main 的 index.html／worker.js／scripts；連 10 輪無今日資料且過 09:20＝休市 |
| `us.yml` | 週二～六 08:10 | `us_sync.py pull`→`us_fetch.py`→`us_fin.py`→情緒→`analyze.py us`→`make_us_page.py`→`us_sync.py push`→`us_gapcheck.py` |
| `us_intraday.yml` | Worker 平日 21:30／22:30／03:10 各叫一次 | 美股盤中每 5 分更新漲跌與強弱族群 |
| `news.yml` | Worker 平日 06:00–23:30 每 30 分＋01:00／03:30、週末每小時；GitHub 每小時備援 | 新聞＋重訊＋目標價 |
| `tdcc.yml` | Worker 週六 12:00 起每小時到週日 12:00 | 集保最新一週，抓到就 commit 並叫 update.yml |
| `mgn.yml` | Worker 平日 21:40 起每 30 分到 23:40 | 大盤融資（margin-mkt.md） |
| 摘要 | 平日 19:00 | AI 摘要（同時 2 檔、最多 220 次） |
| `weekly-adjust.yml` | 週日 05:00 | 行情來源 核對除權息（只替換近 2 年） |
| 族群同步 `trig_01C1hrzzY2io3gRmGr7zX3ce` | 週六 15:15 | 照 `weekly-sync` 技能（使用者建，只有他能改） |
| 新聞日報 `trig_01Uhcg4uxGQoczg7zAGxg21B` | 每天 07:47 | Haiku，我能改；alert 第一行、第 5c 步 `/api/bot-daily` |
- **交易日 08:50–13:50 不推 main**（盤中循環會用 main 的檔案）；Hook 已自動擋（平日 08:50–13:50，含休市日），休市日或使用者明說要推，先單獨 `touch /tmp/claude-push-main-intraday-ok` 再照常推。
## 固定檢查（上線前）
- **美股步驟一律用 `bash scripts/quiet.sh 指令`（輸出丟掉只印成功／失敗）**，新增任何美股相關工作流程步驟都要照做（失敗只看得到「失敗」，要看原因得到本機用假資料重跑，或存 KV 看）。
- `python3 -m unittest discover -s scripts/tests`（含 Worker 管理者路由未登入檢查、新股欄位檢查、index.html 語法檢查）；發布前 `scripts/check_output.py`（股票數 ≥ 線上 95%、日期不比線上舊）不過不發布。
- `python3 scripts/analyze.py all` 後 `NODE_PATH=$(npm root -g) node scripts/ui_check.js`（約 5 分、放背景；`UI_LIVE=<網址>` 讀線上個股檔），pageerror 要 0。`update.yml` 發布前自動跑精簡版 `scripts/ui_quick.js`（約 1 分鐘，網頁錯誤要 0）。截圖用 Playwright（`NODE_PATH=$(npm root -g) node`）；量間距、送圖規則見 CLAUDE.md。
## 使用者已定、不要再提
- 登入防猜密碼不做；美股新聞／月營收不做；Haiku 不付費；權值股門檻、本週強勢（大型）5%、KD 條件維持；GitHub 資料來源歷史不清；data.js 不再瘦身；NAAIM 不做；美股沒有的功能不要再問。**CDS 不做、不再提（12/13）。**
- 「長榮」＝長榮航 2618。Worker `GH_TOKEN` 不換細部金鑰。Cloudflare 絕不付費（KV 每天寫 1000 次）。`SIGNAL_LIFE` 維持 20。毛玻璃按鈕色已選琥珀金。GPT 畫圖 zip 檔名與角色常對不上，看畫面對。**FinMind 對本雲端一律 402，不要再打**。
## 待辦（舊原文 `docs/archive/archive_handoff_1210.md`、`_1209`、`_1207`、`_1201`）
### 要檢查（已設 `send_later` 鬧鐘，換對話也會觸發；不要叫使用者提醒）
- **12/16 17:55**：持股盤後籌碼有「外資連買／連賣總結」（`chg-1216.md`）。**20:20 每晚排程**回補五國漲跌幅（`rotation.md` 末兩行：漲跌幅＋3 日窗、轉弱退出提醒等已推 main）；跑完後算「過去 30 天平均每天剩幾檔候選」給使用者看，並看實際頁面（沒截圖驗證過，候選回補前暫時是空的）；只印數字，不印族群內容。
- **12/17 凌晨（台灣 01:00／02:00）**美股午間提醒第一次發出：請使用者早上看 Telegram。台股 12:10 強弱族群段、13:40 日報的電金試跑／5 日強勢族群、美股 5 日強勢族群，使用者 12/16 都確認有收到。
- **12/17 14:00**：電金強弱七種訊號第一個完整交易日（`txh-signal-v2.md`）：日報有「已推播 N 則」與被擋下幾則、08:45 夜盤摘要、有沒有重複推播；問使用者 Telegram。盤中停更已修（`chg-1216.md`），推 main 後 12/17 起盤中循環每輪取最新 rotation.html，台股欄標「盤中估算」。
- **12/29**：小助手推 ‼️，使用者說「電金強弱試跑結果」→照 `txh-signal-trial.md`「看成績」做（`python3 scripts/txh_signal.py --report` 已分七類；去重疊後<30 則＝樣本不足、≥60 則且 Wilson 下限高於基準＋5 點才拿掉「準確度未驗證」）。
- `inst_seen`（法人資料第一次出現時間）累積 3～5 天後，把盤後大綱法人說明改成實測時間（現寫最晚約 17:40；使用者實測 15:40），改前先問使用者。
- **工作教訓**：①本專案公開、**工作分支也公開**；新資料來源網址放機密設定，程式／註解／文件不寫來源名稱（data.md 末段），推任何分支前先搜一次來源名稱與網址。②**交接檔、文件、commit 訊息一律不寫美股代號與名稱**（12/9 被擋兩次）。③**使用者 12/16 說窗口現在是 100 萬 token（不是 40 萬），換對話看他給的百分比；他 12/16 在約 27% 時要求換對話**。④**使用者 12/16：交代「整理交接檔、刪已完成待辦、設檢查」都要自己做完，不要等他再講**；他說的小細節（點空白隱藏、紅升綠降、字體大小）要一次做齊。
### 等使用者確認
- 12/10 起使用者已確認小族群、手機子頁指數列、日報版面、週月 KD、管理者專區、小助手、型態列不捲動等；美股頁靠重跑 `us.yml` 才更新，台股改版面後別忘了一併重跑（先查 KV 寫入量）。
### 之後再說
- 新聞對到個股、籌碼＋型態預測、族群輪動預測、月營收創高／法說重訊提醒、ETF 成分股連結等，原文見 `docs/archive/archive_handoff_1207.md`。
