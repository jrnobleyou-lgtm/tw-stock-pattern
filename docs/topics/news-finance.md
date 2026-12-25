# 主題：新聞、重訊、目標價與財報
12/3 前原文 `docs/archive/archive_news-finance_1203b.md`（更早 `archive_news-finance*.md`）。判讀指令與金鑰輪替見 `news-label-lab.md`。

## 新聞來源（`scripts/news.py`）
- 經濟日報、工商、鉅亨（API＋逐檔 `search_arts`、`meta.rot`）、MoneyDJ（4 分類，排除 5850web）、中央社、優分析、科技新報、引用新聞來源。
- 抓不到全文＝付費跳過；DIGITIMES／財訊／自由不做；經濟日報兩岸、基金、房地產不補。RSS 只有最新 20 篇（故加夜間兩輪）。
- 手動補文章 `data/news_extra.txt`，格式見 `docs/archive/archive_news_1208.md`。

## AI 與節流
- 只用 Gemini 免費；`pick_models()` 挑最新 flash-lite→flash（新型號先 `self_check()`）；全掛寫 `news_fatal.flag`。`BLOCKED_MODELS` 暫停 gemini-3.8-flash（太慢）；11/27 起不用 3.5-flash 備援。
- `judge()` flash-lite（4 次）→ flash（2 次）→ flash-lite（2 次）；503 不排除型號，額度／下架／格式壞才排除；測試 `test_news_fallback.py`。
- 第一次 429 等 50 秒（`WAIT_429`），再 429 才排除；Quota 429 暫停 1 小時、503 暫停 10 分鐘。
- 每批 ≤10 篇、批間 7 秒；優先關注清單＋成交值前 100（`priority_codes()`）；單輪 16 分鐘收工。補抓 `backfill=yes`（`NEWS_BACKFILL`）。

## 輸出與防呆
- news-data 分支（強制推送）：`s/<h%64>.json`、items/seen/tries/meta/daily/mops.json；發布前 `rm -f targets.json`。
- **防清空**：先 `git ls-remote`，clone 重試 4 次仍失敗或文章數少一半以上就不推。
- 偏多／偏空 `news_bias()`：近 7 天、只算事件＋法人、同檔同天同方向一次、差 ≥2。
- 設定頁：各來源篇數（連 3 輪 0 篇標紅）、各型號狀況（`daily.json` 的 `api`、`dirby`）；「新聞判斷日報」＝Worker `rptBlk`。

## 重訊、目標價、關注清單
- 重訊 `scripts/mops.py`（鉅亨公告＋開放資料隔天校正）；「今天有重訊」＝上一交易日 13:30 後，連續重複只算第一次。
- 目標價細節見 `docs/archive/archive_news_1208.md`（`scripts/targets.py`）。
- 存 KV `state/targets_tw.json`，只有登入看得到（`SHOW_TARGETS` 預設關）；每檔至少留最新一筆，超過 60 天標「已超過 60 天」。
- 關注清單：KV `state/watchlist_tw`，`scripts/apply_watchlist.py` 寫入（<20 檔拒寫），來源分頁「關注股票_台股」；不放 GitHub。

## 財報與估值
- 月營收 `scripts/revenue.py`（`data/rev/<YYYY-MM>.json` 千元；1～12 號每天，其他只週日或有營收重訊）。EPS `scripts/eps.py`（`data/eps_cum.json`＋`data/eps_fm.json`）；三率 `scripts/margins.py`。
- 不足 13 個月不標月營收創新高、36 個月不標年增新高。回補 `revenue.py`／`eps.py`／`margins.py backfill`（可續跑）。
- **FinMind**：使用者平日白天自己在用，回補要台灣 18:00 後；金鑰在雲端環境 network secret（代理自動帶）。11 月從雲端打一律 402，12/25 起正常；再回 402 就停，不要一直重試。GitHub Actions 沒有設這把金鑰。
- PE／PB／殖利率 `scripts/valuation.py`：上市 `BWIBBU_d`、上櫃 `tpex_mainboard_peratio_analysis`（日期要同天）。

## 新聞小模型：12/4 已整個拿掉（使用者定），舊說明見 `docs/archive/archive_small_model_1204.md`；AI 摘要仍在（`summary.py`→news-data `sum.json`→`/api/sum?c=`；月統計 `news_month.py`）。
## 新聞重複標記（12/3 上線，main `e224aba`）
- 新聞去重 `mark_dup`／`same_event`、前端 `loadNews`、12/5 下市公司不抓新聞等細節見 `docs/archive/archive_news_1208.md`。
- 新聞來源連續 ≥3 輪沒抓到（`newsZeroNotify`）、美股新聞連續 2 次失敗（`usNewsFailAlert`，6 小時內一次）→ **叫醒 Claude 去查**（12/25；`claudeFire`，做法見 `txh-strength.md` 中斷提醒），叫不醒才發 Telegram。試叫：KV `ops/firetest` 寫任意字，10 分鐘內叫一次，結果在 `ops/fire`。舊新聞不回頭補標，新規則只影響 12/3 21:00 之後的新聞。

- 12/6 起新增（營收／EPS 星星、AI 摘要開放、公司簡介、**新聞主角標記 m**）全搬到 `docs/topics/news-ai-sum.md`。
