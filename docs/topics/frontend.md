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
- **籌碼分頁（台股）**：琥珀金毛玻璃兩鈕「法人進出」（5/10/20/30 日）、「集保大戶持股比例」（不滿 4 週也顯示本週，走勢滿 4 週才畫）；`loadChip` 讀 `f/<代號>.json` 的 `inst`、`tdcc`。美股不做、ETF 只有法人；不仿三竹。
- 消息分頁讀 `site/f/<代號>.json`；新聞列標題 `a.nl`（`nlTitle()` 尾字＋圖示不換行），AI 摘要框 `.aisum`。

## 管理者畫線（粉紅 #ff5fd2；新 kind 要加進 worker 白名單）
- 圓弧 arc（12/5：點 3 下＝左端、頂或底、右端；畫完按「圓弧頂／圓弧底」切換、調弧度／大小／位置；worker 白名單已加）；平行線 chan、杯柄 cup（點 4 下→`cupAdj()` 調整列，`cu-ok` 才存）；上一步／下一步；`extDraw` ◀◀◀▶▶▶。自動重算已送出再按顯示「不用再按」。

- 籌碼分頁「集保大戶持股比例」一律預設進「持股比例走勢」（12/5 使用者定；不管滿不滿 4 週，不滿時該頁顯示「已累積 N 週」提示）。

## 我的自選💖
- `.fv`（`fvBtn`）、導覽 `#myfav`；localStorage `fav_TW／US`；管理者另存 KV `fav/TW|US`（`/api/fav?m=`）；台股 KV 空時用 `state/watchlist_tw`。

## 大量K棒、週K趨勢排名、使用統計
- `scripts/bigvol.py`：日K近 20 根內、60 根量前 5、≥前 20 均量 1.5 倍；週K近 10 週、26 週前 5、≥前 4 週 1.5 倍。欄位 `bv`／`bvd`、`bw`／`bwd`。美股用成交值，不改回股數。
- `analyze.py trend_rank()` 欄位 `tr`（0～100）＝26 週報酬排名×0.5＋收盤÷52 週高排名×0.5；`trChip`、篩選 `tr20`、排序 `tr`；美股待驗證。
- 使用統計 `trk(e,k,n)`／`trkPage(h)`：sendBeacon `/api/track`（pg／fl／st／sk），pg 60 秒、其餘 10 秒內不重送，美股不送。
- **12/8 K 線選項沿用**：`Chart.loadPrefs/savePrefs`，localStorage `ks:TW`／`ks:US`（日週月、形態、支撐、回檔%、反彈%、區間框、還原價、大量高低、均線開關、布林／DMI／KD／MACD）；臨時工具（畫線、剪刀、自訂區間）不存。「大量高低」鈕移到「均線」後面。
- **12/8 網站導覽**：`runTour(steps,key,force)`＋`TOUR_HOME`／`TOUR_CHART`（index.html 最後）；第一次自動（localStorage `tour:home:v1`、`tour:chart:v1`，webdriver 自動化不跑）；首頁左下琥珀金「🧭 網站導覽」鈕、K 線視窗右上「🧭 導覽」鈕可重看。
