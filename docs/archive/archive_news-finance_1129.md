# 封存：news-finance.md 11/29 濃縮前原文

11/29 濃縮時：措辭縮短；「11/26 使用者同意 gemini-3.5-flash 當備援」依 HANDOFF 11/27 記載改寫為「11/27 起不用 3.5-flash 備援」；加入 HANDOFF 的「本雲端打 FinMind 一律 402」與小模型門檻。拿掉或簡化的細節：優分析網址格式 `/articles/<數字>`、改版排查的「網址正規化、標題取最長片段、每家獨立 try/except」、`dirby`＝各型號上修／持平／下修篇數、
`rptBlk` 讀 daily.json／meta.json、目標價「超過 70 天也留」與 worker／`summarize` 同規則、名稱並排或「分別」不收、`due()` 函式名、EPS `single()`／`ytd()`、三率檔名 `margin_cum/fm.json`、回補環境變數 `REV_DIR`／`EPS_FM`／`MARGIN_FM` 指到 scratchpad、FinMind 金鑰在 network secret（api.finmindtrade.com）、
免費版逐檔、每檔欄位 `pe/pb/dy/pq/pl` 與 data.js `valDate`、小模型 fp32／`NLP_MODEL_DIR`／shadow 欄位（n、agree、hi_*、tab 混淆表；on／why／secs）、下載失敗自動清殘缺資料夾、摘要試做內容（5 檔、近 30 天新聞判斷＋月營收年增＋累計 EPS、三句摘要）與「本雲端無法直接呼叫 Gemini 金鑰」、勝率 AUC 0.54。以下為濃縮前全文。

---

# 主題：新聞、重訊、目標價與財報（起因、舊細節見 `docs/archive/archive_news-finance.md`）

## 新聞來源（`scripts/news.py`）
- 經濟日報（股市／產業／要聞）、工商（stock＋tech＋industry）、鉅亨（API＋逐檔搜尋 `search_arts`、`meta.rot`，每分類重試 3 次）。
- MoneyDJ（MB010000＋MB06＋MB07＋MB070100，排除 5850web）、中央社、優分析（`/articles/<數字>`）、科技新報（finance＋全部）、Yahoo股市（tw-market＋research）。
- 抓不到全文＝付費跳過；DIGITIMES／財訊／自由不做；經濟日報兩岸、基金、房地產不補。RSS 只有最新 20 篇（所以加夜間兩輪）。
- 手動補文章：`data/news_extra.txt` 每行一個網址。查漏：抓其他分類 RSS，看 `md5(連結)[:16]` 是否在 news-data 的 `seen.json`。
- 改版排查：`curl -s -m 20 -A "Mozilla/5.0" <網址>`，200 有內容＝改版，403／429／空白＝被擋；網址要正規化、標題取最長片段、每家獨立 try/except。

## AI 與節流
- 只用 Gemini 免費（secret `GEMINI_API_KEY`）；`pick_models()` 自動挑最新正式 flash-lite→flash，新型號先 `self_check()`；全掛寫 `news_fatal.flag`。
- 11/20 暫停 gemini-3.8-flash（太慢，`BLOCKED_MODELS`）。11/26 使用者同意 gemini-3.5-flash 當備援。
- `judge()` 順序 flash-lite（4 次）→ flash（2 次）→ 再回 flash-lite（2 次）；忙碌（503）不排除型號，額度／下架／格式壞才排除；測試 `test_news_fallback.py`。
- 第一次 429 等 50 秒重試（`WAIT_429`），再 429 才排除該型號；Quota 429 暫停 1 小時、503（每次等 20 秒重試）只暫停 10 分鐘。
- kind 盤面不收；同篇轉載比對標題前 18 字；每批 ≤10 篇、批間 7 秒。優先判關注清單＋成交值前 100（`priority_codes()`）；單輪 16 分鐘收工。
- 補抓 `backfill=yes`（`NEWS_BACKFILL`）。Worker `jobsAt()` 含台灣 01:00、03:30 兩輪夜間新聞。

