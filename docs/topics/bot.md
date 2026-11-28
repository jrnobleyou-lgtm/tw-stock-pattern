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
