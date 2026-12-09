# 12/10 第二次濃縮：主題檔濃縮前原文（整份照搬；美股代號已改泛稱）

## 原 docs/topics/us-news.md

# 主題：美股新聞系統（12/4 已上線、排程每 30 分自動跑）
- **鐵則（使用者 12/3）：美股的一切（標題、代號、判讀、來源、連結）不能印進公開紀錄、不能上傳成 artifact、不能寫進公開分支。** 所有美股新聞流程輸出一律 `> /dev/null 2>&1`，只看成功／失敗；內容只存 Cloudflare KV `state/us_news.json`，使用者登入管理者專區看（我登不進，驗證靠使用者截圖）。
- 程式：`scripts/us_news.py`（`prod` 模式＝正式版：讀 KV 舊資料→只抓／翻譯／判讀新文章→舊的保留 72 小時→單檔寫回；`us_news.mark_us`＝首／NG 標記）、`scripts/us_news_preview.py`（本機預覽）、`data/us_news_sources.json`（20 個來源可啟停）、`data/us_alias.json`（113 家公司對照）、測試 `scripts/tests/test_us_news.py`（27 項）。
- 流程：`.github/workflows/us_news.yml`（只有 workflow_dispatch，輸出全丟）；Worker `jobsAt` 每小時 **:10、:40** 觸發（Worker 每 10 分才醒，寫 :15 會永遠對不上，12/4 踩過；測試在 `worker_check.js`）。約每天 48 次 KV 寫入。Worker 的 GitHub OIDC 新增 `usnews` 身分，只准讀寫 `state/us_news.json`。
- 判讀：沿用台股 `news.PROMPT` v5.3 只換 3 句＋補「在手訂單／backlog／RPO／訂單簿單獨出現＝持平」；**只有「全文」才判讀**，摘要／標題＝未判讀（不標符號）；公司自己發的稿標「官方公告」。
- 畫面（使用者 12/3 定：**和台股一模一樣**）：不合併事件，同一檔 72 小時相似新聞用台股 `news.mark_dup` 規則標「首／NG／①②③」。Worker `/api/us-news?c=代號`（登入後才給，輸出同台股 `/api/news`），`site/index.html` `loadNews` 美股左財報右新聞。**美股頁是存在 KV 的複製品，改 index.html 後要等 `us.yml` 重跑才生效**（12/4 為此手動重跑一次）。
- 金鑰：GitHub 已有 `GEMINI_API_KEY`、`_2`、`_3`、`_4`（_4 備用）；`news.py providers()` 依序輪替；`us_news.yml` 傳 1～4，台股 `news.yml` 仍只傳 1、2。
- 12/4 已上線：新聞排程、消息頁新聞區塊、小助手美股盤中修正（`botUsLive`，使用者說美股盤中字樣已出現）。第一輪 12/4 00:45 成功、排程 09:40 自動跑成功。
- **待辦**：①**公開紀錄刪除（使用者 12/4 說「等我回家」才教，不要主動提前做）**：12/3 跑過的 run 47138687909、47142076014、47134934125、47130592254 可能含美股內容，要使用者在 GitHub → Actions → 該次執行 → 右上 ⋯ → Delete all logs（我的刪除會被自動模式擋）；下載檔 3 天自動消失。教的時候一步一步、請他截圖確認。
  - ②觀察：使用者還沒回報消息頁內容品質（判讀對不對、同事件是否合理標首／NG、未判讀比例）；有問題再微調判讀指令或配對。③Gemini 額度：台美共用金鑰，若 429 變多要看 `cron/newsfail` 或加金鑰；
  - ④SEC 要真實聯絡信箱才可能通，使用者未決定；⑤「合法授權」：只存標題、中文理由、短摘要翻譯、連結，不存全文，各媒體條款未逐一核對（非法律意見）。
- 舊內容（12/3 實測數字、驗證限制、小助手補丁細節、原規劃）：`docs/archive/archive_us_news_1203.md`。
- **12/4 晚新增（已上線 main `f6648f0`）**：①個股消息頁只顯示「有 AI 判讀摘要」的新聞（Worker `usNewsRoute` 過濾；順帶提到、只有標題／短摘要的不顯示；使用者決定不判讀「順帶提到」的文章）。
  - ②**美股 AI 摘要**：`scripts/us_summary.py`（沿用台股 `summary.py` 的 parse／ask；專用金鑰 GitHub secret `GEMINI_API_KEY_5`；資料＝KV `state/us_news.json` 近 72 小時有判讀的新聞＋SEC 季財報；結果存 KV `state/us_sum.json`）。
  - 接在 `us.yml` 最後一步（輸出全丟、失敗不擋）；Worker `/api/us-sum?c=`（登入才給）；前端 `sumGet` 美股改打該 API、美股也有「✨AI 摘要」鈕（無月營收行）；測試 `test_us_summary.py`。
