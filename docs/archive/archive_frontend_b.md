# 封存：frontend.md 11/26 濃縮前原文

11/26 濃縮時刪掉或縮短的細節：趨勢排名色塊的版面描述（名稱下白字色塊＋「趨勢排名」＋ⓘ）、自選導覽配色三版（1 薄荷 2 玫瑰粉 3 淡灰）、🔍比對鈕顏色（天空藍毛玻璃）、「11/26」上線流水帳（已分散寫回各節）、消息分頁／多空比小節併成一行。以下為濃縮前全文，供查證。

---

# 主題：前端畫面（site/index.html）
配色、版本常數、舊細節見 `docs/archive/archive_frontend.md`。

## 頁首與導覽
- 電腦 ≥901px、寬 1260px：`#ttl` 兩行（h1；`#asof`＋🧰`#xl` 同列 `.arow`）、設定 `#n-set`。
- ≥1200：`#ttl{margin-bottom:-24px}`（900～1200 不拉）。`fitHdr()`（ResizeObserver）：日期行蓋到指數列加 `html.hdrtall`、搜尋框 `margin-left` 補到標題右邊（除以 `style.zoom`）。
- 901–1199：`.fz` 整組換行、按鈕 `nowrap`。手機導覽 `html.nvA`、返回 `#hbk`；≤640 `#ttl`／`.arow` `display:contents`。「美股／台股」鈕：電腦 `#mktrow`（A＋下）、手機 A＋右。
- 管理者🔍`#cmpb`（天空藍毛玻璃）：POST `/api/recompare?m=TW|US`（防連按台 10、美 30 分）；選項見 data.md「畫線比對」。
- 🧰小工具：停利停損試算器、台股玄學預測。返回：`navStack`／`goPrev()`／`restoreNav`、`#ttBack`、`TTV`／`TTA`。
- 搜尋 `fuzzyStocks()`；跨市場跳一次 `__bounced`；最近搜尋 5 筆（`sqh_T／U`）。

## 首頁
- 五卡 →「盤後一眼看懂」（`mkcol`）→「強弱族群」（`swGroups()`／`swPanel()`，盤中每 2 分 `swLiveTick`）。
- 統計鈕 `.sum .chip[data-st]` 毛玻璃；通道標記下降綠（`.tag.chn.chd`）、上升金褐，圖上線仍橘。
- 強弱族群：中位數、≥5 檔、成交值 <1 千萬不算、6 成漲／跌、重疊過半留高者；另有相對抗跌。
- 族群排序 `GSORTS`＋自訂 `GSE`／`GSW`（`gso` 只存該裝置）：🤚拖拉、雙上三角＝`gsMove(name,-999)`、▲▼、雙下三角。

## 列表與篩選
- 漲跌 `chgCell`（`limPx`）；排序 `sortList()`／`SORTK`。篩選 `FILTERS`、反轉 `SUBF`（頂部只算 `dir==="bear"`）。
- 綜合：mops、revhi／yoyhi、m3up、nwup、本益比 6 顆、強勢、權值股 `wt`（`WTN` 50）。美股只有本週強勢、今日強勢、三率三升。
- data.js 台股 `geo` 只留 kind/dir/status/day，座標在 `site/s/<代號>.json`（美股不變）。

## K 線視窗
- 預設還原 `ADJDEF`；形態最多 2 個；通道鈕見 patterns.md；預設點最新一根。
- 支撐：前低＝最高點前最近未跌破波段低點（`calcStats().swingU`）、近期＝最高點後最低；`findSupport` 不用。頸線 `neckJobs`。
- 上下一檔 `__navList`；`valBar`（PE>100 標「獲利低基期」）。
- 電腦 `.mrt`、`#mclose`、`.mtags`；手機 `.mrt{display:contents}`。測試先 `location.hash="#s-代號"` 再 `openStock`。
- 選股清單「2/N ▾」`navList()`（`NVP`／`NVG`／`#nvbd`）；在消息頁切換仍留消息頁。

## 管理者畫線（粉紅 #ff5fd2；新 kind 要加進 worker 白名單）
- 平行線 kind=chan（自動帶第二條）；杯柄 kind=cup（點 4 下，杯身拋物線）；日K可點最後一根右邊空白；上一步／下一步。
- 線長度 `extDraw` ◀◀◀▶▶▶（5／1 根，沿斜率，按住連續）；`.dre`。

## 消息分頁（`site/f/<代號>.json`）、專業機構多空比／市場情緒（`#funds`，台美都有）：細節在 archive_frontend.md
- 腳本 `cftc_funds.py`、`sentiment.py`（CNN 本雲端抓不到、Actions 抓得到）；不寫「對沖基金」；NAAIM 不做。

## 我的自選💖
- 代號左 `.fv`（`fvBtn`）：點加入／再點取消，不開 K 線（capture 攔截）。
- 導覽 `#myfav`（「我的畫線」右）：依族群分區、依合計成交值排；`.fgl` 玫瑰粉毛玻璃（`window.FGV` 1 薄荷 2 玫瑰粉 3 淡灰）。
- 存 localStorage `fav_TW`／`fav_US`；管理者（cookie `adm=1`）另存 KV `fav/TW|US`，`/api/fav?m=`（`favRoute`，未登入 403）；台股 KV 空時以 `state/watchlist_tw` 起始。

