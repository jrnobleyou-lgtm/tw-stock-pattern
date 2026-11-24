# 主題：前端畫面（site/index.html）
配色、版本常數、舊細節見 `docs/archive/archive_frontend.md`。

## 頁首與導覽
- 電腦 ≥901px、寬 1260px：`#ttl` 兩行（h1；`#asof`＋🧰`#xl` 同列 `.arow`）、搜尋框撐滿、上班模式最右、設定 `#n-set`。
- ≥1200：`#ttl{margin-bottom:-24px}` 指數列貼近搜尋框（900～1200 不拉）。`fitHdr()`（ResizeObserver）：日期行蓋到指數列加 `html.hdrtall`；搜尋框 `margin-left` 補到標題右邊（距離÷頁首 `style.zoom`，A＋最大 1.24）。
- 901–1199：`.fz` 放不下整組換行、按鈕 `nowrap`。手機導覽五顆一列 `html.nvA`、返回 `#hbk`；≤640 小工具與美股／設定／A－／A＋同排（`#ttl`／`.arow` `display:contents`）。
- 「美股／台股」鈕：電腦在 A＋下（`#mktrow`，頁首高 192）；手機在 A＋右（295）。
- 管理者🔍`#cmpb`（電腦在設定左、手機在日期排右；天空藍毛玻璃）：POST `/api/recompare?m=TW|US`（防連按台 10、美 30 分）；選項見 data.md「畫線比對」。
- 🧰小工具：停利停損試算器、台股玄學預測（外部網址）。返回：`navStack`／`goPrev()`／`restoreNav`、`#ttBack`、`TTV`／`TTA`。
- 搜尋容錯 `fuzzyStocks()`；跨市場跳一次 `__bounced`；最近搜尋 5 筆（`sqh_T／U`）。

## 首頁
- 五卡 →「盤後一眼看懂」（`mkcol`）→「強弱族群」（`swGroups()`／`swPanel()`）。
- 統計鈕 `.sum .chip[data-st]` 毛玻璃；通道標記下降綠（`.tag.chn.chd`）、上升金褐，圖上線仍橘。
- 強弱族群：中位數、≥5 檔、成交值 <1 千萬不算、6 成漲／跌、重疊過半留高者；另有相對抗跌。盤中每 2 分 `swLiveTick`。
- 族群排序 `GSORTS`＋自訂 `GSE`／`GSW`（`gso` 只存該裝置）：🤚拖拉、雙上三角＝`gsMove(name,-999)`、▲▼、雙下三角。

## 列表與篩選
- 漲跌欄 `chgCell`（漲跌停底色 `limPx`）；排序 `sortList()`／`SORTK`。
- 篩選 `FILTERS`、反轉 `SUBF`（頂部只算 `dir==="bear"`）。綜合：mops、revhi／yoyhi、m3up、nwup、本益比 6 顆、強勢、權值股 `wt`（`WTN` 50）。美股只有本週強勢、今日強勢、三率三升。
- data.js 台股 `geo` 只留 kind/dir/status/day，座標在 `site/s/<代號>.json`（美股不變）。

## K 線視窗
- 有除權息預設還原 `ADJDEF`；形態最多 2 個；通道鈕見 patterns.md；預設點最新一根。
- 支撐：前低＝最高點前最近未跌破的波段低點（`calcStats().swingU`）；近期＝最高點後最低；`findSupport` 不用。頸線紅漲綠跌 `neckJobs`。
- 上下一檔 `__navList`；`valBar`（PE>100 標「獲利低基期」）。
- 電腦 `.mrt` 包 K線／消息＋上下檔（上下排）、`#mclose` 右上 ✕、`.mtags` `flex:1 1 260px`；手機 `.mrt{display:contents}`。測試先 `location.hash="#s-代號"` 再 `openStock`。
- 選股清單「2/N ▾」`navList()`（`NVP`／`NVG`／`#nvbd`，細節見 archive）；在消息頁切換仍留消息頁。

## 管理者畫線（粉紅 #ff5fd2；新 kind 要加進 worker 白名單）
- 平行線 kind=chan：自動帶第二條，可加寬／縮小、翻面。杯柄 kind=cup：點 4 下（杯口左、杯底、杯口右、柄最低），杯身拋物線。
- 日K可點最後一根右邊空白；上一步／下一步。
- 線長度（日K 直線／平行線／水平線）：`extDraw` ◀◀◀▶▶▶（5／1 根）沿斜率伸縮，按住連續（放開由 window 收）、放開 0.5 秒存檔；`.dre`。

## 消息分頁：左財報右新聞（`site/f/<代號>.json`）；細節見 archive_frontend.md

## 專業機構多空比、市場情緒（`#funds`，台美都有）：細節在 archive_frontend.md
- 腳本 `cftc_funds.py`、`sentiment.py`（CNN 本雲端抓不到、Actions 抓得到）；不寫「對沖基金」；NAAIM 不做。

## 我的自選💖
- 代號左 `.fv`（`fvBtn`）：自選💖、否則線條愛心；點加入／再點取消，不開 K 線（capture 攔截）。
- 導覽「我的自選💖」在「我的畫線」右（`#myfav`）：依族群分區、依合計成交值排；族群框 `.fgl` 玫瑰粉毛玻璃（`window.FGV` 1 薄荷 2 玫瑰粉 3 淡灰）；欄位同列表。
- 存 localStorage `fav_TW`／`fav_US`；管理者（cookie `adm=1`）另存 KV `fav/TW|US`，`/api/fav?m=`（`favRoute`，未登入 403）；台股 KV 空時以關注清單 `state/watchlist_tw` 起始，美股從空。

## 大量K棒（11/23 日K、11/24 週K＋美股）
- 日K：近 20 根內、近 60 根量前 5、≥前 20 根均量 1.5 倍，取量最大那根；週K（`bigvol_w`）：近 10 週內、近 26 週日均量前 5、≥前 4 週日均量 1.5 倍，短週用日均量，沒收完的最新週不算。欄位 `bv`／`bvd`（日）、`bw`／`bwd`（週，bwd＝該週第一個交易日）；規則在 `scripts/bigvol.py`，測試 `test_bigvol*.py`。
- 篩選鈕（綜合篩選 `FILTERS` bvu／bvd／bwu／bwd，美股也有）：日＝金／天藍、週＝橘／靛藍（使用者選 A）毛玻璃；從週鈕點進 K 線預設開週K（`__bvCtx==="W"`）。K線「大量高低」鈕畫三條線，只從大量那根往右（大量高、中值紫紅、低）。
- 美股（11/24 使用者定）：台股同一套規則，但量改用「成交值＝量×收盤」（`analyze.py` `US_BV_D/W`，門檻近 20 日均成交值 ≥ 500 萬美元），才跟圖上柱子一致；改用股數＋2 倍前 3 名試過，AMD 會抓錯。約 7 成美股會有標籤，若嫌多再調。
