# 主題：研究快照設計細節（總覽與接手待辦在 `research-snapshot.md`；鐵則：美股／快照／Token 不進公開處，文件不寫美股代號與名稱）
## KV 鍵
- 正式紀錄：`research/<tw|us|rot>/day/<日期>.json`（每市場每交易日一個獨立鍵，唯一真相來源）。衍生可重建：`m/<YYYY-MM>.json`（月分片）、`latest.json`（只有標頭）、`members/<分類版本>.json`＋`members/latest.json`（完整成分股）、`research/map.json`（跨市場對照層）。
- **已定案的紀錄不被改寫**：同一交易日已有 final＋ok 的紀錄時，分類版本不同的重跑（週六族群同步、除權息調整、推 main 都會觸發）一律略過（`skipped_class_change`），新分類由下一個交易日的紀錄反映。
- **缺日不偽造連續**：紀錄含 `continuity`（`prev_trade_date` 取自 `data.js` 的 `dates`、`gap`、`missing_dates`）；缺日時旗標補 `-`、連續天數重算、1 日變化給 null。
- 月分片寫失敗（例如超過大小上限）時仍更新 latest 並標 `month_stale`，步驟顯示失敗；下次成功會補回。researchtw 單次 PUT 上限 8 MB。
- `research/tw/` 只放台股內容（update.yml 讀得到那個前綴，日後不可把美股衍生欄位填進去）。
- 冪等：同市場同交易日重跑，內容相同零寫入；舊的或較不完整的不覆蓋新的（排序：狀態、完整度、產生時間）；latest 日期不倒退；寫入順序 day→月分片→latest→成分股，中斷後下次自動補；`verify`／`repair` 可檢查與重建衍生資料。KV 最終一致造成月分片漏日，靠 `repair` 或下一輪重建修復（測試有模擬）。
## 台股「官方資料到齊」怎麼判斷
- `site/data.js` 的 `live`、`asofM` 都可能混入盤中暫時價，不能單獨相信；台股用 `data/hist/YYYY-MM.csv`（只有官方日 K）的當日列數，上市、上櫃各自比對（≥97%）才算官方到齊；沒到齊＝暫時價，不寫入。
- 資料完整性（價格有效比例）與官方到齊分開判定；缺資料一律 `null`，不當成轉弱；資料不足的族群 `list: null`。
## 單位（已核對）
- 台美股 `vol` 都是張（千股），成交值＝收盤價×張×1000（台幣／美元）；`chg`、`w5` 是百分比；占比 `turnover_share_ratio` 是 0～1 比例；五國 `share_pct` 是 0～100 百分比、變化用 `_pp`（百分點）。
- 現有網站不一致處（照原樣移植、不改）：強弱族群門檻台美都是 1,000 萬（美股＝1,000 萬美元），5 日強勢美股是 500 萬美元；已寫進紀錄的 `params`。
## 對照層與回推
- 對照層以五國 CSV 的 sector 為基礎，用成分股重疊度算；保留一對多、原始分類；低可信度不歸類（列在 `low_confidence`）；人工修正放 `overrides`（存 KV）。
- 台股歷史回推暫緩（使用者 12/21）；可行但族群表只有現行版本，會有分類時點與倖存者偏差，要放獨立命名空間 `research/tw/rc/`。
## 測試
- `test_research_groups.py`、`test_research_parity.py`（前端 `swGroups`、小助手 `botGroups`／`botStrong5`、Python 三邊對同一份資料）、`test_research_snapshot.py`、`test_research_leak.py`（假機密＋假美股標記）、`test_research_api.py`（`research_api_check.js`）。
