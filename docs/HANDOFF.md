# 交接文件（主檔，每次自動載入）

整理自舊的 HANDOFF 1～4（2026-11-12～11-19；舊檔在 `docs/archive/`，要查歷史才翻）。最後整理 11/23。工作規則看 CLAUDE.md。

## 碰到哪個主題，先去讀對應那一份（不要整包都讀）
| 要處理 | 先讀 |
|---|---|
| Worker API、KV 額度、資料來源 | `docs/topics/data.md` |
| 排程（觸發、時間表） | 本檔第 2 節 |
| 型態、盤整、DMI、強勢、標籤、趨勢通道 | `docs/topics/patterns.md` |
| 網頁畫面、K 線視窗、按鈕、外觀開關 | `docs/topics/frontend.md` |
| 新聞、AI、目標價、月營收／EPS／FinMind | `docs/topics/news-finance.md` |
| 族群試算表、每週同步、美股、ETF | `docs/topics/groups-us-etf.md` |

## 1. 部署與分支
- 網址 `https://news-findstockpattern-swing-breakout.news-stockpatten.workers.dev/`；GitHub `jrnobleyou-lgtm/tw-stock-pattern`（公開）。`main`＝程式＋台股資料，`deploy`＝自動產生（只有 `site/`）。
- **新對話開在 `claude/*` 工作分支，可能含還沒上線的改動**：讀碼、推送一律以 `origin/main` 為準；要推 main 時用乾淨工作樹：`git worktree add /tmp/mainwt origin/main`，只 checkout 要上線的檔案、commit、`git push origin HEAD:main`（不要在工作分支 `pull --rebase`，會衝突；`git push -f` 被擋）。
- Cloudflare Workers 專案 `news-findstockpattern-swing-breakout`，Production branch `deploy`，部署指令 `npx wrangler deploy --assets=./ ...`，讀 `site/wrangler.jsonc`（KV 綁定 `US`）。
- 沒自動建置時：API `POST /accounts/{acc}/builds/triggers/{trigger_uuid}/builds` 帶 `{"branch":"deploy"}`（trigger 用 `GET .../builds/workers/{script_tag}/triggers` 查）；Cloudflare 金鑰在本雲端環境 network secret。
- 部署看門狗：Worker cron 每 10 分，最後一次建置比最新 deploy 舊超過 4 分鐘就補建置（secret `CF_BUILD_TOKEN`）；KV `deploy/check`、`deploy/last`，設定頁可看。
- 推完要比對線上與 deploy 分支，**5～10 分鐘後再 curl 線上 grep 新程式碼一次**（曾被盤中循環舊版蓋掉）。使用者說「沒變」先查線上檔案。
- 只改資料檔推 main 不一定觸發 update.yml（路徑已含 `data/rev/**`、`data/eps_*.json`、`data/fin_meta.json`、margin 檔、族群檔），其他要手動觸發。
- 美股頁（存在 KV）要等 `us.yml` 跑完才會更新；`us.yml` 同時只跑一個，新觸發會取消排隊中的舊的。
- 不能用：`gh run cancel`（被擋，等結束或請使用者按）、`git push -f`（被擋）。

## 2. 排程
- 觸發主力＝Cloudflare Worker cron `*/10`（`jobsAt()` 判斷，用 secret `GH_TOKEN`［永不到期］呼叫 workflow_dispatch）；GitHub cron 留作備援。`cron/last` 記最後觸發（新聞不寫）；新聞觸發失敗記 `cron/newsfail`。
| workflow／任務 | 台灣時間 | 內容 |
|---|---|---|
| `update.yml` | 上櫃 15:10–17:40、上市隔天 06:00–07:30 每 30 分；push main 也跑 | `daily_update.py`→`build_prices.py`→`analyze.py all`→ETF→市場情緒→固定檢查（失敗不發布）→推 deploy |
| `intraday.yml` | 交易日 08:50 起單一長工作循環到 13:50 | `intraday_loop.sh`：每輪 `/api/mis` 取現價→重算→推 deploy；每輪先 checkout origin/main 的 index.html／worker.js／scripts 等；連 10 輪無今日資料且過 09:20＝休市結束 |
| `us.yml` | 週二～六 08:10 | `us_sync.py pull`→`us_fetch.py`→`us_fin.py`→市場情緒→`analyze.py us`→`make_us_page.py`→`us_sync.py push` |
| `news.yml` | Worker：平日 06:00–23:30 每 30 分、夜間加 01:00／03:30、週末每小時；GitHub 每小時備援 | 新聞＋重訊＋目標價，細節見 news-finance.md |
| `weekly-adjust.yml` | 週日 05:00 | Yahoo 核對除權息（只替換近 2 年） |
| 每週六族群同步 `trig_01C1hrzzY2io3gRmGr7zX3ce` | 週六 15:15 | 照 `weekly-sync` 技能同步族群＋關注清單（使用者建，只有他能改） |
| 新聞日報 `trig_01Uhcg4uxGQoczg7zAGxg21B` | 每天 07:47 | Haiku，我能改；已含 alert 第一行 |
- **交易日 08:50–13:50 不推 main**（盤中循環會用 main 的檔案）；週末、休市日可推。

