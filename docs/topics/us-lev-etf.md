# 主題：美股槓桿／反向 ETF（12/9 上線、12/10 使用者登入驗證完成）
濃縮前原文（含當初 grilling 四題與規劃）`docs/archive/archive_topics_1210.md`。
- 使用者原話：「以後槓桿跟反向 ETF 都要這樣顯示」＝顯示原股的新聞、反向的標「⚠️反向」。使用者定：只放庫存裡的、新族群「槓桿反向ETF」、由庫存自動帶入、台股不做、標籤選 A。
- **鐵則**：美股代號一律不寫進公開檔案與交接檔。
- **庫存在哪**：使用者另一份試算表（Worker 機密 `HOLD_SHEET`；Drive 檔名「交易績效追蹤_2026」，分頁「即時庫存_美股」，欄位有代號、名稱、槓桿＝是）。用 Google Sheets 工具讀。
## 程式
- Worker 端「庫存名稱 N倍XXX → 原股」對應：`usUnd`／`usUndOf`／`usHoldNews`（日報、消息分頁、AI 摘要都查原股；見 tg-report.md）。
- `site/worker.js` `levSync`（`runSchedule` 每小時前 10 分跑）：讀庫存「N倍XXX」→ KV `state/groups_us_lev.csv`（欄位同族群檔，把握度＝槓桿，族群＝槓桿反向ETF；沒變不寫）。
- `scripts/us_sync.py`：`pull` 併進 `data/groups_us_all.csv`；`push` 推回 KV 前濾掉「把握度＝槓桿」的列 → **不污染使用者分類檔，週六 `weekly-sync` 比對若看到這類列請忽略**。
- 前端 `site/index.html`：`lvt(s)` 名稱前標籤（槓桿琥珀框、⚠️反向紅底），用在族群頁個股列、搜尋結果標題。
- **K 線視窗「原股」鈕**（橘珊瑚毛玻璃 A 版，`b6a16a1`／`82093ff`）：標題列右側「原股 代號 中文名 ▶」，換成原股視窗並停在同一分頁；原股視窗有「◀ 回 …」鈕。程式 `lvU`、`ubt`、`.ubtn`；反向也有；只在美股頁。
- **新聞補抓模式**：`scripts/us_news.py` `run_prod(redo=True)`、`us_news.yml` 手動觸發輸入 `redo=1`（填 1，不寫任何代號）。舊文章全部重新比對，只有「多對到公司」的才換掉並重判。**`data/us_alias.json` 新增公司後要補抓舊文章才用**；沒新聞可補＝來源（約 48 小時內）真的沒報導。
## 以後要注意
- 買新槓桿 ETF：庫存名稱要是「N倍代號」「N倍反向代號」，原股要先登記在 `data/us_alias.json`（現 113 家）且在美股清單裡，按鈕與新聞才有。庫存新增／出清後，最多 1 小時進 KV、下次 `us.yml` 進頁面。
- 改完要讓 `us.yml` 重跑才進美股頁（先查當天 KV 寫入量，每天 1000 次），再請使用者登入 `/admin/` 驗證。
- 測試資料：下載線上台股 `data.js` 加美股補丁、改名成「2倍XXX」假 ETF（本機 Playwright）。
