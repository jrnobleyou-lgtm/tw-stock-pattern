# 封存：HANDOFF.md 11/30 濃縮前原文

# 交接文件（主檔，每次自動載入）
最後整理 11/29（舊版原文 `docs/archive/archive_handoff_1129.md`，更早的在 `archive_handoff_b.md`、`HANDOFF-2～4.md`）。工作規則看 CLAUDE.md。

## 碰到哪個主題，先去讀對應那一份（不要整包都讀）
| 要處理 | 先讀 |
|---|---|
| Worker API、KV 額度、資料來源、畫線備份 | `docs/topics/data.md` |
| 排程（觸發、時間表） | 本檔第 2 節 |
| 型態、盤整、DMI、強勢、標籤、趨勢通道 | `docs/topics/patterns.md` |
| 網頁畫面、K 線視窗、按鈕、外觀開關 | `docs/topics/frontend.md` |
| 新聞、AI、目標價、月營收／EPS／FinMind、新聞小模型 | `docs/topics/news-finance.md` |
| 族群試算表、每週同步、美股、ETF | `docs/topics/groups-us-etf.md` |
| 網站 AI 小助手（嫦伊／嫣紫，11/29 上線） | `docs/topics/bot.md` |

## 1. 部署與分支
- 網址 `https://news-findstockpattern-swing-breakout.news-stockpatten.workers.dev/`；GitHub `jrnobleyou-lgtm/tw-stock-pattern`（公開）。`main`＝程式＋台股資料，`deploy`＝自動產生（只有 `site/`）。
- **新對話開在 `claude/*` 工作分支，可能含還沒上線的改動**：讀碼、推送一律以 `origin/main` 為準。
- 推 main 用乾淨工作樹：`git worktree add /tmp/mainwt origin/main`，只 checkout 要上線的檔案、commit、`git push origin HEAD:main`（不要在工作分支 `pull --rebase`，會衝突；`git push -f` 被擋）。
- Cloudflare Workers 專案 `news-findstockpattern-swing-breakout`，Production branch `deploy`，部署指令 `npx wrangler deploy --assets=./ ...`，讀 `site/wrangler.jsonc`（KV 綁定 `US`、Durable Object `QUOTA`）。
- 沒自動建置時：API `POST /accounts/{acc}/builds/triggers/{trigger_uuid}/builds` 帶 `{"branch":"deploy"}`（trigger 用 `GET .../builds/workers/{script_tag}/triggers` 查）；Cloudflare 金鑰在本雲端環境 network secret。
- 部署看門狗：Worker cron 每 10 分，最後一次建置比最新 deploy 舊超過 4 分鐘就補建置（secret `CF_BUILD_TOKEN`）；KV `deploy/check`、`deploy/last`，設定頁可看。
- 推完要比對線上與 deploy 分支，**5～10 分鐘後再 curl 線上 grep 新程式碼一次**（曾被盤中循環舊版蓋掉）。使用者說「沒變」先查線上檔案。
- 只改資料檔推 main 不一定觸發 update.yml（路徑已含 `data/rev/**`、`data/eps_*.json`、`data/fin_meta.json`、margin 檔、族群檔），其他要手動觸發。
- 美股頁（存在 KV）要等 `us.yml` 跑完才會更新；`us.yml` 同時只跑一個，新觸發會取消排隊中的舊的。
- 不能用：`gh run cancel`（被擋，等結束或請使用者按）、`git push -f`（被擋）。