- 12/4 21:11 重跑 us.yml 全步驟成功；**內容我看不到，待使用者登入確認**：摘要鈕與內容、消息頁新聞量是否太少、EPS 由舊到新（台美都已改，`eps.slice().reverse()`）、某檔 季營收 🌟（`us_fin.view` 的 rows[0][10]）。
- 12/4 另修：小助手開線圖時分頁鈕版面（`.mrt` 補包）。

## 原 docs/topics/hold-alert.md

# 主題：持股警示（12/7，只給站長；台股先做，美股之後）
- **做法**：Worker 用 Google 服務帳戶（機密 `GSA_KEY`）唯讀讀持股試算表（機密 `HOLD_SHEET` 放試算表編號），Telegram 機器人（機密 `TG_TOKEN`）通知；持股資料只放 Worker 記憶體，不進 GitHub、不印紀錄。程式在 `site/worker.js`「持股警示」段（`loadHold`、`holdEval`、`holdTick`、`holdRoute`），cron `* * * * *`（`ev.cron` 判斷，和 `*/10` 分開）。
- **讀的分頁**：「即時庫存_台股」（停損／加碼／停利價、股數、成本）、「波段風控框架」（有效停損、下一階停利、達標賣出股數；11/03 以前舊倉免用、沒有價位）、「APP防守決策」（櫃買狀態、建議動作）；欄位依表頭文字對應。美股分頁已列入讀取範圍，但警示尚未做。
- **規則**：平日 09:00–13:30 每分鐘；停損取兩處較高者；跌破停損、接近停損 2% 預警、到停利（兩處取較低）、到加碼價、漲停、跌停；同一項目一天只通知一次（KV `hold/st` 狀態，只在變化時寫）；12:10 固定再送一則彙整；13:40 送收盤日報；今天無成交資料＝休市不送。署名「桃奈（AI 小助手）」。
- **綁定與測試**：登入後開 `/api/tg-setup`（設 webhook、顯示 `/start 綁定碼`），在 Telegram 對機器人傳該指令，chat id 存 KV `hold/chat`；`/api/hold-test` 看日報、`?send=1` 發到 TG、`?ping=1` 測試訊息。台股小助手登入後多「💼 持股日報」「📲 TG測試」。
- 12/7 加做（收盤日報損益與新聞、15:30 法人出來送盤後籌碼）、美股待辦、12/7～12/8 當天細節、費率與損益扣費稅、日報新聞過濾：見 `docs/archive/archive_hold_1208b.md`、`archive_hold_1207.md`、`archive_hold_1208.md`。
- **美股（12/7）**：另一個機器人（機密 `TG_TOKEN_US`、署名嫣紫，chat id 存 KV `hold/chat_us`）；`holdTickUS`：台灣 21:00–05:30 盯盤，單日漲跌 ±10%＋試算表「即時庫存_美股」停損／停利／加碼價。
  推播：台灣 21:00—01:00 前才推，，01:00 後只記錄（KV `hold/stus`），週二～六早上 08:00 送收盤日報（列出夜間觸發項目）。綁定 `/api/tg-us-setup`、試跑 `/api/hold-test-us`（`?send=1`、`?ping=1`）。現價用 `SRC_CHART`；
  12/9 起日報新聞（台股只放當天、美股加新聞、槓桿／反向 ETF 用原股）、盤後籌碼版面（收盤價、小結論、圓點粗體、贏輸指數）：見 `docs/topics/hold-fmt.md`。
