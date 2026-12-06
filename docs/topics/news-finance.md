# 主題：新聞、重訊、目標價與財報
12/3 前原文 `docs/archive/archive_news-finance_1203b.md`（更早 `archive_news-finance*.md`）。判讀指令與金鑰輪替見 `news-label-lab.md`。

## 新聞來源（`scripts/news.py`）
- 經濟日報、工商、鉅亨（API＋逐檔 `search_arts`、`meta.rot`）、MoneyDJ（4 分類，排除 5850web）、中央社、優分析、科技新報、Yahoo股市。
- 抓不到全文＝付費跳過；DIGITIMES／財訊／自由不做；經濟日報兩岸、基金、房地產不補。RSS 只有最新 20 篇（故加夜間兩輪）。
- 手動補文章 `data/news_extra.txt`（每行一網址）；改版排查 `curl -s -m 20 -A "Mozilla/5.0" <網址>`（403／429／空白＝被擋）。查漏：看 `md5(連結)[:16]` 是否在 news-data 的 `seen.json`。

## AI 與節流
- 只用 Gemini 免費；`pick_models()` 挑最新 flash-lite→flash（新型號先 `self_check()`）；全掛寫 `news_fatal.flag`。`BLOCKED_MODELS` 暫停 gemini-3.8-flash（太慢）；11/27 起不用 3.5-flash 備援。
- `judge()` flash-lite（4 次）→ flash（2 次）→ flash-lite（2 次）；503 不排除型號，額度／下架／格式壞才排除；測試 `test_news_fallback.py`。
- 第一次 429 等 50 秒（`WAIT_429`），再 429 才排除；Quota 429 暫停 1 小時、503 暫停 10 分鐘。
- 每批 ≤10 篇、批間 7 秒；優先關注清單＋成交值前 100（`priority_codes()`）；單輪 16 分鐘收工。補抓 `backfill=yes`（`NEWS_BACKFILL`）。

## 輸出與防呆
- news-data 分支（強制推送）：`s/<h%64>.json`、items/seen/tries/meta/daily/mops.json；發布前 `rm -f targets.json`。
- **防清空**：先 `git ls-remote`，clone 重試 4 次仍失敗或文章數少一半以上就不推。
- 偏多／偏空 `news_bias()`：近 7 天、只算事件＋法人、同檔同天同方向一次、差 ≥2。
- 設定頁：各來源篇數（連 3 輪 0 篇標紅）、各型號狀況（`daily.json` 的 `api`、`dirby`）；「新聞判斷日報」＝Worker `rptBlk`。日報是否讀 `dirby` 待確認（不必問使用者）。

## 重訊、目標價、關注清單
- 重訊 `scripts/mops.py`（鉅亨公告＋開放資料隔天校正）；「今天有重訊」＝上一交易日 13:30 後，連續重複只算第一次。
- 目標價 `scripts/targets.py`：FactSet 速報（每 2 小時）＋具名券商句子；0.3～3 倍現價、60 天、同家留最新、≥3 家才算最高／中位數／最低；一句多檔只收緊貼的（`targets._multi`）。待查 2454。
- 存 KV `state/targets_tw.json`，只有登入看得到（`SHOW_TARGETS` 預設關）；每檔至少留最新一筆，超過 60 天標「已超過 60 天」。
- 關注清單：KV `state/watchlist_tw`，`scripts/apply_watchlist.py` 寫入（<20 檔拒寫），來源分頁「關注股票_台股」；不放 GitHub。

## 財報與估值
- 月營收 `scripts/revenue.py`（`data/rev/<YYYY-MM>.json` 千元；1～12 號每天，其他只週日或有營收重訊）。EPS `scripts/eps.py`（`data/eps_cum.json`＋`data/eps_fm.json`）；三率 `scripts/margins.py`。
- 不足 13 個月不標月營收創新高、36 個月不標年增新高。回補 `revenue.py`／`eps.py`／`margins.py backfill`（可續跑）。
- **FinMind**：使用者平日白天自己在用，回補要台灣 18:00 後；Actions Secrets `FINMIND_TOKEN_1／_2`。本雲端打 FinMind 一律 402，不要打。
- PE／PB／殖利率 `scripts/valuation.py`：上市 `BWIBBU_d`、上櫃 `tpex_mainboard_peratio_analysis`（日期要同天）。

## 新聞小模型：12/4 已整個拿掉（使用者定），舊說明見 `docs/archive/archive_small_model_1204.md`；AI 摘要仍在（`summary.py`→news-data `sum.json`→`/api/sum?c=`；月統計 `news_month.py`）。
## 新聞重複標記（12/3 上線，main `e224aba`）
- `scripts/news.py` `mark_dup`／`same_event`：同一檔、72 小時內、標題 2-gram 相似度 ≥0.45（月份／季別不同不算）；只處理上修；第一則維持上修，之後的 d 改 0、`dup:1`、`d0:1`（原判斷）、`g`＝組別、`dr`＝對照第一則。每次存檔從原始 AI 判斷重算，第一則 30 天後消失時，剩下最早的自動變「首」。
- 前端 `loadNews`：第一則標綠「首」、重複標橘「NG」，同檔有 2 組以上加圈號（①②）；圖例一行（使用者 12/3 選 B）。檢查 `scripts/tests/test_news_dup.py`。試跑線上 3806 則上修有 67 則被改（1.8%）。
- 使用者說回家要構思「新聞」後續做法，等他說；之前的舊新聞不回頭補標，新規則從 12/3 21:00 起的新聞更新才生效。

- **12/5 要下市的公司不抓新聞**（未推 main，等使用者說可以推）：`news.py` `DELISTED`＝證交所終止上市名單（近 400 天）＋標題「公司名＋終止上市／下市」；`resolve()` 略過；燦坤風險提示、全額交割、現增憑證終止上市不算。舊新聞不動；美股不做。測試 `tests/test_news_delist.py`。
- **12/6 星星規則（使用者）**：月營收、季營收、單季 EPS 創歷史新高：最新一期 `🌟`、過去曾創高的期＝紅色 SVG 星（前端 `RSTAR`／`starOf`，類別 `rstar`，#FF3535／#FFAAAA／#FF7777、18px）。EPS 旗標 `fin.ehi`（台股 `eps.hi_flags`，資料自 2023、之前≥8 季；美股 `us_fin` 完整歷史、之前≥11 季；美股要 us.yml 重跑才有）。
