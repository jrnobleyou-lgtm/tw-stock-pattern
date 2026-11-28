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
| 網站小 AI 機器人（11/28 新決定，待做） | `docs/topics/bot.md` |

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
- 觸發主力＝Cloudflare Worker cron `*/10`（`jobsAt()`，secret `GH_TOKEN` 呼叫 workflow_dispatch）；`cron/last` 記最後觸發、新聞失敗記 `cron/newsfail`。
- 11/26 起 `intraday.yml`、`us.yml` 的 GitHub 自己排程已移除（實測晚 7～9 小時才到），`update.yml` 的仍在（沒新資料自動略過）。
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
- `python3 -m unittest discover -s scripts/tests`（目前 109 項）。盤中循環程式有更新時會先跑一次，沒過沿用上一版；發布前 `scripts/check_output.py`（股票數 ≥ 線上 95%、日期不比線上舊）不過就不發布。
- 上線前：`python3 scripts/analyze.py all` 後 `NODE_PATH=$(npm root -g) node scripts/ui_check.js`（所有篩選鈕、族群、ETF、K 線＋消息分頁、美股模式；跑約 5 分鐘，放背景；`UI_LIVE=<網址>` 讀線上個股檔），pageerror 要 0。
- 截圖用 Playwright（`NODE_PATH=$(npm root -g) node`）；動到標題列／導覽列要量間距（見 CLAUDE.md）。

## 使用者已定、不要再提
- 登入防連續猜密碼不做；美股新聞／月營收不做；Haiku 付費不買（免費 Gemini 夠用）；權值股門檻、本週強勢（大型）5% 維持；KD 條件維持；GitHub 上的資料來源歷史不清；data.js 不再瘦身；NAAIM 不做（改成付費）。
- 減資原定不補、11/24 改為補到 2024-11（見下節）；本週強勢不放寬「前幾天跌、今天漲停」（11/26）；「台達電通道比對、全市場比對紀錄、回到使用者專區」三件事早已弄好（11/26）。
- 「長榮」＝長榮航 2618。Worker `GH_TOKEN` 不換成細部金鑰（使用者 11/27：不用換）。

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

