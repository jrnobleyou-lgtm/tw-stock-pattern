# 交接文件（主檔，每次自動載入）

整理自舊的 HANDOFF 1～4（2026-11-12～11-19；舊檔在 `docs/archive/`，要查歷史才翻）。最後整理 11/26（舊待辦原文在 `docs/archive/archive_handoff_b.md`）。工作規則看 CLAUDE.md。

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
- **新對話開在 `claude/*` 工作分支，可能含還沒上線的改動**：讀碼、推送一律以 `origin/main` 為準。
- 推 main 用乾淨工作樹：`git worktree add /tmp/mainwt origin/main`，只 checkout 要上線的檔案、commit、`git push origin HEAD:main`（不要在工作分支 `pull --rebase`，會衝突；`git push -f` 被擋）。
- Cloudflare Workers 專案 `news-findstockpattern-swing-breakout`，Production branch `deploy`，部署指令 `npx wrangler deploy --assets=./ ...`，讀 `site/wrangler.jsonc`（KV 綁定 `US`）。
- 沒自動建置時：API `POST /accounts/{acc}/builds/triggers/{trigger_uuid}/builds` 帶 `{"branch":"deploy"}`（trigger 用 `GET .../builds/workers/{script_tag}/triggers` 查）；Cloudflare 金鑰在本雲端環境 network secret。
- 部署看門狗：Worker cron 每 10 分，最後一次建置比最新 deploy 舊超過 4 分鐘就補建置（secret `CF_BUILD_TOKEN`）；KV `deploy/check`、`deploy/last`，設定頁可看。
- 推完要比對線上與 deploy 分支，**5～10 分鐘後再 curl 線上 grep 新程式碼一次**（曾被盤中循環舊版蓋掉）。使用者說「沒變」先查線上檔案。
- 只改資料檔推 main 不一定觸發 update.yml（路徑已含 `data/rev/**`、`data/eps_*.json`、`data/fin_meta.json`、margin 檔、族群檔），其他要手動觸發。
- 美股頁（存在 KV）要等 `us.yml` 跑完才會更新；`us.yml` 同時只跑一個，新觸發會取消排隊中的舊的。
- 不能用：`gh run cancel`（被擋，等結束或請使用者按）、`git push -f`（被擋）。

## 2. 排程
- 觸發主力＝Cloudflare Worker cron `*/10`（`jobsAt()`，secret `GH_TOKEN` 呼叫 workflow_dispatch）；`cron/last` 記最後觸發、新聞失敗記 `cron/newsfail`。11/26 起 `intraday.yml`、`us.yml` 的 GitHub 自己排程已移除（實測晚 7～9 小時才到），`update.yml` 的仍在（沒新資料自動略過）。
- 觸發失敗（非新聞）10 分鐘後補一次（`cron/retry`，最多 3 次）；盤中 deploy 15 分鐘沒更新，看門狗取消卡住的循環並重啟（`intraday/stale`，最多 3 次；今天已有成功結束的循環＝休市不重啟）。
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
- `python3 -m unittest discover -s scripts/tests`（目前 104 項）。盤中循環程式有更新時會先跑一次，沒過沿用上一版；發布前 `scripts/check_output.py`（股票數 ≥ 線上 95%、日期不比線上舊）不過就不發布。
- 上線前：`python3 scripts/analyze.py all` 後 `NODE_PATH=$(npm root -g) node scripts/ui_check.js`（所有篩選鈕、族群、ETF、K 線＋消息分頁、美股模式；跑約 5 分鐘，放背景；`UI_LIVE=<網址>` 讀線上個股檔），pageerror 要 0。
- 截圖用 Playwright（`NODE_PATH=$(npm root -g) node`）；動到標題列／導覽列要量間距（見 CLAUDE.md）。

## 使用者已定、不要再提
- 登入防連續猜密碼不做；美股新聞／月營收不做；Haiku 付費不買（免費 Gemini 夠用）；權值股門檻、本週強勢（大型）5% 維持；KD 條件維持；減資原定不補、11/24 改為補到 2024-11（見下節）；GitHub 上的資料來源歷史不清；data.js 不再瘦身；NAAIM 不做（改成付費）。；本週強勢不放寬「前幾天跌、今天漲停」（11/26）；「台達電通道比對、全市場比對紀錄、回到使用者專區」三件事早已弄好（11/26）
- 「長榮」＝長榮航 2618。

## 長歷史（台股日K 5 年半、週月K 10 年；美股日K 2 年、週月K 10 年）
- 台股日K 2021-06 起（`build_prices` 預設 `HIST_FROM=2021-06-01`）；`site/h` 約 19MB、重算約 3.5 分；3 年版與 5 年版全市場狀態／標籤／型態相同。
- 2016-01～2021-05 官方日資料＋2016～2020 除權息在 main（`data/hist_old`、`adjust_old.csv`）。**FinMind 對本雲端一律 402，不要再打**。
- 週K／月K 10 年：`scripts/build_wm.py`→`site/m/<代號>.json`（約 39MB／40 秒，update.yml 與盤中循環第一輪產生，`.gitignore` 排除）；前端 `joinOld()`／`loadOld()`。
- 減資補正（11/24 使用者同意）：`data/adjust_cap.csv`（450 筆，2016～2024-11，k＝恢復買賣參考價÷停止買賣前收盤價）＋原始檔 `data/capred/`。
  由 `capred_backfill.yml`／`scripts/capred_old.py` 產生，`build_prices`／`build_wm` 會讀；2024-11-11 以後由 `adjust.csv`（Yahoo）負責。