## 固定檢查（上線前）
- `python3 -m unittest discover -s scripts/tests`（目前 68 項）。
- 上線前：`python3 scripts/analyze.py all` 後 `NODE_PATH=$(npm root -g) node scripts/ui_check.js`（所有篩選鈕、族群、ETF、K 線＋消息分頁、美股模式；跑約 5 分鐘，放背景；`UI_LIVE=<網址>` 讀線上個股檔），pageerror 要 0。
- 截圖用 Playwright（`NODE_PATH=$(npm root -g) node`）；動到標題列／導覽列要量間距（見 CLAUDE.md）。

## 使用者已定、不要再提
- 登入防連續猜密碼不做；美股新聞／月營收不做；Haiku 付費不買（免費 Gemini 夠用）；權值股門檻、本週強勢（大型）5% 維持；KD 條件維持；減資不補；GitHub 上的資料來源歷史不清；data.js 不再瘦身；NAAIM 不做（改成付費）。
- 「長榮」＝長榮航 2618。

## 長歷史（2 年線，台股 480／美股 504）：台股 5 年版 11/21 已上線
- 台股歷史 2021-06 起（`build_prices` 預設 `HIST_FROM=2021-06-01`）；`data/hist_old`、`adjust_old.csv` 在 main。驗證過：3 年版與 5 年版全 1982 檔狀態／標籤／型態完全相同、2330 接縫正常、線上 K 線無錯誤。代價：`site/h` 約 7.6MB→19MB，重算約 3.5 分。
- 美股 5 年不急（使用者定）：`us_fetch.py` `KEEP_DAYS=800` 改 1900 並首抓 5y。

