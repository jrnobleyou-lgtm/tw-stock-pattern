# 主題：台股頁首第二排（費半 SOXX／韓國綜合／日經225）與 SOXX 夜盤（12/7 做好，未推 main）
- **畫面**：`site/index.html` 的 `#idx2`（獨立一排，放在指數排與導覽列之間；CSS 用 order 5／nav 6／p 7，手機 order 4／5／6）。美股頁不用（頁首自己有 SOXX，`#idx2` 空的就隱藏）。實測各寬度導覽列只往下移新排自己的高度、沒有多餘空白。
- **資料**：SOXX 走既有 `/api/quote?s=SOXX&ext=1`；韓國／日經走 `/api/gq?k=KS11|N225`（上游網址在機密設定 `GLB_CFG`，程式碼不寫來源）；每 60 秒；韓日約延遲 20 分，用台灣時間平日 08:00～14:35 判斷「盤中／收盤」。SOXX 帶盤前／盤後小框（`splitExt`，不再 1 小時消失，框內標台灣時間）。
- **夜盤（登入 adm=1 才有）**：`/api/ovn?s=SOXX`（worker，要登入，不進 KV、10 秒快取）讀 Worker 機密設定 `OVN_URL`（含 `{s}`）；`parseOvn` 看「成交時間」分時段（美東 20:00～04:00＝夜盤），漲跌幅對正式盤收盤；有夜盤就不顯示盤後框，沒有顯示盤後＋「夜盤 —」；沒登入看不到夜盤格也打不到端點。**來源網站名稱不寫進公開文件**，要看請問使用者。
- **K 線（12/7 使用者要）**：點三格開 10 年日 K（週／月由前端整合）。worker `/api/gidx?k=SOXX|KS11|N225` 即時向上游抓（網址在機密設定 `GLB_CFG` 的 `h`），快取 1 小時、不進 KV；SOXX 要登入（美股不公開），所以沒登入時 SOXX 格不能點。`openIndex` 的 `SOXX/KS11/N225` 分支；`startLive(…,gl)` 的 `gl.open`（`asiaOpen`／`usMarketOpen`）、`gl.url`。
- **使用者定案**：三個指數與夜盤的來源網址都放機密設定（`GLB_CFG` 為 JSON：`{"KS11":{"name":"…","q":"當日 1 分線網址","h":"10 年日線網址"},"N225":{…},"SOXX":{"name":"…","h":"…"}}`；`OVN_URL` 單獨一個）、歷史版本不刪；夜盤授權未確認，所以只給登入者；備案：另一家券商的免費行情 API（需註冊）。
- **待上線**：見 `docs/HANDOFF.md` 待辦第 0 項（推 main 步驟、驗證、機密 `OVN_URL`／`GLB_CFG` 12/7 已存；沒存時韓日兩格不顯示、夜盤顯示「夜盤 —」）。
## 待辦步驟（12/7 寫；機密 `OVN_URL`、`GLB_CFG` 已存進 Worker，程式碼與文件不寫來源網站名稱）
① 交易日 08:50–13:50 不推；
  使用者說「可以推」後：`git fetch origin` → `git worktree add /tmp/mainwt origin/main`（先確認成功）→ 在 `/tmp/mainwt` 裡 `git checkout origin/claude/great-sagan-iexkij -- site/index.html site/worker.js docs/topics/global-idx.md docs/HANDOFF.md`（先 `git diff origin/main -- docs/HANDOFF.md` 看 main 的交接檔有沒有別人改過）→ commit → **單獨** `touch /tmp/claude-push-main-ok` → `git push origin HEAD:main`。
  
② 等 `update.yml` 跑完、`deploy` 有新版；5～10 分鐘後 `curl` 線上 `index.html` 與 `worker.js` grep `idx2`、`/api/gq`。公開測試：`curl 線上網址/api/gq?k=KS11` 要回 JSON（有 `c`）；`/api/gidx?k=KS11` 要回 `bars`；沒登入打 `/api/ovn?s=SOXX` 要 401。
③ 請使用者**登入後**打開 `線上網址/api/ovn?s=SOXX`：看到 `c`、`s:"夜盤"` 才算通（Worker 呼叫夜盤上游還沒實測；不通就回報錯誤碼，不要印出網址）。夜盤只在美東 20:00–04:00（台灣約 09:00–17:00 冬令）有資料。
④ 告訴使用者：美股頁 SOXX 新框要等下次 `us.yml`（週二 08:10）；不為此重跑（KV 額度）。