- **持股盤後籌碼（12/8 深夜推 main，待使用者看真實內容；原「盤後見解」改名）**：每檔 3 行資料＋1 行 AI 判斷，最上面 AI 總評。
  ①價量：量比、5 日漲幅贏輸大盤（`data.js` 的 `vr`／`w5`，大盤＝全市場 `w5` 中位數）。②法人：外資／投信／自營張數、外資投信連買賣天數（`f/<代號>.json` 的 `inst` 接上當天原始檔）、近 5 日占量 `ir`（個股檔日期對得上才顯示）。
  ③集保千張大戶 `p[14]` 週增減與股東人數增減（`tdcc`，ETF／新股顯示「無」）。程式 `holdChips`（worker.js，不寫 KV、不呼叫 AI）；`holdInsight` 要 AI 下判斷（結論＋關鍵理由＋明天留意；餵型態、持股損益、新聞標題；不給買賣指令）。
  美股不做（沒有法人、集保、空單資料）。第二版待辦：型態位置（距盤整區間上下緣）、美股盤後看量價／強弱／型態／財報。
- 同日小助手按鈕列：拿掉「綁定通知」，「📲 TG綁定／測試」合一（沒綁先出步驟，綁過直接送測試）；「使用說明」移到輸入框旁「📖 說明」（美股沒有）。
  聊天區與按鈕間有「▾ 收合選項」，預設展開，記在 localStorage `botc_hide`。
  AI 見解圖示 🤔；AI 忙碌（逾時／503）時 Telegram 先通知「請稍等」，每分鐘重試最多 4 次，仍失敗才送資料並註明（`holdAiTry`）。
  小助手「持股盤後籌碼」按鈕：今天還沒產生時，改用最近一個有法人資料的日子現場算（標明哪一天；10 分鐘內重按用記憶體 `holdLiveMem`，不重打 AI）。

## 原 docs/topics/frontend.md

# 主題：前端畫面（site/index.html）
12/3 前原文 `docs/archive/archive_frontend_1203b.md`（頁首尺寸、K 線版面、新聞列顏色全文）；更早 `archive_frontend*.md`。

## 頁首與導覽（改之前先讀 archive，並照 CLAUDE.md 量間距）
- ≥901px 寬 1260：`#ttl` 兩行（h1；`#asof`＋🧰`#xl` 同列 `.arow`）；`fitHdr()` 日期行蓋到指數列加 `html.hdrtall`。手機 `html.nvA`、返回 `#hbk`；美股／台股鈕 `#n-mkt`（電腦 `#mktrow`）。
- 指數 `pollIdx`＋`tfetch`（8 秒逾時）；管理者🔍`#cmpb` POST `/api/recompare?m=TW|US`（防連按台 10、美 30 分）。
- 置頂欄收合 `#hcb`（紫色毛玻璃）：localStorage `hdrc`、`html.hc`，`--hh` 跟著。返回 `navStack`／`goPrev()`／`#ttBack`；搜尋 `fuzzyStocks()`（跨市場跳一次 `__bounced`）。

## 首頁
- 五卡 →「盤後一眼看懂」（`mkcol`、`mktCards()`）→「強弱族群」（`swGroups()`／`swPanel()`，盤中每 2 分 `swLiveTick`）。
- 強弱族群：≥5 檔、成交值 <1 千萬不算；強勢＝6 成上漲＋中位數>0＋平均 ≥+2%；弱勢＝6 成下跌、看中位數；沒達標列相對最強 3 個；重疊過半留高者。
- 族群排序 `GSORTS`＋自訂 `GSE`／`GSW`（🤚拖拉、雙三角＝`gsMove`）。族群表「平均漲幅」`gAvgCell(g)`（不含新股／停牌）。多空比 `#funds`（不寫「對沖基金」）。

## 列表與篩選
- 排序 `sortList()`／`SORTK`／`SORTS`；篩選 `FILTERS`、反轉 `SUBF`（頂部只算 `dir==="bear"`）。新增篩選鈕要補 worker `TRK_FN`（bot.md）。
- 綜合：mops、revhi／yoyhi、m3up、nwup、本益比 6 顆、強勢、權值股 `wt`（`WTN` 50）、`tr20`、法人 9 顆（chips-filter.md）。美股白名單：wk、td、m3up、大量4顆、tr20。
- data.js 台股 `geo` 只留 kind/dir/status/day，座標在 `site/s/<代號>.json`（美股照舊）。