## 待辦（使用者 11/21 已驗收：趨勢通道、畫線、市場情緒、小工具、試算表同步等）
0. 近況（已上線、使用者已驗收，細節在各主題檔）：11/21 畫線比對與設定頁紀錄／回上一頁鈕（data.md「畫線比對」）；11/22 台股 5 年版、自選💖（frontend.md）；11/23 封測改名（線上族群 38）、頁首與 K 線視窗修正、消息頁 ▲紅▼綠。事欣科 4916 目標價（康和 155）是手動寫進 KV，約 11/28 過期。
0a. **待使用者確認**：(1) 美股頁要等 `us.yml` 跑完才帶新版（11/23 已手動跑一次；我沒有美股密碼看不到）→ 請使用者開美股頁確認有 💖、搜尋框、新頁首；(2) 家裡電腦 A＋最大時搜尋框是否還蓋到標題；(3) 設定頁（比對紀錄、靛藍回上一頁鈕）使用者還沒開過；(4) 美股「只重算畫線股」要等使用者畫美股線才能真正驗證。
0c. **⏳ 個股 10 年歷史（使用者 11/23 決定）**：週K、月K 各 10 年（月K 另存 `site/m/<代號>.json`），日K 維持 5 年半；大盤指數 10 年已上線。**FinMind 對本雲端一律 402（出口 IP 被限），不要再打**。改用官方單日資料補 2016-01～2021-05：櫃買 `tpex.org.tw/www/zh-tw/afterTrading/otc?date=YYYY%2FMM%2FDD&type=EW&response=json` 本環境可抓；證交所被擋，要在 GitHub Actions 跑 `scripts/fetch_all.py`（分次續跑）。接縫日 2021-05-31；上櫃轉上市用代號串；減資斷崖先列清單給使用者；`exdiv_old.py` YEARS 改 2016～2020；site/h 約 45MB。完整步驟見 archive/HANDOFF.md。
0d. **✅ 11/23 日K大量K棒已上線**（`bigvol.py`、`bv`／`bvd`、篩選兩顆、K線「大量高低」鈕；規則見 frontend.md）。**待做（使用者說好）**：①週K大量（站上週大量高中值／跌破週大量低中值；近26週量前5、≥前4週均量1.5倍、10週內；短週用日均量；只用收完的K棒）②美股版 ③週K趨勢確認與回測（先問用意）。
0e. **11/23 夜新做完**：①大量K棒標記＋毛玻璃（金／天藍，線從大量K棒往右）已上線；②**美股盤中更新**（`us_intraday.yml`＋`scripts/us_intraday.py`，開盤期間每 5 分抓 Yahoo spark 改線上 data.js 的 close／pc／chg／`usLive`，每輪 1 筆 KV；三個 cron 涵蓋夏冬令；Worker `githubOidcOk` 已放行；前端 `swLiveTick` 美股走美東 09:30–16:05）——**使用者還沒確認畫面**（要看美股頁日期後有沒有「盤中 美東 HH:MM」、強弱族群會動）；Actions 執行中看不到日誌，結束後用 `get_job_logs` 看；成交量沿用昨日。③歷史補抓 `backfill.yml`（`scripts/backfill_official.py`，每月存檔到 `backfill-data` 分支 `bf/YYYYMM.csv.gz`）：2016-01-04～2021-04-30 全段 11/23 23:00 起跑（約 3 小時、可續跑，缺月份再跑一次同範圍即可；2021-05 已有）。**TWSE 本環境這次抓得到**（之前 307 被擋，可能時好時壞）。補完後接 0c 步驟：除權息 2016–2020、接縫 2021-05-31、驗證、週K／月K 10 年檔。
0f. **✅ 11/24 10 年週K／月K 已上線**（使用者看過截圖說可以）：官方日資料 2016-01～2021-05＋除權息 2016～2020 在 main（`data/hist_old`、`adjust_old.csv`，預設仍 2021-06 起算）；`scripts/build_wm.py` 產生 `site/m/<代號>.json`（約 39MB／1953 檔／約 40 秒，update.yml 每次跑、盤中循環第一輪跑一次，`.gitignore` 排除）；前端 `Chart.joinOld()`／`loadOld()`。上線後要查：線上 `m/2330.json`、台股週K／月K 往左有 10 年、盤中循環後 m 檔還在（不能被覆蓋掉）。
0g. **⏳ 減資斷崖補正（使用者 11/24 說要補）進行中**：`scripts/capred_old.py`（上市 `exchangeReport/TWTAUU?response=json&startDate&endDate`、上櫃 `bulletin/revivt`；k＝恢復買賣參考價÷停止買賣前收盤價，日期＝恢復買賣日）由 `capred_backfill.yml` 在 Actions 跑，結果在 `backfill-data` 分支 `capred/adjust_cap.csv`＋原始檔。`build_prices.py`／`build_wm.py` 已會讀 `data/adjust_cap.csv`（檔案不存在就略過）。**接下來**：①把分支上的 `adjust_cap.csv`、`data/capred/` 拷進 main 工作樹 ②本機 `build_prices`＋`analyze all` 前後比對（狀態／標籤／形態變動幾檔）③驗證斷崖消失（例：2603 長榮 2022-09-19 週K 不再斷崖、約 132 檔清單）④跑固定檢查與 `build_wm.py` ⑤回報使用者結果再推 main（會動到 2021-06 起日K 還原價與分析，使用者要先看比對結果）。注意：2024-11-11 以後的減資由 `adjust.csv`（Yahoo）負責，沒另外補。
0h. **❓ 待使用者決定**：美股 5 年或 10 年歷史（估算 KV 約 60MB／每日寫入不增／單筆 0.25MB／一次性抓 600 多檔；我建議先試跑只抓不上線量大小，使用者還沒回）；美股減資不用做（Yahoo 已還原）。**美股盤中更新**已上線且使用者確認有動（`us_intraday.yml`），之後只需觀察。
0b. 交接檔 11/23 已濃縮（舊文搬 `docs/archive/`）；下次到期 12/7（11/23 再濃縮）。
1. **日期提醒（使用者 11/21：平常不要提，11/24 當天提醒一次就好）**：回報目標價每天新增檔數與事欣科 4916 有沒有進來；2454 目標價是否出現；專業機構多空比 11/26 感恩節那週延到下週一公布。（已設 11/24 的排程提醒）
2. **觀察**：新聞補漏（11/19 推上，各家篇數、AI 每日用量有沒有爆；萬泰科 6190 要出現在消息頁）；2412 短通道若使用者再說不像，調 `patterns.py _chan_cands`。
3. **之後再說**：畫線杯柄的伸縮（第二階段，直線／平行線／水平線已做）；個股空單比例（FINRA）；ETF 成分股連結、折溢價、規模；季營收以外的美股功能（52 週新高低、相對強度、財報日跳空）；重訊按鈕名稱（「今天有重訊」或「最新重訊」）看 `meta.mops.check` 決定；Opus 審查剩下的小項（`/api/mis`、`/api/quote` 公開、Cloudflare 每月建置分鐘數、index.html 台美分支集中成設定表〔不建議現在拆〕）。
- 已上線的 VIX／CNN／黑天鵝市場情緒：`scripts/sentiment.py`，Actions 抓得到 CNN、本雲端抓不到；細節見 frontend.md。
- 交接檔濃縮規則（主檔 80 行、主題檔 50 行／5KB、單行 300 字）見 CLAUDE.md；舊版細節在 `docs/archive/`。
