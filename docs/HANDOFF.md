# 交接文件（主檔，每次自動載入）
最後整理 12/5（12/4 換新聞指令 v5.6、拿掉小模型、ETF 自訂搜尋、ANT 美股新聞；舊小模型說明見 archive）；上次整理 12/3（本次濃縮前原文 `docs/archive/archive_handoff_1203b.md`；更早 `archive_handoff_1203.md`、`_1201`、`_1130`、`_1129`、`_b`、`HANDOFF-2～4.md`）。工作規則看 CLAUDE.md。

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
- 觸發主力＝Worker cron `*/10`（`jobsAt()`，secret `GH_TOKEN` 呼叫 workflow_dispatch）；KV `cron/last` 最後觸發、`cron/newsfail` 新聞失敗。`intraday.yml`、`us.yml` 的 GitHub 排程已移除（會晚 7～9 小時），`update.yml` 的仍在。 觸發失敗（非新聞）10 分後補（`cron/retry`，最多 3 次）；盤中 deploy 15 分沒更新→看門狗重啟循環（`intraday/stale`，最多 3 次；今天已有成功結束的循環＝休市不重啟）。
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
| `weekly-adjust.yml` | 週日 05:00 | Yahoo 核對除權息（只替換近 2 年） |
| 族群同步 `trig_01C1hrzzY2io3gRmGr7zX3ce` | 週六 15:15 | 照 `weekly-sync` 技能（使用者建，只有他能改） |
| 新聞日報 `trig_01Uhcg4uxGQoczg7zAGxg21B` | 每天 07:47 | Haiku，我能改；alert 第一行、影子對帳、第 5c 步 `/api/bot-daily` |
- **交易日 08:50–13:50 不推 main**（盤中循環會用 main 的檔案）；週末、休市日可推。
## 固定檢查（上線前）
- `python3 -m unittest discover -s scripts/tests`；發布前 `scripts/check_output.py`（股票數 ≥ 線上 95%、日期不比線上舊）不過不發布。
- `python3 scripts/analyze.py all` 後 `NODE_PATH=$(npm root -g) node scripts/ui_check.js`（約 5 分、放背景；`UI_LIVE=<網址>` 讀線上個股檔），pageerror 要 0。 截圖 Playwright（`NODE_PATH=$(npm root -g) node`）；動到標題列／導覽列要量間距；給使用者的圖用 `SendUserFile`（render）。
## 使用者已定、不要再提
- 登入防猜密碼不做；美股新聞／月營收不做；Haiku 不付費；權值股門檻、本週強勢（大型）5%、KD 條件維持；GitHub 資料來源歷史不清；data.js 不再瘦身；NAAIM 不做；美股沒有的功能不要再問。
- 「長榮」＝長榮航 2618。Worker `GH_TOKEN` 不換細部金鑰。Cloudflare 絕不付費（KV 每天寫 1000 次）。`SIGNAL_LIFE` 維持 20。毛玻璃按鈕色已選琥珀金。GPT 畫圖 zip 檔名與角色常對不上，看畫面對。 **FinMind 對本雲端一律 402，不要再打**。
## 待辦（12/3 更新；更早待辦原文 `docs/archive/archive_handoff_1201.md`）
### 要檢查（新對話先做）
0. **新對話先做（使用者 12/5 指示）**：
   - **先設鬧鐘叫醒自己：台灣 12/6 08:01 推美股**。用 `send_later`（`at: 2026-12-06T08:01:00[Asia/Taipei]`）或 `create_trigger`（一次性 `run_once_at`，fires into this session）；被擋就立刻告訴使用者請他手動叫醒，不要默默放棄。
   - 叫醒後做：①查 KV 當天寫入量（GraphQL `kvOperationsAdaptiveGroups` write，12/6 台灣 08:00 重置，需 <800）→ ②`gh api -X POST repos/jrnobleyou-lgtm/tw-stock-pattern/actions/workflows/us.yml/dispatches -f ref=main`（美股輸出不印、不貼）→ ③跑完回報，請使用者登入管理者專區看：圓弧鈕、季營收🌟、族群名玫瑰粉、CNN 改版、新的小助手。使用者 12/5 已說「美股直接推、不用再問」。
   - 12/5 已上線台股：圓弧左右端、季營收🌟、小助手「👥 自選集保大戶」（持股 1,000 張以上本週對上週；一鍵複製在最前面、只從「大戶增加」起複製；點個股直接開籌碼→集保大戶持股比例，靠 `__keepTab="c"`＋一次性 `__chipOnce`）、族群名膠囊底色（台股亮藍、美股玫瑰粉）、市場情緒 CNN 改版（`cnn-fng.md`）、手機字級 `clamp(11.5px,3.2vw,14px)`。**使用者要自己確認線上畫面，不要在那邊等上線**。
   - **12/5 踩的坑**：新加 CSS 類別名撞到舊的（`.chn/.chd` 是「下降趨勢通道」標籤，我的時間線也用，標籤被壓成直排，線上壞了約 3 小時）。**新增類別一律加專屬前綴（本次改用 `cq-`），上線前用 `git show <舊版>:site/index.html` grep 新名稱有沒有舊檔已用**；並且在「有各種標籤的個股 K 線視窗」截圖確認。修正已推 main（commit「修正：歷史上的 CNN 樣式名稱…」），使用者尚未確認線上。
   - 使用者要補的：CNN 時間線 2026 年事件（日期＋一句話）；「自選集保大戶」手機實測。原則：使用者要求一個功能時，台股／美股、月／季同類顯示一併連動。
