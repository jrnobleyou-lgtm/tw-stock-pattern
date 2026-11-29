# 封存：data.md 11/29 濃縮前原文

11/29 濃縮時：措辭縮短；拿掉或簡化的細節——`EX` 正規式收大小寫、Yahoo 無 `^TWOII`、cookie Path=/ 與 Worker 補 `adm=1`、`draw-list` 鍵只看 span、`/api/targets?c=&close=` 參數、看門狗 09:20–13:40 的說明（已在 HANDOFF 排程節）、11/28 KV 寫入 1217 次實例、美股底包存日期字串、`analyze.py cached()` 涵蓋項目（新聞／重訊／畫線／PE／股數）、
`site/cache/` 不進版控、ETF `build()` 有 `SITE_URL` 才呼叫與 `etf.json live{date,hms}`、`/api/draw-list?span=1` 對 chan 附 `pts`、`recompare.yml` 的 `LIVE_DIR=live` 與移除畫線補回系統通道、`us_recompare.yml` 的 `US_NO_FETCH=1` 與 `us_sync.py pull-live／push-partial`、
SNDK 缺日實例與小時線參數 `range=1mo&interval=1h`、台股畫線 `/api/draw?m=TW` 公開可讀。以下為濃縮前全文。

---

# 主題：排程資料與後端（舊細節 `docs/archive/archive_data_b.md`）

## Worker API
- `/api/quote?s=`：台股走證交所 MIS（重試 3 次）再退 Yahoo；美股 Yahoo 即時。回傳**不含 `src`**（前端以 `q.delay>0` 標「延遲約20分」）。
- `misQuote`：證交所回空時 3 秒後換新憑證重試；`^TWII`／`^TWOII` 失敗沿用上次最多 10 分（`stale:true`）；Yahoo 無 `^TWOII`，櫃買指數無備援。
- `/api/mis`（批次現價，`EX` 正規式收大小寫，結尾英文字母的 ETF 要大寫）、`/api/tx`（台指期：期交所常回 520，改 Yahoo 奇摩 `WTX&,WTX00`）、`/api/macro`（匯率／油／美債；`?m=US` 四指數＋VIX）。
- `/api/news?c=`：讀 raw.githubusercontent news-data 分包（200 快取 300 秒、404 60 秒）。
- `/api/draw?m=&c=`（GET 公開、美股要登入；POST 管理者）、`/api/draw-list`（`span=1` 公開、快取 90 秒、鍵只看 span；`all=1` 要登入）。
- `/admin/*`：密碼 PBKDF2 存 KV `auth`；cookie `us_auth`（Path=/、HttpOnly）＋`adm=1`（前端判斷，Worker 會補）；設定頁 `/admin/settings`。
- `/admin/s/<代號>.json` 文字搜尋切單檔（JSON.parse 會超 10ms）；`/admin/f/<代號>.json` 美股財報。
- `/api/us-ingest`：OIDC 只認 main；`githubOidcOk` 回 full（只 us.yml）或 limited（只讀 `state/watchlist_tw`、讀寫 `state/targets_tw.json`）。
- `X-Ingest-Key`（secret `US_INGEST_KEY`）全權限；GET 只讀 `site/`、`state/`、`meta`。
- `/api/targets?c=&close=`（要登入）。紅色提醒 `/api/alerts`（要登入）：KV `intraday/stale`（看門狗平日 09:20–13:40 見 deploy 逾 15 分沒更新）、`cron/newsfail`、`deploy/check` 非正常。
- 前端 `alertPoll()` 只在 `adm=1` 時每 5 分抓，顯示於導覽下（sticky），休市日可能誤報一次。
- Worker `page()`（登入／設定頁）也讀 localStorage `work`（上班模式），改外觀兩邊都改。檢查 `scripts/tests/worker_check.js`（`test_worker.py` 叫）。

