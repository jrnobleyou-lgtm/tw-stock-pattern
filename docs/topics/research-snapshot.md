# 主題：研究快照（主流族群研究資料介面；12/21 在工作分支開發，**12/21 已合併 main（242b80a）、12/22 已設 RESEARCH_KEY、台美股第一筆已寫入（讀取端要帶自訂 User-Agent）**）
**鐵則：美股、研究快照、Token 不進公開 GitHub／前端／日誌；文件與 commit 不寫美股代號與名稱。**
## 做什麼
- 把既有運算結果（台股 `site/data.js`、美股 `site/us/data.js`、五國 `rot.json`）每個交易日存成一筆紀錄到 Cloudflare KV（`research/` 前綴），給外部研究程式用專用 Token 唯讀讀取。不重抓、不重算原始資料。
- 檔案：`scripts/research_groups.py`（強弱族群、5 日強勢族群，規則同網站）、`research_snapshot.py`（日紀錄、發布、對照層、五國、verify／repair）、`research_store.py`（假 KV／本機資料夾／Worker／Cloudflare API）、`data/research_params.json`（門檻參數，主流狀態先不寫死）。
- Worker：`/api/research/{status,latest,day,history,map,params,members}`（`site/worker.js` 的 `researchRoute`）；沒設 `RESEARCH_KEY` 整組回 503。`update.yml` 另有極窄的 OIDC 層 `researchtw`（只多讀寫 `research/tw/`）。
- 工作流程：`update.yml` 發布後一步（台股，帶 `--hist-dir data/hist`）、`us.yml` 上傳後一步（美股，`quiet.sh`）；都 `continue-on-error`。五國排程的那一步**還沒加**（等使用者放行）。
## 接手待辦（12/21 換對話時的狀態；使用者每一步都要另外放行）
- 工作分支 `claude/sweet-gates-6tdhi3`（34f30a78）：開發完成、固定檢查 353 項全過、Opus 審查已修完（已定案紀錄不被新分類改寫、缺日不偽造連續、月分片失敗仍更新 latest、身分層純函式、成分股原型安全、PUT 上限 8 MB、對照層 Wilson 下限與同票不歸類）。工作分支落後 main 的資料更新，合併要用乾淨工作樹只帶這次的檔案。
- 使用者已定：Cloudflare KV＋專用 `RESEARCH_KEY` 唯讀 API；Token 等正式上線再建（他在 Cloudflare 後台設 Worker 機密，我給按法；外部研究程式放他的私人 GitHub repo，Token 存該 repo 機密、資料存該 repo 檔案）；五國跨國 CSV 對照要做；台股歷史回推暫緩；台股當日紀錄只存官方版（上市約隔天 06:00～07:30 才到）；五國正式排程修改待驗收後另外放行。
- 12/21 已改：`full` 層只認本專案 us／us_recompare／us_intraday 的 workflow_ref 路徑，不再認名稱。
## 上線前（都要使用者另外放行）
- Opus 審 `githubOidcOk` 新層與路由 → 合併 main → 使用者在 Cloudflare 設 `RESEARCH_KEY`（Worker 機密）→ 第一次台股、美股快照（先查當天 KV 寫入量；第一輪後請使用者親自看 Actions 紀錄確認沒有外洩；記下真實紀錄、月分片、成分股大小）→ 五國排程加一步（`research_snapshot.py rot`、`map`）。
- 設計細節（KV 鍵、冪等、官方資料到齊判斷、單位、對照層、測試）在 `research-design.md`。
- **12/23 五國接研究室（使用者同意做，畫面確認後上線）**：`rot` 紀錄加 `dates`（各國最近 10 個資料日）；每晚五國排程多跑 `research_snapshot.py rot --rot-kv --store cf`（多寫 3 筆）。族群對照不用 `map`（五國與台美股同一套名稱，研究室端只認同名）。研究室端在私人 repo `daily/update.py` 的 `WithFive`。
