# 近期改動結論：12/18（盤中對照、漲跌停補價、來源逾時、Gemini 型號）
## 已上 main（`72754bd9`，使用者要求盤中提前推）
- 台股早盤提醒海外行情拿掉國旗符號（Telegram 畫成字母方框）；盤中對照（台 09:30／美 10:00）候選未達標也列平均漲跌，並附當下盤中強弱族群快照（細節 `morning-notify.md`）。
- `scripts/intraday_carry.py` 的 `lock_price`：漲停／跌停鎖死沒成交（成交價、開盤價皆空）用漲跌停價補，循環日誌印「漲跌停鎖死補價 N 檔」。12/18 實測補 0 檔，新漢／樺漢早上「尚無成交」其實是來源逾時沒抓到，不是鎖死。
- 工業電腦 3 檔（友通、艾訊、廣積）已套用，網站 11 檔；台股試算表「異動紀錄」已補列；關注清單 179 檔無異動。
## 12/18 盤中來源整天逾時（結論）
- run 50196015890 日誌：第 1 輪 09:02 開始抓了約 10 分鐘只拿到 386 檔（缺 1,491，大量 502／讀取逾時），第 2～5 輪累計 1,118→1,754→1,806→1,838 檔；每輪連建價、分析約 15 分鐘。所以第一次發布晚到 09:20、強弱族群沒即時更新。上游問題，非程式卡住。
- 看門狗 10:40 重啟新循環（run 50211273674）屬正常。
## 待使用者說「推」（在工作分支 `claude/vigilant-gates-ny43yt`，commit `85712fcf`，尚未上 main）
- `scripts/intraday.py`：單次逾時 25→15 秒、重試 3→2 次（仍一批一批依序抓，不增加來源壓力；使用者要「不被擋為主」，選不加間隔、不做同時抓）。**使用者 12/18 說「等實測再推」**。推 main 時順手刪 main 上的臨時工作 `.github/workflows/gemini_models.yml`（看完就刪）。
## Gemini 型號（12/18 用臨時工作 `gemini_models.yml` run 50241340300 列出）
- 帳號可用正式版名稱：flash-lite 最新 `gemini-3.5-flash-lite`；flash 有 3.5／3.6／3.7／3.8；Pro 只有預覽版；另有 `gemini-4-…`（argon、carbon、hydrogen、neon，用途不明）。
- `scripts/news.py` 每輪自動挑「最高版本」flash-lite 與 flash，但 `BLOCKED_MODELS = {gemini-3.8-flash, gemini-3.5-flash}`（11/20、11/27 使用者封鎖：3.8 太慢、3.5-flash 備援全忙碌），所以新聞現在**只剩 3.5-flash-lite 一個型號、沒有備援**（503 忙碌比例 12/16 33.5%→12/17 27.4%）；3.6、3.7 從沒被試過，因為程式只挑最高版。
- 小助手 `site/worker.js` `botGemini` 寫死 `gemini-3.5-flash`、`gemini-3.5-flash-lite`，不會自動更新。
- **使用者 12/18 決定：先實測 3.6、3.7 Flash，結果出來再決定要不要加進新聞備援（1）與升小助手（2）、再推逾時那筆（3）；先換對話再做。**
## 實測計畫（新對話照做；使用者要求「先實測 3.6、3.7」）
1. 先告知使用者：用 GitHub 臨時工作（金鑰用 `secrets.GEMINI_API_KEY`，輸出別印金鑰，美股內容不碰）對 `gemini-3.6-flash`、`gemini-3.7-flash` 各跑 `scripts/news.py` 的 `self_check`（8 篇）＋約 20 篇真實新聞判讀，量成功率、忙碌（503）比例、每次成功秒數，與 3.5-flash-lite 對照；說明總呼叫數（免費 flash-lite 每天 500 次），他同意才跑。可用環境變數 `NEWS_FORCE_MODELS` 指定型號。
2. 結果給他看，再問：①新聞要不要加 3.6 或 3.7 當備援（要改 `BLOCKED_MODELS`／`pick_models` 邏輯，目前只挑最高版）②小助手 `botGemini` 要不要升級。③逾時那筆與刪臨時工作要不要推。
3. 都要先給他看、等「可以推」；改 `scripts/news.py` 要跑 `scripts/tests/test_news_models.py`。

