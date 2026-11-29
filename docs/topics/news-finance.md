# 主題：新聞、重訊、目標價與財報（舊細節 `docs/archive/archive_news-finance*.md`）

## 新聞來源（`scripts/news.py`）
- 經濟日報（股市／產業／要聞）、工商（stock＋tech＋industry）、鉅亨（API＋逐檔 `search_arts`、`meta.rot`，每分類重試 3 次）。
- MoneyDJ（MB010000＋MB06＋MB07＋MB070100，排除 5850web）、中央社、優分析、科技新報（finance＋全部）、Yahoo股市（tw-market＋research）。
- 抓不到全文＝付費跳過；DIGITIMES／財訊／自由不做；經濟日報兩岸、基金、房地產不補。RSS 只有最新 20 篇（所以加夜間兩輪）。
- 手動補文章：`data/news_extra.txt` 每行一個網址。查漏：看 `md5(連結)[:16]` 是否在 news-data 的 `seen.json`。
- 改版排查：`curl -s -m 20 -A "Mozilla/5.0" <網址>`，200 有內容＝改版，403／429／空白＝被擋。

## AI 與節流
- 只用 Gemini 免費（secret `GEMINI_API_KEY`）；`pick_models()` 挑最新正式 flash-lite→flash，新型號先 `self_check()`；全掛寫 `news_fatal.flag`。
- `BLOCKED_MODELS` 暫停 gemini-3.8-flash（太慢）；11/27 起不用 3.5-flash 備援。
- `judge()` flash-lite（4 次）→ flash（2 次）→ flash-lite（2 次）；503 不排除型號，額度／下架／格式壞才排除；測試 `test_news_fallback.py`。
- 第一次 429 等 50 秒（`WAIT_429`），再 429 才排除；Quota 429 暫停 1 小時、503（每次等 20 秒）暫停 10 分鐘。
- 盤面不收；轉載比對標題前 18 字；每批 ≤10 篇、批間 7 秒；優先關注清單＋成交值前 100（`priority_codes()`）；單輪 16 分鐘收工。
- 補抓 `backfill=yes`（`NEWS_BACKFILL`）；Worker `jobsAt()` 含台灣 01:00、03:30 夜間兩輪。

## 輸出與防呆
- news-data 分支（強制推送）：`s/<h%64>.json`、items/seen/tries/meta/daily/mops.json；發布前 `rm -f targets.json`。
- **防清空**：先 `git ls-remote`，clone 失敗重試 4 次仍失敗不推；文章數少一半以上不推。
- 偏多／偏空 `news_bias()`：近 7 天、只算事件＋法人、同檔同天同方向一次、差 ≥2。
- 設定頁：各來源篇數（連 3 輪 0 篇標紅）、各型號狀況（`daily.json` 的 `api`、`dirby`）；最上方「新聞判斷日報」＝Worker `rptBlk`。
- 手機通知＝07:47 排程 `trig_01Uhcg4uxGQoczg7zAGxg21B`；日報是否讀 `dirby` 待確認（不必問使用者）。

## 重訊、目標價、關注清單
- 重訊 `scripts/mops.py`（鉅亨公告＋證交所／櫃買開放資料隔天校正）；「今天有重訊」＝上一交易日 13:30 後，連續重複只算第一次。
- 目標價 `scripts/targets.py`：FactSet 速報（`factset_rows`，每 2 小時）＋具名券商句子；0.3～3 倍現價、60 天、同家留最新、≥3 家才算最高／中位數／最低。
- 存 KV `state/targets_tw.json`，只有登入看得到（`SHOW_TARGETS` 預設關）；每檔至少留最新一筆，近 60 天沒有時標「已超過 60 天」（`out.old`）。
- 一句多檔只收「名稱＋目標價＋價格」緊貼的（`targets._multi`）；`meta.tp_bf2` 補撈 30 天含「目標價」文章（每輪 40 篇）。待查：2454 有沒有資料。
- 關注清單：KV `state/watchlist_tw`，`scripts/apply_watchlist.py` 寫入（<20 檔拒寫），來源分頁「關注股票_台股」；不放 GitHub。

## 財報與估值
- 月營收 `scripts/revenue.py`（`data/rev/<YYYY-MM>.json` 千元；1～12 號每天，其他日子只在週日或有營收重訊）。
- EPS `scripts/eps.py`（`data/eps_cum.json`＋`data/eps_fm.json`）；三率 `scripts/margins.py`（金融業無毛利率「—」）。
- 不足 13 個月不標月營收創新高、36 個月不標年增新高。回補 `revenue.py`／`eps.py`／`margins.py backfill`（可續跑；`REV_DIR`／`EPS_FM`／`MARGIN_FM` 指到 scratchpad）。
- **FinMind**：免費版約 8 秒一次、402 等整點；**使用者平日白天自己在用，回補要台灣 18:00 後**；Actions Secrets `FINMIND_TOKEN_1／_2`。本雲端打 FinMind 一律 402，不要打。
- PE／PB／殖利率 `scripts/valuation.py`：上市 `BWIBBU_d`、上櫃 `tpex_mainboard_peratio_analysis`（日期要同天）；盤中固定收盤值。

## 新聞小模型（影子模式，11/28 上線）
- `nlp_small.py`：Gemini 判成一篇一檔事件／法人的文章，小模型（roberta ONNX）也判，只記 `daily.json shadow`、`meta.json shadow`，不顯示。
- `news.yml` 用 `NLP_TOKEN` 下載私人專案 `tw-stock-model` Release `nlp-v1`（3 塊）；門檻 7 天一致率 ≥73%、下修召回 ≥60% 才談分流。
- 摘要試做 `scripts/research/summary_trial.py`＋`summary_trial.yml`（只在 GitHub 跑、不上網站）。勝率研究 `colab_wr/wr_train.py` 不上線。
- 個股 AI 摘要（11/29）：`scripts/summary.py`→news-data `sum.json`→Worker `/api/sum?c=`；每次最多 220 次呼叫、429 即停；`rv`（月營收、月增、年增、創歷史新高⭐，程式算）＋AI 挑的 `pu`／`pd` 紅綠片語；測試 `test_summary.py`。
- 月統計（11/29）：`scripts/news_month.py` 每月 1 號後存 news-data `month/<YYYY-MM>.json`＋`index.json`；設定頁 `newsMonthHtml()` 每月一顆按鈕開視窗（日均、較上月日均 ▲紅▼綠）；每日表改近 30 天。
