# 主題：AI 產業研究室（獨立私人網站；12/22 上線）
- 網址 `https://ai-industry-research-private.news-stockpatten.workers.dev`。程式在**私人 repo** `jrnobleyou-lgtm/ai-industry-research` 的 `private-worker/`（新對話用 `add_repo` 加入；先讀它的 README）。
- 架構：獨立 Worker＋獨立 KV、Google 登入只放行擁有者一人、Cloudflare Workers Builds 連私人 repo 的 main（推 main 即部署）。不用 Access／R2（開通要綁付款方式，使用者不付費）。
- 使用者 12/22 定：走獨立網站、**我寫程式**、之後 GPT 照 README 維護。原投資網站只在首頁放連結。
- 目前內容：V3.2.0 固定版（94 筆，頁面日期 12/21），直接寫進 KV `published/current.html`。使用者已登入驗收成功；別的帳號被拒只有模擬測試。
- 5 個 Cloudflare 機密已設；`PUBLISH_KEY` **未設**＝發布通道關閉。
## 待辦
- 自動更新：**使用者 12/22 改定由 GPT 寫**（資料與研究進度在他那邊）；我給指令、檢查結果。指令已給：每天台灣約 10:00、直接發布、未經人工審核標「待確認」、狀態存私密 KV、併到私人 repo main 前要他同意。
- 使用者要自己設 `PUBLISH_KEY`（Cloudflare Worker 機密＋私人 repo Actions 機密，同一串）。
- 發布要帶 `User-Agent`（Python 預設 UA 會被 Cloudflare 擋，1010）。美股內容只能在登入後。
