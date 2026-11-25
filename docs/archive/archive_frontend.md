# 封存：前端細節（從 docs/topics/frontend.md 濃縮時移出，2026-11-21）
現行規則以 `docs/topics/frontend.md` 與程式碼為準；這裡是查舊樣式、版本常數意義用。

## 頁首外觀
- 標題框：㊙️、紫色發光、非首頁有「↩ 回首頁」；指數卡片與導覽置中；🧰小工具放標題正下方、與資料日期同一行；手機靠左展開。
- 11/20：資料日期那行（型態依…收盤價計算）移到標題正下方（#ttl 包 h1+#asof），電腦版空出的橫向空間給搜尋框。
- 11/21：🧰小工具選單取代原本單一「停利停損」連結；玄學預測網址已去追蹤參數。

## 版本常數（目前選定值；其他數字是舊樣式）
- 強弱族群 `SWV` 3；漲跌欄 `CPV` 2；手機列表 `MCV` 3；型態介紹目錄 `LIX` 3、`LZV` 2；反彈% `RBV` 2；AI 摘要 `AIV` 2；小字柔白 `--mute` `MTV` 2；上一檔／下一檔 `NVV` 3；楔形 `WLV` 5。
- 選股清單 `NVP` 3＝定案（1／2 舊樣式）；`NVG` 2 深灰毛玻璃＝預設（1 淺灰）。
- 新聞總結 `NBV` 1＝霓光玻璃（使用者選定）；2 柔彩漸層、3 淡底彩字。
- 消息分頁版本 2＝左財報右新聞。

## 配色
- MA 5 #facc15、10 #7FDBFF、20 #AF73E8、60 #e5e7eb、120 #FF9D70、250 #FFA300；綠 K #2DEB73。
- 折線型態 #4D7CFF（突破實線、未成型虛線）；楔形 #D6DBE3；學習頁突破箭頭黃 #facc15。
- 消息頁分頁鈕香檳黃（`.npy2`）、選頁面板琥珀金；底欄有分隔線，新聞不被鈕蓋住。
- 消息頁「▲7 ▼2 －6（有分量的新聞…）」說明列淡黃字 #fde68a（`.nw .src.nbs`），避免跟下面新聞混在一起。
- 最近搜尋下拉：偏紫毛玻璃面板、每筆淡藍框，點一筆直接搜尋、每筆 ✕ 單刪、「清除全部」。
- 型態統計五卡毛玻璃、置中。

## K 線視窗功能清單
- 日週月、還原價、均線、布林、DMI、KD、MACD、自訂區間、剪刀、區間框、形態、支撐、回檔%、反彈%（右側標籤）、管理者畫線。
- 族群編輯列 🤚拖拉用 pointer 事件、拖到邊緣自動捲動；儲存／取消／重設三鈕。
- 強弱族群在背景分頁時不重抓。

## 多空比頁
- 多單÷空單 >1 紅、<1 綠；顯示近一年範圍；圖可滑鼠移動／手機按住左右滑動，數值顯示在圖上方獨立框 `.fro`；每張卡有 ⓘ 白話說明。
- 市場情緒版面：寬螢幕左 VIX＋期限結構、右 CNN、黑天鵝（SKEW）橫跨最下。
- 導覽按鈕 11/21 改名為「專業機構多空比及市場情緒」；名稱「對沖基金」是 Opus 建議避免。

## 畫線歷史
- 11/20 平行線 kind=chan 陽春版（手畫兩條、4 點）；用意是使用者畫幾檔趨勢（2412、6782 上升；6488、6515、6725 下降）讓我們討論判定規則，後來成為趨勢通道固定案例。Opus／Sonnet 原型 detect.py 在當時 scratchpad，未進程式。
- 11/20 修正：以前點最後一根右邊會被吸回最後一根，線的斜率被扭；畫線提示列多一行說明，避免畫面跳動。
- 11/21 平行線改成畫一條自動帶第二條；上一步／下一步只存在畫面，關視窗清空。