## 待辦（已上線並驗收的近況細節在各主題檔，流水帳在 `archive_handoff_b.md`；11/26 K線視窗標題列重排已上線）
### 新對話先做（11/28 更新）
0. **🔴 新對話第一件事（11/28 深夜交接）**：使用者 GitHub 帳號 11/28 晚被 GitHub 標記（申訴中），Claude 推送／讀取都回 403，**以下工作都還沒推 main**。工作分支 `claude/monthly-revenue-record-list-1tyxpt`（GitHub 上有前面的存檔，含台股公開版主程式；**最後 3 個存檔只有使用者手上的 3 個修補檔 0001／0002／0003**：測試檔修正、紫色收合鈕＋交接、交接補充，要先 `git am` 套用）。內容＝命名嫦伊／嫣紫＋頭上標籤、盤後大綱改版（走勢、年線、週五對比）、可點使用說明、台股公開版（Durable Object，細節與推完 4 件事在 `docs/topics/bot.md` 最下面）、置頂欄收合鈕（紫色毛玻璃）。ui_check 11/28 已過（440 畫面 0 錯誤）、unittest 112 項過。**推 main 步驟**：`git am` 修補檔→看 HANDOFF 第 1 節用乾淨工作樹把 `site/worker.js`、`site/index.html`、`site/wrangler.jsonc`、`scripts/bot_preview.mjs`、`scripts/tests/*`、`docs/*`、`CLAUDE.md` 推 main→盯 Cloudflare 建置（第一次含 Durable Object 遷移，失敗就 revert 設定檔並回報）→5～10 分鐘後查線上→bot.md 最下面「推 main 後要做」4 件事（含改 07:47 日報排程）。美股頁 11/28 us.yml 因 KV 寫入額度用完上傳 500（使用者絕不付費），**原排的 11/29 08:20 重跑（trig_01X9ndFEtWwRGmbi9khx1PtS，綁在舊對話，GitHub 連線壞掉時無法執行；我想刪但被權限擋下，新對話可 delete_trigger 或忽略）**；週二 08:10 Worker 會自動跑 us.yml，推 main 後等它或使用者要求再手動觸發一次（先查 KV 當天寫入 <800）。🔴 規則：改動集中、使用者確認才一次推 main。
1. 使用者還沒回答：摘要要不要做成個股視窗「AI 摘要」分頁（11/28 試做 12 檔結果好：偏空股真的判偏空，缺點是沒新聞時寫「資料不足」；選項 a 不做／b 做、我先出原型／c 再試更多）。我建議 b。
2. **交接檔濃縮**（使用者 11/28 說等 Colab 任務跑完再做，現在 Colab 都跑完了，可以提醒他同意）：`frontend.md`、`news-finance.md`、`data.md` 超上限；他同意後我與 Opus 各整理一份比對，舊內容搬 `docs/archive/`。
3. 使用者要確認手機寬度排版（美／台股切換鈕、杯柄調整列）：台股頁首我 11/28 用 390 寬量過沒問題；美股頁和個股視窗需使用者用手機截圖給我。
4. 11/28 A100：large 模型（不換 base）與勝率訓練（AUC 0.636、控制波動後 0.54，不上線）都跑完，**沒有要用 A100 的待辦**；A100 已斷開，Colab 對話「Colab 實驗文件」也被請停止重開。之後訓練新聞小模型等影子對帳滿 7 天（約 12/5）再看。
5. 可選的新訓練方向（使用者 11/28 說要找新東西）：新聞對到個股（現約 37%）、新聞去重聚合、籌碼＋型態預測（先在電腦試）、族群輪動預測；他的 Grok 團隊痛點（月營收創高清單、新聞去重／付費牆、法說／重訊提醒）網站有資料可做。
### 等使用者回覆或確認（只講一次）
- ✅ SNDK 缺日已修、使用者 11/28 確認正常。✅ 全美股缺日檢查（`scripts/us_gapcheck.py`＋us.yml 步驟，只列清單）11/28 首跑（run 67）：4407 檔、中間缺日 7 檔（PRHIZ 308 天、DHCNL 115、WHLRL 35、VABK 4、CASK 3、OXLCM 3、EMBJ 1，多是權證／特別股類冷門代號）、最後一天落後 328 檔（多是 ACGLN 這類特別股／票券，最後交易日 11/11～11/12）。**還沒決定要不要處理**：建議不處理（冷門代號），只在使用者問時說明；要看清單到 GitHub 該次 us 工作紀錄「全美股缺日檢查」步驟。
- 美股頁要等 `us.yml` 跑完才帶新版（我沒有美股密碼）：請使用者確認 💖、搜尋框、新頁首、10 年週月K、指數頁首、盤後 6 卡。
- 家裡電腦 A＋最大時搜尋框是否還蓋到標題；設定頁（比對紀錄、靛藍回上一頁鈕）使用者還沒開過；美股「只重算畫線股」等使用者畫美股線才能驗證。
- 觀察：事欣科 4916：目標價只有康和 1 家（155，未滿 3 家不顯示統計），手動寫進 KV；每檔至少留最新一筆、超過 60 天標註（11/26）。專業機構多空比 11/26 感恩節那週延到 11/30 公布。
- 觀察：新聞補漏（11/19 推上；11/27 改不用 3.5-flash 備援、flash-lite 忙碌越等越久，13:50 後推 main，隔天看日報成功率有沒有比 69% 高；各家篇數、AI 每日用量有沒有爆；萬泰科 6190 要出現在消息頁）；2412 短通道若使用者再說不像，調 `patterns.py _chan_cands`。
- **新聞小模型（11/28）**：影子模式已上線（`meta.shadow.on=true`，只對帳、不顯示；設定頁日報與每天 07:47 日報都加了對帳一行，門檻 7 天一致率≥73%、下修召回≥60% 才談分流）。模型在私人專案 `tw-stock-model` Release `nlp-v1`（3 塊），GitHub 一般處理器跑（Colab 只訓練）。A100 large 模型 11/28 評估完：時間切分一致率 80.7%（base 81.2%）、下修抓到 15／18（base 16），結論不換、繼續用 base；結果檔在使用者電腦 `Colab實驗`。A100 還開著（每小時約 8 單位），等使用者說斷開。**使用者 11/28 同意的下一步**：影子對帳累積滿 7 天（約 12/5）後看設定頁一致率與下修召回，再決定用累積的 Gemini 標籤重訓 base（`scripts/research/news_ft/train_ft.py`，Colab 一般 GPU 約 4 分鐘即可，不需 A100）；事件類型分類原型等這步有結果再說；型態辨識等畫線累積約 100 條。11/28 A100 上的勝率訓練與 large 評估都已跑完，沒有要用 A100 的待辦。。
- 11/28 新做：杯柄畫完可調（弧度／放大縮小／上下左右移）、杯弧貼杯底；畫線永久備份 `drawarc/*`（設定頁「匯出畫線備份」，台股畫線才 2 條，累積約 100 條再做「型態辨識」）；研究 `scripts/research/colab_wr/wr_train.py`（突破後勝率：控制波動後優勢很小，不上線）；`summary_trial.yml` 摘要試做（已觸發一次，看工作紀錄給使用者）。之後再說：個股空單比例（FINRA）；ETF 成分股連結、折溢價、規模。
- 之後再說：季營收以外的美股功能（52 週新高低、相對強度、財報日跳空）；重訊按鈕名稱（「今天有重訊」或「最新重訊」）看 `meta.mops.check` 決定。
- 之後再說：index.html 台美分支集中成設定表（不建議現在拆）。Opus 架構檢查 11/26：11 項做完 10 項＋小項；建置分鐘不用處理（每月約 1000）；`/admin/*` 重複驗證不改。