## KV 與額度
- 免費方案每天寫 1000 次（台灣 08:00 重置），超過出錯 1101。**美股失敗重跑一天不超過 2～3 次**，手動推前先看當天用量。11/28 實例：當天寫入 1217 次，us.yml 上傳全回 500（不是暫時性）；查用量：Cloudflare GraphQL `kvOperationsAdaptiveGroups`（accountTag＋datetime 範圍，看 actionType=write）。使用者 11/28：絕不付費，等 08:00 重置。
- 美股 K 線（方案 B，`scripts/us_store.py`）：底包 `site/sh/<h%256>`＋近期包 `site/rc/<h%16>`，存日期字串；週六或近期包 >12 根時整理（約 285 筆），平日約 28 筆；`check_cap()` 一次 >400 筆就停。
- 其他鍵：`site/*`、`state/*`、`draw/<TW|US>/<代號>`、`auth`、`meta`、`cron/*`、`deploy/*`、`recmp/*`、`fav/*`（全表在 archive_data_b.md）。
- 美股頁存 KV：前端改動等下次 us.yml push 才換新。`site/.assetsignore` 排除 `us`、`us/*`。

## 資料來源與限制
- 台股日 K：證交所／櫃買 OpenAPI。除權息：上市當天 `scripts/exadj.py` 算（收盤－漲跌價差＝參考價，差 >0.04%；價差 0 要 TWT48U_ALL 有列），由 `daily_update.py` 呼叫寫 `adjust.csv`；週日 Yahoo 補漏。
- 減資：2024-11-11 前由 `data/adjust_cap.csv` 補，之後靠 Yahoo `adjust.csv`。
- 三大法人 `fetch_inst()`（BFI82U，僅上市）、外資台指期淨未平倉 `fetch_fut_foreign()`（期交所 futContractsDateDown CSV）；平日 15:00 前不重抓，沿用 `site/cache/inst.json`、`fut.json`；抓不到不可放舊數字。
- 權值股股數 `fetch_shares()`（t187ap03_L，去掉 91 開頭）、`index_weights()`。
- `analyze.py cached()`：新聞／重訊／畫線／PE／股數抓不到讀線上 `/cache/<名稱>.json`（`site/cache/` 不進版控）。
- 盤中判斷要暫時價日期＝台灣今天；各程式的「今天」都用台灣日期。
- 不碰 mops.twse.com.tw／mopsov（擋程式、條款只准開放資料）。證交所 mis `all_etf` 本環境被擋。
- 網站不公開寫資料來源（頁尾「資料來自公開市場資訊」）；媒體名稱保留；GitHub 歷史不動。
- ETF 盤中：`etf.py live()`（`build()` 有 `SITE_URL` 時呼叫）→`data/etf_live.json`（不進版控）→今天暫時日K；`etf.json` 帶 `live{date,hms}`，前端標「盤中 hh:mm」。

## 畫線比對
- `analyze.py` `drawn_channels()`：管理者通道（kind=chan、4 點）以最新價算內／出界，存 `stocks[code].dch`（篩選 chin／chup／chdn 都算）；時間重疊的系統通道拿掉。`/api/draw-list?span=1` 對 chan 附 `pts`。
- 「只重算畫線股」：`recompare.yml`（`ONLY_DRAWN=1 LIVE_DIR=live`）算畫線股＋線上仍帶畫線結果的股（移除畫線會補回系統通道），`merge_partial.py` 補進 deploy 的 data.js／s/；族群統計不動。
- 結果 `recmp.json`（不進版控）給設定頁顯示，按鈕時間記 KV `recmp/log`。
- 畫線新增／修改／刪除（`drawRoute` PUT）自動送重算（`autoRecmp`，3 分內合併，Worker 每 10 分補送 `recmp/dirty/*`），也可手動。
- 美股版 `us_recompare.yml`（`US_NO_FETCH=1`、`us_sync.py pull-live／push-partial`，只寫 3 筆 KV）。

## 11/28 畫線永久備份、美股缺日補洞
- KV `drawarc/<TW|US>/<代號>`＝{畫線 id:{…畫線,first,last,del,delAt}}，只增不減：`drawRoute` PUT 時 `archiveDraws()`，刪除只標 `del`；舊畫線由 cron 一次性補進（旗標 `drawarc/_init`）。管理者 `GET /api/draw-archive` 下載（設定頁「匯出畫線備份」）。台股畫線 `/api/draw?m=TW&c=代號` 公開可讀。
- `us_fetch.py`：Yahoo 日K空白日（SNDK 缺 11/20、23、24、25）用 `range=1mo&interval=1h` 小時線拼；`us.yml` 手動欄位 `repair`＝代號（US_REPAIR）補舊洞。