1. **新聞指令 v5.7（12/5 試過，沒進步、未上線，線上仍是 v5.6）**：我用完整內文（每篇 6000 字）重看使用者抽查的 3 篇，確認他對：揚智＝持平（遠期展望）、第一金納入 00878＝持平（行情籌碼）、川普站台／台積電動土＝上修（客戶喊缺貨、擴廠落實）。照這三點寫了規則 7～9（`scripts/research/news_ft/prompt_v57.py`）。新樣本 90 篇（Opus 盲判，完整內文）＋上述 5 篇：**v5.6 71%、v5.7 68%，差距在浮動範圍內，且 3 個目標案例沒被改過來**（Gemini 仍判川普兩篇持平、第一金上修）。結論：不換版。
   - 用到的工具修正（已在工作分支，未推 main）：`relabel.py` 結果檔改存完整內文（以前只存 300 字，使用者看到的「節錄」就是這個）、`mk_sample.py` 內文上限 1500→6000、`--prompt v57`。
   - 想再試的方向（要先問使用者）：把規則 7～9 改成範例式（直接放這 3 篇的判法當範例）、或只靠 5b 規則 3「行情文章」強化；同一版指令浮動約 8 個百分點，小於這幅度不算進步。
2. **教訓**：不要靠排程叫醒自己（`send_later` 被擋），要做的事當場做完；抽查檔案要放完整內文。
3. `inst_seen`（法人資料第一次出現時間）累積 3～5 天後，把盤後大綱法人說明改成實測時間（現寫最晚約 17:40；使用者實測 15:40）。改前先問使用者。
4. **12/6 週六後**：`data/inst/` 每天自動多一檔；下週六 12/11 確認集保 `2026-12-11.json` 進來。
### 等使用者確認（只講一次，已講過就不再提）
- 美股頁（我登不進 `/admin/`，請使用者登入看）：MACD剛翻紅篩選、小助手 5日強勢族群、💖、搜尋框、新頁首、10 年週月K、指數頁首、盤後 6 卡、嫣紫；手機版強勢／DMI／估值／法人頁不用左右滑、資訊列「億」不被切。
- 台股：設定頁「網站使用統計」有數字、「2026-11 月統計」鈕；族群表平均漲幅；家裡電腦 A＋最大時搜尋框是否蓋到標題；設定頁比對紀錄、靛藍回上一頁鈕；限流用沒登入無痕視窗連點 25 次。美股「只重算畫線股」等他畫美股線才能驗證。
- 觀察：事欣科 4916 目標價（只有康和 1 家，手動寫 KV）；全訊 5222 族群等使用者決定；新聞補漏成功率是否高於 69%、萬泰科 6190 要出現在消息頁。
### 之後再說
- 新聞對到個股（現約 37%）、新聞去重聚合、籌碼＋型態預測、族群輪動預測、月營收創高／法說重訊提醒、個股空單比例（FINRA）、ETF 成分股連結／折溢價／規模。、美股 52 週新高低／相對強度／財報日跳空、`summary.py` 金鑰輪替、index.html 台美分支集中成設定表（不建議現在拆）。