## 其他從主題檔拿掉的細節
- 🧰小工具「台股玄學預測」網址：https://taiex-four-schools.vercel.app/（已去追蹤參數）。
- 型態介紹頁 31 種自繪 SVG。最近搜尋存 localStorage，每台裝置各自（台股 `sqh_T`、美股 `sqh_U` 分開）。
- 選股清單欄位：# 名稱 成交值 代號 漲跌幅（同一組 grid 欄寬並置中）；成交值／漲跌幅標題點擊順序：由大到小→由小到大→原順序，`#` 仍是原清單順序；捲動進度條 `.nvt` 可拖可點。
- 漲跌欄漲跌停用紅綠底；「盤後一眼看懂」預設收合。
- （11/21 從 frontend.md 移來）消息頁細節：；樣式 `NBV` 1（使用者選定）；說明列淡黃 `.nw .src.nbs`、；字體 `nz`；`.aisum`、（`.npy2`，11/19 使用者選定）；近 30 天新聞總結樣式 `NBV` 1＝霓光玻璃（使用者選定）；分頁鈕 `.npy2`（11/19 使用者選定）。

## 11/21 從 frontend.md 搬來（消息分頁細節）
## 消息分頁（左財報右新聞；`site/f/<代號>.json` 不一定存在，要防呆）
- 月營收長條、季營收與三率、EPS（累計、去年全年`ey`）、近 60 天目標價（只在 `adm=1`）；`NWDIR` ▲▼－附「AI 自動整理，僅供參考，非投資建議」。
- 近 30 天新聞總結 `biasHTML`：只算事件／法人、同天同方向一次；利多減利空 ≥2 偏多、≤-2 偏空、其餘持平；有分量 <3 則「太少，暫不判斷」（11/19 選定）。
- 每頁 8 則 `npPager`，右下 ◀ 頁數▾ ▶。只有台股。

- 坑：頁內重畫前設 `navBack=false`（否則 `restoreNav` 捲回去）；inline handler 要寫 `window.scrollTo`。
## 11/23 濃縮時移出的 frontend.md 原文（舊版全文，供查細節；有效規則已濃縮留在 docs/topics/frontend.md）

上線前跑 ui_check；動頁首照 CLAUDE.md 量間距。配色、版本常數見 `docs/archive/archive_frontend.md`。

### 頁首與導覽
- 電腦 ≥901px、寬 1260px：`#ttl` 兩行（h1；資料日期 `#asof`＋🧰小工具 `#xl` 同列 `.arow`）、搜尋框撐滿、上班模式最右、設定 `#n-set`（美股頁／台股登入後）。
- ≥1200px 用 `#ttl{margin-bottom:-24px}` 讓指數列貼近搜尋框；900～1200px 不拉（會壓到標題）。手機導覽五顆一列 `html.nvA`、返回鈕 `#hbk`。
- 手機（≤640px）：小工具與「美股／設定／A－／A＋」同一排（`#ttl`／`.arow` 設 `display:contents`）。管理者有🔍全市場型態比對鈕 `#cmpb`（電腦在設定左、手機在資料日期那排右；天空藍毛玻璃）：POST `/api/recompare?m=TW|US` 叫 GitHub 重算（update.yml／us.yml；防連按台股 10 分、美股 30 分）。
- 🧰小工具：停利停損試算器、台股玄學預測（外部網址）；點外面／Esc 關閉。
- 返回：`navStack`、`goPrev()`、`navPos`／`restoreNav`；電腦 `#ttBack`、頂端／底部膠囊鈕 `TTV`／`TTA`。
- 搜尋容錯 `fuzzyStocks()`；跨市場跳轉一次 `__bounced`；最近搜尋 5 筆（localStorage `sqh_T`／`sqh_U`）。

