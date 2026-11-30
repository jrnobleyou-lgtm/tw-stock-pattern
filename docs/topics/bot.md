# 主題：網站 AI 小助手（嫦伊／嫣紫）
11/29 上線。細節原文 `docs/archive/archive_bot_1130.md`；做法流水帳 `archive_bot_1129.md`。

## 使用者已定
- 台股公開（每人每天聊天 10 次）；美股只有管理者能用（`m:"US"` 沒登入一律 401，一定保留）。
- 台股粉色嫦伊、美股紫色嫣紫；去背人形站右下，名牌兩行（「AI小助手」上、名字下）；點人物或 ✕ 開關。
- 全繁中、標資料日期、不給買賣建議；查不到寫「查不到」不補 0；禁用預測字眼（止跌、落底、反轉、看漲、可望、建議、支撐、壓力…）；盤後大綱全規則式不用 Gemini。
- Gemini 只用 `GEMINI_BOT_KEY`。月營收、重訊美股不做（按鈕隱藏）。
- 新增網站功能同步更新使用說明 `HELP`；新增族群補 emoji 表 `BOT_GEM`（對不上用 🏷️）。

## 程式位置
- 前端：`site/index.html` 最後的 IIFE（`#botb`／`#botp`，名字 `NM`；對話泡 `__botSay`、動畫 `__botPlay`）；圖 `site/bot-t1～4.webp`、`bot-u1～4.webp`、`bot-t-help1-5.webp`。
- 後端：`site/worker.js` `botRoute`（`POST /api/bot`，body `{a,q,m}`）；美股讀 KV `site/data.js`、`site/idx.json`。
- 按鈕：`groups`／`close`（盤後大綱）／`focus`／`stock`／`botRevHi`／`botMops` 用資料算；`news`／`chat` 用 Gemini（3.5-flash→flash-lite，429 立刻停）。
- 重訊分頁：每頁法說 8＋其他 12，最後 `⟦m|mops|頁|看更多⟧`（前端 `window.__botGo`）；`botMops(d,env,origin,page)`，`q`＝頁碼 0～30。
- 強弱族群規則同前端 `swGroups`（見 frontend.md）。新聞去重 `botDedup`（標題 2-gram ≥0.6）。
- 盤後大綱 `botIdx`／`botTrend`：ZigZag 門檻加權／那指 5%、櫃買／費半 7%（<65 根寫「資料不足」）；均線 5～240，總結只講 20 日以上且距離 ≤3%；`SL` 均線方向、`CR` 近 10 日黃金／死亡交叉、`AP` 差距 ≤1.5% 且縮小＝接近交叉（寫「尚未發生」）；週五加對比上週五。
- Gemini：新聞 `max_tokens 6000`＋`reasoning_effort:low`，5～8 點附來源（最多 12 則）；聊天 `botSysChat`（300 字內、`max_tokens` 2500、逾時 15 秒、不輸出網址）；訪客輸出經 `botClean`，錯誤不顯示內部原因。
- 標記 `⟦r|⟧`紅 `⟦g|⟧`綠 `⟦w|⟧`警訊 `⟦l|網址|字⟧` `⟦i|代號|名⟧` `⟦p|頁|字⟧`；前端 `rich()` 只建文字節點、只收 https。
- 警訊門檻：族群中位數 ≤-3%、個股 ≤-5%、外資賣超 ≥100 億、台指期外資空單增加。

## 外觀（使用者選定）
- 台股淡粉底深莓紅字、美股淡紫底深紫字；15px 粗體 BIZ UDPGothic（退 Noto Sans TC）；人物 102×108；閒置半透明 50% 只在手機（≤900），電腦不透明。
- 手機 ≤640 左右留 6px、鍵盤用 `visualViewport` 縮；ESC 先關 K 線再關小視窗；底部固定免責聲明。

## 限流與統計（Durable Object `Quota`，數字在 `BOT_LIM`）
- 每人每分 20 次；聊天每人每分 2、每天 10；全站聊天每天 300；新聞 AI 全站每天 100；Gemini 429 旗標 15 分；管理者不限流。
- 新聞重點快取：盤中 10 分、收盤後 60 分。訪客只存當天加鹽 SHA-256 前 16 碼，不存 IP。
- 設定頁統計分「訪客」「我自己（台股／美股）」（DO 鍵 `act:*`、`me:act:*`、`usme:act:*`；11/29 以前只有總數）；「標記這台裝置為我自己」設 cookie `bot_me=1`（一年，只影響統計）。使用者 11/30 已在電腦與手機標記。
- 公開 `GET /api/bot-daily?d=YYYY-MM-DD`（不給 d＝昨天），07:47 日報第 5c 步讀。設定頁最上面「小模型對帳」表格 `shadowCardHtml`（news-data `daily.json`／`meta.json` 的 shadow）。

## 測試
- 預覽 `scripts/bot_preview.mjs`（用法在檔頭）；固定檢查 `scripts/tests/test_bot_trend.py`＋`bot_trend_check.mjs`。
- 離線測 Gemini：`NODE_USE_ENV_PROXY=1 NODE_EXTRA_CA_CERTS=/root/.ccr/ca-bundle.crt`，key 給 dummy。

## 待辦
1. 限流雲端測不到（出口 IP 會變）：請使用者用沒登入的無痕視窗連點 25 次，確認跳「你點得太快了」。
2. 使用者還沒實測：美股嫣紫、Gemini 新聞重點與自由提問、點個股／族群跳頁；美股盤後大綱未用真資料驗證。
3. 新聞去重效果小，看使用者意見再調。之後再說：付費牆過濾、法說提醒、綠幕待機圖 `05_idle_green.gif`（要先去背）。
- 11/30 網站使用統計（後端 `trackRoute`／`siteStatsHtml`，DO 鍵 `t:<事件>:<v訪客|m我自己>:<鍵>`，`t:uv:*` 當天不重複人數、表 `uvd`、`skn` 存代號→名稱；每天全站上限 30000 次；過濾：事件白名單＋鍵格式；`stats` 操作排除 `t:%`、`tstats` 專讀）。分我自己＝管理者登入或 `bot_me=1`；篩選鈕中文名在 worker 的 `TRK_FN`（新增篩選鈕要補）。近 7／30 天人數＝各天加總。
