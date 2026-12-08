
- **12/8 網站導覽**：`runTour(steps,key,force)`＋`TOUR_HOME`／`TOUR_CHART`（index.html 最後）；第一次自動（localStorage `tour:home:v1`、`tour:chart:v1`，webdriver 自動化不跑）；首頁左下琥珀金「🧭 網站導覽」鈕、K 線視窗右上「🧭 導覽」鈕可重看。　12/8 擴充：`TOURS`（首頁 11＋步、型態篩選 scr、綜合篩選 mix、ETF etf、專業機構 funds、族群頁／狀態頁共用排序導覽 g／st；key `tour:<頁>:v1`），第一次進入自動跑、左下金鈕重看；`usedEl`（框實際內容）、`centerEl`（置中卡片）、步驟可帶 `act` 按鈕；美股頁整個不顯示導覽（使用者 12/8）。

- 圓弧 arc（12/5：點 3 下＝左端、頂或底、右端；畫完按「圓弧頂／圓弧底」切換、調弧度／大小／位置；worker 白名單已加）；平行線 chan、杯柄 cup（點 4 下→`cupAdj()` 調整列，`cu-ok` 才存）；上一步／下一步；`extDraw` ◀◀◀▶▶▶。自動重算已送出再按顯示「不用再按」。
