# 主題：Telegram 日報／盤後籌碼版面、大盤週月 KD（12/9～12/17 合併，都已上 main）
原文（hold-fmt、kd-report、hdr-tg-1211、chg-1216、intraday-carry-1217）在 `docs/archive/archive_topics_1217.md`。持股警示基本運作見 `hold-alert.md`。
程式都在 `site/worker.js`：`holdReport`、`holdChips`、`holdInsight`、`holdNews`、`usHoldNews`、`usReport`。
## 版面（只有 Telegram 版 `rich=false`；網頁小助手 `rich=true` 不套）
- 每檔一個引用框（`⟦q⟧…⟦/q⟧`→blockquote）、框間 `HOLD_SEP`、股名粗體 `⟦b|…⟧`；紅綠色塊（`holdBar`）只放每檔第一行。框的顏色由 Telegram 決定，改不了。
- `tgSend` 超過 3600 字分段；切在框中間要補 `⟦/q⟧`／`⟦q⟧`，否則 Telegram 回 400、整份沒送（KV `hold/fail`）。**新版面一定用 40 檔長訊息測分段。**
- 盤後籌碼每檔拆短行（量比＋5日／比大盤強弱／外資投信／自營／近5日法人占量／千張大戶／股東人數），「小結論」放框外；股價前寫「收盤」；贏輸跟加權比（上櫃跟櫃買）。
- 不尋常數字粗體門檻：連買賣≥3天、占量≥5%、千張週增減≥1、股東增減≥1%、量比≥1.5 或≤0.6、贏輸≥5%、單日≥5%。
- 最後「📌 外資連買／連賣總結」：外資連 ≥2 天的持股，括弧寫天數；外資投信同向寫「土洋同買／賣 N 天」（取較短者），否則投信連 ≥2 天才寫；天數多的在前；名稱補全形空白到 4 字。美股不做（沒法人資料）。
- AI 個股看法（`holdInsight`）：容許「代號 股名｜」；比對 `BOT_BAD` 前先用 `SYN` 把支撐／壓力等換成近義字，真正像建議的字照丟。AI 忙碌先發「請稍等」、`holdAiTry` 重試。
- 小助手「📨 也發到 Telegram」：台股重新產生（`?kind=ins&send=1`，10 分鐘內不重算 AI），美股送存好的文字。
## 新聞
- 台股收盤日報只放當天新聞（`holdNews(codes,true)`），跳過非主角 `m=0`；美股日報附 24 小時內有 AI 判讀的新聞（每檔≤2 則）；槓桿／反向 ETF 用原股新聞（`usUndOf`，見 `us-lev-etf.md`）。
## 大盤週月 KD（台股盤後籌碼與收盤日報最前面：加權、櫃買；美股收盤日報：費半、納指）
- KD 9,3,3，和前端 `calcKD` 相同（固定檢查比對）。函式 `kdAgg`、`kdCalc`、`kdWord`、`kdLine`、`kdTitle`（週五收盤後寫「週 K 已收線」、月底最後交易日才寫月 K 收線）、`holdKdLoad`（data.js 指數日 K＋當天收盤）、`usKdLoad`（12/17 起抓日線自己合成週月，機密 `SRC_CHART`；失敗整段不顯示、不影響日報）。
- 12/17 加箭頭 `kdArrow`：K、D 各標 ↑↓→，對比昨天同一組週月值（差 <0.05 為 →）；週、月各一行（手機不跨行）。
- 12/30 月 KD 下面加兩行月線（`maLine`，台股加權、櫃買與美股費半、納指同一套）：「今日月線下彎｜收盤在月線上方 1.2%」「隔日扣抵 41,252，預計偏下彎」。方向跟 5 個交易日前比、差 <0.1% 走平（同 `botTrend`，固定檢查比對）；隔日＝今天收盤比扣抵值高或低，1% 以內寫「接近走平」。
- 12/31 盤中 `data.js` 的指數日 K 不含當天，13:40 會少算今天：`holdKdBuild` 補上今天收盤（`holdIxShut`），抓不到就標「資料到 M/D」。
## 其他推播（12/16～12/17）
- 台股 12:10 午間、13:40 收盤日報與美股收盤日報最後加「🏆 近 5 日強勢族群」（`holdG5Load`／`usG5Load`＋`botStrong5`，只 Telegram）；台股午間另加當日強弱族群（`holdSTxt`）。
- 美股午間提醒（美東 13:00，提早收盤日改收盤前 2 小時；`usMidDue`／`usMidText`，KV `holdus:mid:<美東日>`；12/17 已確認收到）。
- 盤中持股通知（桃奈／嫣紫）現價後加「（今日 ±x.xx%）」（`holdTick`／`holdTickUS`）。
## 固定檢查
- `scripts/tests/kd_report_check.mjs`（由 `test_kd_report.py` 呼叫；假資料含 40 檔分段、色塊只第一行、小結論在框外）；`scripts/tests/worker_check.js`（午間提醒、看門狗）。
