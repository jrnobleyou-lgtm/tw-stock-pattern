# 封存：bot.md 11/29 濃縮前原文

11/29 濃縮時：11/28 第一版做法、去背人形改版、最終外觀、三項新功能原型、盤後大綱改版、公開版設計、置頂欄收合鈕選款等流水帳（都已於 11/29 推 main，86f15a7；11/29 查 origin/main 的 worker.js 已含 botRevHi／botMops／botDedup）縮成新版 bot.md 的「使用者已定／程式位置／外觀／限流與統計／測試／待辦」各節。
已完成的「推 main 後要做」清單、GitHub 帳號被標記無法推送的經過、圖檔來源 zip 名稱、emoji 對照（日期📅、強勢🔥、弱勢🧊、成交值💰、籌碼🏦、外資🌏／投信🏦／自營🧾、台指期📊、個股🔎、新聞📰、個股行📈／📉）、待機動作細節、置頂欄收合鈕（移到 frontend.md）只留在這裡。以下為濃縮前全文，供查證。

---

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
- 11/28 晚追加（使用者：現在台股都在年線附近，要看每天最靠近的線，不是只有 20／60）：均線改看 5／10／月線 20／季線 60／半年線 120／年線 240；📏行寫收盤在哪些線之上／之下，🎯行寫「最靠近的長期均線」（20 日以上）與另一側最近一條，總結句加「貼近年線（在收盤上方 0.9%）」（距離 ≤3% 才寫）。固定檢查已含 🎯 行。
- 11/28 晚追加：人物頭上加標籤「AI小助手　嫦伊／嫣紫」（`#botb .bn`，台股粉、美股紫膠囊）；視窗往上讓 26px（電腦 bottom 138px、手機高度 vh-148）。已存工作分支，等使用者看過與其他調整一起推。
- 11/28 晚追加（使用者）：①🎯最靠近的均線改成 6 條（5／10／月／季／半年／年線）全都算（只算月線以上被使用者否決），總結句仍只講 20 日以上且距離≤3% 的；②選項加「📖 使用說明」（固定文字 `HELP`，前端本機顯示、不呼叫後端；台股／美股兩版，新增網站功能時要同步更新 `HELP`）。已存工作分支，與命名、標籤、盤後大綱改版等一起等使用者確認後推 main。
- 11/28 晚追加（使用者）：使用說明裡網站頁面名稱要能點（新標記 `⟦p|頁面代碼|文字⟧`：home→#、scr、mix、etf、funds、myfav、mydraw、learn、st-<編碼後的狀態>、/admin/；點了先收起小視窗）＋加「五種型態」說明（轉強／弱轉強／型態好／盤整／走弱，各自連到該狀態頁，另連 #learn「什麼是股票型態」）。
## 11/28 深夜：台股小助手公開版（已寫好、本機測過，**還沒推 main**；使用者 11/28 同意：台股公開、美股仍要登入、聊天可回答一般問題、每人每天 10 次、設定頁加統計表、早上日報加統計、置頂欄收合鈕所有頁面都要）
- Opus 顧問設計：不用 KV 寫入額度、不用 Cache API（workers.dev 不適用）；全站一個 Durable Object `Quota`（SQLite，`site/worker.js` 的 `export class Quota`，綁定 `QUOTA`，`site/wrangler.jsonc` 加 `durable_objects`＋`migrations`〔new_sqlite_classes Quota〕；`wrangler deploy --dry-run` 驗過）。它管：每人每分鐘 20 次、聊天每人每分鐘 2 次／每天 10 次、全站聊天每天 300 次、新聞 AI 整理（快取沒命中）全站每天 100 次、使用統計（`stat` 表）、新聞重點共用快取（盤中 10 分／收盤後 60 分）、Gemini 429 旗標（15 分鐘，期間聊天回「額度用完」、新聞退回原始標題）。數字在 `BOT_LIM`，之後看統計再調。
- 訪客只存「當天加鹽 SHA-256 前 16 碼」不存 IP；管理者（cookie `us_auth` 驗證過）不限流、只計「我自己」。`botRoute`：`m:"US"` 沒登入一律 401（一定要保留）；訪客錯誤訊息不顯示內部原因；AI 輸出用 `botClean` 去掉 `⟦⟧` 標記與網址；聊天 system prompt `botSysChat`（一般問題也可答、不給買賣建議、不輸出網址、300 字內）；`botGemini` 遇 429 立刻停、逾時 15 秒、聊天 `max_tokens` 2500。按鈕結果用 isolate 記憶體 `botMemoize` 省 CPU。
- 設定頁新區塊「小助手使用統計（最近 14 天）」＝`botStatsHtml`；公開加總 API `GET /api/bot-daily?d=YYYY-MM-DD`（不給 d＝昨天；只有數字：visitors、uses、chat、chat_fail、news_ai、news_cache、blocked{…}、gemini_429、by_action、admin_uses）。前端：台股頁不再需要 adm=1 就顯示小助手（美股仍要）；視窗底部固定免責聲明一行。
- **推 main 後要做**：①看 Cloudflare 建置有沒有成功（第一次含 Durable Object 遷移；失敗就 `git revert` 設定檔那次並回報使用者）；②用沒登入的瀏覽器／curl 每個按鈕點一次、連點 25 次看 429、`/api/bot-daily?d=今天` 有數字；③**把每天 07:47 日報排程 `trig_01Uhcg4uxGQoczg7zAGxg21B` 的提示詞加一步**：curl `https://news-findstockpattern-swing-breakout.news-stockpatten.workers.dev/api/bot-daily`（昨天），報「小助手昨天：訪客 N、使用 N 次（聊天 N、新聞 AI N／快取 N）、被擋 N、Gemini 額度用完 N 次」，異常（被擋很多、429>0、chat_fail 多）第一行 ⚠️；④設定頁看統計表有沒有顯示。
- 置頂欄收合鈕（使用者要所有頁面都有）：已做 A／B／C 三款原型截圖給他挑（`/tmp` 暫存，不在 repo），**等使用者選定才寫進 index.html**；實作要點：`header` 是 sticky、`--hh` 由 ResizeObserver 更新（收合後自動跟著變）；收合狀態記 localStorage、`html.hc` 隱藏 header 子元素只留按鈕。
- 11/28 深夜：置頂欄收合鈕使用者選 **C 款＋紫色毛玻璃**，已寫進 `site/index.html`（`#hcb`，狀態記 localStorage `hdrc`，`html.hc`；展開高 192／手機 314px、收合 34px，`--hh` 自動跟著；所有頁面都有）。ui_check 跑完前不推。GitHub 帳號 11/28 晚被 GitHub 標記（橫幅：This account is flagged, and therefore cannot authorize a third party application），Claude 的推送被拒（403）；使用者要去 GitHub Support 申訴解除標記，解除前只能在對話的電腦裡存檔、不能推。
- **11/29 已推 main 上線**（86f15a7）：上面「推 main 後要做」①建置成功、②沒登入按鈕與美股 401 已測；限流連點沒在雲端測成功（出口 IP 會變），要使用者自己連點確認；07:47 日報已加 `/api/bot-daily` 第 5c 步。