## 輸出與防呆
- news-data 分支（強制推送）：`s/<h%64>.json`、items/seen/tries/meta/daily/mops.json。發布前 `rm -f targets.json`。
- **防清空**：先 `git ls-remote`，clone 失敗重試 4 次仍失敗不推；文章數少一半以上不推。
- 近期消息偏多／偏空 `news_bias()`：近 7 天、只算事件＋法人、同檔同天同方向一次、差 ≥2。
- 設定頁：各來源篇數（連 3 輪 0 篇標紅）、每日判斷統計、各型號狀況（`daily.json` 的 `api`、`dirby`＝各型號上修／持平／下修篇數）。
- 設定頁最上方「新聞判斷日報（前一天）」：Worker `rptBlk` 讀 daily.json／meta.json 算。
- 手機通知＝每天 07:47 排程 `trig_01Uhcg…`；日報是否讀 `dirby` 待確認（不必問使用者）。

## 重訊、目標價、關注清單
- 重訊 `scripts/mops.py`（鉅亨公告分類＋證交所／櫃買開放資料隔天校正）；「今天有重訊」＝上一交易日 13:30 後；連續重複只算第一次。
- 目標價 `scripts/targets.py`：FactSet 速報（`factset_rows`，每 2 小時）＋具名券商句子；0.3～3 倍現價、60 天、同家留最新、≥3 家才算最高／中位數／最低。
- 存 KV `state/targets_tw.json`，**只有登入看得到**（`SHOW_TARGETS` 預設關）。
- 11/26 使用者：每檔至少留最新一筆（超過 70 天也留）；近 60 天沒有時仍顯示並標「已超過 60 天」（`out.old`，worker 與 `summarize` 同規則）。
- 一句多檔只收「名稱＋目標價＋價格」緊貼的（`targets._multi`），名稱並排或「分別」不收；`meta.tp_bf2` 補撈 30 天標題含「目標價」文章（每輪 40 篇）。待查：2454 有沒有資料。
- 關注清單：KV `state/watchlist_tw`，`scripts/apply_watchlist.py` 寫入（<20 檔拒寫），來源分頁「關注股票_台股」，每週同步處理；不放 GitHub。

## 財報與估值
- 月營收 `scripts/revenue.py`（`data/rev/<YYYY-MM>.json` 千元；`due()`：1～12 號每天，其他日子只在週日或有營收重訊）。
- EPS `scripts/eps.py`（`data/eps_cum.json` 官方累計＋`data/eps_fm.json` FinMind 單季，`single()`、`ytd()`）；三率 `scripts/margins.py`（`margin_cum/fm.json`，金融業無毛利率「—」）。
- 不足 13 個月不標月營收創新高、36 個月不標年增新高。補資料 `revenue.py`／`eps.py`／`margins.py backfill`（可續跑；`REV_DIR`／`EPS_FM`／`MARGIN_FM` 指到 scratchpad）。
- **FinMind**：金鑰在 network secret（api.finmindtrade.com）；免費版逐檔、約 8 秒一次、402 等整點；**使用者平日白天自己在用，回補要台灣 18:00 後**。
- Actions 用 Secrets `FINMIND_TOKEN_1／_2`（第一把優先）。
- PE／PB／殖利率 `scripts/valuation.py`：上市 `BWIBBU_d`、上櫃 `tpex_mainboard_peratio_analysis`（日期要同天）；每檔 `pe/pb/dy/pq/pl`、data.js `valDate`；盤中固定收盤值。

## 11/28 小模型影子模式與摘要試做
- `nlp_small.py`＋`news.py`：Gemini 判成「一篇一檔、事件／法人」的文章，小模型（roberta fp32 ONNX，`NLP_MODEL_DIR`）也判，只記 `daily.json shadow`（n、agree、hi_*、tab 混淆表）與 `meta.json shadow`（on／why／secs）；`news.yml` 用 `NLP_TOKEN` 下載私人專案 `tw-stock-model` Release `nlp-v1`（3 塊接回），失敗自動清掉殘缺資料夾（避免被快取）。
- 對帳顯示：設定頁日報＋每天 07:47 日報（門檻 7 天一致率≥73%、下修召回≥60%）。Colab 大模型訓練交給使用者電腦的對話，等結果。
- `scripts/research/summary_trial.py`＋`summary_trial.yml`：5 檔個股（近 30 天新聞判斷、月營收年增、累計 EPS）給 Gemini 寫三句摘要，只印工作紀錄、不上網站；本雲端對 Gemini 金鑰無法直接呼叫，只能在 GitHub 上跑。
- 研究：`scripts/research/colab_wr/wr_train.py` 突破後勝率（控制波動後 AUC 0.54，優勢很小，不上線）。
