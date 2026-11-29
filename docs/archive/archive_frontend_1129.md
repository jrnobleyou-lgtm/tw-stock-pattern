# 封存：frontend.md 11/29 濃縮前原文

11/29 濃縮時：措辭縮短、同節合併；新增 bot.md 移來的置頂欄收合鈕 `#hcb` 一行。拿掉或簡化的細節：`TTV`／`TTA`、`.mtitle` 滑過內容「代號 名稱・族群・產業」、`.cl .info` 的 `minmax(70px,1fr)`、`--up`＝`#chart.offsetTop` 減第一排下一列 offsetTop、`#mclose` 手機用 `font-size:0`＋`::before`、消息頁切換上下一檔仍留消息頁、11/26 漏測無鈕的事故、
`.fgl`、cookie `adm=1` 判斷管理者、`test_bigvol*.py`、週鈕預設週K（`__bvCtx==="W"`）、`.tri`／`.trpop`、杯柄調整的 `idxOfDate`／`dateOfIdx`、杯弧改法起因（2610 驗證）、`worker.js dispatchRecmp`。以下為濃縮前全文。

---

# 主題：前端畫面（site/index.html）
舊細節、配色見 `docs/archive/archive_frontend.md`、`archive_frontend_b.md`。

## 頁首與導覽
- ≥901px 寬 1260px：`#ttl` 兩行（h1；`#asof`＋🧰`#xl` 同列 `.arow`）、設定 `#n-set`。≥1200：`#ttl{margin-bottom:-24px}`。
- `fitHdr()`：日期行蓋到指數列加 `html.hdrtall`、搜尋框 `margin-left` 補到標題右。
- 901–1199：`.fz` 整組換行、鈕 `nowrap`。手機導覽 `html.nvA`、返回 `#hbk`；≤640 `#ttl`／`.arow` `display:contents`。
- 「美股／台股」鈕 `#n-mkt`：電腦 `#mktrow`（A＋下）、手機 A＋右；點下顯示「切換中…」。
- 頁首指數 `pollIdx`＋`tfetch`（8 秒逾時）。管理者🔍`#cmpb`：POST `/api/recompare?m=TW|US`（防連按台 10、美 30 分）。
- 返回 `navStack`／`goPrev()`／`restoreNav`、`#ttBack`、`TTV`／`TTA`；搜尋 `fuzzyStocks()`、跨市場跳一次 `__bounced`、最近紀錄 `sqh_T／U`。

## 首頁
- 五卡 →「盤後一眼看懂」（`mkcol`）→「強弱族群」（`swGroups()`／`swPanel()`，盤中每 2 分 `swLiveTick`）。
- 強弱族群：中位數、≥5 檔、成交值 <1 千萬不算、6 成漲／跌、重疊過半留高者、相對抗跌。
- 族群排序 `GSORTS`＋自訂 `GSE`／`GSW`（🤚拖拉、雙三角＝`gsMove`）。
- ETF 頁盤中每 2 分重讀。消息分頁 `site/f/<代號>.json`、多空比／情緒 `#funds`（`cftc_funds.py`、`sentiment.py`，不寫「對沖基金」）。

## 列表與篩選
- 排序 `sortList()`／`SORTK`、`SORTS`。篩選 `FILTERS`、反轉 `SUBF`（頂部只算 `dir==="bear"`）。
- 綜合：mops、revhi／yoyhi、m3up、nwup、本益比 6 顆、強勢、權值股 `wt`（`WTN` 50）、`tr20`。美股白名單：wk、td、m3up、大量4顆、tr20。
- data.js 台股 `geo` 只留 kind/dir/status/day，座標在 `site/s/<代號>.json`（美股照舊）。