## K 線視窗
- 預設還原 `ADJDEF`；形態最多 2 個；預設點最新一根；`valBar`（PE>100「獲利低基期」）；頸線 `neckJobs`。
- 支撐：前低＝最高點前最近未跌破波段低點（`calcStats().swingU`）、近期＝最高點後最低。
- 上下一檔 `__navList`、「2/N ▾」`navList()`；換股票停原分頁（`curTab()`、`__keepTab`）；測試先設 hash `#s-代號` 再 `openStock`。
- `#livetag`：「收盤 13:30・明天 06:00 更新」（上櫃「今天 15:10」）。**上班模式視窗大小固定**（`html.work .mpanel`）。
- 改版面測全組合：有／無上下一檔 × 上班／一般 × 電腦／手機 × K線圖／消息／籌碼。
- 籌碼分頁（台股）琥珀金毛玻璃兩鈕等細節：`docs/archive/archive_frontend_1208b.md`。
- 消息分頁讀 `site/f/<代號>.json`；新聞列標題 `a.nl`（`nlTitle()` 尾字＋圖示不換行），AI 摘要框 `.aisum`。

## 管理者畫線（粉紅 #ff5fd2；新 kind 要加進 worker 白名單）
- 圓弧 arc：細節見 `docs/archive/archive_frontend_1208.md`（12/5 點 3 下＝左端、頂或底、右端）。

- 籌碼分頁「集保大戶持股比例」一律預設進「持股比例走勢」（12/5 使用者定；不管滿不滿 4 週，不滿時該頁顯示「已累積 N 週」提示）。

## 我的自選💖
- `.fv`（`fvBtn`）、導覽 `#myfav`；localStorage `fav_TW／US`；管理者另存 KV `fav/TW|US`（`/api/fav?m=`）；台股 KV 空時用 `state/watchlist_tw`。

## 大量K棒、週K趨勢排名、使用統計：細節搬到 `docs/archive/archive_frontend_1208b.md`（bigvol.py、trend_rank、trk）
- **12/8 K 線選項沿用**：`Chart.loadPrefs/savePrefs`，localStorage `ks:TW`／`ks:US`（日週月、形態、支撐、回檔%、反彈%、區間框、還原價、大量高低、均線開關、布林／DMI／KD／MACD）；臨時工具（畫線、剪刀、自訂區間）不存。「大量高低」鈕移到「均線」後面。
- **12/8 網站導覽**：`runTour`＋`TOURS`（index.html 最後）：首頁、型態篩選 scr、綜合篩選 mix、ETF、專業機構 funds，族群頁／狀態頁共用排序導覽（key `tour:<頁>:v1`）；第一次自動跑、左下金鈕重看，K 線視窗右上「🧭 導覽」。
  步驟可帶 `act` 按鈕、`usedEl`框實際內容、`centerEl`置中卡片；美股頁整個不顯示（使用者 12/8）；webdriver 自動化不跑。細節 `docs/archive/archive_frontend_1208.md`。
- **12/8 K 線視窗分頁鈕毛玻璃四色（已上線）**：`.mtabs .btn[data-mt=k|n|c|s]`＝金／藍／綠／粉紅（使用者選 A 組、AI摘要不要紫色因為圖內其他按鈕已有紫、要求整體調亮）；選到的更亮。導覽 `TOUR_CHART` 把「上方分頁」拆成四步（K線圖、消息、籌碼、AI摘要各一步，AI摘要沒資料時按鈕隱藏會自動略過）；自動跳出紀錄 key 仍 `tour:chart:v1`，只有按「🧭 導覽」才看到新步驟。
- 12/8 另：消息頁與偏多／偏空標籤只顯示新聞「主角」（`x.m!==0`，見 news-ai-sum.md）；個股視窗本機測試要用 `location.hash='#s-代號'` 才會載完 K 線。

## 原 docs/topics/news-label-lab.md

# 新聞判讀指令（v2～v5.3）＋Gemini 金鑰輪替
12/3 前原文 `docs/archive/archive_news-label-lab_1203b.md`（含 v5 缺點細節、人工標準集與全部重標的舊計畫全文）。
目的：改好「上修／持平／下修」判讀指令，之後用乾淨標籤重訓新聞小模型（`scripts/research/news_ft/train_ft.py`）。使用者定：**只用 3 類**，**不用信心／重要性分數**。

## 目前狀態（12/3）
- **線上已換 v5.3**：12/2 16:35 推 main `58f9495`，直接寫在 `scripts/news.py` 的 `PROMPT`（開頭「台股個股新聞判讀 v5.3」）；只影響之後新抓的新聞，**舊新聞不重標**（使用者定）。
- v5.1～v5.3 沒存成 `prompt_v5x.py`，`relabel.py --prompt` 的 choices 仍只有 v2～v5；要用 v5.3 做離線實驗得先把 `news.PROMPT` 接進 `relabel.py`。
- 12/4 08:00 提醒比較新舊指令比例（trigger id 與做法見 HANDOFF 待辦第 1 項）。12/3 20:00「全部重標」提醒已刪、不需要。

