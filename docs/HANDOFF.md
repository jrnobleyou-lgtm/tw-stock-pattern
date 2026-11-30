# 交接文件（主檔，每次自動載入）
最後整理 11/30（濃縮前原文 `docs/archive/archive_handoff_1130.md`，更早 `archive_handoff_1129.md`、`archive_handoff_b.md`、`HANDOFF-2～4.md`）。工作規則看 CLAUDE.md。

## 碰到哪個主題，先去讀對應那一份（不要整包都讀）
| 要處理 | 先讀 |
|---|---|
| Worker API、KV 額度、資料來源、法人／集保、畫線備份 | `docs/topics/data.md` |
| 排程（觸發、時間表） | 本檔第 2 節 |
| 型態、盤整、DMI、強勢、標籤、趨勢通道 | `docs/topics/patterns.md` |
| 網頁畫面、K 線視窗、籌碼分頁、按鈕、外觀開關 | `docs/topics/frontend.md` |
| 新聞、AI、目標價、月營收／EPS／FinMind、新聞小模型 | `docs/topics/news-finance.md` |
| 族群試算表、每週同步、美股、ETF | `docs/topics/groups-us-etf.md` |
| 網站 AI 小助手（嫦伊／嫣紫） | `docs/topics/bot.md` |

## 1. 部署與分支
- 網址 `https://news-findstockpattern-swing-breakout.news-stockpatten.workers.dev/`；GitHub `jrnobleyou-lgtm/tw-stock-pattern`（公開）。`main`＝程式＋台股資料，`deploy`＝自動產生（只有 `site/`）。
- **新對話開在 `claude/*` 工作分支，可能含還沒上線的改動**：讀碼、推送一律以 `origin/main` 為準。
- 推 main 用乾淨工作樹：`git worktree add /tmp/mainwt origin/main`（**先確認成功再往下**，11/29 失敗過、commit 錯落工作分支），只 checkout 要上線的檔案、commit、`git push origin HEAD:main`；不要在工作分支 `pull --rebase`。被自動模式擋下就請使用者回「可以推 main」。
- Cloudflare Workers 專案 `news-findstockpattern-swing-breakout`，Production branch `deploy`，部署 `npx wrangler deploy --assets=./ ...`，讀 `site/wrangler.jsonc`（KV `US`、Durable Object `QUOTA`）。
- 沒自動建置時：API `POST /accounts/{acc}/builds/triggers/{trigger_uuid}/builds` 帶 `{"branch":"deploy"}`（trigger 用 `GET .../builds/workers/{script_tag}/triggers` 查）；Cloudflare 金鑰在本雲端環境 network secret。
- 部署看門狗：Worker cron 每 10 分，最後建置比最新 deploy 舊超過 4 分鐘就補建置（secret `CF_BUILD_TOKEN`；KV `deploy/check`、`deploy/last`）。
- 推完比對線上與 deploy 分支，**5～10 分鐘後再 curl 線上 grep 新程式碼一次**（曾被盤中循環舊版蓋掉）。使用者說「沒變」先查線上檔案。
- 只改資料檔推 main 不一定觸發 update.yml（路徑已含 `data/rev/**`、`data/eps_*.json`、`data/fin_meta.json`、margin、族群檔），其他要手動觸發。
- 美股頁（存 KV）要等 `us.yml` 跑完才更新；`us.yml` 同時只跑一個，新觸發會取消排隊中的舊的。
- 不能用：`gh run cancel`（被擋）、`git push -f`（被擋）。

