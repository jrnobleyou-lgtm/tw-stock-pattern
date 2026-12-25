# 主題：研究快照（給研究室讀的唯讀資料；12/22 上線，12/23 起含五國）
**鐵則：美股、研究快照、Token 不進公開 GitHub／前端／日誌；文件與 commit 不寫美股代號與名稱。**
設計細節（KV 鍵、冪等、官方資料到齊判斷、單位、對照層、測試）在 `research-design.md`。
- 做什麼：把既有運算結果（台股 `site/data.js`、美股 `site/us/data.js`、五國 `rot.json`）每個交易日存一筆到 Cloudflare KV（`research/` 前綴），外部研究程式用 `RESEARCH_KEY` 唯讀讀取。不重抓、不重算。
- 程式：`scripts/research_groups.py`（強弱族群、5 日強勢，規則同網站）、`research_snapshot.py`（日紀錄、發布、對照層、五國、verify／repair）、`research_store.py`（假 KV／本機／Worker／Cloudflare API）、`data/research_params.json`（門檻參數）。
- Worker：`/api/research/{status,latest,day,history,map,params,members}`（`researchRoute`）；沒設 `RESEARCH_KEY` 整組回 503；讀取端要帶自訂 User-Agent。
- 權限：`update.yml` 用極窄的 OIDC 層 `researchtw`（只多讀寫 `research/tw/`）；`full` 層只認本專案 us／us_recompare／us_intraday 的 workflow_ref 路徑，不認名稱。
- 何時寫：台股 `update.yml` 發布後（只存官方版，上市約隔天 06:00～07:30 才到）；美股 `us.yml` 上傳後（`quiet.sh`）；都 `continue-on-error`。
- **五國**：每晚 20:20 五國排程多跑 `research_snapshot.py rot --rot-kv --store cf`（多寫 3 筆），紀錄含 `dates`（各國最近 10 個資料日）。族群不用 `map`，研究室專案（`daily/update.py` 的 `WithFive`）只認同名。
- 使用者已定：Token 與資料存他的私人 repo；台股歷史回推暫緩。
