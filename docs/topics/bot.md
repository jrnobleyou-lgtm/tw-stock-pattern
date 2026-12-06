# 主題：網站 AI 小助手（嫦伊／嫣紫）＋網站使用統計
11/29 上線。12/3 前原文 `docs/archive/archive_bot_1203b.md`（外觀尺寸、Gemini 參數、標記語法、警訊門檻全文）；更早 `archive_bot_1130.md`、`_1129`。
5日強勢族群（`g5`）見 `macd-strong-groups.md`；盤後融資判讀見 `margin-mkt.md`。

## 使用者已定
- 台股公開（每人每天聊天 10 次）；美股只有管理者能用（`m:"US"` 沒登入一律 401，一定保留）。
- 台股粉色嫦伊、美股紫色嫣紫；去背人形站右下，名牌兩行（「AI小助手」上、名字下）；點人物或 ✕ 開關。外觀已定，改前先看 archive。
- 全繁中、標資料日期、不給買賣建議；查不到寫「查不到」不補 0；禁用預測字眼（止跌、落底、反轉、看漲、可望、建議、支撐、壓力…）；盤後大綱全規則式不用 Gemini。
- Gemini 只用 `GEMINI_BOT_KEY`。月營收、重訊美股不做（按鈕隱藏）。
- 新增網站功能同步更新使用說明 `HELP`；新增族群補 emoji 表 `BOT_GEM`（對不上用 🏷️）。

## 程式位置
- 前端：`site/index.html` 最後的 IIFE（`#botb`／`#botp`；`__botSay`、`__botPlay`、`rich()` 只建文字節點只收 https）；圖 `site/bot-t*.webp`（嫦伊）、`bot-u*.webp`（嫣紫）（依動作分）。
- 後端：`site/worker.js` `botRoute`（`POST /api/bot`，body `{a,q,m}`）；美股讀 KV `site/data.js`、`site/idx.json`。
- 按鈕：`groups`／`close`（盤後大綱）／`focus`／`stock`／`botRevHi`／`botMops`／`g5` 用資料算；`news`／`chat` 用 Gemini（3.5-flash→flash-lite，429 立刻停）。
- 重訊分頁每頁法說 8＋其他 12，`botMops(d,env,origin,page)`，`q`＝頁碼 0～30。強弱族群規則同前端 `swGroups`。新聞去重 `botDedup`（標題 2-gram ≥0.6）。
- 盤後大綱 `botIdx`／`botTrend`：ZigZag 門檻加權／那指 5%、櫃買／費半 7%（<65 根寫「資料不足」）；均線 5～240，總結只講 20 日以上且距離 ≤3%；接近交叉寫「尚未發生」；週五加對比上週五。
- 聊天 `botSysChat`（300 字內、逾時 15 秒、不輸出網址）；訪客輸出經 `botClean`，錯誤不顯示內部原因。

- 12/5「👥 自選集保大戶」（`showTdcc`，純前端，不呼叫後端；美股不顯示）：讀 `/tdcc_big.json`＋瀏覽器 `fav_TW`，增加紅▲／減少綠▼／持平、同族群放一起，附「📋 一鍵複製」（純文字）。族群名膠囊（`a.sk.gp[title="開族群頁"]`）台股亮藍、美股玫瑰粉，與個股名稱底色分開。

## 限流與統計（Durable Object `Quota`，數字在 `BOT_LIM`）
- 每人每分 20 次；聊天每人每分 2、每天 10；全站聊天每天 300；新聞 AI 全站每天 100；Gemini 429 旗標 15 分；管理者不限流。
- 訪客只存當天加鹽 SHA-256 前 16 碼，不存 IP。設定頁統計分「訪客」「我自己（台股／美股）」（DO 鍵 `act:*`、`me:act:*`、`usme:act:*`）。
- 「標記這台裝置為我自己」設 cookie `bot_me=1`（一年，只影響統計）；使用者 11/30 已在電腦與手機標記。
- 公開 `GET /api/bot-daily?d=YYYY-MM-DD`（不給 d＝昨天），07:47 日報第 5c 步讀。設定頁最上面「小模型對帳」表 `shadowCardHtml`。