## 2. 排程
- 觸發主力＝Worker cron `*/10`（`jobsAt()`，secret `GH_TOKEN` 呼叫 workflow_dispatch）；`cron/last` 記最後觸發、新聞失敗記 `cron/newsfail`。`intraday.yml`、`us.yml` 的 GitHub 排程已移除（會晚 7～9 小時），`update.yml` 的仍在。
- 觸發失敗（非新聞）10 分鐘後補（`cron/retry`，最多 3 次）；盤中 deploy 15 分鐘沒更新，看門狗重啟循環（`intraday/stale`，最多 3 次；今天已有成功結束的循環＝休市不重啟）。
| workflow／任務 | 台灣時間 | 內容 |
|---|---|---|
| `update.yml` | 上櫃 15:10–17:40、上市隔天 06:00–07:30 每 30 分；push main 也跑 | `daily_update.py`→`build_prices.py`→法人 `inst.py`→`analyze.py all`→ETF→市場情緒→固定檢查（失敗不發布）→推 deploy |
| `intraday.yml` | 交易日 08:50 起單一長循環到 13:50 | `intraday_loop.sh`：每輪 `/api/mis`→重算→推 deploy；每輪先 checkout origin/main 的 index.html／worker.js／scripts；連 10 輪無今日資料且過 09:20＝休市結束 |
| `us.yml` | 週二～六 08:10 | `us_sync.py pull`→`us_fetch.py`→`us_fin.py`→市場情緒→`analyze.py us`→`make_us_page.py`→`us_sync.py push`→`us_gapcheck.py` |
| `us_intraday.yml` | Worker 平日台灣 21:30／22:30／03:10 各叫一次；同時只跑一個 | 美股盤中每 5 分更新漲跌與強弱族群 |
| `news.yml` | Worker：平日 06:00–23:30 每 30 分、夜間加 01:00／03:30、週末每小時；GitHub 每小時備援 | 新聞＋重訊＋目標價＋小模型影子對帳（news-finance.md） |
| `tdcc.yml` | Worker：週六 12:00 起每小時到週日 12:00 | 集保最新一週，抓到就 commit 並叫 update.yml |
| 摘要 | 平日 19:00 | AI 摘要（同時 2 檔、最多 220 次；Gemini 額度用完會做不完） |
| `weekly-adjust.yml` | 週日 05:00 | Yahoo 核對除權息（只替換近 2 年） |
| 每週六族群同步 `trig_01C1hrzzY2io3gRmGr7zX3ce` | 週六 15:15 | 照 `weekly-sync` 技能同步族群＋關注清單（使用者建，只有他能改） |
| 新聞日報 `trig_01Uhcg4uxGQoczg7zAGxg21B` | 每天 07:47 | Haiku，我能改；含 alert 第一行、影子對帳、第 5c 步小助手統計 `/api/bot-daily` |
- **交易日 08:50–13:50 不推 main**（盤中循環會用 main 的檔案）；週末、休市日可推。

## 固定檢查（上線前）
- `python3 -m unittest discover -s scripts/tests`（含小助手檢查）。盤中循環程式有更新時先跑一次，沒過沿用上一版；發布前 `scripts/check_output.py`（股票數 ≥ 線上 95%、日期不比線上舊）不過就不發布。
- 上線前：`python3 scripts/analyze.py all` 後 `NODE_PATH=$(npm root -g) node scripts/ui_check.js`（所有篩選鈕、族群、ETF、K 線＋消息／籌碼分頁、美股模式；約 5 分鐘，放背景；`UI_LIVE=<網址>` 讀線上個股檔），pageerror 要 0（11/30 為 440 畫面 0 錯誤）。
- 截圖用 Playwright（`NODE_PATH=$(npm root -g) node`）；動到標題列／導覽列要量間距（見 CLAUDE.md）。給使用者看的圖用 `SendUserFile`（display render）。

## 使用者已定、不要再提
- 登入防連續猜密碼不做；美股新聞／月營收不做；Haiku 付費不買（免費 Gemini 夠用）；權值股門檻、本週強勢（大型）5% 維持；KD 條件維持；GitHub 資料來源歷史不清；data.js 不再瘦身；NAAIM 不做。
- 「長榮」＝長榮航 2618。Worker `GH_TOKEN` 不換細部金鑰。Cloudflare 絕不付費（KV 每天寫 1000 次）。`SIGNAL_LIFE` 維持 20。毛玻璃按鈕色已選琥珀金。
- GPT 畫圖的 zip 檔名與角色常對不上，一律看畫面內容對。

## 長歷史資料（細節 `docs/archive/archive_handoff_1129.md`）
- 台股日K 2021-06 起、週月K 10 年（`scripts/build_wm.py`→`site/m/`）；2016～2021-05 官方資料 `data/hist_old`；減資補正 `data/adjust_cap.csv`。**FinMind 對本雲端一律 402，不要再打**。
- 美股週月K＋指數期貨：`scripts/us_wm.py`、`us_sync.py push-wm`，每週六 `us.yml` 重抓。回測結論 `docs/archive/archive_research_wkbt.md`。

