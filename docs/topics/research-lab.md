# 主題：AI 產業研究室（獨立私人網站；12/22 上線）
- 網址 `https://ai-industry-research-private.news-stockpatten.workers.dev`。程式在**私人 repo** `jrnobleyou-lgtm/ai-industry-research` 的 `private-worker/`（新對話用 `add_repo` 加入；先讀它的 README）。
- 架構：獨立 Worker＋獨立 KV、Google 登入只放行擁有者一人、Cloudflare Workers Builds 連私人 repo 的 main（推 main 即部署）。不用 Access／R2（開通要綁付款方式，使用者不付費）。
- 使用者 12/22 定：走獨立網站、**我寫程式**、之後 GPT 照 README 維護。原投資網站只在首頁放連結。
- 目前內容：V3.2.0 固定版（94 筆，頁面日期 12/21），直接寫進 KV `published/current.html`。使用者已登入驗收成功；別的帳號被拒只有模擬測試。
- 5 個 Cloudflare 機密已設；`PUBLISH_KEY` **未設**＝發布通道關閉。
## 12/22 下午進度
- V3.3 每日更新（GPT 寫）已併私人 repo main；14:16 手動跑成功。我查過 KV 頁面：94 筆在、有「待確認」、台美股 12/21。定時（週二～六 10:07）GitHub 端仍註解，使用者確認頁面後貼給 GPT 開啟（指令已給他一句話）。
- 使用者要**網站自己發現、搜尋、研究題材**（嫌現有美股新聞太少）。Opus 看過；V3.4 完整指令已給使用者貼 GPT：第一步只做美股，Tavily（免費每月 1000）＋標題來源詞頻＋Gemini 免費；不用 Google 新聞 RSS、不用 Gemini 搜尋功能（條款不允許）；第一步不接 SEC；不付費。GPT 先回來源清單與改法，使用者貼給我檢查。
- 使用者已加私人 repo 機密 `TAVILY_API_KEY`、`GEMINI_API_KEY`（未驗證能用）。
- 選項（未做，建議先不做）：原網站開一個要金鑰、唯讀的美股新聞出口給研究室。
- 發布要帶 `User-Agent`。美股內容只能在登入後。
