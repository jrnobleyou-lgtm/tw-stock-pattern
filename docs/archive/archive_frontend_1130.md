# 封存：topics/frontend.md 11/30 濃縮前原文（濃縮版只留現行規則，細節在此）

# 主題：前端畫面（site/index.html）
舊細節、配色見 `docs/archive/archive_frontend*.md`。

## 頁首與導覽
- ≥901px 寬 1260px：`#ttl` 兩行（h1；`#asof`＋🧰`#xl` 同列 `.arow`）、設定 `#n-set`。≥1200：`#ttl{margin-bottom:-24px}`。
- `fitHdr()`：日期行蓋到指數列加 `html.hdrtall`、搜尋框 `margin-left` 補到標題右。901–1199：`.fz` 整組換行、鈕 `nowrap`。
- 手機導覽 `html.nvA`、返回 `#hbk`；≤640 `#ttl`／`.arow` `display:contents`。
- 「美股／台股」鈕 `#n-mkt`：電腦 `#mktrow`（A＋下）、手機 A＋右；點下顯示「切換中…」。
- 頁首指數 `pollIdx`＋`tfetch`（8 秒逾時）。管理者🔍`#cmpb`：POST `/api/recompare?m=TW|US`（防連按台 10、美 30 分）。
- 置頂欄收合鈕 `#hcb`（使用者選 C 款紫色毛玻璃，全頁面）：狀態 localStorage `hdrc`、`html.hc`；展開高 192／手機 314px、收合 34px，`--hh` 自動跟著。
- 返回 `navStack`／`goPrev()`／`restoreNav`、`#ttBack`；搜尋 `fuzzyStocks()`、跨市場跳一次 `__bounced`、最近紀錄 `sqh_T／U`。

## 首頁
- 五卡 →「盤後一眼看懂」（`mkcol`）→「強弱族群」（`swGroups()`／`swPanel()`，盤中每 2 分 `swLiveTick`）。
- 強弱族群：中位數、≥5 檔、成交值 <1 千萬不算、6 成漲／跌（強勢另需平均漲幅 ≥ +2%（欄位強勢顯示平均、小字寫中位數；弱勢維持中位數），11/29 使用者：低軌漲停多、中位數看不出；最近 60 天約 39 天有強勢族群；沒達標仍列相對最強 3 個）、重疊過半留高者、相對抗跌。
- 族群排序 `GSORTS`＋自訂 `GSE`／`GSW`（🤚拖拉、雙三角＝`gsMove`）。
- ETF 頁盤中每 2 分重讀。消息分頁 `site/f/<代號>.json`、多空比／情緒 `#funds`（`cftc_funds.py`、`sentiment.py`，不寫「對沖基金」）。

## 列表與篩選
- 排序 `sortList()`／`SORTK`、`SORTS`。篩選 `FILTERS`、反轉 `SUBF`（頂部只算 `dir==="bear"`）。
- 綜合：mops、revhi／yoyhi、m3up、nwup、本益比 6 顆、強勢、權值股 `wt`（`WTN` 50）、`tr20`。美股白名單：wk、td、m3up、大量4顆、tr20。
- data.js 台股 `geo` 只留 kind/dir/status/day，座標在 `site/s/<代號>.json`（美股照舊）。

## K 線視窗
- 預設還原 `ADJDEF`；形態最多 2 個；通道鈕見 patterns.md；預設點最新一根；`valBar`（PE>100 標「獲利低基期」）。
- 支撐：前低＝最高點前最近未跌破波段低點（`calcStats().swingU`）、近期＝最高點後最低；`findSupport` 不用。頸線 `neckJobs`。
- 上下一檔 `__navList`；「2/N ▾」`navList()`（`NVP`／`NVG`／`#nvbd`）。測試先設 `location.hash="#s-代號"` 再 `openStock`。
- 電腦第一排：`.mtitle`（單行截斷，滑過顯示全名族群）＋`.mrt`（K線圖／消息／上下一檔）＋`#mclose`「✕ 關閉（ESC）」。
- 電腦：`.mhead::after` 換行；`.mtags`／`.pevr` 寬 `calc(100% - var(--gw))`（304／上班 262px）；`.cl .info` 七格一行；右側 `.cr` 用 `--up`（JS `fit()`）往上補，消息分頁 `.mpanel.nws` 取消。
- 手機（≤900px）：`.mrt` 一列置中，`#mclose` 只顯示 ✕，徽章 `nowrap`，趨勢排名與名稱同一行。
- `#livetag` 紅字：「收盤 13:30・明天 06:00 更新」（上櫃「今天 15:10 更新」、指數「稍後更新」）。
- **上班模式視窗大小固定**（`html.work .mpanel` 寬 min(78vw,1180px)、高 min(72vh,720px)），只能動裡面排法。
- 改版面要測全組合：有／無上下一檔 × 上班／一般 × 電腦／手機 × K線圖／消息。

## 管理者畫線（粉紅 #ff5fd2；新 kind 要加進 worker 白名單）
- 平行線 chan（自動帶第二條）；杯柄 cup（點 4 下）；可點最後一根右邊空白；上一步／下一步；`extDraw` ◀◀◀▶▶▶（5／1 根）。
- 杯柄點完進調整列 `cupAdj()`（`cu-*`：弧度、以杯口中點縮放、左右移 3 根、上下移 1%、點圖設杯底），`cu-ok` 才取名儲存；週月 K 不超出現有 K 棒。
- 杯弧＝以杯底為最低點、左右各一段拋物線。自動重算已送出時手動再按顯示「不用再按」（`recmp/TWd` 存 `auto`）。

## 我的自選💖
- 代號左 `.fv`（`fvBtn`）；導覽 `#myfav` 依族群分區、成交值排。存 localStorage `fav_TW／US`；管理者另存 KV `fav/TW|US`（`/api/fav?m=`，未登入 403）；台股 KV 空時用 `state/watchlist_tw`。

## 大量K棒（日週K，台美）
- `scripts/bigvol.py`：日K近 20 根內、近 60 根量前 5、≥前 20 根均量 1.5 倍；週K近 10 週、26 週前 5、≥前 4 週 1.5 倍，未收完週不算。
- 欄位 `bv`／`bvd`、`bw`／`bwd`；「大量高低」畫高中低三線。美股用成交值（`US_BV_D/W`，20 日均 ≥500 萬美元），不改回股數（AMD 會抓錯）。

## 週K趨勢排名（美股 11/26 上線待驗證）
- `analyze.py trend_rank()` 欄位 `tr`（0～100）＝26 週報酬（跳過最近 1 週）排名×0.5＋收盤÷52 週高排名×0.5。只當描述、不寫「會漲」。
- `trChip(s)`（前10%金、前20%天藍、其餘灰）、`TR_HELP`；篩選 `tr20`（≥80）、排序 `tr`。
- 11/29 晚：K 線視窗新分頁「籌碼」（台股）：頂端毛玻璃琥珀金兩鈕「法人進出」「集保大戶持股比例」，版面刻意不仿三竹。法人＝N 日（5/10/20/30）累計四卡＋逐日明細（數字後淡橫條）；集保＝級距分布（金字塔）、持股比例走勢、股東人數（走勢累積滿 4 週才畫），增減用自製紅綠三角箭頭 `.ar`。程式 `loadChip`，資料讀 `f/<代號>.json` 的 `inst`、`tdcc`。美股不做、ETF 只有法人。