## 待辦（11/30 更新）
### 最近上線（細節在各主題檔）
- 11/30 晚 `9f68ddb`：**小助手道歉動畫**（`bot-t-sorry1～3.webp`，按鈕跑不出結果／連線失敗／法人沒出來／點太快／額度用完時桃奈顯示，`__botSorry(msg)`，美股不做）、首頁強弱族群標題 13:30 後寫「收盤」。
- 11/30 晚 `aeebc67`：**消息分頁新聞標題**改亮粉紫 `#E4B5FF`（字重 600、放大 1px、後面接外部連結圖示、hover `#F5DBFF`＋底線＋微光；使用者選 B 方案）、移除「點標題」提示行、AI 摘要框縮小；**小助手盤後大綱**：盤中（台股最新快照 <13:30）回前一交易日那份（DO 鍵 `close:last`，worker cron 收盤後每 30 分存）、法人／台指期外資還沒出來寫「請再稍等一下喔😓」＋網站更新節奏；盤中判斷改用 `botIntra(d)`（舊的 `d.live` 在 13:33 收盤快照後還是真，會誤寫盤中）。族群表平均漲幅欄（`gAvgCell`，樣本少標籤換行、平均靠左）也已上線。
- 11/30 `c4dff77`：**網站使用統計**（設定頁「網站使用統計」，台股、訪客／我自己、今天／7／30 天、型態篩選與綜合篩選各小按鈕次數、五種型態、熱門個股前10，可收合；美股不記；資料在 Durable Object `t:*` 鍵，端點 `/api/track`）＋**族群表加「平均漲幅」欄**（檔數左邊）。使用者已同意；從推上線那刻才開始累積。細節 frontend.md／bot.md。
- 11/30 凌晨 `0c8e446`：籌碼分頁集保不滿 4 週也顯示本週數字（持股比例、股東人數），已部署、固定檢查 440 畫面 0 錯誤。
- 11/30 凌晨 `34b034a`：設定頁「小模型對帳」表格、小助手統計訪客／我自己分列，已部署；使用者已看過並在電腦與手機按過「標記為我自己」，11/30 起「我自己」分功能統計。
- 11/29：籌碼分頁、法人／集保資料、平底杯、突破後盤整框橘色、「已成形待突破」、W／M 起點、小助手重訊分頁、強勢族群新規則、AI 摘要、新聞月統計、盤後大綱均線、突破後守上緣。
### 要檢查
0b. **幾天後**：日報／`/api/bot-daily` 的 `inst_seen`＝當天法人資料第一次出現在網站的台灣時間（cron 每 10 分看一次）；累積 3～5 天後把盤後大綱的法人說明改成實測時間（目前只寫網站每 30 分更新、最晚約 17:40）。使用者 11/30 實測 15:40 就有，比我猜的 16:00 早。
0c. **11/30 晚試算表同步**：台股 4533 協易機加低軌衛星（`3278ab2`，要確認線上 data.js 已更新）、關注清單 178 檔無變動、已寫兩表異動紀錄；**美股 SPCX 待使用者決定**：試算表寫「低軌衛星」（異動紀錄 11/29 他叫拿掉航太國防），網站現為「低軌衛星+航太國防」，我先沒動（上次交接寫他決定維持航太副族群，互相矛盾）；使用者回覆後用 `apply_groups.py us … --upload` 再觸發 `us.yml`。
0. **12/1 起**：請使用者登入設定頁看「網站使用統計」有沒有數字（自己的裝置要已標記為我自己）；若「我自己」都是 0 表示標記沒生效；族群表平均漲幅他看過沒問題才算完成（他說的「族群頁」我先做在首頁族群表，若他指點進族群後的頁面要再問）。
1. **週一 11/30**：①摘要 19:00 補齊沒（11/29 只做 148／187）；②小助手「重訊」週一有新資料後「看更多」是否正常；③族群：事欣科 4916 維持低軌衛星＋航太國防副族群（使用者已定）、全訊 5222 等使用者決定；美股 SPCX 維持航太副族群。
2. **週六 12/6 集保**：台灣 12:00 起 `tdcc.yml` 有沒有抓到新一週（`data/tdcc/` 多一個 2026-12-04 檔），籌碼分頁有沒有增減箭頭；滿 4 週（約 12/20）走勢才畫。法人：確認 `data/inst/` 每天自動多一個檔。
3. **12/1 凌晨後**：設定頁出現「2026-11 月統計」按鈕（`news_month.py`，資料 11/17 起）；07:47 日報有小助手統計。
4. **新聞小模型**：影子模式中；約 12/5 看設定頁一致率 ≥73%、下修召回 ≥60%，再決定用 Gemini 標籤重訓 base（`scripts/research/news_ft/train_ft.py`，Colab 一般 GPU 約 4 分）。型態辨識等畫線累積 10 條（現 2 條，備份 `drawarc/*`）。沒有 A100 待辦。
### 等使用者確認（只講一次）
- 美股頁登入後看 💖、搜尋框、新頁首、10 年週月K、指數頁首、盤後 6 卡、嫣紫；手機寬度排版請他手機截圖；限流用沒登入的無痕視窗連點 25 次。
- 家裡電腦 A＋最大時搜尋框是否蓋到標題；設定頁比對紀錄、靛藍回上一頁鈕還沒開過；美股「只重算畫線股」等他畫美股線才能驗證。
- 觀察：事欣科 4916 目標價（只有康和 1 家，手動寫 KV）；新聞補漏成功率是否高於 69%、萬泰科 6190 要出現在消息頁；2412 短通道若再說不像，調 `patterns.py _chan_cands`。
### 之後再說
- 新方向（使用者 11/28 要找新東西）：新聞對到個股（現約 37%）、新聞去重聚合、籌碼＋型態預測、族群輪動預測、月營收創高／法說重訊提醒。
- 個股空單比例（FINRA）；ETF 成分股連結／折溢價／規模；美股 52 週新高低、相對強度、財報日跳空；重訊按鈕名稱看 `meta.mops.check`；index.html 台美分支集中成設定表（不建議現在拆）。