## 實驗檔案（`scripts/research/news_ft/`，都在 main）
- `prompt_v2.py`～`prompt_v5.py`；`relabel.py --prompt v5 --n 600 --out relabel600_v5.json`（每批存檔、續跑、間隔 `news.GAP`、格式壞拆半重送）；`mk_sample.py --down 200 --up 200 --flat 200`（抽已標新聞＋抓內文，要 `pip install trafilatura`）。
- `sample.json`／`relabel*.json`／給 GPT 的 `gpt_*.md` 含新聞內文，gitignore、只在舊雲端容器；新容器要重抽（約 5 分鐘，抽樣會因新資料變）。

## 使用者定的判讀原則（法人思維）
- **下修**：遞延／缺料／掉單砍單、成本侵蝕毛利率、營收年減、虧損／轉虧／獲利衰退（含自結數）、財測或預估下調、欠款追討／破產聲請／停工。
- **上修**：上調財測、追加量產單且排定交貨、稼動率或毛利率實際改善、實績優於原估；**年增創高單獨不算**；**月增斜率加速算上修**（至少兩期可比增速）。
- 看好、宣傳、送樣驗證 MOU、個資外洩無營運影響、盤勢護盤＝持平。

## 12/1 v2～v5 實驗結果表：已搬到 `docs/archive/archive_news-label-lab_1204.md`（v5 當時最好，之後 GPT 改寫成 v5.3）

## 12/3 人工標準集（Opus 盲判 100 篇）：v5.3 一致 81%；使用者定的 3 條規則與細節搬到 `docs/archive/archive_news-label-lab_1204.md`

## Gemini 金鑰與額度（踩過的坑）
- 免費 `gemini-3.5-flash-lite` **每天 500 次**（錯誤含 `PerDay`，約台灣 16:00 重置）；每分鐘限速另計。12/1 實驗用光過額度、線上新聞被擋；`meta.quota_until` 真 429 擋 1 小時。
- **實驗用獨立金鑰**：雲端環境 network secret（host `generativelanguage.googleapis.com`）12/1 已換成使用者新專案金鑰；用完請使用者在 Google AI Studio **新專案**再申請、`request_credential` 存入。
- **線上輪替**（`2f854239`）：`news.py providers()` 依序讀 GitHub secrets `GEMINI_API_KEY`、`GEMINI_API_KEY_2`、`_3`；每日額度用完直接換下一把。`summary.py` 還只認一把。測試 `test_news_fallback.py KeyRotationTest`。

## 12/4 換 v5.6（使用者同意，台美一起；細節 `docs/archive/archive_news-label-lab_1205.md`）
- 線上 `scripts/news.py` `PROMPT`（開頭 v5.6）；新規則：被主管機關處分或事故影響大量客戶＝下修；外國公司或盤勢文章回空陣列。標準答案＝Opus 盲判＋使用者親判。

## 12/5 v5.8～v5.11 離線實驗（全沒上線，線上仍 v5.6；全文 `docs/archive/archive_news-label-lab_1205b.md`，檔在 `scripts/research/news_ft/prompt_v58～v511.py`）
- **結論：不換**。使用者親判的 50 篇新文章，公司＋方向一致率：v5.6 74%、v5.11 72%、v5.10 64%、v5.8 62%（v5.8 在舊 45 篇的 93% 是過擬合）。v5.8 以前的測試 prompt 有兩段 5b（已修）。
- 使用者定義：只有營收數字＝持平；爆衝（單月月增 ≥30% 或年增 ≥150%）、轉虧為盈且切入 AI／新題材、AI 占比提高已反映在營收、營建股已預售且明載完工認列＝上修；月營收年增 159% 但月減 30%＝下修（十銓）；冷門推廣稿不重要。
- 離線分析：v5.6 vs v5.11 兩版都對 34、只 v5.6 對 3、只 v5.11 對 2、都錯 11；「兩版掛股同、方向不同才送大模型」只送 6 篇，涵蓋 v5.6 純方向錯 9 篇中的 3 篇，且含 3 篇原本對的 → 分流複判效益低。
- M1～M4（GPT 提過的測試清單）沒人知道，不驗。下市過濾已上線（見 news-finance.md）。

## 原 docs/topics/us-lev-etf.md