## 網站使用統計（11/30）
- 後端 `trackRoute`／`siteStatsHtml`（`site/worker.js`），DO 鍵 `t:<事件>:<v訪客|m我自己>:<鍵>`，`t:uv:*` 當天不重複人數；每天全站上限 30000 次；事件白名單＋鍵格式過濾。
- 「我自己」＝管理者登入或 `bot_me=1`。**新增篩選鈕要在 worker 的 `TRK_FN` 補中文名**。前端 `trk()`／`trkPage()`（見 frontend.md）。

## 測試
- 預覽 `scripts/bot_preview.mjs`（用法在檔頭）；固定檢查 `scripts/tests/test_bot_trend.py`＋`bot_trend_check.mjs`。
- 離線測 Gemini：`NODE_USE_ENV_PROXY=1 NODE_EXTRA_CA_CERTS=/root/.ccr/ca-bundle.crt`，key 給 dummy。

## 待辦
1. 限流雲端測不到（出口 IP 會變）：請使用者用沒登入的無痕視窗連點 25 次，確認跳「你點得太快了」。
2. 使用者還沒實測：美股嫣紫、Gemini 新聞重點與自由提問、點個股／族群跳頁；美股盤後大綱未用真資料驗證。
3. 新聞去重效果小，看使用者意見再調。之後再說：付費牆過濾、法說提醒、綠幕待機圖 `05_idle_green.gif`（要先去背）。
- 12/3 手機版對話框捲動出現白畫面（iOS 毛玻璃＋內部捲動）：≤640px 拿掉 `backdrop-filter`、底色改不透明（台股白→粉、美股白→淡紫）、`#botm` 加 `overscroll-behavior:contain`＋`translateZ(0)`（main `e224aba`）。**待使用者用 iPhone 捲動確認**；還白就換更保守做法。
- **12/6 族群／全市場排名（`botRankParse`／`botRankText`，worker.js；待使用者確認後推 main）**：聊天問「某族群最強前 N／外資買最多／這週…」→ 程式用 data.js 的 `w5`（近 5 日漲幅）、`iv`（法人近 5 日合計，張）、`ir`（占量）直接排名，動作改記成 `rank`（不算聊天額度、不呼叫 AI）。族群名由程式對 `d.groups`；多個對到→請使用者說完整名稱；對不到→「查不到」＋最接近 3 個。「這週」一律說「近 5 個交易日」；法人日期來自 `data.js` 的 `ivd`（analyze.py 新增，沒有時寫「日期查不到」）。族群成交值 ≥1000 萬、全市場 ≥5000 萬；美股只排漲幅、問法人回「沒有法人資料」。Opus 顧問 12/6 看過設計（原建議另產 inst5.json，查到 iv 已在 data.js 就不需要）。
- **12/6「有推薦的股票嗎」（`botRecoParse`／`botRecoText`，待使用者確認後與排名功能一起推 main）**：只給硬數據，不推薦個股（防法規風險）。回答＝AI 1～2 句開場（不給它任何股票資料；出現 `BOT_BAD` 預測／推薦字眼、代號或超過 140 字就改用固定開場）＋全市場近 5 日漲幅前 10＋三大法人近 5 日買超金額前 5（美股只有漲幅）＋程式固定免責聲明（`BOT_DISC`）。使用者堅持要推薦也是同一個回答。單股「可以買嗎」仍走一般聊天（提示詞已禁買賣判斷）。算聊天額度（有用到 AI）；AI 失敗改固定開場。
- **12/6 踩的坑（推薦開場白）**：Gemini 3.5 在 `max_tokens` 太小（300）時會把英文思考過程（`Check constraints: Tone: Friendly…`）當答案吐出，還被 `botGemini` 加上「…（內容太長，後面被截掉）」；而我原本的過濾把「不能推薦」這種正確句型也擋掉。已改 `botOpenOk`（全中文、15～140 字、要有「不能／無法」、不含英文單字／星號／冒號／截斷字樣，否定用法不算違規）、max 900。**以後任何「讓 AI 只寫一兩句」的地方都要加這種驗證，不能只擋壞字。**
