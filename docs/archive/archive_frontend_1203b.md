# 主題：前端畫面（site/index.html）
細節原文 `docs/archive/archive_frontend_1130.md`；更早與配色 `archive_frontend*.md`。

## 頁首與導覽
- ≥901px 寬 1260：`#ttl` 兩行（h1；`#asof`＋🧰`#xl` 同列 `.arow`）；≥1200 `#ttl{margin-bottom:-24px}`；901–1199 `.fz` 整組換行。`fitHdr()` 日期行蓋到指數列加 `html.hdrtall`。
- 手機 `html.nvA`、返回 `#hbk`；≤640 `#ttl`／`.arow` `display:contents`。美股／台股鈕 `#n-mkt`（電腦 `#mktrow`）。
- 指數 `pollIdx`＋`tfetch`（8 秒逾時）；管理者🔍`#cmpb` POST `/api/recompare?m=TW|US`（防連按台 10、美 30 分）。
- 置頂欄收合 `#hcb`（紫色毛玻璃）：localStorage `hdrc`、`html.hc`；展開 192／手機 314、收合 34px，`--hh` 跟著。
- 返回 `navStack`／`goPrev()`／`#ttBack`；搜尋 `fuzzyStocks()`（跨市場跳一次 `__bounced`、紀錄 `sqh_T／U`）。

## 首頁
- 五卡 →「盤後一眼看懂」（`mkcol`）→「強弱族群」（`swGroups()`／`swPanel()`，盤中每 2 分 `swLiveTick`）。
- 強弱族群：≥5 檔、成交值 <1 千萬不算；強勢＝6 成上漲＋中位數>0＋平均 ≥+2%（顯示平均、小字中位數）；弱勢＝6 成下跌、看中位數；沒達標列相對最強 3 個；重疊過半留高者。
- 族群排序 `GSORTS`＋自訂 `GSE`／`GSW`（🤚拖拉、雙三角＝`gsMove`）。ETF 頁盤中每 2 分重讀。
- 消息分頁 `site/f/<代號>.json`；多空比／情緒 `#funds`（`cftc_funds.py`、`sentiment.py`，不寫「對沖基金」）。

## 列表與篩選
- 排序 `sortList()`／`SORTK`／`SORTS`；篩選 `FILTERS`、反轉 `SUBF`（頂部只算 `dir==="bear"`）。
- 綜合：mops、revhi／yoyhi、m3up、nwup、本益比 6 顆、強勢、權值股 `wt`（`WTN` 50）、`tr20`。美股白名單：wk、td、m3up、大量4顆、tr20。
- data.js 台股 `geo` 只留 kind/dir/status/day，座標在 `site/s/<代號>.json`（美股照舊）。

## K 線視窗
- 預設還原 `ADJDEF`；形態最多 2 個；預設點最新一根；`valBar`（PE>100「獲利低基期」）；頸線 `neckJobs`。
- 支撐：前低＝最高點前最近未跌破波段低點（`calcStats().swingU`）、近期＝最高點後最低。
- 上下一檔 `__navList`、「2/N ▾」`navList()`；測試先設 `location.hash="#s-代號"` 再 `openStock`。
- 電腦第一排 `.mtitle`＋`.mrt`＋`#mclose`；`.mtags`／`.pevr` 寬 `calc(100% - var(--gw))`；右側 `.cr` 用 `--up`（`fit()`）。手機 ≤900 `.mrt` 一列置中、`#mclose` 只 ✕。
- `#livetag`：「收盤 13:30・明天 06:00 更新」（上櫃「今天 15:10」、指數「稍後更新」）。
- **上班模式視窗大小固定**（`html.work .mpanel` 寬 min(78vw,1180px)、高 min(72vh,720px)）。
- 改版面測全組合：有／無上下一檔 × 上班／一般 × 電腦／手機 × K線圖／消息／籌碼。
- **籌碼分頁（台股，11/29）**：琥珀金毛玻璃兩鈕「法人進出」（5/10/20/30 日累計四卡＋逐日明細）、「集保大戶持股比例」（級距金字塔、持股比例、股東人數；不滿 4 週也顯示本週數字，走勢滿 4 週才畫）；紅綠三角 `.ar`；`loadChip` 讀 `f/<代號>.json` 的 `inst`、`tdcc`。美股不做、ETF 只有法人；不仿三竹。

## 管理者畫線（粉紅 #ff5fd2；新 kind 要加進 worker 白名單）
- 平行線 chan、杯柄 cup（點 4 下→`cupAdj()` 調整列 `cu-*`，`cu-ok` 才存；杯弧＝杯底兩段拋物線）；上一步／下一步；`extDraw` ◀◀◀▶▶▶。
- 自動重算已送出再按顯示「不用再按」（`recmp/TWd` 存 `auto`）。

## 我的自選💖
- `.fv`（`fvBtn`）、導覽 `#myfav`；localStorage `fav_TW／US`；管理者另存 KV `fav/TW|US`（`/api/fav?m=`）；台股 KV 空時用 `state/watchlist_tw`。

## 大量K棒、週K趨勢排名
- `scripts/bigvol.py`：日K近 20 根內、60 根量前 5、≥前 20 均量 1.5 倍；週K近 10 週、26 週前 5、≥前 4 週 1.5 倍。欄位 `bv`／`bvd`、`bw`／`bwd`。美股用成交值（`US_BV_D/W`），不改回股數。
- `analyze.py trend_rank()` 欄位 `tr`（0～100）＝26 週報酬（跳過最近 1 週）排名×0.5＋收盤÷52 週高排名×0.5；只當描述。`trChip`（前10%金、20%天藍）、篩選 `tr20`、排序 `tr`；美股待驗證。
- 11/30 族群表「平均漲幅」`gAvgCell(g)`（檔數左邊，紅漲綠跌，不含新股／停牌）。使用統計前端 `trk(e,k,n)`／`trkPage(h)`：sendBeacon 送 `/api/track`（pg 頁面／fl 篩選鈕／st 五種型態／sk 個股），同事件 pg 60 秒、其餘 10 秒內不重送，美股不送；個股記在 `openStock` 的 `mountModal` 前。
- 11/30 消息分頁新聞列（只動 `.nw .it`）：標題 `a.nl`（`nlTitle()` 把最後 1～2 字或英數詞＋SVG 圖示 `.xi` 包成不換行 `.tl`）；來源 `.nsrc` #9CA3AF、時間 `.dt` #CBD5E1、分隔線 #27272A；AI 摘要框 `.aisum` 縮小（2px 8px、11.5px）。
