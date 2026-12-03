# 交接文件（主檔，每次自動載入）
最後整理 12/3（濃縮前原文 `docs/archive/archive_handoff_1130.md`，更早 `archive_handoff_1129.md`、`archive_handoff_b.md`、`HANDOFF-2～4.md`）。工作規則看 CLAUDE.md。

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
| 法人買賣超篩選、防呆 Hook（推 main 要標記） | `docs/topics/chips-filter.md` |
| 新聞判讀指令實驗（v2～v5）、Gemini 金鑰輪替與額度 | `docs/topics/news-label-lab.md` |
| 大盤融資餘額／融資維持率（12/3 已上線） | `docs/topics/margin-mkt.md` |

## 1. 部署與分支
- 網址 `https://news-findstockpattern-swing-breakout.news-stockpatten.workers.dev/`；GitHub `jrnobleyou-lgtm/tw-stock-pattern`（公開）。`main`＝程式＋台股資料，`deploy`＝自動產生（只有 `site/`）。
- **新對話開在 `claude/*` 工作分支，可能含還沒上線的改動**：讀碼、推送一律以 `origin/main` 為準。
- 推 main 用乾淨工作樹：`git worktree add /tmp/mainwt origin/main`（**先確認成功再往下**，11/29 失敗過、commit 錯落工作分支），只 checkout 要上線的檔案、commit、`git push origin HEAD:main`；不要在工作分支 `pull --rebase`。被自動模式擋下就請使用者回「可以推 main」。 **推 main 前要先單獨執行 `touch /tmp/claude-push-main-ok`（使用者說「可以推」後；一次有效，不可和 push 寫在同一個指令），否則 Hook 會擋。**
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
- 登入防連續猜密碼不做；美股新聞／月營收不做；Haiku 付費不買（免費 Gemini 夠用）；權值股門檻、本週強勢（大型）5%、KD 條件維持；GitHub 資料來源歷史不清；data.js 不再瘦身；NAAIM 不做；美股沒有的功能不要再問。
- 「長榮」＝長榮航 2618。Worker `GH_TOKEN` 不換細部金鑰。Cloudflare 絕不付費（KV 每天寫 1000 次）。`SIGNAL_LIFE` 維持 20。毛玻璃按鈕色已選琥珀金。
- GPT 畫圖的 zip 檔名與角色常對不上，一律看畫面內容對。

## 長歷史資料（細節 `docs/archive/archive_handoff_1129.md`）
- 台股日K 2021-06 起、週月K 10 年（`scripts/build_wm.py`→`site/m/`）；2016～2021-05 官方資料 `data/hist_old`；減資補正 `data/adjust_cap.csv`。**FinMind 對本雲端一律 402，不要再打**。
- 美股週月K＋指數期貨：`scripts/us_wm.py`、`us_sync.py push-wm`，每週六 `us.yml` 重抓。回測結論 `docs/archive/archive_research_wkbt.md`。

