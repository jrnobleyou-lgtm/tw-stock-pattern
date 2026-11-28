# 網站小 AI 機器人（使用者 11/28 決定；第一版 11/28 已寫好上線，待使用者登入實測）

## 使用者已定
- 只給使用者自己用（登入管理者專區後才看得到、才打得到後端），好用再公開；第一版只做台股，美股第二版。
- 右下角小圓鈕，點開出對話框；**對話框要有可選的選項（按鈕）**，也能自己打字問。圖示由使用者請 GPT 做，圖片之後直接給我（沒給前先用暫時圖示）。
- 外觀先出 2～3 個原型截圖給他挑，選定才上線（CLAUDE.md prototype 規則）；上線前跑固定檢查＋ui_check，並在線上自己問一輪。
- 預設選項（先做這些）：今日強弱族群、個股狀態與型態（輸入代號）、當天新聞重點、**當天焦點個股（盤中要抓得到，用 `/api/mis` 現價與 `data.js` 的 `live`）**、**盤後大綱**（照使用者定案版：約 8 行族群資金＋3 行籌碼：外資／投信／自營＋台指期外資淨空；來源 `data.js` 的 `groups`、`inst`、`fut`；查不到寫「查不到」不補 0；不寫買賣建議）。
- 之後再做（他的 Grok 團隊痛點，網站有資料）：月營收創高清單、新聞去重／付費牆過濾、法說／重訊提醒。Grok 團隊自己的交稿、貼大群、寫 Google 文件流程我不碰（全文 `/root/.claude/uploads/...self-intro-for-claude.md` 只在 11/28 對話環境，已摘要於此）。

## 已備好
- Worker 機密 `GEMINI_BOT_KEY` 已設好（Cloudflare，11/28 查過名稱存在；使用者在 Google 新專案申請，額度與新聞整理分開）。
- 登入判斷：後端 `usAuthed(req, env)`（參考 `/api/alerts`，未登入回 401）；前端用 cookie `adm=1` 判斷是否顯示圓鈕。
- 資料：Worker 可 `fetch(origin + "/data.js")`（約 1.8MB，`window.DATA={...}`，欄位 `stocks`、`groups`、`inst`、`fut`、`index`；個股有 `state/sub/tags/close/chg/vol/r5`），記憶體快取約 60 秒；新聞 `/api/news`。
- 模型：Gemini（別用新聞整理的鑰匙）；回答要標資料日期、全繁體中文、不給買賣建議、只根據撈到的網站資料回答。

## 注意
- 做完要檢查美股頁不受影響（第一版美股不顯示圓鈕：`D.market==="US"` 隱藏）。
- 盤中 08:50–13:50 不推 main。

## 11/28 第一版做法（已推 main）
- 外觀：使用者選「暗紫毛玻璃＋紫黑髮圖」（動畫圖 `site/bot-1～4.webp`＝睜眼張嘴／眨眼／微笑／揮手，裁自使用者 11/28 給的 `ai_assistant_character_pack.zip`，192px）；圓鈕在右下、回頂端鈕上方，輕微動畫（浮動、星星閃、回答時跳動；`prefers-reduced-motion` 不動）。程式在 `site/index.html` 最後的 IIFE（`#botb`／`#botp`）。
- 後端：`site/worker.js` 的 `botRoute`（`POST /api/bot`，body `{a,q}`，未登入 401）。`a`＝`groups`／`close`／`focus`／`stock`（用資料算，不靠 AI）、`news`／`chat`（Gemini，`GEMINI_BOT_KEY`，先 gemini-3.5-flash、失敗換 flash-lite，OpenAI 相容端點，各 20 秒）。資料從 `origin/data.js` 讀（快取 60 秒）。
- 離線測試：把 worker.js 載進 node，用線上 data.js 跑 `botStrong/botClose/botFocusTxt/botStockTxt`，再用 Playwright 攔截 `/api/bot` 看畫面（我沒有管理者密碼，**Gemini 與登入實測要使用者做**）。
- 動畫（11/28 已做）：圓鈕自動眨眼（每 2.5～5 秒）、回答中張嘴／微笑輪流、打開面板揮手 1.4 秒；`prefers-reduced-motion` 不動。包內還有 `05_idle_green.gif`（綠幕待機 3 秒）沒用上，要用得先去背。
- 待辦：①使用者登入實測各按鈕與自由提問；②（動畫圖已換上）；③第二版：美股、月營收創高清單、新聞去重／付費牆、法說／重訊提醒。

