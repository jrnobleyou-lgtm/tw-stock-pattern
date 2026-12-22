# 主題：AI 產業研究室（獨立私人網站；12/22 上線）
- 網址 `https://ai-industry-research-private.news-stockpatten.workers.dev`。程式在**私人 repo** `jrnobleyou-lgtm/ai-industry-research` 的 `private-worker/`（新對話用 `add_repo` 加入；先讀它的 README）。
- 架構：獨立 Worker＋獨立 KV、Google 登入只放行擁有者一人、Cloudflare Workers Builds 連私人 repo 的 main（推 main 即部署）。不用 Access／R2（開通要綁付款方式，使用者不付費）。
- 使用者 12/22 定：走獨立網站、**我寫程式**、之後 GPT 照 README 維護。原投資網站只在首頁放連結。
- 目前內容：V3.2.0 固定版（94 筆，頁面日期 12/21），直接寫進 KV `published/current.html`。使用者已登入驗收成功；別的帳號被拒只有模擬測試。
- 5 個 Cloudflare 機密已設；`PUBLISH_KEY` **未設**＝發布通道關閉。
## 待辦
- 自動更新（使用者 12/22 要）：**直接發布，不確定的地方在頁面標「待確認」**，看到再改（他沒時間逐次審）。下一步：讀私人 repo `acceptance/` 裡 GPT 的研究引擎（目前要先 `review_summary` 才能 `publish`、狀態檔要跨次保存且不可進 Git／artifact），列出要改什麼、使用者要設什麼，**先給他看再做**。
- 發布要帶 `User-Agent`（Python 預設 UA 會被 Cloudflare 擋，1010）。美股內容只能在登入後。
