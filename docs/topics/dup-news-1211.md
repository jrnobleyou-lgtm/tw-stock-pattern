# 主題：新聞重複修正、美股頁首順序／置中、美股摘要公司簡介（12/11）
- **重複原因**：新聞連結後面的 `utm_` 追蹤參數每次抓都不同，舊程式用整條連結算 id／key，同一篇被當成新文章、重複判讀（耗 Gemini 額度）。12/11 實測：美股 KV 1272 篇有 449 篇重複；台股 news-data `items.json` 20456 篇有約 6800 篇重複。
- **修法**：`canon()` 去掉 `utm_*／fbclid／gclid／mc_*` 與 `#` 後面再算雜湊。
- 美股 `scripts/us_news.py`（`canon`、`make_id`、`dedupe_old`，`run_prod` 一開始就清舊重複；已上 main `bb2cde6`，10:43 那輪清到 811 篇、重複 0；清理前備份在 KV `state/us_news.bak.json`，讀備份要用未編碼斜線 `values/state/us_news.bak.json`）。
- 台股 `scripts/news.py`（`canon`、`link_key`、`dedupe_items`；新舊 key 並認，`seen` 舊紀錄不失效，載入時自動去重）；測試 `scripts/tests/test_news_dedup.py`、`test_us_news.py` 的 `Dedup1211`。
- **台股修法已於 12/11 16:11 上 main（`43fc8a6`）**，`news-data` 篇數 20456→14164，下面是當時的待辦（已做完）：
  在工作分支 `claude/gifted-cannon-g82zm9` 的提交 `51f1140`（`news.py`＋測試）。**新對話要做**：①`git fetch origin claude/gifted-cannon-g82zm9`、用乾淨工作樹 `git worktree add /tmp/mainwt origin/main`（先確認成功）、`git cherry-pick 51f1140`；②`python3 -m unittest discover -s scripts/tests` 要過；
  ③**先單獨** `touch /tmp/claude-push-main-ok`（交易日 08:50–13:50 外才推；之後再 `git push origin HEAD:main`）；
  ④5～10 分鐘後確認下一輪 `news.yml` 成功，公開分支 `news-data` 的 `items.json` 篇數從 20456 降到約 1.3～1.4 萬、沒有大量重新判讀（看 Gemini 額度）。
- **美股頁首**：道瓊與那指對調（`US_COLS`，期貨跟著指數）；設定／字體被擠到下一排時指數列改置中（`fitHdr` 加 `header.ixwrap`，只在掉下去時啟動，沒掉下去不變）。使用者公司電腦 1920×1080、Windows 縮放約 125%、32 吋；原本因夜盤框使指數列太寬而偏右。已上 main（`1202fcfb`、`4b576dd6`），美股頁要等 `us.yml` 重跑才生效（12/11 11:00 已手動重跑一次，帶 `sumforce=1`）。
- **美股 AI 摘要公司簡介**：原本批次 `scripts/us_summary.py` 的提示詞沒有 `p` 欄，只有「點開即時產生」才寫簡介；12/11 已加 `p`（`bb2cde6`）。批次一天只做一次（`今天已做過`會略過），所以 `us.yml` 加手動輸入 `sumforce`（填 1＝強制重做）。
- **待使用者確認（美股登入看）**：頁首順序、指數列置中（請他傳整個螢幕截圖）、AI 摘要有沒有簡介、新聞消息頁不再重複。`us.yml` 12/11 11:00 那次結果要查（只看成功／失敗，美股內容不印）。
- 教訓：①算 id 用的網址要先去追蹤參數；②台股頁面共用檔改版面後，美股頁要重跑 `us.yml`（先查 KV 寫入量，今天重跑前只用了 117 次）；③「盤中」在本專案指台股交易日 08:50–13:50（推 main 的防呆 Hook），跟美股有沒有開盤無關。