## 11/28 改版（使用者追加，已推 main）
- 使用者要「去背的人形、不要圓框」：現在是右下角直接站一個人（`site/bot-t1～4.webp` 粉色＝台股、`site/bot-u1～4.webp` 黑色＝美股，各 4 張：睜眼張嘴／眨眼／微笑／揮手；來源 `pink_ai_assistant_pack.zip`、`ai_assistant_character_pack.zip`）。面板開著時人物仍在下方，點人物或 ✕ 開關。
- **美股也有機器人了**（使用者 11/28：粉色台股、黑色美股）：前端用 `D.market` 選圖（網址要絕對路徑 `/bot-u1.webp`，因美股頁在 `/admin/`）；`POST /api/bot` 帶 `m:"US"` 時資料改讀 KV `site/data.js`；美股沒有新聞與籌碼，相關按鈕／段落略過，成交值單位「億美元」。
- 美股頁要等 `us.yml` 跑完才會帶新版；我沒有管理者密碼，登入後的實測（含 Gemini）要使用者做。

## 11/28 最終外觀（使用者選定，已推 main）
- 小視窗：台股淡粉底深莓紅字（class `tw`）、美股淡紫白底深紫字（`us`）；字 15px 粗體；字體 **BIZ UDPGothic**（Google Fonts，用 `<link>` 載入，載不到退 Noto Sans TC；缺點：標點是日式半形）。
- emoji：日期📅、強勢🔥、弱勢🧊、成交值💰、籌碼🏦、外資🌏／投信🏦／自營🧾、台指期📊、個股🔎、新聞📰；個股行 📈／📉；**每個族群用自己的 emoji**（worker 的 `BOT_GEM` 關鍵字表，38 個台股族群都對得上，對不上用 🏷️；新增族群要補表）。
- 待機動作：浮動＋微搖、眨眼、每 7～14 秒隨機揮手或微笑、回答時說話。
- 11/28 晚追加：閒置半透明 50%（碰到／開啟／揮手時不透明）、人物 102×108；手機（≤640px）小視窗左右各留 6px、從頂端填滿，鍵盤出現時用 `visualViewport` 縮到鍵盤上方；點空白處或 ✕ 關閉；按指令或送出後捲到「回答第一行」而不是最底。`/api/bot` 讀 data.js 改用 `env.ASSETS`（wrangler.jsonc `assets.binding`），錯誤訊息後面附原因（只有登入者看得到）。
- 11/28 重點紅字（使用者選 1、2 都要、深紅）：worker 輸出標記 `⟦r|…⟧`紅（漲）、`⟦g|…⟧`綠（跌）、`⟦w|…⟧`警訊（深紅粗體＋黃底；族群中位數≤-3%、個股≤-5%、外資賣超≥100 億、台指期外資空單增加）、`⟦l|https網址|文字⟧`連結；Gemini 用 `**…**` 當紅字。前端 `rich()` 只建文字節點與 `<a rel=noopener>`（只收 https）。`botPlain()` 把標記去掉再餵 Gemini。
- 新聞重點修正：Gemini 輸出被截斷（思考字數也算在 max_tokens 內）→ 改 `max_tokens 6000`＋`reasoning_effort:low`；整理 5～8 點；結尾附「🔗新聞來源」連結（最多 12 則）；個股的近期新聞標題也可點。台指期說法改成「空單增加／減少 N 口」。
- 離線測 Gemini：node 要 `NODE_USE_ENV_PROXY=1 NODE_EXTRA_CA_CERTS=/root/.ccr/ca-bundle.crt`，key 給 dummy（代理會換成真的）。

