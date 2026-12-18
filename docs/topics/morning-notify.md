# 主題：早盤提醒與盤中對照通知（12/17 上線，Telegram）
全部在 `site/worker.js`（Worker 每分鐘排程 `scheduled()` 的 `Promise.all` 裡）。固定檢查：`scripts/tests/rot_morning_check.mjs`、`rot_mid_check.mjs`、`rot_us_check.mjs`、`split_ext_check.mjs`（全假資料、不連網）。
## 台股（桃奈，台灣平日）
- **08:50–09:30 早盤提醒** `rotMorning()`→`rotMorningFull()`，合併一則、條列式（`rotBl`／`rotBul` 每項不從中間斷行）：①首頁「盤後一眼看懂」內容：籌碼只留外資台指期（使用者 12/17：三大法人不要）＋融資餘額與維持率、匯率・原油・美債（`macroItems()`，同 `/api/macro`）、強弱族群（`rotStrongLines`）。
- 早盤續：②海外行情：費半收盤、日經225、韓國綜合盤中（`rotGlobalLines`，上游網址在機密 `GLB_CFG`／`SRC_CHART`）；③五國聰明錢 NO.1＋候選 2～5＋重點提醒（`rotMorningText`，讀 KV `site/rot.json`）。同一版五國資料只發一次（休市不發），送失敗下一分鐘補。
- **09:30–09:45 盤中對照** `rotMid()`：候選（儀表板前 5 名）有進盤中強勢榜（6 成上漲、平均漲幅 ≥ +2%）→「✅ NO.幾 已轉強」；強勢但非候選另列「非候選族群但盤中強勢」；都沒對上寫「今天候選族群都還沒轉強」。盤中資料日不是今天（休市）不發。
## 美股（嫣紫，美東時間，冬令夏令用 `America/New_York` 自動換算）
- `rotUs()`：美東平日 **09:20**（台灣冬令 22:20／夏令 21:20）講一遍美股頁「盤後一眼看懂」（6 張卡＋高收益債 OAS＋強弱族群）；美東 **10:00** 盤中對照（同台股邏輯，美股盤中資料不是今天就不發）。早盤遇美股休市日不會自動略過（已告知使用者，未處理）。
## 同日修的 SOXX 盤前框（`splitExt`）
- 正式盤開了以後，盤前漲跌改對「前一日收盤」（舊版對今天正式盤收盤，變成負的）。
## 待辦
- **使用者 12/17 決定要做**：美股早盤（美東 09:20）遇美股休市日自動略過（目前會用前一交易日資料照發）；做法：美東日期對照 NYSE 休市日表，或當天沒有開盤資料就不發。做完先給文字樣本、等「可以推」。
- 12/18 起看實際 Telegram 效果（鬧鐘已設）；蠢蠢欲動（要注意）段：使用者 12/17 決定回測有用才加，要加就一併放儀表板候選 2–5 下方、`rotation.py` 算 `watch` 欄位；回測至少要 20 個交易日（約 1 月初）。
## 待推 12/18（使用者已說「可以推」，等 13:50 後；工作分支 claude/vigilant-gates-ny43yt）
- `bc9358a` 早盤提醒海外行情拿掉國旗符號（Telegram 畫成字母方框）。
- `cb75650` 盤中對照（台 09:30／美 10:00）：候選未達標也列平均漲跌與上漲檔數（標「未達轉強」），並附當下盤中強弱族群快照（`rotStrongLines`），取代舊的「非候選族群但盤中強勢」。
- `0d13eb27` 盤中報價漲跌停鎖死沒成交（成交價、開盤價皆空）改用漲跌停價補（`intraday_carry.lock_price`），不再顯示「尚無成交」；循環日誌印「漲跌停鎖死補價 N 檔」。
- 推法：乾淨工作樹只 checkout `site/worker.js`、`scripts/intraday.py`、`scripts/intraday_carry.py`、`scripts/tests/rot_mid_check.mjs`、`scripts/tests/test_intraday_carry.py`、`docs/`；跑固定檢查後推。

