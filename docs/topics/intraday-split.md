# 主題：盤中價登入／公開分流（12/25 使用者說「直接改」；進行中，還沒測、還沒上線）
## 使用者要什麼
- 沒登入的人一律看備援價（約晚 20 分）；登入（管理者）才看主來源的即時價。公開的程式、註解、文件、commit 用中性說法，不寫來源名稱、網址、抓取細節，也不寫不實說明；細節在記憶 `intraday-source-facts`。
- 做完要：固定檢查全過 → 登入／沒登入截圖給他看 → 他說「可以推」才推 main。要趕在 **12/28（一）08:50 前**上線；12/28 14:40 有驗收鬧鐘。
## 已寫好（分支 `claude/practical-lovelace-fcirbr` 的 `site/worker.js`，只驗過語法）
- 主來源只由一個收集器取價：共用物件 `Quota` 名稱 `live` 的實例（`lvInit`／`lvOn`／`lvTake`／`alarm`／`lvOp`），`lvTick` 每分鐘叫醒。一次 8～40 檔依快慢調整、間隔 4 秒、對方拒絕停 15 分（三次停到隔天）、09:00～13:50、13:34 後補完一輪就停。
- `/api/live` 登入才給快照；`/api/quote` 台股走 `twQuote`；`/api/tx`、`/api/txh-live` 分流；`/api/mis` 已移除；備援 `bkOne`／`bkBatch`（一次 45 檔）／`bkQuote`／`bkIndex`。登入版回應一律 `private, no-store`、不進共用快取。
- 持股提醒 `holdQuotesLv` 經收集器；`rotMid`、`holdG5Load` 用 `lvData` 套即時價（不可改到 `botData` 原本那份，訪客也在用）；看門狗改 09:40–13:50。
## 還沒做（照順序）
1. **測試**：舊的 `worker_check.js`（`misChannel`／`misBatch`／熔斷那幾段）、`tx_check.js` 要改；`worker_auth_check.js` 加 `/api/live`。新增 `live_check.js`（假時鐘快轉一天：快、慢、沒回應、被拒、休市、收盤後不問、訪客拿不到即時價、`lvMerge` 不改原物件），掛進 `test_worker.py`。
2. **`scripts/exref.py`**：備援的昨收沒扣除權息。上市用官方開放資料 `TWT48U_ALL` 算參考價＝（前收－現金＋認購率×認購價）÷（1＋配股率＋認購率），上櫃用 `data/pending_ex.csv` 的 k；停牌多日後跳空超過 10.5% 用開盤價當參考。
3. **`intraday.py`**：只用 `/api/mis2`（一次 45 檔），昨收用自己的歷史 × k；`etf.py live()` 同樣改。**`intraday_loop.sh`**：09:21 開始、14:03 結束、10:05 後連 10 輪沒資料才算休市。
4. **`analyze.py`** 輸出 `site/ll.json`：`{"d":日期,"n":近5日均成交值≥1,000萬的檔數,"l":"t2330,o6488,…"}`（t 上市、o 上櫃，全部股票依均成交值大到小）；`.gitignore` 加這個檔。
5. **`index.html`**：登入且台股才每 45 秒取 `/api/live`，照 `lvStock` 就地改個股的 close／pc／chg／vol／r5／w5（留原值，每次從原值算），再重畫首頁；`D.live.hms`≥13:30 或官方資料到了就不套。`pollIdx` 收盤後不再每 10 秒問大盤（台指期照舊）。
6. **機密設定 `LIVE_CFG`**（推之前用 Cloudflare API 設好；沒設＝全部走備援）：JSON `u`、`h`、`ix`、`tx{u,h}`，值見記憶。
7. `/api/alerts` 加一條：收集器停擺時提醒他目前是備援價。`ui_check.js`、`mp-code-review`、截圖。
8. 推完用 KV `live/test` 寫一個新字串試跑，看 KV `live/result`，看完刪掉兩個鍵；請他刪這條工作分支。
## 已查證，不用重查
- 備援收盤價：上櫃 871 檔全部等於官方；上市有 90 檔和網站不同，疑似網站把委買價當收盤，等 12/24 官方資料出來對答案。備援 `interval=1d&range=1d` 每檔 1.3KB，全市場約 25 秒。
- 共用物件免費上限每天 13,000 GB-s，估用約 2,200；一次執行最多 50 個對外請求。
## 要問他的
- 既有錯誤：上市股除權息當天，`exadj.py` 把當天收盤當參考價（12/21～12/23 有 8 檔，例 5434 應約 416.75 存成 397），週日才修正。建議用第 2 點的公式一起修。
- 告知即可：電金強弱的即時棒沒有備援，改成登入才有；ETF 專區登入也是備援價（點開單檔才即時）。