- 美股週K／月K 10 年、指數＋期貨 K 線：`scripts/us_wm.py`（idx／wm）、`us_sync.py push-wm`、worker `/admin/m/<代號>.json`、前端 `US_IDX`／`openIndex`。
  每週六 `us.yml` 自動重抓，手動填 `trial=wm` 只跑週月K。美股日K 5 年不急（`us_fetch.py` `KEEP_DAYS=800` 改 1900 並首抓 5y）。
- 美股頁首：三大指數＋費半各一欄、下方期貨／SOXX，每 30 秒 `/api/quote`；SOXX 盤前盤後 `/api/quote?s=SOXX&ext=1` 回 `ext{k,c,pct}`（worker `splitExt`），漲跌幅右邊小框、框色跟漲跌（使用者選 C）。
- 美股盤中：`us_intraday.yml`＋`scripts/us_intraday.py`，每 5 分抓 Yahoo 改 KV 的 data.js，成交量沿用昨日；使用者確認有動，之後只觀察。
- 週K回測結論（`docs/archive/archive_research_wkbt.md`）：盤整幅度 ≤25% 後突破較穩但近兩年優勢縮水、停損無助；趨勢排名十分位最強－最弱 +6%（多頭有效、空頭反向）。
  週K趨勢狀態回測 `scripts/research/wkstate.py`：持續略優、發動不賺、走空不預測續跌，等使用者看過再調規則。

## 待辦
- 已上線並驗收的近況（11/21～11/26：畫線比對、5 年版、自選💖、大量K棒、趨勢排名、ETF 盤中、櫃買指數修正等）細節在各主題檔，流水帳在 `archive_handoff_b.md`。
### 新對話先做（使用者 11/26 同意）
0. **先做**：①看 11/26 推 main 的兩次 `update`（架構檢查）有沒有跑成功、網站資料沒被擋；②美／台股切換鈕 11/26 已修（`z-index`，原本被導覽列蓋住），請使用者確認美股頁的「台股」鈕也點得到。
1. **11/27 09:30 後檢查**：ETF 專區標題顯示「盤中」、00631L／00981A 這類結尾英文字母的 ETF 價格有動、頁首櫃買指數有盤中。
1a. **11/27 收盤後**：①確認今天盤中循環有帶身分憑證且正常（看 Actions 紀錄「intraday」沒有 401），再把 `site/worker.js` 的 `MIS_AUTH` 改 `true`（/api/mis 只給本專案 main 的工作流程用）；②確認 `/api/quote?s=00981A.TW` 的 `delay` 是 0；③查 `update.yml`（Worker 觸發、沒新資料）是否真的略過重建。（待使用者：把 Worker 的 `GH_TOKEN` 換成只限本專案、Actions 寫入＋Contents 讀取的細部金鑰，我給步驟。）
2. **趨勢排名美股版：11/26 已推 main（8a02d48），待使用者手動跑 `us.yml` 後開美股頁確認有色塊、排序「趨勢排名」、篩選「趨勢排名前20%」；我沒有美股資料無法自己驗證。**
3. **B 實驗重做：11/26 已跑完，發動、走空都不及格**（`scripts/research/wkcs_b2.py`，結果在 `docs/archive/archive_research_wkbt.md`），不用再做。
### 等使用者回覆或確認（只講一次）
- 美股頁要等 `us.yml` 跑完才帶新版（我沒有美股密碼）：請使用者確認 💖、搜尋框、新頁首、10 年週月K、指數頁首、盤後 6 卡。
- 家裡電腦 A＋最大時搜尋框是否還蓋到標題；設定頁（比對紀錄、靛藍回上一頁鈕）使用者還沒開過；美股「只重算畫線股」等使用者畫美股線才能驗證。
### 觀察
- 事欣科 4916：目標價只有康和 1 家（155，未滿 3 家不顯示統計），是手動寫進 KV；每檔至少保留最新一筆（11/26 使用者改），超過 60 天會標註。目標價「一週後回報」已在 11/24 做完（47 檔／185 筆）。專業機構多空比 11/26 感恩節那週延到 11/30 公布。
- 新聞補漏（11/19 推上，各家篇數、AI 每日用量有沒有爆；萬泰科 6190 要出現在消息頁）；2412 短通道若使用者再說不像，調 `patterns.py _chan_cands`。
### 之後再說
- 畫線杯柄的伸縮（第二階段）；個股空單比例（FINRA）；ETF 成分股連結、折溢價、規模。
- 季營收以外的美股功能（52 週新高低、相對強度、財報日跳空）；重訊按鈕名稱（「今天有重訊」或「最新重訊」）看 `meta.mops.check` 決定。
- index.html 台美分支集中成設定表（不建議現在拆）。Opus 架構檢查 11/26：11 項做完 10 項＋小項（防嵌入標頭 `site/_headers`、data.js 改 304 確認、美股缺資料代號不印）；建置分鐘不用處理（每月約 1000）；`/admin/*` 重複驗證不改。
