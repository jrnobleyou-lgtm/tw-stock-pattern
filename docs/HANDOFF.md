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
- GitHub 帳號 11/28 曾被自動停權又解除（申訴中）：若又出現 403，請使用者到 claude.ai 連接器重連 GitHub，不要反覆授權。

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
- 減資原定不補、11/24 改為補到 2024-11（見下節）；本週強勢不放寬「前幾天跌、今天漲停」（11/26）；「台達電通道比對、全市場比對紀錄、回到使用者專區」三件事早已弄好（11/26）。
- 「長榮」＝長榮航 2618。Worker `GH_TOKEN` 不換成細部金鑰（11/27）。Cloudflare 絕不付費（KV 每天寫 1000 次，見 data.md）。

## 長歷史（台股日K 5 年半、週月K 10 年；美股日K 2 年、週月K 10 年；細節見 archive_handoff_1129.md）
- 台股日K 2021-06 起（`build_prices` `HIST_FROM=2021-06-01`），`site/h` 約 19MB；2016-01～2021-05 官方日資料＋除權息在 `data/hist_old`、`adjust_old.csv`。**FinMind 對本雲端一律 402，不要再打**。
- 週K／月K 10 年：`scripts/build_wm.py`→`site/m/<代號>.json`（不進版控，update.yml 與盤中第一輪產生）；前端 `joinOld()`／`loadOld()`。
- 減資補正：`data/adjust_cap.csv`（2016～2024-11，原始 `data/capred/`，由 `capred_backfill.yml`／`scripts/capred_old.py` 產生）；2024-11-11 以後靠 `adjust.csv`（Yahoo）。
- 美股週月K＋指數期貨 K 線：`scripts/us_wm.py`、`us_sync.py push-wm`、worker `/admin/m/<代號>.json`；週六 us.yml 重抓，手動 `trial=wm` 只跑週月K。美股日K 5 年不急（`us_fetch.py` `KEEP_DAYS=800` 改 1900 並首抓 5y）。
- 美股頁首：指數每 30 秒 `/api/quote`，SOXX 盤前盤後 `?s=SOXX&ext=1`（使用者選 C）；美股盤中 `scripts/us_intraday.py`，成交量沿用昨日。
- 回測結論在 `docs/archive/archive_research_wkbt.md`；週K趨勢狀態 `scripts/research/wkstate.py` 等使用者看過再調規則。

## 待辦（11/29 更新；濃縮前原文在 `docs/archive/archive_handoff_1129.md`）
### 進行中
1. **AI 摘要（使用者待選）**：個股視窗要不要放「AI 摘要」（11/28 試做 12 檔結果好，缺點沒新聞寫「資料不足」）。11/29 已出原型三款：A 第三分頁「✨AI 摘要」、B 消息頁頂折疊卡、C K線下一行；使用者要選 A／B／C，並選沒新聞時照寫或整張隱藏（我建議 A、隱藏）。選定後才做，同回合對照美股（美股沒新聞，只能用財報）。
2. **美股頁更新**：11/29 台灣 12:35 已手動觸發 `us.yml`（當天 KV 寫入 0）；跑完後檢查 💖、搜尋框、新頁首、10 年週月K、指數頁首、盤後 6 卡（我沒有美股密碼，登入後請使用者確認）。
3. **小助手限流**：請使用者用自己手機／電腦連點 25 次，確認會跳「你點得太快了」；07:47 日報看有沒有小助手統計；排程 `trig_01X9ndFEtWwRGmbi9khx1PtS` 已執行完，可 `delete_trigger`。
4. **GitHub 風控**：11/28 帳號被自動停權又解除、申訴中；若又出現 403，請使用者到 claude.ai 連接器重連 GitHub，不要反覆授權。Cloudflare KV 11/28 寫入 1230 次爆額度，11/29 起重置。
5. 手機寬度排版：台股頁首已用 390 寬量過；美股頁、個股視窗要使用者手機截圖給我。
6. **新聞小模型**：影子模式已上線（`meta.shadow.on`，只對帳不顯示）；門檻 7 天一致率≥73%、下修召回≥60% 才談分流；約 12/5 看設定頁數字，再決定用累積 Gemini 標籤重訓 base（`scripts/research/news_ft/train_ft.py`，Colab 一般 GPU 約 4 分鐘）。large 模型 11/28 評估不換；**沒有要用 A100 的待辦**，A100 已斷開。型態辨識等畫線累積約 100 條（台股畫線現 2 條）。
7. 可選新方向（使用者 11/28 要找新東西）：新聞對到個股（現約 37%）、新聞去重聚合、籌碼＋型態預測、族群輪動預測；Grok 團隊痛點（月營收創高清單、新聞去重／付費牆、法說／重訊提醒）網站有資料可做。
### 等使用者回覆或確認（只講一次）
- 美股全缺日檢查（`scripts/us_gapcheck.py`）：中間缺日 7 檔、最後一天落後 328 檔（多為權證／特別股冷門代號），建議不處理；使用者問才說明。
- 家裡電腦 A＋最大時搜尋框是否蓋到標題；設定頁（比對紀錄、靛藍回上一頁鈕）使用者還沒開過；美股「只重算畫線股」等使用者畫美股線才能驗證。
- 觀察：事欣科 4916 目標價（只有康和 1 家，手動寫 KV）；專業機構多空比 11/30 公布；新聞補漏成功率有沒有比 69% 高、萬泰科 6190 要出現在消息頁；2412 短通道若使用者再說不像，調 `patterns.py _chan_cands`。
- 之後再說：個股空單比例（FINRA）；ETF 成分股連結／折溢價／規模；美股 52 週新高低、相對強度、財報日跳空；重訊按鈕名稱看 `meta.mops.check`；index.html 台美分支集中成設定表（不建議現在拆）。