### 首頁
- 型態統計五卡 →「盤後一眼看懂」（收合 `mkcol`）→「強弱族群」（`swGroups()`／`swPanel()`／`grpcol`，點進族群 `data-swg`）。
- 五種型態統計鈕：各色透明漸層毛玻璃＋亮色大數字（`.sum .chip[data-st]`）；通道標記下降＝綠（`.tag.chn.chd`）、上升＝金褐，圖上通道線仍橘。
- 強弱族群：中位數算法、≥5 檔、成交值 <1 千萬不算、6 成上漲／下跌、重疊過半留高者；另有相對抗跌族群。盤中每 2 分重畫 `swLiveTick`→`home()`。
- 族群排序 `GSORTS`（存 `gsk`／`gsd`）＋自訂順序 `GSE`／`GSW`（存 `gso`，只存該裝置）：🤚拖拉、雙上三角＝`gsMove(name,-999)`、▲▼、雙下三角。

### 列表與篩選
- 漲跌欄 `chgCell`（漲跌停底色，`tick`／`limPx`）；排序 `sortList()`／`SORTK`／`SORTD`；表頭 `#sth`。
- 型態篩選 `FILTERS`、反轉小分類 `SUBF`（頂部只算 `dir==="bear"`）。綜合篩選：mops、revhi／yoyhi、m3up、nwup、本益比 6 顆、強勢、權值股 `wt`（`WTN` 50）。美股只有本週強勢、今日強勢、三率三升。
- 型態介紹 `#learn`（`learnPage()`）；聯絡／免責 `#about`。
- data.js：台股 `geo` 只留 kind/dir/status/day，座標在 `site/s/<代號>.json`（美股不變）。

### K 線視窗
- 還原價有除權息預設開 `ADJDEF`；形態同時最多 2 個；反彈% 標籤 `rbk`；通道鈕見 patterns.md；預設點最新一根。
- 支撐：前低＝最高點之前最近一個未被跌破的波段低點（`calcStats().swingU`）；近期＝最高點後最低點；舊 `findSupport` 不用。頸線紅漲綠跌 `neckJobs`。
- 上下一檔 `__navList`＋`location.replace`；標題下 `valBar`（PE>100 標「獲利低基期」）。
- 選股清單（頂端「2/N ▾」，`navList()`）：置中面板 `NVP` 3、搜尋、✕或點背景 `#nvbd` 關閉、欄位共用一組 grid、成交值／漲跌幅標題可排序、捲動條 `.nvt`、`NVG` 2；在消息頁切換仍留消息頁。

### 管理者畫線（粉紅 #ff5fd2；新 kind 要加進 worker 白名單）
- 平行線 kind=chan：畫一條自動帶第二條，可定位、加寬／縮小、翻面。杯柄 kind=cup：點 4 下（杯口左、杯底、杯口右、柄最低），杯身拋物線。
- 日K可點最後一根右邊空白；上一步／下一步（存檔、刪除各一步）。
- 線長度（日K；直線、平行線、水平線）：`extDraw` 左右端 ◀◀◀▶▶▶（5／1 根）沿斜率伸縮，按住連續動（「放開」要由 window 收：面板每動一次重畫）、放開 0.5 秒後存檔；`.dre`。

### 消息分頁：左財報右新聞（`site/f/<代號>.json`）；細節見 `docs/archive/archive_frontend.md`


### 專業機構多空比及市場情緒（`#funds`，`fundsPage()`，台美都有）
- CFTC 槓桿基金（標普 500／那斯達克 100／VIX 期貨）淨口數、多÷空、52 週百分位、3 年走勢；數值框 `.fro`；資料日 >10 天警示；公布美東週五 15:30＝台灣週六 04:30。
- 名稱依使用者 11/20 要求，避免寫「對沖基金」。NAAIM 不做（改付費）（待確認：主檔待辦仍寫要做）；待做個股空單比例（FINRA）。
- 市場情緒 `sentHTML()`：VIX、VIX÷VIX3M、CNN 恐懼貪婪（7 子指標）、SKEW，`.sgrid`、`sparkSvg`／`sentHover`。CNN 非官方：本雲端抓不到、Actions 抓得到；抓不到沿用舊檔，全無只顯示 VIX。
- 資料 `scripts/cftc_funds.py`→`data/funds.json`、`scripts/sentiment.py`→`data/sentiment.json`，各出 `site/`、`site/us/` 兩份（美股走 KV）；update.yml／us.yml／intraday_loop 都跑。

