# 主題：台股盤中資料（抓價、備援補價、熔斷、加速；12/10～12/23 結論合併，都已上 main）
「盤中」在本專案指台股 08:50–13:50。原文在 `docs/archive/archive_topics_1217.md` 與 12/24 前的 git 紀錄。
## 抓價（`scripts/intraday.py`）
- 一批一批依序抓、不加間隔、不同時抓（使用者強調這樣才不被擋）；單次逾時 20 秒、重試 2 次；預算用完或連壞 4 批就跳出，印「停止抓取，還缺 N 檔」。
- 沒抓到的沿用上一輪價（`scripts/intraday_carry.py`，存 `/tmp/intraday_prev.json`，只在同一個長循環有效；meta 的 `carried`），下一輪先抓。盤中缺很多檔時先看 meta 的 `n`。測試 `test_intraday_carry.py`。
- 漲跌停鎖死沒成交（成交價、開盤價皆空）用漲跌停價補（`lock_price`），日誌印「漲跌停鎖死補價 N 檔」。
- `analyze.py`：最後一根是前一交易日＝「尚無成交」（`wait:1`，仍算 stale、不進篩選），更舊的才叫停牌。
## 證交所擋連線（12/21 起，雲端機器與 Worker 都會遇到，不是 GitHub 問題）
- Opus 判斷：主因是來源端加強防護，我們重試太多會讓封鎖拖長。使用者用公司網路開證交所正常。
- **備援補價**：Worker `/api/mis2`（只給 main 的工作流程，OIDC 驗證；網址用機密 `SRC_CHART`；多一欄 `bt`＝資料實際時間）。主來源沒抓到的才補：一次 20 檔、150 秒預算、連 5 批失敗放棄。
- `intraday_carry.use_backup` 比新舊，備援約延遲 20 分，不蓋較新的價。日誌印「備援補價 N 檔」；12/22、12/23 實測有效（單輪最多補 900、1,496 檔）。
- **熔斷**：Worker `misBlockUntil`，502／403／429／5xx 或內容含「安全性」→暫停 3 分鐘，連續加倍最多 15 分；期間 `/api/mis` 回 502 加 `blocked:1`，`/api/quote` 不重試、持股提醒不打。狀態只在各 Worker 機器記憶體。
- `misBatch` 被擋不重試、不清憑證，每次逾時 10 秒；持股提醒共用 `misCookie`。`etf.py` 即時每批 1 次、逾時 20 秒、連 2 批失敗放棄。測試在 `worker_check.js`。
- 沒做的建議：第 1 輪預算縮到 150～180 秒、第 1 輪先抓權值股；`intraday.py` 收到 blocked 整輪改走備援。不建議：昨收先發布、同輪分段發布。
## 循環與速度
- 看門狗 `intradayYoung`：循環開始不到 40 分鐘不重啟。循環遇 index.html／worker.js 更新先跑固定檢查，沒過沿用上一版。
- 趨勢通道用 4 核心一起算（`analyze.py` 的 `channels_parallel()`），失敗自動退回一檔一檔算並印「通道平行計算失敗」。測試 `test_channel_parallel.py`。
- 本益比盤中只抓一次（`val_same_run()` 只認「盤中、同一天、滿 1,500 檔」的 `site/cache/val.json`）。測試 `test_val_once.py`。
- 每輪基準（12/23，加速前中位數約 9 分）：分析 258 秒、抓價 99、休息 90、ETF 44、建價 25、發布 14。再要省，剩抓價與固定休息，還沒跟他提過。
## 即時報價與美股最新一根
- `/api/quote` 沒命中快取：每 IP 每分鐘 240 次（回 429）。前端今天即時 K 棒帶 `p`＝來源的前一日收盤，最後一根漲跌幅用它（台美同）。
- `scripts/us_bar_guard.py`：平日美東 16:10 前不存當天那根。`us.yml` 手動「補日K空白日」填 `ALL`＝重抓最近 1 個月；還不一致用 `us_gapcheck.py` 查。