## 大量K棒（日K、週K，台美都有）
- 規則在 `scripts/bigvol.py`（測試 `test_bigvol*.py`）：日K近 20 根內、近 60 根量前 5、≥前 20 根均量 1.5 倍；週K `bigvol_w` 近 10 週、26 週前 5、≥前 4 週 1.5 倍，未收完週不算。欄位 `bv`／`bvd`、`bw`／`bwd`。
- 篩選 `FILTERS` bvu／bvd／bwu／bwd：日＝金／天藍、週＝橘／靛藍（使用者選 A）毛玻璃；週鈕點進預設週K（`__bvCtx==="W"`）。「大量高低」鈕從大量那根往右畫三條線（高、中值紫紅、低）。
- 美股（使用者定）：量改用成交值＝量×收盤（`analyze.py` `US_BV_D/W`，近 20 日均成交值 ≥ 500 萬美元）；不要改回股數（AMD 會抓錯）。

## 週K趨勢排名（11/25，台股；美股之後）
- `analyze.py trend_rank()` 寫欄位 `tr`（0～100，100＝全市場最強）＝26 週報酬（跳過最近 1 週）排名×0.5＋收盤÷52 週高排名×0.5（還原價週K）；回測見 `docs/archive/archive_research_wkbt.md`（大盤多頭有效、空頭反向，只當描述，不寫「會漲」）。
- 前端：`trChip(s)`（名稱下方白字色塊＋「趨勢排名」＋ⓘ，前10%金、前20%天藍、其餘灰；使用者選版本 3）、`TR_HELP` 說明浮窗（`.tri`／`.trpop`）、K 線視窗標題同款；綜合篩選 `tr20`（≥80，美股白名單不含）。
- 11/26：排序選項加「趨勢排名（強到弱）」（`SORTS` `tr`，美股隱藏）；美股／台股切換鈕 `#n-mkt` 放大版本3（約 86×49、天藍毛玻璃，點下去顯示「切換中…」）；頁首指數更新 `pollIdx` 用 `tfetch`（8 秒逾時、try 包住一定排下一次）；ETF 頁停在畫面時盤中每 2 分鐘重讀。

## 11/26 濃縮移出（來自 `docs/topics/frontend.md`）
為了放進 11/26 K 線視窗標題列重排的內容，以下細節移出或縮短（原文）：
- ≥1200：`#ttl{margin-bottom:-24px}`（900～1200 不拉）。`fitHdr()`：日期行蓋到指數列加 `html.hdrtall`、搜尋框 `margin-left` 補到標題右（除以 `style.zoom`）。
- 「美股／台股」鈕 `#n-mkt`：電腦 `#mktrow`（A＋下）、手機 A＋右；版本3 約 86×49 天藍毛玻璃，點下顯示「切換中…」。
- 頁首指數 `pollIdx` 用 `tfetch`（8 秒逾時，try 包住，一定排下一次）。
- 🧰停利停損試算器、台股玄學預測。返回：`navStack`／`goPrev()`／`restoreNav`、`#ttBack`、`TTV`／`TTA`。
- 搜尋 `fuzzyStocks()`、跨市場跳一次 `__bounced`、最近 5 筆 `sqh_T／U`。
- 統計鈕 `.sum .chip[data-st]` 毛玻璃；通道標記下降綠（`.tag.chn.chd`）、上升金褐，圖上線仍橘。
- 族群排序 `GSORTS`＋自訂 `GSE`／`GSW`（`gso` 只存該裝置）：🤚拖拉、雙上三角＝`gsMove(name,-999)`、▲▼、雙下三角。
- ETF 頁停在畫面時盤中每 2 分重讀。消息分頁 `site/f/<代號>.json`、多空比／情緒 `#funds`（台美，`cftc_funds.py`、`sentiment.py`，不寫「對沖基金」）細節見 archive_frontend.md。
- 漲跌 `chgCell`（`limPx`）；排序 `sortList()`／`SORTK`、`SORTS`。
- 綜合篩選舊寫法：「美股只有本週強勢、今日強勢、三率三升」（已過期：origin/main 的 `index.html` 美股白名單已是 wk、td、m3up、bvu、bvd、bwu、bwd、tr20）。
- 電腦 `.mrt`、`#mclose`、`.mtags`；手機 `.mrt{display:contents}`（已過期：11/26 手機改成 `.mrt` 一列置中）。
- 平行線 kind=chan（自動帶第二條）；杯柄 kind=cup（點 4 下，杯身拋物線）；日K可點最後一根右邊空白；上一步／下一步。
- 線長度 `extDraw` ◀◀◀▶▶▶（5／1 根，沿斜率，按住連續）；`.dre`。
- 代號左 `.fv`（`fvBtn`）點加入／再點取消，不開 K 線（capture 攔截）。
- 導覽 `#myfav`（「我的畫線」右）：依族群分區、合計成交值排；`.fgl` 玫瑰粉毛玻璃（`window.FGV`）。
- 篩選 bvu／bvd／bwu／bwd：日＝金／天藍、週＝橘／靛藍毛玻璃（使用者選 A）；週鈕點進預設週K（`__bvCtx==="W"`）。「大量高低」鈕從大量那根往右畫高、中值（紫紅）、低三條線。
- 美股（使用者定）：用成交值＝量×收盤（`analyze.py` `US_BV_D/W`，近 20 日均成交值 ≥500 萬美元），不改回股數（AMD 會抓錯）。
- ## 週K趨勢排名（台股；美股待做）（已過期：美股版 11/26 已推 main，待驗證）
- `analyze.py trend_rank()` 欄位 `tr`（0～100，100 最強）＝26 週報酬（跳過最近 1 週）排名×0.5＋收盤÷52 週高排名×0.5（還原價週K）。只當描述、不寫「會漲」（回測 `archive_research_wkbt.md`）。
- 前端 `trChip(s)`（前10%金、前20%天藍、其餘灰；使用者選版本3）、`TR_HELP` 浮窗（`.tri`／`.trpop`）、K 線標題同款；篩選 `tr20`（≥80）、排序「趨勢排名（強到弱）」（`SORTS` `tr`），美股都隱藏。

---
