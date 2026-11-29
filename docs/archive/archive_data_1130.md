# 封存：topics/data.md 11/30 濃縮前原文（濃縮版只留現行規則，細節在此）

# 主題：排程資料與後端（舊細節 `docs/archive/archive_data_b.md`、`archive_data_1129.md`）

## Worker API
- `/api/quote?s=`：台股證交所 MIS（重試 3 次）再退 Yahoo；美股 Yahoo。回傳不含 `src`（前端 `q.delay>0` 標「延遲約20分」）。
- `misQuote`：回空 3 秒後換憑證重試；`^TWII`／`^TWOII` 失敗沿用上次最多 10 分（`stale:true`）；櫃買指數無備援。
- `/api/mis`（批次現價，結尾英文字母的 ETF 要大寫）、`/api/tx`（台指期，期交所常回 520，改 Yahoo 奇摩 `WTX&,WTX00`）、`/api/macro`（`?m=US` 四指數＋VIX）。
- `/api/news?c=`：讀 raw.githubusercontent news-data 分包（200 快取 300 秒、404 60 秒）。
- `/api/draw?m=&c=`（GET 公開、美股要登入；POST 管理者）、`/api/draw-list`（`span=1` 公開、快取 90 秒；`all=1` 要登入）。
- `/admin/*`：密碼 PBKDF2 存 KV `auth`；cookie `us_auth`（HttpOnly）＋`adm=1`（前端判斷）；設定頁 `/admin/settings`。
- `/admin/s/<代號>.json` 搜尋切單檔（JSON.parse 會超 10ms）；`/admin/f/<代號>.json` 美股財報。
- `/api/us-ingest`：OIDC 只認 main；`githubOidcOk` 回 full（只 us.yml）或 limited（只讀 `state/watchlist_tw`、讀寫 `state/targets_tw.json`）。
- `X-Ingest-Key`（secret `US_INGEST_KEY`）全權限；GET 只讀 `site/`、`state/`、`meta`。
- `/api/targets`、紅色提醒 `/api/alerts`（都要登入）：KV `intraday/stale`、`cron/newsfail`、`deploy/check` 非正常；前端 `alertPoll()` 只在 `adm=1` 每 5 分抓（休市日可能誤報一次）。
- Worker `page()`（登入／設定頁）也讀 localStorage `work`，改外觀兩邊都改。檢查 `scripts/tests/worker_check.js`。

## KV 與額度
- 免費每天寫 1000 次（台灣 08:00 重置），超過出錯 1101；使用者絕不付費。**美股失敗重跑一天不超過 2～3 次**，推前先查用量。
- 查用量：Cloudflare GraphQL `kvOperationsAdaptiveGroups`（accountTag＋datetime，看 actionType=write）。爆額度時 us.yml 上傳全回 500。
- 美股 K 線 `scripts/us_store.py`：底包 `site/sh/<h%256>`＋近期包 `site/rc/<h%16>`；週六整理約 285 筆、平日約 28 筆；`check_cap()` >400 筆就停。
- 其他鍵：`site/*`、`state/*`、`draw/`、`drawarc/`、`auth`、`meta`、`cron/*`、`deploy/*`、`recmp/*`、`fav/*`。美股頁存 KV，前端改動等下次 us.yml push；`site/.assetsignore` 排除 `us`。

## 資料來源與限制
- 台股日 K：證交所／櫃買 OpenAPI。除權息：`scripts/exadj.py`（收盤－漲跌價差＝參考價，差 >0.04%；價差 0 要 TWT48U_ALL 有列；由 `daily_update.py` 呼叫）寫 `adjust.csv`；週日 Yahoo 補漏。減資 2024-11-11 前由 `data/adjust_cap.csv`。
- 三大法人 `fetch_inst()`（BFI82U，僅上市）、外資台指期 `fetch_fut_foreign()`（期交所 futContractsDateDown CSV）；平日 15:00 前不重抓（`site/cache/inst.json`、`fut.json`），抓不到不可放舊數字。
- 權值股股數 `fetch_shares()`（t187ap03_L，去掉 91 開頭）、`index_weights()`；`analyze.py cached()`：抓不到讀線上 `/cache/<名稱>.json`。
- 盤中判斷要暫時價日期＝台灣今天；各程式的「今天」都用台灣日期。
- 不碰 mops.twse.com.tw／mopsov；證交所 mis `all_etf` 本環境被擋。網站不公開寫資料來源（頁尾「資料來自公開市場資訊」）；媒體名稱保留；GitHub 歷史不動。
- ETF 盤中：`etf.py live()`→`data/etf_live.json`→今天暫時日K，前端標「盤中 hh:mm」。

## 畫線比對與備份
- `analyze.py drawn_channels()`：管理者通道（chan）以最新價算內／出界存 `dch`，時間重疊的系統通道拿掉。
- 只重算畫線股：`recompare.yml`（`ONLY_DRAWN=1`）→`merge_partial.py` 補進 deploy；美股 `us_recompare.yml`（只寫 3 筆 KV）。
- 畫線 PUT 自動送重算（`autoRecmp`，3 分內合併，cron 補送 `recmp/dirty/*`）；結果 `recmp.json`、KV `recmp/log`。
- 永久備份 KV `drawarc/<TW|US>/<代號>`，只增不減（刪除只標 `del`；舊畫線 cron 一次性補，旗標 `drawarc/_init`）；管理者 `GET /api/draw-archive`（設定頁「匯出畫線備份」）。
- 美股缺日：`us_fetch.py` 用小時線拼空白日；`us.yml` 手動欄位 `repair`＝代號補舊洞；缺日清單 `scripts/us_gapcheck.py`。
- 11/29 晚：個股三大法人 `scripts/inst.py`（證交所 T86＋櫃買，單位張，檔 `data/inst/YYYY/MMDD.json`，掛在 update.yml 每輪補缺的日子，兩邊都有才存；證交所要放慢，每次間隔 6 秒；10/23、10/26 抓不到，可能休市）。集保 `scripts/tdcc.py`（opendata.tdcc.com.tw 只有最新一週，存 `data/tdcc/YYYY-MM-DD.json`）；`tdcc.yml` 由 Worker 每週六台灣 12:00 起每小時叫一次到週日 12:00，抓到新一週就 commit 並叫 update.yml（force）。兩者經 `analyze.py` 併進 `f/<代號>.json`；都不寫 KV。本雲端環境已開放 opendata.tdcc.com.tw 供測試。
