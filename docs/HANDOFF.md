# 交接文件（主檔，每次自動載入）

整理自舊的 HANDOFF 1～4（2026-11-12～11-19；舊檔在 `docs/archive/`，要查歷史才翻）。最後整理 11/25。工作規則看 CLAUDE.md。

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
| `us_intraday.yml` | Worker 每平日 UTC 13:30／14:30／19:10（台灣 21:30／22:30／03:10）叫一次（11/24 起，GitHub 自己的排程會漏跑）；同時只跑一個 | 美股盤中每 5 分更新個股漲跌與強弱族群，不在盤中自己結束 |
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
0c. **✅ 個股 10 年歷史已完成**：官方日資料 2016-01～2021-05＋除權息 2016～2020 在 main（`data/hist_old`、`adjust_old.csv`）；日K仍 5 年半，週K／月K 10 年（`scripts/build_wm.py`→`site/m/<代號>.json` 約 39MB／40 秒，update.yml 與盤中循環第一輪會產生，`.gitignore` 排除；前端 `joinOld()`／`loadOld()`）。**FinMind 對本雲端一律 402，不要再打**。上線後要查：線上 `m/2330.json`、盤中循環後 m 檔還在。
0d. **✅ 11/24 日K／週K大量K棒（台股＋美股）、毛玻璃標籤已上線**（規則、畫法、美股差異見 frontend.md「大量K棒」）。**待做**：週K趨勢確認與回測（先問用意）。
0e. **✅ 美股盤中更新已上線、使用者確認有動**（`us_intraday.yml`＋`scripts/us_intraday.py`，每 5 分抓 Yahoo 改 KV 的 data.js，成交量沿用昨日）；之後只需觀察。
0g. **✅ 11/24 減資斷崖補正已推上線**（使用者同意）：`data/adjust_cap.csv`（450 筆，2016～2024-11 減資還原，k＝恢復買賣參考價÷停止買賣前收盤價）＋`data/capred/` 原始檔，由 `capred_backfill.yml`／`scripts/capred_old.py` 產生；`build_prices`／`build_wm` 會讀。全市場前後比對：1983 檔狀態／標籤／形態完全相同（只動 2021-06 起日K還原價與週月K），2603 長榮 2022-09 斷崖已消失。2024-11-11 以後的減資由 `adjust.csv`（Yahoo）負責，沒另外補。
0h. **✅ 11/24 美股 10 年週K／月K、指數＋期貨 K 線已上線**（使用者確認）：`scripts/us_wm.py`（idx／wm）、`us_sync.py push-wm`、worker `/admin/m/<代號>.json`、前端 `US_IDX`／`openIndex`；每週六 `us.yml` 自動重抓週月K，手動填 `trial=wm` 只跑週月K。頁首三大指數＋費半各一欄、下方期貨／SOXX，即時價每 30 秒向 `/api/quote` 取；**SOXX 盤前／盤後**：`/api/quote?s=SOXX&ext=1` 回 `ext{k,c,pct}`（worker `splitExt`），頁首卡漲跌幅右邊小框（框色跟漲跌，使用者選 C）。美股個股日K仍只 2 年。
**週K突破回測（11/25 已做第一～三輪，結果在 `docs/archive/archive_research_wkbt.md`）**：優勢小、盤整型較穩；結論：盤整幅度 ≤25% 後突破較穩但近兩年優勢縮水、停損無助；第二版（`wkcs.py`，Opus 設計）：趨勢排名十分位最強－最弱 +6%（多頭有效、空頭反向）、發動／走空規則無額外價值。**11/25 已上線台股「趨勢排名」欄位／篩選／K線（見 frontend.md）；待辦：美股版、使用者想重做 B（發動＝排名由後半升到前20%、走空＝掉到後20%，兩組固定持有 12 週）。**11/25 另修好盤後卡片台積電 ADR 漲跌幅（`/api/macro` 昨收改取日期早於現價日的最後有效收盤，已上線）。 另有週K趨勢狀態回測 `scripts/research/wkstate.py`（同檔「週K趨勢狀態回測」）：持續略優、發動不賺、走空不預測續跌，等使用者看過再調規則。
0i. **✅ 11/26 已上線（使用者要求）**：①盤後卡片台積電 ADR 漲跌幅修正（`/api/macro` 昨收取日期早於現價日的最後有效收盤）；②台股「趨勢排名」欄位／綜合篩選 `tr20`／排序／K線標題（細節 frontend.md；回測結論在 `docs/archive/archive_research_wkbt.md`，只當描述）；③櫃買指數停在昨天收盤的修正（worker：證交所回空資料時換新憑證重試、指數沿用最近一次最多 10 分鐘；Yahoo 查不到櫃買指數所以沒有備援）＋頁首指數更新加 8 秒逾時；④ETF 專區盤中更新（`etf.py` `live()` 由 `build()` 在有 `SITE_URL` 時自動呼叫；worker `/api/mis` 改收大寫代號，結尾英文字母的 ETF 才查得到）；⑤美股／台股切換鈕放大（版本3天藍毛玻璃，點下去顯示「切換中…」）；⑥`CLAUDE.md` 加「大改動上線前用 `mp-code-review`」。
**新對話先做（使用者 11/26 同意）**：①**明天 09:30 後檢查**：ETF 專區標題是否顯示「盤中」、00631L／00981A 這類結尾英文字母的 ETF 價格有沒有動、頁首櫃買指數有沒有盤中；②**趨勢排名美股版**（`analyze.py` `trend_rank(stocks, by)` 目前只在台股呼叫；美股日K 2 年夠算，前端 `trChip` 已避開美股，要放開）；③**B 實驗重做**（發動＝趨勢排名由後半升到前 20%、走空＝掉到後 20%，兩組固定持有 12 週，事先寫好及格線；腳本 `scripts/research/wkcs.py`）；④**美股頁「台股」鈕點了沒反應**：使用者回報電腦與手機都會、游標有變小手、網址有變；我重現不出（沒有美股密碼看不到真頁），已放大＋加「切換中…」，請使用者確認是否改善，沒改善再查；⑤**交接檔濃縮**：`frontend.md` 超過 5KB（我與 Opus 各濃縮一份比對）。
0b. 交接檔 11/25 已濃縮 frontend.md（舊文在 `docs/archive/archive_frontend.md` 尾端）；下次到期 12/9。
1. **✅ 11/24 日期提醒已回報（提醒排程那個對話）**：目標價共 47 檔／185 筆，4916 事欣科只有康和 1 家（155 元，未滿 3 家不顯示統計），2454 有大摩／高盛；專業機構多空比 11/26 感恩節那週延到 11/30 才公布。**待釐清**：該對話提到「台達電通道比對、全市場比對紀錄、設定頁『回到使用者專區』置頂變大」三件事在等使用者回「都照建議」——本對話沒有這三件事的內容，問使用者是哪些再做。另待使用者決定：本週強勢要不要放寬「前幾天跌、今天漲停」；美股 10 年週月K／指數頁首／盤後 6 卡上線後使用者開美股頁確認。
2. **觀察**：新聞補漏（11/19 推上，各家篇數、AI 每日用量有沒有爆；萬泰科 6190 要出現在消息頁）；2412 短通道若使用者再說不像，調 `patterns.py _chan_cands`。
3. **之後再說**：畫線杯柄的伸縮（第二階段，直線／平行線／水平線已做）；個股空單比例（FINRA）；ETF 成分股連結、折溢價、規模；季營收以外的美股功能（52 週新高低、相對強度、財報日跳空）；重訊按鈕名稱（「今天有重訊」或「最新重訊」）看 `meta.mops.check` 決定；Opus 審查剩下的小項（`/api/mis`、`/api/quote` 公開、Cloudflare 每月建置分鐘數、index.html 台美分支集中成設定表〔不建議現在拆〕）。
- 已上線的 VIX／CNN／黑天鵝市場情緒：`scripts/sentiment.py`，Actions 抓得到 CNN、本雲端抓不到；細節見 frontend.md。
- 交接檔濃縮規則（主檔 80 行、主題檔 50 行／5KB、單行 300 字）見 CLAUDE.md；舊版細節在 `docs/archive/`。
