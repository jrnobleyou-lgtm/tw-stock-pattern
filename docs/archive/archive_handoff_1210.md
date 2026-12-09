# 12/10 濃縮時從主檔移出的「已完成」交接事項

1. **槓桿／反向 ETF（12/9 晚上線，main `a0cfe71`）待使用者登入 `/admin/` 驗證**：美股頁有族群「槓桿反向ETF」（庫存 2 檔）、名稱與 K 線標題前標籤、消息分頁有【原股】新聞。做法與坑見 `docs/topics/us-lev-etf.md`。
   - 其中一檔原股新聞一開始抓不到＝新聞比對表少公司簡稱，已補（只對之後新抓的文章有效）；使用者明天說還是沒新聞再查 `scripts/us_news.py` 的 `Matcher`。
   - 以後買新槓桿 ETF，原股要先登記在 `data/us_alias.json`（現 113 家）才抓得到新聞。
- 12/9 已完成並驗收：持股警示全部（`hold-alert.md`）、盤後籌碼新版面與「比櫃買／加權指數強弱（指數漲跌）」白話寫法（`hold-fmt.md`）、「我的畫線」清除鈕、美股即時 AI 摘要、族群更新（`us-sum-live.md`，使用者 12/9 確認都有了）。Telegram 長訊息會被自動分兩則，貼上時看起來像沒換行，不是程式問題。

（槓桿／反向 ETF 12/10 使用者登入驗證完成：族群、標籤、原股鈕都有；詳見 docs/topics/us-lev-etf.md）

# 12/10 第二次濃縮前的主檔全文（整份照搬）

# 交接文件（主檔，每次自動載入）
最後整理 12/10（已完成事項移出，原文 `docs/archive/archive_handoff_1210.md`）。更早的濃縮原文都在 `docs/archive/`：`archive_handoff_1209.md`、`_1203b`、`_1203`、`_1201`、`_1130`、`_1129`、`HANDOFF-2～4.md`。工作規則看 CLAUDE.md。