## 2. 排程
- 觸發主力＝Cloudflare Worker cron `*/10`（`jobsAt()`，secret `GH_TOKEN` 呼叫 workflow_dispatch）；`cron/last` 記最後觸發、新聞失敗記 `cron/newsfail`。
- 11/26 起 `intraday.yml`、`us.yml` 的 GitHub 自己排程已移除（實測晚 7～9 小時才到），`update.yml` 的仍在（沒新資料自動略過）。
- 觸發失敗（非新聞）10 分鐘後補一次（`cron/retry`，最多 3 次）；盤中 deploy 15 分鐘沒更新，看門狗取消卡住的循環並重啟（`intraday/stale`，最多 3 次；今天已有成功結束的循環＝休市不重啟）。
| workflow／任務 | 台灣時間 | 內容 |
|---|---|---|
| `update.yml` | 上櫃 15:10–17:40、上市隔天 06:00–07:30 每 30 分；push main 也跑 | `daily_update.py`→`build_prices.py`→`analyze.py all`→ETF→市場情緒→固定檢查（失敗不發布）→推 deploy |
| `intraday.yml` | 交易日 08:50 起單一長工作循環到 13:50 | `intraday_loop.sh`：每輪 `/api/mis` 取現價→重算→推 deploy；每輪先 checkout origin/main 的 index.html／worker.js／scripts 等；連 10 輪無今日資料且過 09:20＝休市結束 |
| `us.yml` | 週二～六 08:10 | `us_sync.py pull`→`us_fetch.py`→`us_fin.py`→市場情緒→`analyze.py us`→`make_us_page.py`→`us_sync.py push`→`us_gapcheck.py`（只列清單） |
| `us_intraday.yml` | Worker 每平日台灣 21:30／22:30／03:10 叫一次（GitHub 自己的排程會漏跑）；同時只跑一個 | 美股盤中每 5 分更新個股漲跌與強弱族群，不在盤中自己結束 |
| `news.yml` | Worker：平日 06:00–23:30 每 30 分、夜間加 01:00／03:30、週末每小時；GitHub 每小時備援 | 新聞＋重訊＋目標價＋小模型影子對帳，細節見 news-finance.md |
| `weekly-adjust.yml` | 週日 05:00 | Yahoo 核對除權息（只替換近 2 年） |
| 每週六族群同步 `trig_01C1hrzzY2io3gRmGr7zX3ce` | 週六 15:15 | 照 `weekly-sync` 技能同步族群＋關注清單（使用者建，只有他能改） |
| 新聞日報 `trig_01Uhcg4uxGQoczg7zAGxg21B` | 每天 07:47 | Haiku，我能改；含 alert 第一行、影子對帳、第 5c 步小助手統計 `/api/bot-daily` |
- **交易日 08:50–13:50 不推 main**（盤中循環會用 main 的檔案）；週末、休市日可推。

## 固定檢查（上線前）
- `python3 -m unittest discover -s scripts/tests`（11/28 為 109 項，之後有加小助手檢查）。盤中循環程式有更新時會先跑一次，沒過沿用上一版；發布前 `scripts/check_output.py`（股票數 ≥ 線上 95%、日期不比線上舊）不過就不發布。
- 上線前：`python3 scripts/analyze.py all` 後 `NODE_PATH=$(npm root -g) node scripts/ui_check.js`（所有篩選鈕、族群、ETF、K 線＋消息分頁、美股模式；約 5 分鐘，放背景；`UI_LIVE=<網址>` 讀線上個股檔），pageerror 要 0。
- 截圖用 Playwright（`NODE_PATH=$(npm root -g) node`）；動到標題列／導覽列要量間距（見 CLAUDE.md）。

## 使用者已定、不要再提
- 登入防連續猜密碼不做；美股新聞／月營收不做；Haiku 付費不買（免費 Gemini 夠用）；權值股門檻、本週強勢（大型）5% 維持；KD 條件維持；GitHub 上的資料來源歷史不清；data.js 不再瘦身；NAAIM 不做（改成付費）。
- 「長榮」＝長榮航 2618。Worker `GH_TOKEN` 不換成細部金鑰（11/27）。Cloudflare 絕不付費（KV 每天寫 1000 次，見 data.md）。

## 長歷史資料（細節 `docs/archive/archive_handoff_1129.md`）
- 台股日K 2021-06 起、週月K 10 年（`scripts/build_wm.py`→`site/m/`）；2016～2021-05 官方資料在 `data/hist_old`；減資補正 `data/adjust_cap.csv`。**FinMind 對本雲端一律 402，不要再打**。
- 美股週月K＋指數期貨：`scripts/us_wm.py`、`us_sync.py push-wm`，每週六 `us.yml` 重抓。回測結論 `docs/archive/archive_research_wkbt.md`。

## 待辦（11/29 晚更新；舊待辦原文在 `docs/archive/archive_handoff_1129.md`）
### 新對話先做
00. **（11/30 凌晨最新，使用者要換對話）最後一次推 main＝34b034a**（設定頁「小模型對帳」表格、小助手統計訪客／我自己分列、標記裝置按鈕；worker.js 部署約 10 分鐘）。接手先做：①確認線上已部署（`curl` deploy 分支 `worker.js` 有 `shadowCardHtml`）；②請使用者登入設定頁看兩個新表格，並在**電腦與手機各按一次「標記為我自己」**（他 11/30 凌晨說要趕快標）；③11/30 起「我自己」才分功能統計。
00b. 使用者規則新增：給他看的圖一律 `SendUserFile`（display render）直接顯示，不要只寫路徑（已寫進 CLAUDE.md）；GPT 畫圖的 zip 檔名與角色常對不上，一律看畫面內容對；毛玻璃按鈕已選琥珀金。
00c. ⚠️ 交接檔該濃縮了（使用者 11/29 說「濃縮先等等」，所以還沒做）：`frontend.md`、`bot.md`、`data.md`、`patterns.md` 都超過 5KB，主檔 80 行上下，等使用者說「濃縮」再做（Opus 與我各一份比對，舊內容搬 `docs/archive/`）。
0. **（11/29 深夜）週六 12/6 看集保**：台灣 12:00 起 `tdcc.yml` 有沒有抓到新一週（`data/tdcc/` 多一個 2026-12-04 檔）、籌碼分頁「集保大戶持股比例」金字塔有沒有增減箭頭；滿 4 週（約 12/20）走勢才會畫。法人：確認 update.yml 之後每天自動多一個 `data/inst/` 檔。
1. **（11/29 晚新增）週一 11/30 看三件事**：①摘要 19:00 補齊沒（昨天 148／187）；②小助手「重訊」按鈕週一有新資料後，看「看更多」是否正常；③族群：事欣科 4916 維持低軌衛星＋航太國防副族群（使用者 11/29 決定）、全訊 5222 等使用者決定；美股 SPCX 維持航太副族群（營收有）。
   台股試算表「異動紀錄」第 54 列（我誤寫的）使用者已刪；昇達科 3491 已由使用者改成只有低軌衛星。