### 我的自選💖（11/22）
- 股票代號左邊 `.fv` 愛心鈕（`fvBtn`，列表與 K 線視窗標題）：自選＝💖、非自選＝線條愛心；點一下加入、再點取消，不會打開 K 線（capture 階段攔截）。導覽列「我的自選💖」在「我的畫線」右邊（`#myfav`，`myFav()`）：依族群分區、區塊依合計成交值排，每區左上角玫瑰粉毛玻璃族群框 `.fgl`（`window.FGV` 可切 1 薄荷、2 玫瑰粉、3 淡灰），表格欄位同原列表。
- 儲存：瀏覽器 localStorage `fav_TW`／`fav_US`；管理者（cookie `adm=1`）另存後台 KV `fav/TW|US`，`/api/fav?m=`（`favRoute`，未登入 403）；台股後台還沒有時，第一次用試算表關注清單（`state/watchlist_tw`）當起點，美股從空的開始。
- 「美股／台股」鈕：電腦版浮在 A＋下方（`#mktrow`，不增加頁首高度，192），手機版在 A＋右邊（頁首高度不變，295）。

### 頁首與 K 線視窗修正（11/23，使用者公司／家裡螢幕寬度不同）
- 頁首（電腦版 ≥1200）：`fitHdr()`（ResizeObserver 監看 h1／#ttl／#idx）算兩件事：資料日期行蓋到指數列時加 `html.hdrtall`（標題多一行）；搜尋框 `margin-left` 往左補到標題右邊（量到的距離要除以頁首 `style.zoom`，A＋最大 1.24 倍）。901–1199 寬 `.fz` 放不下整組換行、按鈕 `nowrap`。
- K 線視窗電腦版：`.mrt` 包 K線圖／消息＋上一檔／下一檔（上下排），`#mclose` 絕對定位右上角 ✕，`.mtags` `flex:1 1 260px` 放不下換行；手機 `.mrt{display:contents}` 不變。測試 K 線視窗要 `location.hash="#s-代號"` 再 `openStock`，從列表點開才有上下檔。
- ⚠️ 本檔已超過 5KB（約 6.7KB），該濃縮了（待使用者同意）。