## 碰到哪個主題，先讀對應那一份（不要整包都讀）
| 要處理 | 先讀 |
|---|---|
| Worker API、KV 額度、資料來源、法人／集保、畫線備份、長歷史資料 | `docs/topics/data.md` |
| 型態、盤整、DMI、強勢、標籤、趨勢通道 | `docs/topics/patterns.md` |
| 網頁畫面、K 線視窗、籌碼分頁、按鈕 | `docs/topics/frontend.md` |
| 新聞、AI、目標價、月營收／EPS／FinMind、新聞小模型 | `docs/topics/news-finance.md` |
| 族群試算表、每週同步、美股、ETF | `docs/topics/groups-us-etf.md` |
| 網站 AI 小助手（嫦伊／嫣紫）、網站使用統計 | `docs/topics/bot.md` |
| 法人買賣超篩選、防呆 Hook、手機不用左右滑 | `docs/topics/chips-filter.md` |
| 新聞判讀指令（v2～v5.3）、Gemini 金鑰輪替與額度 | `docs/topics/news-label-lab.md` |
| 大盤融資餘額／維持率（12/3 上線） | `docs/topics/margin-mkt.md` |
| 美股新聞系統（12/4 已上線；**美股一切不可印進公開紀錄**） | `docs/topics/us-news.md` |
| MACD剛翻紅篩選、小助手5日強勢族群（12/3 上線） | `docs/topics/macd-strong-groups.md` |
| 小助手族群／全市場排名、問推薦只給硬數據（12/6；含 Gemini 外洩思考過程的坑） | `docs/topics/bot-rank.md` |
| 營收／EPS 歷史新高：最新 🌟、過去紅星（12/6） | `docs/topics/stars-eps.md` |
| AI 摘要開放、公司簡介、新聞主角標記 m（12/8，順帶提到的新聞不餵 AI） | `docs/topics/news-ai-sum.md` |
| 台股頁首第二排（SOXX／韓國／日經）、SOXX 夜盤、點開 10 年 K（12/7 已上線） | `docs/topics/global-idx.md` |
| 持股警示（試算表→Telegram 停損停利漲跌停、12:10 彙整、收盤日報；12/7 上線，只給站長；美股未做） | `docs/topics/hold-alert.md` |
| 持股日報新聞（台股當天／美股／槓桿 ETF 原股）、盤後籌碼版面圓點粗體（12/9 上線） | `docs/topics/hold-fmt.md` |
| 美股槓桿／反向 ETF（12/9 上線、12/10 驗證；含「原股」鈕、新聞補抓模式、新增 ETF 要登記原股） | `docs/topics/us-lev-etf.md` |
| 畫線「頸線」、自訂頸線、站上／跌破自畫頸線（12/8） | `docs/topics/draw-neck.md` |
| 美股 AI 摘要即時產生＋公司簡介、我的畫線清除鈕、`us.yml` 會蓋掉族群清單的坑（12/9 上線） | `docs/topics/us-sum-live.md` |
| 市場情緒頁 CNN 恐懼貪婪（12/5 改版：橫條、歷史上的 CNN 時間線、事件表） | `docs/topics/cnn-fng.md` |
## 1. 部署與分支
- 網址 `https://news-findstockpattern-swing-breakout.news-stockpatten.workers.dev/`；GitHub `jrnobleyou-lgtm/tw-stock-pattern`（公開）。`main`＝程式＋台股資料，`deploy`＝自動產生（只有 `site/`）。 新對話開在 `claude/*` 工作分支，可能含還沒上線的改動：讀碼、推送一律以 `origin/main` 為準。
- 推 main 用乾淨工作樹：`git worktree add /tmp/mainwt origin/main`（**先確認成功再往下**，11/29 失敗過、commit 錯落工作分支），只 checkout 要上線的檔案、commit、`git push origin HEAD:main`；不要在工作分支 `pull --rebase`。
- **推 main 前先單獨執行 `touch /tmp/claude-push-main-ok`**（使用者說「可以推」後；一次有效，不可和 push 同一指令），否則 Hook 擋。被自動模式擋就請使用者回「可以推 main」。
- Cloudflare Workers 專案 `news-findstockpattern-swing-breakout`，Production branch `deploy`，讀 `site/wrangler.jsonc`（KV `US`、Durable Object `QUOTA`）。
- 沒自動建置：API `POST /accounts/{acc}/builds/triggers/{trigger_uuid}/builds` 帶 `{"branch":"deploy"}`（trigger 用 `GET .../builds/workers/{script_tag}/triggers` 查；金鑰在本雲端環境 network secret）。 看門狗：Worker cron 每 10 分，建置比 deploy 舊 >4 分就補（secret `CF_BUILD_TOKEN`；KV `deploy/check`、`deploy/last`）。
- 推完比對線上與 deploy，**5～10 分鐘後再 curl 線上 grep 新程式碼一次**（曾被盤中循環舊版蓋掉）。使用者說「沒變」先查線上檔案。
- 只改資料檔推 main 不一定觸發 update.yml（路徑已含 `data/rev/**`、`data/eps_*.json`、`data/fin_meta.json`、margin、族群檔），其他要手動觸發。 美股頁（存 KV）等 `us.yml` 跑完才更新；`us.yml` 同時只跑一個，新觸發會取消排隊中的舊的。不能用：`gh run cancel`、`git push -f`（被擋）。
## 2. 排程
- 觸發主力＝Worker cron `*/10`（`jobsAt()`，secret `GH_TOKEN` 呼叫 workflow_dispatch）；KV `cron/last` 最後觸發、`cron/newsfail` 新聞失敗。`intraday.yml`、`us.yml` 的 GitHub 排程已移除（會晚 7～9 小時），`update.yml` 的仍在。
 觸發失敗（非新聞）10 分後補（`cron/retry`，最多 3 次）；盤中 deploy 15 分沒更新→看門狗重啟循環（`intraday/stale`，最多 3 次；今天已有成功結束的循環＝休市不重啟）。
