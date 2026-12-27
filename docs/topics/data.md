# 主題：排程資料與後端
原文 `docs/archive/archive_data_1203b.md`（12/3 前）；更早 `archive_data_1130.md`、`_b`、`_1129`。

## Worker API（檢查 `scripts/tests/worker_check.js`）
- `/api/quote?s=`：台股見 `intraday-data.md`（登入即時、沒登入備援）；美股走圖表來源；`q.delay>0` 標「延遲約20分」。
- `/api/mis2`（批次備援價，只給 main 的工作流程）、`/api/live`（登入版快照）、`/api/board?k=`（強弱族群純文字，給 10:00 回報用，機密 `BOARD_KEY`）、`/api/tx`（台指期，備援來源 `WTX&,WTX00`）、`/api/macro?m=US`；`/api/news?c=` 讀 raw.githubusercontent news-data（快取 300 秒）。
- `/api/draw?m=&c=`（GET 公開、美股要登入；POST 管理者）、`/api/draw-list`（`span=1` 公開；`all=1` 要登入）。
- `/admin/*`：密碼 PBKDF2 存 KV `auth`；cookie `us_auth`（HttpOnly）＋`adm=1`；設定頁 `/admin/settings`；`/admin/s/<代號>.json`、`/admin/f/<代號>.json`。Worker `page()` 也讀 localStorage `work`，改外觀兩邊都改。
- `/api/us-ingest`：OIDC 只認 main，`githubOidcOk` 回 full（只 us.yml）或 limited（讀 `state/watchlist_tw`、讀寫 `state/targets_tw.json`）；`X-Ingest-Key`（`US_INGEST_KEY`）全權限。
- `/api/targets`、`/api/alerts`（要登入）：KV `intraday/stale`、`cron/newsfail`、`deploy/check` 非正常就紅字；前端 `alertPoll()` 只在 `adm=1` 每 5 分。

## KV 與額度
- 免費**整個帳號合計**每天寫 1000 次（台灣 08:00 重置；研究室與使用者的遊戲專案 `monster-home` 共用，查用量不要只篩本站的命名空間），超過錯 1101（us.yml 上傳全 500）。**美股失敗重跑一天 ≤2～3 次**，推前先查用量：Cloudflare GraphQL `kvOperationsAdaptiveGroups`（accountTag＋datetime，actionType=write）。
- **額度通知（12/27，`kvq*`）**：990 次、用完各發一次 Telegram，隔天補完再發一次；週日／一前一天 `us.yml` 失敗會補跑；用完到隔天 09:00 不叫醒 Claude 查失敗。查用量用 `CF_BUILD_TOKEN`，結果看 KV `ops/kvq`。
- 美股 K 線 `scripts/us_store.py`：底包 `site/sh/<h%256>`＋近期包 `site/rc/<h%16>`；`check_cap()` >400 筆就停。`us.yml` 只寫有變動的：12/24～26 實測 08:10 那輪平日約 300 次、週六約 420 次，**同一天重跑約 50 次**。
- 鍵：`site/*`、`state/*`、`draw/`、`drawarc/`、`auth`、`meta`、`cron/*`、`deploy/*`、`recmp/*`、`fav/*`。美股頁存 KV，前端改動等下次 us.yml；`site/.assetsignore` 排除 `us`。

## 資料來源與限制
- 台股日 K：證交所／櫃買 OpenAPI。除權息 `scripts/exadj.py`（`daily_update.py` 呼叫）寫 `adjust.csv`；週日 行情來源 只補缺、不刪不改（`adjmerge.py`）；減資 2024-11-11 前由 `data/adjust_cap.csv`。
- 大盤法人 `fetch_inst()`（BFI82U）、外資台指期 `fetch_fut_foreign()`；平日 15:00 前不重抓（`site/cache/inst.json`、`fut.json`），抓不到不可放舊數字。權值股 `fetch_shares()`、`index_weights()`；`analyze.py cached()` 抓不到讀線上 `/cache/<名稱>.json`。「今天」一律台灣日期。
- 不碰 mops.twse.com.tw／mopsov；證交所 mis `all_etf` 本環境被擋。網站不公開寫資料來源。ETF 盤中 `etf.py live()`→`data/etf_live.json`。
- **個股法人** `scripts/inst.py`（T86＋櫃買，張）→`data/inst/YYYY/MMDD.json`，update.yml 每輪補缺日、兩邊都有才存，間隔 6 秒。**當天傍晚存的還沒定案**（上市投信事後會更正），記在 `_prelim.json`，隔天早上重抓換掉（12/25，`test_inst.py`）。
- **集保** `scripts/tdcc.py`（只有最新一週）→`data/tdcc/YYYY-MM-DD.json`，`tdcc.yml` 抓到就 commit 並叫 update.yml（force）。兩者經 `analyze.py` 併進 `f/<代號>.json`，不寫 KV。

## 長歷史資料（細節 `docs/archive/archive_handoff_1129.md`）
- 台股日K 2021-06 起、週月K 10 年（`scripts/build_wm.py`→`site/m/`）；2016～2021-05 官方資料 `data/hist_old`。FinMind 見 `news-finance.md`。
- 美股週月K＋指數期貨：`scripts/us_wm.py`、`us_sync.py push-wm`，每週六 `us.yml` 重抓。回測結論 `docs/archive/archive_research_wkbt.md`。

## 畫線比對與備份
- `analyze.py drawn_channels()`：管理者通道以最新價算內／出界存 `dch`，時間重疊的系統通道拿掉。
- 只重算畫線股：`recompare.yml`（`ONLY_DRAWN=1`）→`merge_partial.py`；美股 `us_recompare.yml`（只寫 3 筆 KV）。畫線 PUT 自動送重算（`autoRecmp`，3 分內合併，cron 補送 `recmp/dirty/*`）；結果 `recmp.json`、KV `recmp/log`。
- 永久備份 KV `drawarc/<TW|US>/<代號>`，只增不減（刪除只標 `del`）；`GET /api/draw-archive`（設定頁「匯出畫線備份」）。

## 行情來源網址（12/7 起：程式與文件一律不寫來源名稱）
- GitHub 機密設定 `SRC_CHART`（K 線路徑基底）、`SRC_SPARK`（多檔迷你走勢）、`SRC_RSS`（新聞 RSS 基底），各 workflow 頂端 `env:` 帶入，程式用 `scripts/srcs.py` 的 `base()` 讀；缺了就中止並提示。Worker 機密 `SRC_CHART`、`SRC_FUT`（備援台指期）。新增任何來源一律照做，值只放機密設定，不寫進程式、註解、文件、提示字。