## 前端細節（11/23 濃縮時搬出，原文）
- 五種型態統計鈕：各色透明漸層毛玻璃＋亮色大數字（`.sum .chip[data-st]`）；通道標記下降＝綠（`.tag.chn.chd`）、上升＝金褐，圖上通道線仍橘。
- 強弱族群：中位數算法、≥5 檔、成交值 <1 千萬不算、6 成上漲／下跌、重疊過半留高者；另有相對抗跌族群。盤中每 2 分重畫 `swLiveTick`→`home()`。
- 選股清單（頂端「2/N ▾」，`navList()`）：置中面板 `NVP` 3、搜尋、✕或點背景 `#nvbd` 關閉、欄位共用一組 grid、成交值／漲跌幅標題可排序、捲動條 `.nvt`、`NVG` 2；在消息頁切換仍留消息頁。
- 線長度（日K；直線、平行線、水平線）：`extDraw` 左右端 ◀◀◀▶▶▶（5／1 根）沿斜率伸縮，按住連續動（「放開」要由 window 收：面板每動一次重畫）、放開 0.5 秒後存檔；`.dre`。
- 市場情緒 `sentHTML()`：VIX、VIX÷VIX3M、CNN 恐懼貪婪（7 子指標）、SKEW，`.sgrid`、`sparkSvg`／`sentHover`。CNN 非官方：本雲端抓不到、Actions 抓得到；抓不到沿用舊檔，全無只顯示 VIX。
- 資料 `scripts/cftc_funds.py`→`data/funds.json`、`scripts/sentiment.py`→`data/sentiment.json`，各出 `site/`、`site/us/` 兩份（美股走 KV）；update.yml／us.yml／intraday_loop 都跑。
- 股票代號左邊 `.fv` 愛心鈕（`fvBtn`，列表與 K 線視窗標題）：自選＝💖、非自選＝線條愛心；點一下加入、再點取消，不會打開 K 線（capture 階段攔截）。導覽列「我的自選💖」在「我的畫線」右邊（`#myfav`，`myFav()`）：依族群分區、區塊依合計成交值排，每區左上角玫瑰粉毛玻璃族群框 `.fgl`（`window.FGV` 可切 1 薄荷、2 玫瑰粉、3 淡灰），表格欄位同原列表。
- 儲存：瀏覽器 localStorage `fav_TW`／`fav_US`；管理者（cookie `adm=1`）另存後台 KV `fav/TW|US`，`/api/fav?m=`（`favRoute`，未登入 403）；台股後台還沒有時，第一次用試算表關注清單（`state/watchlist_tw`）當起點，美股從空的開始。
- 「美股／台股」鈕：電腦版浮在 A＋下方（`#mktrow`，不增加頁首高度，192），手機版在 A＋右邊（頁首高度不變，295）。
- 頁首（電腦版 ≥1200）：`fitHdr()`（ResizeObserver 監看 h1／#ttl／#idx）算兩件事：資料日期行蓋到指數列時加 `html.hdrtall`（標題多一行）；搜尋框 `margin-left` 往左補到標題右邊（量到的距離要除以頁首 `style.zoom`，A＋最大 1.24 倍）。901–1199 寬 `.fz` 放不下整組換行、按鈕 `nowrap`。
- K 線視窗電腦版：`.mrt` 包 K線圖／消息＋上一檔／下一檔（上下排），`#mclose` 絕對定位右上角 ✕，`.mtags` `flex:1 1 260px` 放不下換行；手機 `.mrt{display:contents}` 不變。測試 K 線視窗要 `location.hash="#s-代號"` 再 `openStock`，從列表點開才有上下檔。
- 🧰小工具：停利停損試算器、台股玄學預測（外部網址）；點外面／Esc 關閉。
- 搜尋容錯 `fuzzyStocks()`；跨市場跳轉一次 `__bounced`；最近搜尋 5 筆（localStorage `sqh_T`／`sqh_U`）。

## 11/23 濃縮搬入：專業機構多空比、市場情緒
## 專業機構多空比、市場情緒（`#funds`，台美都有）
- CFTC 槓桿基金（標普 500／那斯達克 100／VIX 期貨）淨口數、多÷空、52 週百分位、3 年走勢；資料日 >10 天警示；美東週五 15:30＝台灣週六 04:30 公布。
- 不寫「對沖基金」（使用者 11/20）。NAAIM 不做（改付費）；待做個股空單比例（FINRA）。
- `sentHTML()`：VIX、VIX÷VIX3M、CNN 恐懼貪婪（7 子指標）、SKEW。CNN 本雲端抓不到、Actions 抓得到；抓不到沿用舊檔，全無只顯示 VIX。
- `scripts/cftc_funds.py`→`data/funds.json`、`scripts/sentiment.py`→`data/sentiment.json`，各出 `site/`、`site/us/`（美股走 KV）；update／us／intraday 都跑。