2. **12/1 凌晨後**檢查設定頁出現「2026-11 月統計」按鈕（`news_month.py` 存檔；資料只有 11/17 起，視窗標題會寫天數）；07:47 日報看有沒有小助手統計。
3. **摘要**：每天平日台灣 19:00 自動跑（同時 2 檔、最多 220 次）；11/29 因 Gemini 額度用完只做 148／187 檔，明天看補齊沒；備援型號額度用完已不再停主力。
4. 使用者確認：美股頁登入後看 💖、搜尋框、新頁首、10 年週月K、指數頁首、盤後 6 卡、嫣紫小助手（無使用說明鈕）；手機寬度排版（美股頁、個股視窗）請他手機截圖；限流驗證請用沒登入的無痕視窗連點 25 次（他登入的是管理者不限流）。
5. **新聞小模型**：影子模式已上線；約 12/5 看設定頁一致率≥73%、下修召回≥60%，再決定用累積 Gemini 標籤重訓 base（`scripts/research/news_ft/train_ft.py`，Colab 一般 GPU 約 4 分鐘）。型態辨識等畫線累積 **10 條**即可（使用者 11/29：不用 100 條；台股畫線現 2 條，備份 `drawarc/*`、設定頁「匯出畫線備份」）。沒有要用 A100 的待辦。
6. 可選新方向（使用者 11/28 要找新東西）：新聞對到個股（現約 37%）、新聞去重聚合、籌碼＋型態預測、族群輪動預測；Grok 團隊痛點（月營收創高、新聞去重、法說／重訊提醒）網站有資料可做。
### 11/29 晚已推 main 上線（最新 ec744c1，細節在各主題檔）
- **平底杯**（顯示「杯柄」，只剩 2610、2597；柄深 ≤12%）、**突破後盤整框橘色**、**「成形中」改稱「已成形待突破」**、**W／M 起點改第一個底前 10 根內最高點**、**小助手重訊每頁 20 檔＋「看更多」**、**強勢族群新規則**（6 成上漲＋中位數>0＋平均 ≥+2%，欄位顯示平均、小字寫中位數；弱勢不動；美股 `us.yml` 11/29 晚已重跑）。突破有效期 `SIGNAL_LIFE` 維持 20。
- 流程提醒：推 main 偶爾被自動模式擋下，要使用者回「可以推 main」；用 worktree 時先確認 `git worktree add` 成功再往下（11/29 失敗過一次，commit 錯落工作分支，已用 revert 撤回）。
### 11/29 早些時候已推 main 上線（commit 9e0c77f）
- AI 摘要（K 線視窗第三分頁；營收⭐創歷史新高、月增年增箭頭、紅綠片語；青藍毛玻璃）；新聞月統計（設定頁視窗）、每日表近 30 天、「今天判斷 N 篇」；盤後大綱均線方向＋黃金／死亡交叉＋接近交叉；盤整規則（突破後守上緣）；W 包含 V；島型示意圖版本 A；電腦版小助手不半透明；美股小助手拿掉使用說明。
- 美股頁已再跑一次 `us.yml` 帶新版（11/29 晚）；專業機構多空比 CFTC 感恩節延後，11/30 公布後自動更新。
### 等使用者回覆或確認（只講一次）
- 家裡電腦 A＋最大時搜尋框是否蓋到標題；設定頁（比對紀錄、靛藍回上一頁鈕）使用者還沒開過；美股「只重算畫線股」等使用者畫美股線才能驗證。
- 觀察：事欣科 4916 目標價（只有康和 1 家，手動寫 KV）；新聞補漏成功率有沒有比 69% 高、萬泰科 6190 要出現在消息頁；2412 短通道若使用者再說不像，調 `patterns.py _chan_cands`。
- 之後再說：個股空單比例（FINRA）；ETF 成分股連結／折溢價／規模；美股 52 週新高低、相對強度、財報日跳空；重訊按鈕名稱看 `meta.mops.check`；index.html 台美分支集中成設定表（不建議現在拆）。
