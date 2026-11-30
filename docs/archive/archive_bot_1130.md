# 封存：topics/bot.md 11/30 濃縮前原文（濃縮版只留現行規則，細節在此）

# 主題：網站 AI 小助手（嫦伊／嫣紫）
11/29 已上線（86f15a7）。11/28～29 做法、改版流水帳、外觀細節原文見 `docs/archive/archive_bot_1129.md`。

## 使用者已定
- 台股公開（每人每天聊天 10 次），美股仍要登入（`m:"US"` 沒登入一律 401，一定要保留）。
- 台股粉色＝嫦伊、美股紫色＝嫣紫；去背人形站右下（頭上標籤「AI小助手」），點人物或 ✕ 開關。
- 盤後大綱全規則式不用 Gemini、不寫買賣建議；查不到寫「查不到」不補 0；禁用預測字眼（止跌、落底、反轉、看漲、可望、建議、支撐、壓力…）。
- 回答標資料日期、全繁中、不給買賣建議；Gemini 只用 `GEMINI_BOT_KEY`（不用新聞整理的鑰匙）。
- 看得到的改動先原型截圖，使用者說「推」才推 main；台股做完同回合對照美股（月營收、重訊美股不做，按鈕隱藏）。
- 新增網站功能要同步更新使用說明 `HELP`；新增族群要補 emoji 表 `BOT_GEM`（對不上用 🏷️）。

## 程式位置
- 前端：`site/index.html` 最後的 IIFE（`#botb`／`#botp`，名字 `NM`）；圖 `site/bot-t1～4.webp`（台）、`bot-u1～4.webp`（美，絕對路徑）。
- 後端：`site/worker.js` `botRoute`（`POST /api/bot`，body `{a,q,m}`）；data.js 由 `env.ASSETS` 讀，美股讀 KV `site/data.js`、`site/idx.json`。
- 按鈕：`groups`／`close`（盤後大綱）／`focus`／`stock`／月營收創高 `botRevHi`／最新重訊 `botMops`（news-data `mops.json`）用資料算；`news`／`chat` 用 Gemini（3.5-flash→flash-lite，429 立刻停）。
- 重訊分頁（11/29）：每頁 法說 8＋其他 12＝20 檔，標題寫「本次列出 N 檔／累計／共」，最後 `⟦m|mops|頁|看更多⟧` 按鈕（前端 `window.__botGo`）；後端 `botMops(d,env,origin,page)`，請求 `q`＝頁碼（0～30）。
- 強弱族群（11/29）：強勢＝6 成上漲＋中位數>0＋平均 ≥+2%，依平均排序、顯示平均（中位寫括號）；弱勢維持中位數。台股前端 `swGroups` 同步。
- 新聞去重 `botDedup`（標題 2-gram ≥0.6 視為同則，留來源可靠、無付費牆者）。
- 盤後大綱：`botIdx`／`botTrend`（ZigZag 門檻加權／那指 5%、櫃買／費半 7%；K 線 <65 根寫「資料不足」）；均線 5／10／20／60／120／240，總結只講 20 日以上且距離 ≤3% 的；週五加對比上週五。
- Gemini：新聞 `max_tokens 6000`＋`reasoning_effort:low`、整理 5～8 點附來源連結（最多 12 則）；聊天 `botSysChat`（一般問題可答、不輸出網址、300 字內、`max_tokens` 2500、逾時 15 秒）；訪客看到的 AI 輸出經 `botClean` 去標記與網址，錯誤不顯示內部原因。
- 標記：`⟦r|⟧`紅 `⟦g|⟧`綠 `⟦w|⟧`警訊 `⟦l|網址|字⟧` `⟦i|代號|名⟧` `⟦p|頁|字⟧`；前端 `rich()` 只建文字節點、只收 https。
- 警訊門檻：族群中位數 ≤-3%、個股 ≤-5%、外資賣超 ≥100 億、台指期外資空單增加。

## 外觀（使用者選定）
- 台股淡粉底深莓紅字（`tw`）、美股淡紫底深紫字（`us`）；15px 粗體 BIZ UDPGothic（載不到退 Noto Sans TC）；人物 102×108、閒置半透明 50%；族群／項目 emoji 規則見 archive。
- 手機 ≤640px 小視窗左右留 6px、鍵盤出現用 `visualViewport` 縮；ESC 先關 K 線再關小視窗；底部固定免責聲明。

## 限流與統計（Durable Object `Quota`，數字在 `BOT_LIM`）
- 每人每分 20 次；聊天每人每分 2、每天 10；全站聊天每天 300；新聞 AI 整理全站每天 100；Gemini 429 旗標 15 分。
- 新聞重點共用快取：盤中 10 分、收盤後 60 分。訪客只存當天加鹽 SHA-256 前 16 碼，不存 IP；管理者不限流。
- 統計：設定頁「小助手使用統計（最近 14 天）」、公開 `GET /api/bot-daily?d=YYYY-MM-DD`（不給 d＝昨天）；07:47 日報第 5c 步讀它。

## 測試
- 預覽：`scripts/bot_preview.mjs`（用法在檔頭，免登入截手機寬）；固定檢查 `scripts/tests/test_bot_trend.py`＋`bot_trend_check.mjs`。
- 離線測 Gemini：`NODE_USE_ENV_PROXY=1 NODE_EXTRA_CA_CERTS=/root/.ccr/ca-bundle.crt`，key 給 dummy。

## 待辦
1. 限流在雲端連點沒擋到（出口 IP 會變）：請使用者用自己手機／電腦連點 25 次，確認跳「你點得太快了」。
2. 使用者還沒實測：美股紫色嫣紫（要等 `us.yml` 跑完）、Gemini 新聞重點與自由提問、點個股／族群跳頁；美股盤後大綱還沒用真資料驗證。
3. 新聞去重原型只去掉 1 則、效果小，之後看使用者意見再調。
4. 之後再說：Grok 團隊痛點（月營收創高、重訊已做）裡的付費牆過濾加強、法說提醒；包內綠幕待機圖 `05_idle_green.gif` 未用（要先去背）。
- 盤後大綱均線（11/29）：`botTrend` 的 `SL`（月／季／半年／年線各自向上／向下／走平）、`CR`（近 10 日黃金／死亡交叉）、`AP`（差距 ≤1.5% 且縮小＝接近交叉，寫「尚未發生」）；輸出 🔀 行與總結句；固定檢查在 `bot_trend_check.mjs`。
- 外觀（11/29）：閒置半透明 50% 只在手機（≤900px）；電腦版不透明（`@media(min-width:901px){#botb{opacity:1}}`）。
- 11/29 晚：名牌改兩行（「AI小助手」白字在上、名字在下，不超出人物）；對話泡 `__botSay`；「使用說明」播放大鏡動畫 `bot-t-help1-5.webp`（桃奈專用）、「查個股」借 focus 放大鏡，皆 `__botPlay` 約 2 秒。
- 11/29 深夜：設定頁統計改「訪客」「我自己（台股）」「我自己（美股）」分列對比（DO 鍵 `me:act:*`、`usme:act:*`、`act:*`＝訪客；11/29 以前只有總數 `admin`，顯示「未分功能」）；按鈕「標記這台裝置為我自己」設 cookie `bot_me=1`（一年，只算統計，不給權限、限流照樣）。美股小助手只有管理者能用。設定頁最上面新增「小模型對帳」表格（`shadowCardHtml`，資料 news-data `daily.json`／`meta.json` 的 shadow）。