## 待辦（12/1 深夜更新；11/30 舊待辦原文 `docs/archive/archive_handoff_1201.md`）
### 最近上線（細節在各主題檔）
- **12/3 融資功能全部上線**（main `c214dfeb`／`9978e011`／`cb9630a5`）：指數圖融資餘額／維持率按鈕＋紅點標籤＋★、盤後專區兩卡＋法人買賣超紅綠箭頭、小助手盤後融資判讀、換股票停原分頁、手機按鈕列不跳回最左邊；回補到 2024-12-05 完成；Worker 21:40 起叫 `mgn.yml` 正常。細節 `docs/topics/margin-mkt.md`。
- 12/1：`a9fb43d`／`48bb0e4`＝K 棒資訊列恢復紅漲綠跌（`--up` 變數被版面蓋掉，改名 `--lift`）、開高低收也上色、電腦版 19 號置中、手機成交值佔兩格（美股「46.1 億」不被切）、手機版 K線圖／消息／籌碼／AI摘要同一行＋上一檔下一檔只留 ◀ ▶（使用者選 A）；`2f854239`＝新聞 Gemini 金鑰輪替（`docs/topics/news-label-lab.md`）。線上 grep 已確認有新程式碼。11/30 夜 `8b44f8a`（手機不用左右滑、法人排序）線上也已有。
- 台股關注清單 12/1 加碩禾 3691（179 檔，KV 已寫、異動紀錄已寫）；美股只做簡單檢查（異動紀錄沒新列），沒整張重比。
### 要檢查（新對話先做）
1. **使用者 12/3 要兩個新功能，規則還沒確認（我 12/3 已問 ❓1～4，使用者說「先寫交接、換對話再做」，尚未回答）**：新對話先把下面四題原樣再問一次（用 ❓＋編號、每題附建議答案），使用者回「都照建議」就開工。
   - **A. 小助手（嫦伊／嫣紫）加「五日內強勢族群」**。建議：新按鈕「5日強勢族群」，近 5 個交易日累計漲幅排名前 5 族群，各寫累計漲幅並附 2～3 檔最強個股；規則照現有族群統計（中位數為準、成交量門檻，見 `docs/topics/bot.md`、frontend.md 的 `swGroups`／後端 `botRoute`）。
   - **B. 新增篩選按鈕「日 MACD 剛翻紅」**。現況：MACD 只在 K 線圖前端現算（`site/index.html` `calcMACD`），每檔 data.js 沒有欄位，要在 `scripts/analyze.py` 補算（欄位必須假設可能不存在，新上市股要保持一致，見 CLAUDE.md IPO 坑）。建議定義：MACD 柱狀體（OSC）前一天 ≤0、最近 3 個交易日內轉 >0＝剛翻紅；列表加「翻紅第幾天」並標 DIF 在零軸上／下；按鈕放「型態篩選」頁現有按鈕列，名稱「MACD剛翻紅」，排序先翻紅天數再成交值。
   - **C. 美股同步做**（建議）：analyze.py us、嫣紫都做；美股頁要等 `us.yml` 重跑才更新，**等使用者全部確認後一次推、推完最多重跑美股一次**，推前先查當天 KV 寫入量（免費額度每天 1000 次）。
   - 流程照 CLAUDE.md：新功能先 `grilling`、型態規則用 `tdd`（把使用者舉的股票寫成固定檢查）、外觀用 `prototype` 出截圖；改好→截圖（`SendUserFile` render）→等使用者「可以推」→單獨 `touch /tmp/claude-push-main-ok` 再推；盤中 08:50–13:50 不推。完成算：固定檢查＋`ui_check.js` pageerror 0＋線上 grep 新程式碼＋對照美股。
2. **新聞指令 12/2 16:35 已換 v5.3**（main `58f9495`，細節 `docs/topics/news-label-lab.md`；舊新聞不重標）。**12/4（週五）台灣 08:00 提醒**（12/3 已重建為 `trig_01VQHzj3R1Hn3wPFJ4LytyRd`，仍綁在舊對話，新對話請 `delete_trigger` 後用 `send_later` 重建一次）：比較 12/1（舊指令）與 12/3（新指令）上修／持平／下修比例、額度、小模型一致率；新對話請 `delete_trigger` 後用 `send_later` 重建。12/3 20:00 的「全部重標」提醒已刪、不需要。
3. 使用者 12/2 說：台揚、雙酚 A 不重要；新客戶新訂單「第一次報導上修、第二三次持平」（需要新聞去重聚合，之後再做）。
4. 美股手機版（`48bb0e4` 後）請使用者登入看：強勢／DMI／估值／法人頁不用左右滑、資訊列「億」不被切（我登不進 `/admin/`）。
5. **12/1 起**：設定頁「網站使用統計」有沒有數字；族群表平均漲幅他看過沒。**12/6 週六**：集保 `data/tdcc/` 多 2026-12-04 檔、籌碼分頁箭頭；法人 `data/inst/` 每天自動多檔。**12/1 凌晨後**：設定頁「2026-11 月統計」鈕。
6. 幾天後：`inst_seen`（法人資料第一次出現時間）累積 3～5 天後把盤後大綱法人說明改成實測時間（現寫最晚約 17:40；使用者實測 15:40）。
### 等使用者確認（只講一次）
- 美股頁登入後看 💖、搜尋框、新頁首、10 年週月K、指數頁首、盤後 6 卡、嫣紫；限流用沒登入的無痕視窗連點 25 次。家裡電腦 A＋最大時搜尋框是否蓋到標題；設定頁比對紀錄、靛藍回上一頁鈕；美股「只重算畫線股」等他畫美股線才能驗證。
- 觀察：事欣科 4916 目標價（只有康和 1 家，手動寫 KV）；全訊 5222 族群等使用者決定；新聞補漏成功率是否高於 69%、萬泰科 6190 要出現在消息頁。
### 之後再說
- 新方向：新聞對到個股（現約 37%）、新聞去重聚合（重複新聞判持平需要它）、籌碼＋型態預測、族群輪動預測、月營收創高／法說重訊提醒。個股空單比例（FINRA）；ETF 成分股連結／折溢價／規模；美股 52 週新高低、相對強度、財報日跳空；`summary.py` 也加金鑰輪替；index.html 台美分支集中成設定表（不建議現在拆）。