## K 線視窗
- 預設還原 `ADJDEF`；形態最多 2 個；通道鈕見 patterns.md；預設點最新一根；`valBar`（PE>100 標「獲利低基期」）。
- 支撐：前低＝最高點前最近未跌破波段低點（`calcStats().swingU`）、近期＝最高點後最低；`findSupport` 不用。頸線 `neckJobs`。
- 上下一檔 `__navList`；「2/N ▾」`navList()`（`NVP`／`NVG`／`#nvbd`），消息頁切換仍留消息頁。測試先設 `location.hash="#s-代號"` 再 `openStock`。
- 電腦（≥901px）第一排：`.mtitle`（單行、… 截斷，滑過顯示「代號 名稱・族群・產業」）＋`.mrt`（K線圖／消息／上一檔／1/N／下一檔）＋`#mclose`「✕ 關閉（ESC）」。
- 電腦：`.mhead::after` 強制換行；`.mtags`／`.pevr` 寬 `calc(100% - var(--gw))`（`--gw` 304／上班 262px）；`.cl .info` 七格 `minmax(70px,1fr)` 一行。
- 電腦：右側 `.cr` 用 `--up`（JS `fit()`＝`#chart.offsetTop` 減第一排下一列 offsetTop）往上補；消息分頁加 `.mpanel.nws` 取消。
- 手機（≤900px）：`.mrt` 一列置中，`#mclose` 只顯示 ✕（`font-size:0`＋`::before`），徽章 `nowrap`，趨勢排名與名稱同一行。
- `#livetag` 紅字：「收盤 13:30・明天 06:00 更新」（上櫃「今天 15:10 更新」、指數「稍後更新」）。
- **上班模式視窗大小固定**（`html.work .mpanel` 寬 min(78vw,1180px)、高 min(72vh,720px)）：11/26 使用者強調只能動裡面排法。
- 改版面要測全組合：有／無上下一檔 × 上班／一般 × 電腦／手機 × K線圖／消息（11/26 漏測無鈕，標籤擠進第一排）。

## 管理者畫線（粉紅 #ff5fd2；新 kind 要加進 worker 白名單）
- 平行線 chan（自動帶第二條）；杯柄 cup（點 4 下）；可點最後一根右邊空白；上一步／下一步；`extDraw` ◀◀◀▶▶▶（5／1 根）。

## 我的自選💖
- 代號左 `.fv`（`fvBtn`）點加入／取消；導覽 `#myfav` 依族群分區、成交值排（`.fgl`）。
- 存 localStorage `fav_TW／US`；管理者（cookie `adm=1`）另存 KV `fav/TW|US`，`/api/fav?m=`（`favRoute`，未登入 403）；台股 KV 空時用 `state/watchlist_tw`。

## 大量K棒（日週K，台美）
- `scripts/bigvol.py`（`test_bigvol*.py`）：日K近 20 根內、近 60 根量前 5、≥前 20 根均量 1.5 倍；週K `bigvol_w` 近 10 週、26 週前 5、≥前 4 週 1.5 倍，未收完週不算。
- 欄位 `bv`／`bvd`、`bw`／`bwd`；週鈕預設週K（`__bvCtx==="W"`）；「大量高低」畫高中低三線。
- 美股用成交值＝量×收盤（`US_BV_D/W`，20 日均 ≥500 萬美元），不改回股數（AMD 會抓錯）。

## 週K趨勢排名（台股；美股 11/26 推 main 待驗證）
- `analyze.py trend_rank()` 欄位 `tr`（0～100）＝26 週報酬（跳過最近 1 週）排名×0.5＋收盤÷52 週高排名×0.5。只當描述、不寫「會漲」。
- `trChip(s)`（前10%金、前20%天藍、其餘灰）、`TR_HELP`（`.tri`／`.trpop`）；篩選 `tr20`（≥80）、排序 `SORTS` `tr`。

## 11/28 畫線：杯柄調整與弧（使用者要求）
- 杯柄點完 4 點不直接存：進調整列（`cupAdj()`，按鈕 `cu-*`）弧度加深／變淺、放大縮小（以杯口中點縮放）、左右移 3 根、上下移 1%，點圖＝設杯底價位，`cu-ok` 才進取名儲存；日期↔索引用 `idxOfDate`／`dateOfIdx`，週月 K 不超出現有 K 棒。
- 杯弧改「以杯底為最低點、左右各一段拋物線」（原三點拋物線在杯底靠一邊時會凹過頭，2610 驗證過）。
- 畫線後自動重算已送出時，手動再按顯示「不用再按」（`recmp/TWd` 存 `auto`；`worker.js dispatchRecmp`）。
