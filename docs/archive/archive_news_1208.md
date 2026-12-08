# 新聞細節（從 topics/news-finance.md 搬出，12/8）
- `scripts/news.py` `mark_dup`／`same_event`：同一檔、72 小時內、標題 2-gram 相似度 ≥0.45（月份／季別不同不算）；只處理上修；第一則維持上修，之後的 d 改 0、`dup:1`、`d0:1`（原判斷）、`g`＝組別、`dr`＝對照第一則。每次存檔從原始 AI 判斷重算，第一則 30 天後消失時，剩下最早的自動變「首」。
- 前端 `loadNews`：第一則標綠「首」、重複標橘「NG」，同檔有 2 組以上加圈號（①②）；圖例一行（使用者 12/3 選 B）。檢查 `scripts/tests/test_news_dup.py`。試跑線上 3806 則上修有 67 則被改（1.8%）。
- **12/5 要下市的公司不抓新聞**（未推 main，等使用者說可以推）：`news.py` `DELISTED`＝證交所終止上市名單（近 400 天）＋標題「公司名＋終止上市／下市」；`resolve()` 略過；燦坤風險提示、全額交割、現增憑證終止上市不算。舊新聞不動；美股不做。測試 `tests/test_news_delist.py`。
- 目標價 `scripts/targets.py`：FactSet 速報（每 2 小時）＋具名券商句子；0.3～3 倍現價、60 天、同家留最新、≥3 家才算最高／中位數／最低；一句多檔只收緊貼的（`targets._multi`）。待查 2454。
- 手動補文章 `data/news_extra.txt`（每行一網址）；改版排查 `curl -s -m 20 -A "Mozilla/5.0" <網址>`（403／429／空白＝被擋）。查漏：看 `md5(連結)[:16]` 是否在 news-data 的 `seen.json`。