## 11/25 濃縮 frontend.md 搬出的原文（Opus 版）
- 電腦 ≥901px、寬 1260px：`#ttl` 兩行（h1；`#asof`＋🧰`#xl` 同列 `.arow`）、搜尋框撐滿、上班模式最右、設定 `#n-set`。
- ≥1200：`#ttl{margin-bottom:-24px}` 指數列貼近搜尋框（900～1200 不拉）。`fitHdr()`（ResizeObserver）：日期行蓋到指數列加 `html.hdrtall`；搜尋框 `margin-left` 補到標題右邊（距離÷頁首 `style.zoom`，A＋最大 1.24）。
- 901–1199：`.fz` 放不下整組換行、按鈕 `nowrap`。手機導覽五顆一列 `html.nvA`、返回 `#hbk`；≤640 小工具與美股／設定／A－／A＋同排（`#ttl`／`.arow` `display:contents`）。
- 「美股／台股」鈕：電腦在 A＋下（`#mktrow`，頁首高 192）；手機在 A＋右（295）。
- 管理者🔍`#cmpb`（電腦在設定左、手機在日期排右；天空藍毛玻璃）：POST `/api/recompare?m=TW|US`（防連按台 10、美 30 分）；選項見 data.md「畫線比對」。
- 🧰小工具：停利停損試算器、台股玄學預測（外部網址）。
- 搜尋容錯 `fuzzyStocks()`。
- 漲跌欄 `chgCell`（漲跌停底色 `limPx`）。
- 有除權息預設還原 `ADJDEF`。
- 支撐：前低＝最高點前最近未跌破的波段低點（`calcStats().swingU`）；近期＝最高點後最低；`findSupport` 不用。頸線紅漲綠跌 `neckJobs`。
- 電腦 `.mrt` 包 K線／消息＋上下檔（上下排）、`#mclose` 右上 ✕、`.mtags` `flex:1 1 260px`；手機 `.mrt{display:contents}`。
- 選股清單「2/N ▾」`navList()`（`NVP`／`NVG`／`#nvbd`，細節見 archive）。
- 平行線 kind=chan：自動帶第二條，可加寬／縮小、翻面。杯柄 kind=cup：點 4 下（杯口左、杯底、杯口右、柄最低），杯身拋物線。
- 線長度（日K 直線／平行線／水平線）：`extDraw` ◀◀◀▶▶▶（5／1 根）沿斜率伸縮，按住連續（放開由 window 收）、放開 0.5 秒存檔；`.dre`。
- 代號左 `.fv`（`fvBtn`）：自選💖、否則線條愛心；點加入／再點取消，不開 K 線（capture 攔截）。
- 導覽「我的自選💖」在「我的畫線」右（`#myfav`）：依族群分區、依合計成交值排；族群框 `.fgl` 玫瑰粉毛玻璃（`window.FGV` 1 薄荷 2 玫瑰粉 3 淡灰）；欄位同列表。
- 存 localStorage `fav_TW`／`fav_US`；管理者（cookie `adm=1`）另存 KV `fav/TW|US`，`/api/fav?m=`（`favRoute`，未登入 403）；台股 KV 空時以關注清單 `state/watchlist_tw` 起始，美股從空。
- 大量K棒（11/23 日K、11/24 週K＋美股）日K：近 20 根內、近 60 根量前 5、≥前 20 根均量 1.5 倍，取量最大那根；週K（`bigvol_w`）：近 10 週內、近 26 週日均量前 5、≥前 4 週日均量 1.5 倍，短週用日均量，沒收完的最新週不算。欄位 `bv`／`bvd`（日）、`bw`／`bwd`（週，bwd＝該週第一個交易日）；規則在 `scripts/bigvol.py`，測試 `test_bigvol*.py`。
- K線「大量高低」鈕畫三條線，只從大量那根往右（大量高、中值紫紅、低）。
- 美股（11/24 使用者定）：台股同一套規則，但量改用「成交值＝量×收盤」（`analyze.py` `US_BV_D/W`，門檻近 20 日均成交值 ≥ 500 萬美元），才跟圖上柱子一致；改用股數＋2 倍前 3 名試過，AMD 會抓錯。約 7 成美股會有標籤，若嫌多再調。