| workflow／任務 | 台灣時間 | 內容 |
|---|---|---|
| `update.yml` | 上櫃 15:10–17:40、上市隔天 06:00–07:30 每 30 分；push main 也跑 | `daily_update.py`→`build_prices.py`→`inst.py`→`analyze.py all`→ETF→市場情緒→固定檢查（失敗不發布）→推 deploy |
| `intraday.yml` | 交易日 08:50 起單一長循環到 13:50 | `intraday_loop.sh`：每輪 `/api/mis`→重算→推 deploy；每輪先 checkout origin/main 的 index.html／worker.js／scripts；連 10 輪無今日資料且過 09:20＝休市 |
| `us.yml` | 週二～六 08:10 | `us_sync.py pull`→`us_fetch.py`→`us_fin.py`→情緒→`analyze.py us`→`make_us_page.py`→`us_sync.py push`→`us_gapcheck.py` |
| `us_intraday.yml` | Worker 平日 21:30／22:30／03:10 各叫一次 | 美股盤中每 5 分更新漲跌與強弱族群 |
| `news.yml` | Worker 平日 06:00–23:30 每 30 分＋01:00／03:30、週末每小時；GitHub 每小時備援 | 新聞＋重訊＋目標價＋小模型影子對帳 |
| `tdcc.yml` | Worker 週六 12:00 起每小時到週日 12:00 | 集保最新一週，抓到就 commit 並叫 update.yml |
| `mgn.yml` | Worker 平日 21:40 起每 30 分到 23:40 | 大盤融資（margin-mkt.md） |
| 摘要 | 平日 19:00 | AI 摘要（同時 2 檔、最多 220 次） |
| `weekly-adjust.yml` | 週日 05:00 | 行情來源 核對除權息（只替換近 2 年） |
| 族群同步 `trig_01C1hrzzY2io3gRmGr7zX3ce` | 週六 15:15 | 照 `weekly-sync` 技能（使用者建，只有他能改） |
| 新聞日報 `trig_01Uhcg4uxGQoczg7zAGxg21B` | 每天 07:47 | Haiku，我能改；alert 第一行、影子對帳、第 5c 步 `/api/bot-daily` |
- **交易日 08:50–13:50 不推 main**（盤中循環會用 main 的檔案）；週末、休市日可推。
## 固定檢查（上線前）
- `python3 -m unittest discover -s scripts/tests`；發布前 `scripts/check_output.py`（股票數 ≥ 線上 95%、日期不比線上舊）不過不發布。
- `python3 scripts/analyze.py all` 後 `NODE_PATH=$(npm root -g) node scripts/ui_check.js`（約 5 分、放背景；`UI_LIVE=<網址>` 讀線上個股檔），pageerror 要 0。 截圖 Playwright（`NODE_PATH=$(npm root -g) node`）；動到標題列／導覽列要量間距；給使用者的圖用 `SendUserFile`（render）。
## 使用者已定、不要再提
- 登入防猜密碼不做；美股新聞／月營收不做；Haiku 不付費；權值股門檻、本週強勢（大型）5%、KD 條件維持；GitHub 資料來源歷史不清；data.js 不再瘦身；NAAIM 不做；美股沒有的功能不要再問。
- 「長榮」＝長榮航 2618。Worker `GH_TOKEN` 不換細部金鑰。Cloudflare 絕不付費（KV 每天寫 1000 次）。`SIGNAL_LIFE` 維持 20。毛玻璃按鈕色已選琥珀金。GPT 畫圖 zip 檔名與角色常對不上，看畫面對。 **FinMind 對本雲端一律 402，不要再打**。
## 待辦（12/10 濃縮；濃縮前原文 `docs/archive/archive_handoff_1210.md`、`_1209`，更早 `_1207`、`_1201`）
### 要檢查（新對話先做）
1. **12/11 週六**：確認集保 `data/tdcc/2026-12-11.json` 進來（`data/inst/` 每天自動多一檔）。
2. `inst_seen`（法人資料第一次出現時間）累積 3～5 天後，把盤後大綱法人說明改成實測時間（現寫最晚約 17:40；使用者實測 15:40）。改前先問使用者。
3. 待使用者回報：盤後籌碼 AI 判斷夠不夠有看法（不夠調 `holdInsight` 提示詞）；美股頁畫頸線、篩選鈕自己驗證；日 K 刪頸線後系統頸線改用他的價位、「還原系統頸線」鈕。
- **工作教訓**：①本專案公開、**工作分支也公開**；新增資料來源時網址放 Worker 機密設定，程式碼／註解／文件都不寫來源名稱，推任何分支前先搜一次來源名稱與網址。②**交接檔、文件、commit 訊息一律不寫美股代號與名稱**（12/9 兩次被系統擋下）。③推 main 的 `touch /tmp/claude-push-main-ok` 標記一次有效，指令失敗也會被消耗，要重 touch。
### 等使用者確認（只講一次，已講過就不再提）
- 使用者自己看：管理者專區美股頁（星星說明、排名、推薦回答、CNN）；小助手「問推薦」AI 開場白；「自選集保大戶」手機實測。
- 美股頁（我登不進 `/admin/`）：MACD剛翻紅篩選、小助手 5日強勢族群、💖、搜尋框、新頁首、10 年週月K、指數頁首、盤後 6 卡、嫣紫；手機版強勢／DMI／估值／法人頁不用左右滑。
- 台股：設定頁「網站使用統計」、「2026-11 月統計」鈕；族群表平均漲幅；設定頁比對紀錄、靛藍回上一頁鈕；限流用無痕視窗連點 25 次。
### 之後再說
- 新聞對到個股、籌碼＋型態預測、族群輪動預測、月營收創高／法說重訊提醒、ETF 成分股連結等，原文見 `docs/archive/archive_handoff_1207.md`。