## ★ 接下來要做（使用者 11/28 說「1.都做」，新對話從這裡開始）
共通規則：**每項都先做原型截圖給使用者看，等他說「推」才推 main**（CLAUDE.md 11/28 新規則）；看得到的改動只推他確認過的；台股做完要同回合對照美股（月營收／重訊美股不做，美股隱藏該按鈕）。預覽工具：`scripts/bot_preview.mjs`（用法寫在檔頭，不用登入就能截手機寬度圖）。推完等部署、再跑美股更新（`us.yml` workflow_dispatch，約 25 分），用 `PushNotification` 通知使用者。
1. **月營收創高清單**（新按鈕「📈 月營收創高」，只台股）：資料＝個股 `s.tags`（字串，含「月營收創新高」「年增新高」）；列成交值前 15 檔，每行「📈 代號 名稱（膠囊可點）　收盤　漲跌　月營收年增…」，不用 AI；欄位若網站有月營收數字（`docs/topics/news-finance.md` 的月營收檔）再補年增率。查不到寫「查不到」。
2. **重訊提醒**（新按鈕，名稱待定：「今天有重訊」或「最新重訊」，看 `news-data` 分支 `mops.json` 與 `meta.mops.check`；規則：「今天有重訊」＝上一交易日 13:30 後、連續重複只算第一次，見 news-finance.md）：先讀 `scripts/mops.py` 與 `mops.json` 格式，Worker 用 `botNews` 同一種方式從 `raw.githubusercontent.com/jrnobleyou-lgtm/tw-stock-pattern/news-data/mops.json` 讀；列代號＋名稱（可點）＋重訊標題＋時間。法說會單獨一組。
3. **新聞去重**：`botNewsDigest`（worker.js）把要給 Gemini 的新聞先去重——標題正規化（去標點空白、全形半形）後 2-gram 相似度 ≥0.6 視為同一則，只留來源最可靠（經濟日報／工商時報／鉅亨優先於轉載）的一則；付費牆文章（標題含「會員」「付費」「訂閱」或內文被截）降權。完成後用 `bot_preview.mjs tw 4` 對照前後。
- 目前上線但**使用者還沒實測**：登入後各按鈕（台股／美股）、美股頁黑色機器人、點個股開 K 線、點族群開族群頁、Gemini 整理（新聞重點、自由提問）。美股更新（觸發於台灣 19:14）完成後 PushNotification 提醒；使用者實測有問題會截圖。
- 外觀已定：台股粉（淡粉底深莓紅字、粉紅膠囊白字）、美股紫（淡紫底深紫字、中紫膠囊白字）、連結黃字深色膠囊（僅新聞來源）、BIZ UDPGothic 字體、emoji 規則見上節；族群 emoji 表 `BOT_GEM`（worker.js），新增族群要補。
- 通知：使用者 11/28 同意手機推播（長工作做完、需要他回答才推），已寫進 CLAUDE.md。

## 11/28 晚：三項新功能原型已做完（在工作分支 `claude/monthly-revenue-record-list-1tyxpt`，**使用者 11/28 說「都做完再一起推」，還沒推 main**）
- 📈月營收創高（`botRevHi`＋`botFin` 讀 `/f/<代號>.json`）、📢最新重訊（`botMops`，讀 news-data `mops.json`，法說會單獨一組、略過注意／處置公告）、新聞去重（`botDedup`：標題 2-gram ≥0.6 同檔視為同則，留來源／無付費牆分數最高者）。美股不顯示前兩個按鈕。預覽 `bot_preview.mjs tw 5／6`。
- 推 main 前還要：固定檢查、ui_check、使用者看過新聞去重（原型只去掉 1 則，效果小）；推完觸發 `us.yml`。
- 11/28 追加（已推 main）：盤後大綱最上面加「大盤分析（當日 K 線）」（`botIdx`／`botIdxLines`，規則式不用 AI：K 線型態、吞噬／孕線、均線、新高低、量能、近 5／20 日）；台股加權＋櫃買、美股那斯達克＋費半（使用者選；指數名稱是膠囊，標記 `⟦i|代號|名稱⟧` → `#i-代號` 開指數 K 線；美股讀 KV `site/idx.json`）。ESC：小視窗開著先關小視窗（K 線視窗開著時仍先關 K 線）；點 K 線視窗的 ✕／空白只關 K 線、機器人視窗保留。
- 11/28 命名（使用者）：台股粉色＝嫦伊、美股紫色＝嫣紫（`site/index.html` 機器人 IIFE 的 `NM`，視窗標題、圓鈕提示、第一句問候）。已存工作分支，等使用者看過截圖、與其他調整一起推 main。
- 11/28 晚 盤後大綱改版（Opus 顧問設計，使用者 1 可以、開高低收要留、週五要對比上週五）：全部規則式不用 Gemini。版面＝日期→一句總結（兩指數相對 20／60 日線＋反彈幅度＋外資／期貨）→【大盤走勢】每指數 6 行（行情、開高低收、今天 K 線＋量、🧭走勢階段、📍位置、📏均線）＋週五才有的 📆本週對比上週五→族群資金 8 行＋一句統計→籌碼。走勢階段（`botTrend`，收盤價、60 日、ZigZag 門檻加權／那指 5%、櫃買／費半 7%）：下跌中／空頭排列中的反彈／上漲中接近前高／上漲後拉回／盤整／方向不明；K 線不到 65 根或日期不符寫「資料不足」。禁用預測字眼（止跌、落底、反轉、看漲、可望、建議、支撐、壓力…），固定檢查 `scripts/tests/test_bot_trend.py`＋`bot_trend_check.mjs`（5 組假 K 線）。美股：那指＋費半，無籌碼，總結句加「費半近 20 日比那指多／少 X 個百分點」（尚無真實美股資料驗證，等明天 us.yml 重跑後看）。盤後大綱是按按鈕時才算，只改 worker 即生效。**已存工作分支、使用者看過截圖後與命名一起推 main。**