# 主題：美股槓桿／反向 ETF 放進網站（12/9 上線、12/10 使用者登入驗證完成）
- 使用者原話：「你根本沒有抓槓桿跟反向 ETF 進網站」「以後槓桿跟反向 ETF 都要這樣顯示」＝顯示原股的新聞、反向的標「⚠️反向」。
- **現況**：只有 Worker 端做了「庫存名稱 N倍XXX → 原股票」對應（`usUnd`／`usUndOf`／`usHoldNews`；日報、消息分頁、AI 摘要都會查原股）。
- **缺的**：那些 ETF 本身沒有進美股頁的股票清單（沒有 K 線、型態、搜尋、消息分頁入口），所以上面的對應用不到。
- **做法**：先用 `grilling` 問使用者，每題附建議答案：
  - ①範圍：只放庫存裡的？還是所有槓桿／反向 ETF？
  - ②歸哪個族群、要不要標「槓桿／反向」。
  - ③資料來源：`us_fetch.py` 抓 K 線；試算表「美股分類」要不要加列，或由庫存自動帶入。
  - ④台股槓桿／反向 ETF（網站 ETF 專區預設隱藏）是否同樣顯示原股新聞。
- **庫存在哪**：使用者另一份試算表（Worker 機密 `HOLD_SHEET`；Drive 檔名「交易績效追蹤_2026」，分頁「即時庫存_美股」，欄位有代號、名稱、槓桿＝是）。用 Google Sheets 工具讀。
- **鐵則**：美股代號一律不寫進公開檔案與交接檔。
- **上線**：改完要讓 `us.yml` 重跑才進美股頁（先查當天 KV 寫入量，免費額度每天 1000 次），再請使用者登入管理者專區驗證。
- 已完成的 Worker 端對應見 `docs/topics/hold-fmt.md`。

## 12/9 已做（使用者答：只放庫存裡的、新族群、庫存自動帶入、台股不做、標籤選 A）
- `site/worker.js` 的 `levSync`（`runSchedule` 每小時前 10 分跑）：讀庫存「N倍XXX」→ KV `state/groups_us_lev.csv`（欄位同族群檔，把握度＝槓桿，族群＝槓桿反向ETF；內容沒變不寫）。12/9 晚我手動先寫了一份（目前 2 檔）。
- `scripts/us_sync.py`：`pull` 把該清單併進 `data/groups_us_all.csv`；`push` 推回 KV 前濾掉「把握度＝槓桿」的列 → **不污染使用者分類檔，週六 `weekly-sync` 比對不會看到它們**（比對時若看到這類列請忽略）。
- 前端 `site/index.html`：`lvt(s)` 名稱前標籤（槓桿琥珀框、⚠️反向紅底），用在族群頁個股列、搜尋結果標題；K 線視窗標題沒加。
- 驗證：本機假資料電腦／手機截圖、pageerror 0、單元測試 192 過。12/9 晚觸發 `us.yml` 一次，跑完後請使用者登入 `/admin/` 看「槓桿反向ETF」族群。庫存新增／出清後，最多 1 小時進 KV、下次 `us.yml` 進頁面。

## 12/10 新增（已推 main：`b6a16a1` 補抓、`82093ff` 原股鈕；使用者已驗證）
- **新聞補抓模式**：`scripts/us_news.py` 的 `run_prod(redo=True)`、`us_news.yml` 手動觸發輸入 `redo=1`（填 1，不寫任何代號）。舊文章全部重新比對，只有「多對到公司」的才換掉並重判，其餘原樣。**比對表（`data/us_alias.json`）新增公司後要補抓舊文章才用**；沒新聞可補＝來源（約 48 小時內）真的沒報導，不是壞掉。
- **K 線視窗「原股」鈕**（使用者選橘珊瑚毛玻璃 A 版）：槓桿／反向 ETF 標題列右側「原股 代號 中文名 ▶」，按了換成原股視窗並停在同一分頁；原股視窗有「◀ 回 …」鈕。程式 `site/index.html` 的 `lvU`、`ubt`、`.ubtn`；反向也有。只在美股頁（台股不做）。
- 以後買新槓桿 ETF：庫存名稱要是「N倍代號」「N倍反向代號」，原股要先登記在 `data/us_alias.json`（現 113 家）、且在美股清單裡，按鈕與新聞才有。
- 測試資料做法：下載線上台股 `data.js` 加美股補丁、改名成「2倍XXX」假 ETF（本機 Playwright）。

