# 主題：前端畫面（site/index.html）
濃縮前原文 `docs/archive/archive_topics_1210.md`；12/3 前 `docs/archive/archive_frontend_1203b.md`（頁首尺寸、K 線版面、新聞列顏色全文）；更早 `archive_frontend*.md`。

## 頁首與導覽（改之前先讀 archive，並照 CLAUDE.md 量間距）
- ≥901px 寬 1260：`#ttl` 兩行（h1；`#asof`＋🧰`#xl` 同列 `.arow`）；`fitHdr()` 日期行蓋到指數列加 `html.hdrtall`。手機 `html.nvA`、返回 `#hbk`；美股／台股鈕 `#n-mkt`（電腦 `#mktrow`）。
- 指數 `pollIdx`＋`tfetch`（8 秒逾時）；管理者🔍`#cmpb` POST `/api/recompare?m=TW|US`（防連按台 10、美 30 分）。
- 置頂欄收合 `#hcb`（紫色毛玻璃）：localStorage `hdrc`、`html.hc`，`--hh` 跟著。返回 `navStack`／`goPrev()`／`#ttBack`；搜尋 `fuzzyStocks()`（跨市場跳一次 `__bounced`）。
- **網站導覽**（12/8）：`runTour`＋`TOURS`（index.html 最後）：首頁、scr、mix、ETF、funds，族群頁／狀態頁共用排序導覽（key `tour:<頁>:v1`）；第一次自動跑、左下金鈕重看；步驟可帶 `act`、`usedEl`、`centerEl`；美股頁不顯示；webdriver 不跑。細節 `docs/archive/archive_frontend_1208.md`。

## 首頁
- 五卡 →「盤後一眼看懂」（`mkcol`、`mktCards()`）→「強弱族群」（`swGroups()`／`swPanel()`，盤中每 2 分 `swLiveTick`）。
- 強弱族群：≥5 檔、成交值 <1 千萬不算；強勢＝6 成上漲＋中位數>0＋平均 ≥+2%；弱勢＝6 成下跌、看中位數；沒達標列相對最強 3 個；重疊過半留高者。
- 族群排序 `GSORTS`＋自訂 `GSE`／`GSW`（🤚拖拉、雙三角＝`gsMove`）。族群表「平均漲幅」`gAvgCell(g)`（不含新股／停牌）。多空比 `#funds`（不寫「對沖基金」）。

## 列表與篩選
- 排序 `sortList()`／`SORTK`／`SORTS`；篩選 `FILTERS`、反轉 `SUBF`（頂部只算 `dir==="bear"`）。新增篩選鈕要補 worker `TRK_FN`（bot.md）。
- 綜合：mops、revhi／yoyhi、m3up、nwup、本益比 6 顆、強勢、權值股 `wt`（`WTN` 50）、`tr20`、法人 9 顆（chips-filter.md）。美股白名單：wk、td、m3up、大量4顆、tr20。
- data.js 台股 `geo` 只留 kind/dir/status/day，座標在 `site/s/<代號>.json`（美股照舊）。大量K棒、週K趨勢排名、使用統計細節 `docs/archive/archive_frontend_1208b.md`。

## K 線視窗
- 預設還原 `ADJDEF`；形態最多 2 個；預設點最新一根；`valBar`（PE>100「獲利低基期」）；頸線 `neckJobs`。支撐：前低＝最高點前最近未跌破波段低點（`calcStats().swingU`）、近期＝最高點後最低。
- 上下一檔 `__navList`、「2/N ▾」`navList()`；換股票停原分頁（`curTab()`、`__keepTab`）。本機測試先設 `location.hash='#s-代號'` 再 `openStock`，K 線才會載完。
- `#livetag`：「收盤 13:30・明天 06:00 更新」（上櫃「今天 15:10」）。**上班模式視窗大小固定**（`html.work .mpanel`）。
- 改版面測全組合：有／無上下一檔 × 上班／一般 × 電腦／手機 × K線圖／消息／籌碼。
- **選項沿用**（12/8）：`Chart.loadPrefs/savePrefs`，localStorage `ks:TW`／`ks:US`（日週月、形態、支撐、回檔%、反彈%、區間框、還原價、大量高低、均線開關、布林／DMI／KD／MACD）；臨時工具（畫線、剪刀、自訂區間）不存。
- **分頁鈕毛玻璃四色**（12/8）：`.mtabs .btn[data-mt=k|n|c|s]`＝金／藍／綠／粉紅（AI摘要不要紫）；選到的更亮。K 線右上「🧭 導覽」`TOUR_CHART` 四步（AI摘要沒資料自動略過），自動跳出 key 仍 `tour:chart:v1`。
- 消息分頁讀 `site/f/<代號>.json`；只顯示新聞「主角」（`x.m!==0`，見 news-ai-sum.md）；標題 `a.nl`（`nlTitle()` 尾字＋圖示不換行），AI 摘要框 `.aisum`。
- 籌碼分頁（台股）：琥珀金毛玻璃兩鈕等細節 `docs/archive/archive_frontend_1208b.md`；「集保大戶持股比例」一律預設進「持股比例走勢」（12/5 使用者定；不滿 4 週顯示「已累積 N 週」）。

## 管理者畫線（粉紅 #ff5fd2；新 kind 要加進 worker 白名單）
- 圓弧 arc 細節 `docs/archive/archive_frontend_1208.md`（點 3 下＝左端、頂或底、右端）。頸線見 draw-neck.md。

## 我的自選💖
- `.fv`（`fvBtn`）、導覽 `#myfav`；localStorage `fav_TW／US`；管理者另存 KV `fav/TW|US`（`/api/fav?m=`）；台股 KV 空時用 `state/watchlist_tw`。
## 12/14 手機版 K 線視窗
- 手機（≤900px）關閉鈕 ✕ 在左上角（42×40）、其他列按鈕放大（使用者選「大」）；樣式在 `site/index.html` 最後一個 `<style>` 區塊。大量K棒標籤（日／週）改 `bvJobs`：找空白放深色小標籤，線連到K棒頂端或底端，不碰K棒與文字（做法同「目前」箭頭）。**給使用者看的截圖要先放大自己檢查有沒有重疊**（12/14 被抱怨兩次）。
- **12/24 開頁速度（使用者同意全做）**：①頁首先留位置：`</header>` 後的小段程式照上次高度（localStorage `hdrh2:市場:寬度`，沒有就用預設值）放佔位，`hdrDone()` 數字到齊後放開並存高度；改頁首高度要同步改預設值。
  ②綜合／型態篩選 `putList()`：新切進來先畫 40 檔，其餘每批 120 檔補完；返回上一頁、頁內勾選一次畫完；點股票前 `__flush` 先補完。③`fitHdr` 在 900px 以下直接略過。④背景圖改 `bg.webp`，圖片快取一天（`_headers`，換圖要換檔名）。
  ⑤`/api/tx` 期交所連不上時記 5 分鐘，直接用備援（`tx_check.js`）；頁首先畫加權／櫃買再補台指期。⑥`/api/quote` 台股較慢＝測試機在美國、Worker 也在美國機房，繞回證交所造成，沒改。
