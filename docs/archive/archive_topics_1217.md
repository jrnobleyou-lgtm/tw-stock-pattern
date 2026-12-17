# 封存：12/17 交接檔整理前的原文（主題檔合併前全文＋主檔整理前全文）
整理後的結論在 `docs/topics/tg-report.md`、`recent-1210-1213.md`、`recent-1216-1217.md` 等；這裡只供查細節。

## 原檔 docs/topics/chg-1216.md（12/17 整理前）
### 主題：12/16 改動（五國儀表板、電金小時圖、持股盤後籌碼外資連買賣總結）
全部使用者看過截圖／文字範例、說可以才推 main（`72b5685`、`3d446b4`）。
- **五國聰明錢儀表板**（`site/rotation.html`；管理者專區內嵌版在 `site/index.html`）：熱度圖與上方五國卡片的 +／− 改**紅升綠降**（`.up` 紅、`.dn` 綠，熱度格 `lo/hi` 色對調）；拿掉「試算候選・未回測」標籤（兩處都拿）；熱度圖格內字 17／13、國名族群名 17；下方三格（熱度圖／近 5 天趨勢／已確認）上下置中、已確認那格字放大（族群 19、說明 16）。
- **電金強弱小時圖**（`site/index.html` `txhSetup`）：判讀卡字放大（標題 16、區間位置 16、盤勢觀察 17）；圖內座標文字 +2px（11→13）；**點旁邊空白＝資訊列與黃選取線都不顯示**（`sel=-1`；打開預設最新一根，「重設」回最新），與大盤指數窗一致。
- **持股盤後籌碼最後總結**（`site/worker.js` `holdReport` kind==="ins"，Telegram 與網頁小助手都有）：「📌 外資連買／連賣總結」，外資連買／連賣 ≥2 天的持股，括弧寫天數，投信連買賣 ≥2 天才一併寫（如「甲公司（3 天｜投信連買 2 天）」）；天數多的排前面；沒有符合就寫「持股裡沒有…」。美股不做（法人資料只有台股）。
- **待驗收（已設鬧鐘 send_later）**：①12/16 約 00:20 部署確認；②12/16 17:55 看 Telegram 持股盤後籌碼是否出現該段、天數對不對，再問使用者看起來如何。
- **12/16 深夜第二批（已推 main `1b628f3f`）**：
  - ①首頁導覽鈕粉彩毛玻璃（`nav a#n-*` 各一色；點到的亮起；台美共用）。
  - ②手機（≤900px）「我的自選」用 flex `order` 排在 ETF專區右邊；390／430 寬兩行、360 寬三行（使用者說不用處理）。
  - ③五國儀表板：占比前加「占」；卡頓修正（拿掉整頁 backdrop-filter 與 fixed 背景，捲動 35→16ms）；五國卡片 +/− 改紅升綠降（`.up/.dn` 在主題區塊第 48 行）。
  - ④台股收盤日報（13:40）與美股收盤日報（嫣紫）最後加發「🏆 近 5 日強勢族群」：`worker.js` `holdG5Load`／`usG5Load`，用 `botStrong5`＋`botPlain`，只有 Telegram。
- 12/16 00:37 已手動觸發 `us.yml` 讓美股頁套新版（當天 KV 寫入 193／1000）。鬧鐘：約 01:18 查 us.yml 結論；12/16 14:10 驗收台股日報 5 日強勢族群、請使用者確認美股那段。
- **使用者 12/16 同意、還沒做（先查可行再說）**：五國儀表板「台股欄」盤中也更新占比（候選與提醒仍每晚一次；要能算出和每晚資料同口徑的占比才做，不行就回報原因）。
- **使用者 12/16 要求早上提醒**：討論電金強弱翻色 Telegram 即時通知（鬧鐘 08:40 已設）。
- **12/16 午間提醒加發當日強弱族群（已推 main）**：
  - 台股 12:10 午間提醒最後加小助手 `botStrong`（`holdSTxt`，由 `holdG5Load` 載入）。
  - 美股新增美東 13:00 午間提醒（`usMidDue`／`usMidText`，在 `holdTickUS` 開盤中分支）：提早收盤改收盤前 2 小時（收盤時間讀報價 meta）；KV 旗標 `holdus:mid:<美東日>`；內容＝持股觸發項目＋估計未實現損益＋強弱族群。測試在 `worker_check.js`。
  - 待驗收：12/16 12:10 台股；12/17 凌晨 01:00／02:00（台灣）美股，請使用者確認 Telegram。
- **12/16 盤中停更與修正（待 13:55 後推 main）**：09:02 報價來源回 502／逾時，第 1 輪抓資料花 11 分鐘，09:20 看門狗誤砍正在發布的循環。修正：`intraday.py` 逾時 60→25 秒、重試 3 次；看門狗 `intradayYoung`（循環開始不到 40 分鐘不重啟，測試在 `worker_check.js`）。
- **12/16 五國儀表板台股欄盤中估算（使用者 12/15 同意「只讓台股欄盤中更新」，待 13:55 後推 main）**：
  - `rotation.py` 存 `twmap`（最新一天台股前 100 名代號→主族群，也放 `hist` 最新 TW 日的 `map`）。KV `site/rot.json` 12/16 已手動補上（97 檔）。
  - `rotation.html` 讀公開 `/data.js`，用 twmap 名單今日成交值加總÷今日全市場成交值，補成台股欄今天那一點（標「盤中估算 hh:mm」或「收盤估算」，每 5 分鐘重算）；候選、提醒、已確認仍每晚一次。
  - `intraday_loop.sh` 加進每輪取最新 `site/rotation.html`（否則盤中循環會用開盤時的舊版蓋掉；下一個交易日的循環才生效）。
- **土洋同買／賣（12/16 使用者確認、已推 main 上線）**：總結每檔括弧內，外資與投信同方向（今天都買或都賣）就寫「土洋同買／賣 N 天」（N＝兩者連續天數較短者，取代投信連買賣）；名稱補全形空白到 4 字對齊；自營商不加。

## 原檔 docs/topics/us-bar-fix-1216.md（12/17 整理前）
### 主題：12/16 美股 K 線「最新棒漲跌幅不對」修正（使用者看到某檔 K 線視窗 +2.46%、清單 +5.45%）
- **原因一（前端）**：K 線視窗的漲跌幅＝這根收盤 ÷ 圖上前一根收盤。今天的即時 K 棒是疊上去的，前一根卻是靜態資料，兩邊對不上。
- **原因二（資料）**：12/15 台灣 00:37 在美東盤中手動跑了 `us.yml`，抓到「當天還沒收完」的價被存成日 K；之後盤後那次因為「已有最新一天」略過，半根 K 棒一直留著。
- **修一（已推 main，ea209da）**：`site/index.html` 即時 K 棒帶 `p`＝報價來源的前一日收盤（`/api/quote` 的 `prev`），日 K 最後一根漲跌幅用它（還原價開關不影響）。台股盤中同樣生效。
- **修二（已推 main，ff0fdf3）**：`scripts/us_bar_guard.py` `unfinished_date()`＋`us_fetch.py` `parse()`：平日美東 16:10 以前，當天那根不存。測試 `scripts/tests/test_us_bar_guard.py`。
- **補舊資料**：`us.yml` 手動觸發時「補日K空白日」欄位填 `ALL`＝全部股票重抓最近 1 個月覆蓋（`US_REPAIR=ALL`）。12/16 台灣 23:54 已跑過一次：抓價、分析、上傳都成功；後面「AI 摘要」步驟 17 分鐘後被取消（該步驟失敗不影響其他，摘要之後照常即時產生）。
- **待確認**：使用者再開那檔 K 線，看前一根收盤是否回到真正前收、漲跌幅與清單一致。若仍有別檔不一致，用 `us_gapcheck.py` 的缺日／落後清單查（只看狀態，不印美股內容）。
- **教訓**：盤中不要手動跑 `us.yml`（現在有防呆，但仍會多耗 KV 額度）。

## 原檔 docs/topics/intraday-carry-1217.md（12/17 整理前）
### 主題：12/17 盤中「一堆股票顯示停牌」修正、持股通知與 KD 箭頭
- **症狀**：台灣 09:06～09:22 盤中資料只有約 850 檔（共 1980），約 1100 檔被標「停牌」。原因＝報價來源整批抓不到（單輪抓取上限 6 分鐘，`scripts/intraday.py`）；12/16 11:54 也發生過一次（還缺 1088 檔），下一輪就恢復。
- **修一（已推 main，664a5bbd）**：`scripts/intraday_carry.py`——每輪把抓到的列存 `/tmp/intraday_prev.json`，下一輪沒抓到的沿用上一輪的價（meta 多 `carried` 檔數）；上一輪沒抓到的排最前面先抓；整輪都抓不到也用上一輪，網站不會變空。測試 `scripts/tests/test_intraday_carry.py`。
- **修二**：`scripts/analyze.py`——盤中（`intraday_meta.json` 日期＝今天）且最後一根是前一個交易日的股票，不標停牌，標「尚無成交」（欄位 `wait:1`，前端 `site/index.html` 約 1159 行顯示「尚無成交」；仍算 stale，不進篩選）；更舊的才叫停牌。收盤後官方資料出來才判斷。
- **實測**：10:05 網站 1798 檔有價、182 檔 stale（172 尚無成交、10 真停牌）。
- **持股通知（桃奈／嫣紫）盤中通知加「（今日 ±x.xx%）」**（d40157e，`site/worker.js` `holdTick`、`holdTickUS`）；真正格式待下次觸發時請使用者看。
- **週月 KD 箭頭（ac599ff1）**：`kdLine`／`kdWord`／`kdArrow`（worker.js）——K、D 各加 ↑↓→（對比昨天同一組週月 K 的值，差 <0.05 為 →），週、月各一行（手機不跨行）；台股加權／櫃買＋美股費半／納指（美股改抓日線自己合成週月，`usKdLoad`）。**待驗收**：12/17 13:40 台股收盤日報；12/18 08:00 美股日報（雲端測不了，沒顯示＝日線抓不到）。
- **教訓**：盤中資料缺很多時，先看 meta 的 `n`；`/tmp/intraday_prev.json` 只在同一個長循環的機器上有效（循環重啟會重新抓）。

## 原檔 docs/topics/plan-1213.md（12/17 整理前）
### 主題：12/13 使用者已同意、還沒做完的四件事（新對話先讀這份）
**鐵則：美股代號、名稱不寫進交接檔／文件／commit；新資料來源網址只放機密設定（見 data.md 末段）。每項外觀改動都要「做畫面→截圖給使用者→說可以才推 main」。**
#### 已定（不要再提）
- **CDS 整個不做、不寄信給資料網站、不要再提**（12/13 使用者定：資料每天不一定有更新）。只做高收益債 OAS。
#### 1. 停損線拿掉（已上 main，12/13 使用者看過同意）
- `site/index.html` 拿掉島型反轉的停損線／標籤與「停損參考」文字；後端 stop 欄位不動。**美股頁要重跑 `us.yml` 才生效**（見下方「待跑」）。
#### 2. 美股 ETF 專區（12/13 已做完，見 `us-etf-oas.md`）（使用者要看大盤、半導體、全球股市這類主流 ETF，要能自訂搜尋）
- 使用者答：收主流約 109 檔；比照台股 ETF（只日 K、不做型態、不進個股統計與族群）；分類篩選＋自訂搜尋；清單由使用者在美股試算表分頁「ETF清單_美股」增減（草案已寫好，欄位 代號／名稱／分類／備註）；清單另存 KV（不進 GitHub），每週六同步（要擴充 `weekly-sync` 技能）。
- 資料存法（已算過額度）：K 線合併成 1 個 KV 檔、歷史 1 個檔，跟著 `us.yml` 每天更新，**多寫約 2 次／天**；抓價多約 109 檔、`us.yml` 多 2～3 分鐘。美股頁現在隱藏台股 ETF 專區，要新做一個美股版（參考 `scripts/etf.py` 與前端 `#etf`）。
- 先用假資料做畫面截圖給使用者看，不推 main。
#### 3. 高收益債 OAS 卡（12/13 已做完，見 `us-etf-oas.md`；機密名稱用 `SRC_HYOAS`）（美股頁「盤後一眼看懂」，只有管理者登入才看得到）
- 只做一條線：高收益債 OAS，3 年走勢圖＋目前水位與歷史高低。資料是聯準會公開的 ICE 指數利差（歷史只有近 3 年、晚約 1 個交易日；來源網址放機密設定，**需要請使用者在 GitHub Secrets 加一個 `SRC_` 開頭的新機密**，見 data.md 末段）。
- ICE 資料條款：只限內部使用、不得重製 → 只放管理者專區、存 KV（每天多寫 1 次）、不進公開 GitHub／紀錄。接在 `us.yml`，用 `scripts/quiet.sh` 包起來；Worker 加登入才給的路由並加進 `worker_auth_check.js` 的 LOCKED。先確認美股頁現有的「盤後一眼看懂」卡片區在哪（我還沒確認）。
#### 4. 集保大戶「連續幾週增加／減碼」（已上 main，12/13 使用者看過同意）
- 三處：小助手「👥 自選集保大戶」按鈕（`index.html` `showTdcc`）、盤後籌碼（`worker.js` `holdChips`／`kind==="ins"`）、K 線視窗籌碼分頁大戶卡（`stkTag`）；產生資料 `scripts/tdcc.py` `big_streak`（`site/tdcc_big.json` 第 3 欄）、測試 `test_tdcc_streak.py`。
- 規則：連續 2 週以上才標，持平或轉向從頭算；目前集保只存 3 週（11/27 起），最多「連 2 週」，每週六多一週。台股限定（美股無集保）。**下週六集保抓到後，確認 `tdcc_big.json` 第 3 欄有出現 3 的值。**
#### 待跑／待做
- 上線後：`tdcc_big.json` 只有 `tdcc.yml`（週六）會重算；12/13 已手動重算並推上 main（864 檔連續≥2 週）；前端舊資料沒有第 3 欄時自動不顯示連續週數（`v[2]||0`）。
- **美股頁要重跑 `us.yml`（停損線）**：先查當天 KV 寫入量再手動觸發；使用者 12/13 同意「直接跑」。
- 下一步：照 2、3 做畫面（假資料）給使用者看。

## 原檔 docs/topics/opus-review-1210.md（12/17 整理前）
### 主題：12/10 Opus 整體檢視後的改動（使用者說「全都要做」）
- 檢視範圍：效能、穩定、結構、資安、體驗、維運；Opus 認為載入速度、拆 index.html、KV 寫入、新聞標題轉純文字都不必動。
- **1 輸出外露**：美股缺日檢查（`us_gapcheck.py`）會逐檔印代號，12/9 那次 `us.yml`（第 114 次）已由使用者手動刪紀錄。修法＝新增 `scripts/quiet.sh`，`us.yml`／`us_intraday.yml`／`us_recompare.yml` 的美股步驟全包起來（輸出丟掉，只印成功／失敗）。12/3 起 63 次紀錄掃過，只有那 1 次外露。
- **2 文件代號**：`docs/archive/` 舊文件裡能比對到的美股代號改成「某檔」（只能比對 `data/us_alias.json` 與已知幾檔，冷門的比對不到）。
- **3 資料落後警示**：Worker `dataLagAlerts`（`wdLag` 算落後平日數）；台股／美股資料日期落後 ≥2 個平日，網頁底部紅字（`/api/alerts`）＋ Telegram（`runSchedule`，每 6 小時最多一次，用 Durable Object 去重，不寫 KV）。連假、休市日會誤報，文案已註明可不理。
- **4 發布前畫面檢查**：`scripts/ui_quick.js`（約 1 分鐘）接在 `update.yml` 發布前；Playwright 裝不起來時略過不擋發布。完整版 `ui_check.js` 仍手動跑。
- **5 盤中循環**：`intraday_loop.sh` 現在 `site/index.html`、`site/worker.js` 有更新也先跑固定檢查，沒過沿用上一版。新增 `test_index_syntax.py`（index.html 內嵌程式語法）。
- **6 防呆 Hook**：`guard_push_main.py` 自動擋平日台灣 08:50–13:50；例外標記 `/tmp/claude-push-main-intraday-ok`（一次有效）。測試 `test_guard_hook.py`（用 `GUARD_NOW` 指定時間）。
- **7 新股欄位**：`test_new_stock_fields.py`（需先有 `site/data.js`），新股缺少一般股常見欄位且不在 `ALLOWED_MISSING` 就失敗；`update.yml` 發布前跑。
- **8 管理者路由**：`scripts/tests/worker_auth_check.js`（22 項沒登入一律被擋，美股資料不外露的最後一道保險）；新增 `/api/…` 管理者路由要加進它的 `LOCKED`。
- **9 Worker CPU**：查 Cloudflare 後台近 7 天 57,785 次請求，沒有超過運算上限的失敗（P50 約 2.6 毫秒、P99 約 33 毫秒），不用動。
- **10 報價限流**：`/api/quote` 沒命中快取的請求，每個 IP 每分鐘最多 240 次（Durable Object `qlim`；DO 壞了放行；回 429）。
- **11／12 整理**：`scripts/SCHEDULE.txt`、`merge_bf.py`、`fetch_all.py`、`fetch_hist.py`、`make_hist.py`、`run_backfill.sh`、`us_bot_live_fix.patch` 與三個一次性工作流程（`capred_backfill`、`exdiv_backfill`、`summary_trial`）搬到 `docs/archive/old_files/`。`us_news_preview.py`、`bot_preview.mjs` 文件有寫，保留。
- **審查後調整**：新股欄位檢查在 `update.yml` 只警告不擋發布（`continue-on-error`；怕為一個選填欄位整天停更），開發時 `unittest` 仍會失敗；盤中例外標記 30 分鐘過期；管理者路由測試只有 Telegram 相關路由允許 404；`quiet.sh` 不包 `cftc_funds`／`sentiment`（非個股）；`us.yml` 試抓 10 年步驟保留量大小輸出。
- **已知限制**：舊文件的冷門美股代號只能掃已知的；`us_gapcheck.py`／`us_intraday.py`／`us_wm.py` 腳本本身仍會逐檔印，全靠 workflow 外層 `quiet.sh`，單檔手動跑時要自己丟輸出。

## 原檔 docs/topics/hdr-tg-1211.md（12/17 整理前）
### 主題：Telegram 日報新版面、頁首版面、發 Telegram 鈕（12/11 上線，main `3d703b1`、`1f918af`、`23f5f59`）
#### Telegram 日報（`site/worker.js`）
- 週月 KD 標題改看日期（`kdTitle(head, eff)`）：週五收盤後寫「週 K 已收線；月 K 還沒收完…」、月底最後交易日才寫月K收線；台股兩份＋美股日報都用。
- 盤後籌碼（Telegram 版，`rich=false`）：每檔拆短行（量比＋5日／比大盤強弱／外資投信／自營（張）／近5日法人占量／千張大戶＋集保日／股東人數）；**小結論放引用框外**（字變大）；紅綠色塊**只放每檔第一行**（收盤日報、美股日報同）。網頁小助手版（`rich=true`）沒動。
- 固定檢查 `scripts/tests/kd_report_check.mjs` 已更新（色塊只第一行、自營獨立行、小結論在框外）。
- **坑**：小助手「📨 也發到 Telegram」原本送「存好的舊文字」（`cached=1`＋`botPlain`），所以看到舊版；12/11 起台股改走新版重新產生（`?kind=ins&send=1`，10 分鐘內有記憶不重算 AI）；美股維持 cached。直接貼網址開 `/api/hold-test` 會 `forbidden`（要網頁帶登入）。
#### 頁首版面（`site/index.html`，電腦寬度 ≥1200）
- 「全市場型態比對／設定／字體」＋右邊台股美股切換鈕整組（`header .fz`）改 `position:absolute`，位置由 `fitHdr` 量好寫進 `--fzr`／`--fzt`（貼搜尋列下面 2px），不再佔指數那一排；指數列對準整個畫面正中（隱藏 `.hr::after`、`#idx` 左右 auto；美股 `#idx.us` 再 `margin-top:-2px` 留 8px 不碰撞）。美股沒指數列（`#idx:empty`）、<1200 寬、手機沿用舊規則。
- 量測：1920／1536／1280 台股指數中心＝畫面一半、網頁錯誤 0；美股只能用複製台股框模擬，**真實美股待使用者登入確認**。美股頁需 `us.yml` 重跑才生效（12/11 23:35 已重跑成功）。
- 教訓：Playwright 加 cookie `adm=1` 可顯示管理者專屬按鈕（只改畫面，不繞過登入）；模擬截圖要多跑要放背景（單次逾時 120 秒）。
#### 盤後籌碼 AI 個股看法消失的修正（12/11 深夜，main `152e824`、`5fa857a`）
- 原因：AI 常把個股行寫成「代號 股名｜看法」，`holdInsight` 只認「代號｜」就整行丟掉（只剩總評）；另外「支撐、壓力、止跌、落底、反轉、可望／有望、建議」在 `BOT_BAD` 禁用字裡會整句被擋。
- 修法：容許代號後多一個股名；檢查前先把上述字換成相近說法（`SYN`：承接、賣壓、跌勢趨緩、探底、轉向、有機會、提醒）；真正像建議的字（看好、買進、推薦、目標價等）不換、照丟；提示詞加「不要寫股名、避免用這些字」。使用者 12/11 實測 14 檔個股看法都出來。**教訓**：註解不要接在同一行程式後面（一度把後面程式吃掉）。
- 粗體「比大盤強弱」（差距≥5%）原本沒獨立成行，已修（拆行判斷改認 `⟦b|比`）；固定檢查 `kd_report_check.mjs` 已加。
- 重現 AI 輸出格式用假資料呼叫 Gemini（雲端有代理金鑰，不耗 Worker 金鑰），單次約 25 秒、易逾時，要放背景。

## 原檔 docs/topics/kd-report.md（12/17 整理前）
### 主題：大盤週月 KD、Telegram 日報版面、指數圖預設指標（12/10 上線，main `48adf0f`→`8fb9dfe`→`30ca0a7`）
#### 大盤週月 KD（持股盤後籌碼、收盤日報最前面）
- 台股兩份最前面加「📊 大盤 KD」兩行（加權、櫃買）：週 K／D、月 K／D＋白話（高檔／低檔、鈍化＝連 3 根在 80 以上或 20 以下、剛黃金／死亡交叉、K>D／K<D）；週、月最後一根沒收完，標「進行中」。
- 美股收盤日報（嫣紫）最前面放費半、納指同樣兩項；沒資料就不顯示該段。KD 用 9,3,3，和 `site/index.html` 的 `calcKD` 完全一樣（固定檢查比對）。
- 程式在 `site/worker.js`（`holdReport` 前）：`kdAgg`、`kdCalc`、`kdWord`、`kdLine`、`holdKdLoad`（讀網站 data.js 的 `index.TWII／OTC` 日 K）、`usKdLoad`（向 `SRC_CHART` 取 費半指數、那斯達克指數（各有備援 ETF）的10 年週線／月線，失敗略過）。不寫 KV、不呼叫 AI。
#### Telegram 日報版面（使用者 12/10 定：引用框＋紅漲綠跌色塊＋分隔線＋股名粗體）
- 只有 Telegram 版（`rich=false`）：每檔股票一個引用框（`⟦q⟧…⟦/q⟧`→`<blockquote>`），框內每行最左邊加色塊（`holdBar()`：漲 `holdBarUp`＝🟥、跌 🟩、平盤 ⬜），框與框之間 `HOLD_SEP` 分隔線，股名 `⟦b|…⟧` 粗體。網頁小助手版不變。台股盤後籌碼、收盤日報、午間／盤中快照、美股日報都套用。
- 引用框本身的顏色由 Telegram 依機器人名字色決定，機器人改不了（使用者問過）；漲跌顏色只能靠色塊。
- **踩過的坑（12/10）**：`tgSend` 超過 3600 字會分段，分段切在引用框中間會讓 Telegram 回 400、整份沒送到（KV `hold/fail`）；已修（切在框內時上段補 `⟦/q⟧`、下段補 `⟦q⟧`，不產生空框）。新增 Telegram 版面一定要用長訊息（40 檔）測分段。
- 固定檢查：`scripts/tests/kd_report_check.mjs`（`test_kd_report.py` 呼叫；假資料不連網，含 40 檔分段）。
#### 指數圖 K 線預設（12/10）
- 加權、櫃買（`this.mg`）：日 K 預設開融資餘額＋KD＋MACD；按週K／月K自動關融資餘額、開 KD＋MACD；切回日K回到三個全開。所有指數圖（含美股、日韓、費半，`s.idx`）按週K／月K自動開 KD＋MACD。
- 指數圖的指標開關**不寫進共用選項**（`savePrefs`），否則會變成所有個股的預設（12/10 實測抓到過）。週K／月K的 KD 鈍化字寫「週」「個月」，日K寫「天」。
#### 待確認
- 美股 KD 段第一次真的跑＝週五 12/11 台灣 08:00 嫣紫日報；`SRC_CHART` 週月線雲端測不了，沒資料時整段不顯示、不影響日報。
- 使用者 12/10 已看過盤後籌碼新版（Telegram 有收到）；收盤日報、美股日報新版面待實際收到。

## 原檔 docs/topics/dup-news-1211.md（12/17 整理前）
### 主題：新聞重複修正、美股頁首順序／置中、美股摘要公司簡介（12/11）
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

## 原檔 docs/topics/hold-fmt.md（12/17 整理前）
### 主題：持股日報／盤後籌碼的版面與新聞（12/9）
接在 `docs/topics/hold-alert.md` 後面；程式在 `site/worker.js`（`holdReport`、`holdChips`、`holdNews`、`usHoldNews`、`usReport`）。
12/9 盤後籌碼版面改：股價前寫「收盤」（收盤日報也是，午間不寫）、千張大戶「週 +x%」、「股東人數 N 人（週 ±n 人）」、AI 句前加「小結論：」，量比與贏輸大盤（＝5 日漲跌幅減全市場中位數）的白話說明只放小結論、數據後不寫。
12/9 晚再改：盤後籌碼「贏輸」改跟加權指數（上櫃跟櫃買指數）比、單位用 %（`holdChips` 的 `rel`／`rn`，`holdEx` 記上市櫃）；Telegram 版數字前加 🔴🟢⚪ 圓點、不尋常數字粗體（`⟦b|…⟧`，門檻：連買賣≥3天、占量≥5%、千張週增減≥1、股東增減≥1%、量比≥1.5 或≤0.6、贏輸≥5%、單日≥5%；使用者尚未回覆門檻是否調整）。網頁版維持紅綠字。
12/9 新增：美股日報附近 24 小時有 AI 判讀的新聞（`usHoldNews`，每檔最多 2 則、附連結，不放 AI 判斷）；**槓桿／反向 ETF（庫存名稱「N倍XXX」，`usUnd`）12/9 起日報、消息分頁（標題加【原股 XXX】）、AI 摘要都改用原股票的新聞與財報（`usUndOf`，反向偏多偏空反轉）**；台股收盤日報新聞 12/9 起只放當天（`holdNews(codes,true)`，無「近期」），🤖 AI 判斷每天照附。

## 原檔 docs/topics/small-groups.md（12/17 整理前）
### 主題：手機子頁隱藏指數列、首頁「小族群大漲／大跌」（12/10 已上線）
- **手機版子頁隱藏指數列**（main `59e0fda`）：`site/index.html` 的 `@media(max-width:640px)` 區塊加 `html.sub #idx,html.sub #idx2{display:none}`；`html.sub`＝網址有 `#xxx` 的子頁（族群、型態篩選、綜合篩選、ETF 等），回首頁才顯示指數。電腦版不變；美股頁共用同一行。
- **小族群大漲／大跌**（main `ea9d16f`）：首頁「強弱族群」面板，強勢欄底部「小族群大漲」、弱勢欄底部「小族群大跌」，虛線分隔、每列帶「樣本少」標籤、檔數、最強／最弱個股，最多各 5 個。程式在 `swGroups()`（收集成交值 ≥1 千萬的檔數 1～4 的族群到 `small`）與 `swPanel()`（`SMT=5`、`SMO={"先進製程":2}`、`smt()`、`smBox()`、`smItem()`）；CSS `.swsmw/.swsmh/.swtag`。
- **門檻（使用者 12/10 定）**：平均漲跌幅 ≥5%（或 ≤−5%）才列；「先進製程」只有台積電 1 檔，2% 就列（`SMO` 加其他族群的例外要使用者同意）。原本強勢面板要 ≥5 檔，所以單一主角族群永遠上不去，才加這塊。放法選「放在強弱各自欄底部」（另一個放法是面板下方獨立一區，沒選）。
- 美股：同一套程式，等 `us.yml` 重跑才生效（12/10 已手動重跑，前先查 KV 寫入量，當天約 218 筆）。今天行情沒有小族群達 5%，畫面不會出現這塊，不是壞掉；要看效果可在瀏覽器主控台改 `D.stocks` 的 `chg` 再 `route()`。

## 原檔 docs/topics/stars-eps.md（12/17 整理前）
### 主題：營收／EPS 歷史新高星星（12/6 上線）
- **12/6 星星規則（使用者）**：月營收、季營收、單季 EPS 創歷史新高：最新一期 `🌟`、過去曾創高的期＝紅色 SVG 星（前端 `RSTAR`／`starOf`，類別 `rstar`，#FF3535／#FFAAAA／#FF7777、18px）。EPS 旗標 `fin.ehi`（台股 `eps.hi_flags`，資料自 2023、之前≥8 季；美股 `us_fin` 完整歷史、之前≥11 季；美股要 us.yml 重跑才有）。

## 原檔 docs/topics/txh-signal-v2.md（12/17 整理前）
### 主題：電金強弱七種訊號＋盤中即時 Telegram（12/16 使用者決定、Opus 看過；12/16 使用者說可以推，已推 main）
- **使用者要的**：訊號太少看不到預警；要「盤中即時通知＋收盤日報」。他選 B（放寬），不加 Opus 建議的「段高≥0.75S」；通知發給站長 Telegram（`tgSend`）。
- **規則（只寫在 `scripts/txh_signal.py` 的 `detect()`，Worker 不重寫）**：①即將翻色＝同色≥2 根、長度<段高 70%（或掉進中間區）②已翻色③翻色持續＝翻色後共 2 根都在新色（12/16 使用者改 2 小時）④高位／低位持續＝|v|≥1.5S 連 3 根⑤極端值＝|v|≥2S⑥背離＝偏色連 3 根、強度沒變弱、台指 3 根裡 2 根反向且累計≥0.25%（12/16 放寬；標「觀察」）。S 有地板（歷來 S 第 25 百分位）。每段每種只一次；同一根只一則（併「同時：」）；每種每交易日≤2、全部≤6；同種同方向 3 小時內不重發。
- **夜盤**：15:00–23:59 不推背離、高位持續；00:00–08:44（柱子 0–4 點）不即時推，08:45–10:00 併成一則「🌙 電金夜盤摘要」。
- **即時流程**：`txlive.py`（每 10 分鐘）`live_events()` 用「正式檔＋`/api/txh-live` 舊即時棒＋這輪棒」算，只用收滿 3 分鐘後的柱子，事件收滿超過 40 分鐘不補發；讀不到舊即時棒就不判斷。POST `/api/txh-ingest` 帶 `events`，Worker `hClaim("txsig:"+key)` 去重（3 天）→`tgSend`→`txSentLog` 記 DO（`txsent:<交易日>`）。收盤日報「🔔 電金強弱提醒」列今天實際推播的；`‼️` 滿 14 天提醒照舊。
- **回算（26 個交易日）**：共 39 則（即將翻 15、已翻 8、翻色持續 5、極端 4、高位 4、背離 3），平均每天約 1.5 則、單日最多 4。
- **12/29 驗收（Opus）**：試跑期樣本太少不下結論；去重疊後<30 則＝樣本不足、≥60 則且 Wilson 下限高於基準＋5 點才拿掉「準確度未驗證」。`python3 scripts/txh_signal.py --report` 已改成分七類。
- **待辦**：推 main 後觀察第一個盤中有沒有重複推播／洗版。日報另寫「被上限或冷卻擋下 N 則」（Python 帶 `blocked` 給 ingest，存 DO `txblk:<日>`）。
- **驗收鬧鐘（已設）**：12/16 15:55 確認部署與 txlive 正常、問使用者今晚有沒有收到；12/17 14:00 看第一個完整交易日（日報段、夜盤摘要、有沒有重複）。
- **12/16 改「即將翻色」（使用者決定，待看過範例才推 main）**：同一段第一次照發，之後只有「比上一次通知更弱」才再發（原本一段一次）；訊息附「紅／綠柱剩最高點 N%（最高 ±x），再轉弱時註明上次 N%」；日盤每天最多 5 則、夜盤（15:00～04:59 的柱子）不計入也不受 3 小時冷卻；其他六種規則不變。程式 `txh_signal.py`（`WEAK_DAY_CAP`、`_weak_mark`、`is_night`）、`txlive.py`（訊息、去重 key 加柱子時間）。回算 26 日：即將翻色 16→33 則（日盤 18、夜盤 15），單日最多 3 則。

## 原檔 docs/topics/cnn-fng.md（12/17 整理前）
### 主題：市場情緒頁的 CNN 恐懼貪婪（12/5 改版上線）
資料與畫面都在 `scripts/sentiment.py`（update.yml、us.yml 都會跑）＋ `site/index.html` 的 `sentHTML`／`cnnHist`／`CNN_EV`。台股頁與美股頁共用（同一頁「專業機構多空比及市場情緒」）。
#### 資料（`data/sentiment.json`、`site/sentiment.json`、`site/us/sentiment.json`）
- `cnn.hist`＝近 380 天（卡片走勢圖用）；`cnn.long`＝2020-07-15 起每日分數（時間線用；CNN 介面對更早的起始日回空內容，2020 年 3 月新冠股災抓不到，畫面說明有寫）；`cnn.subh`＝7 項分數**每天累積一筆**（CNN 只給今天的，12/4 起存）；`cnn.sub`＝今天 7 項。
- 起始日依序試 2020-07-15 → 2021 → 2022 → 2023，都不行退回 380 天；`long` 少於 300 筆就不沿用 2 小時快取、繼續重試。本雲端連不到 CNN（代理 403），只能靠 GitHub 排程跑；**手動 `workflow_dispatch` 跑 update.yml 不會存檔也不發布，要靠 push main 或排程**。
#### 畫面（使用者 12/5 逐項確認）
- 卡片：標題旁「資料日 12/04（美股收盤）」、大數字上方「今日 7 項平均分數」、「前一交易日」、近一年三格（比今天低幾天／極度恐懼天數／極度貪婪天數，只講天數不預測）、7 項改**分數橫條由低到高**（刻線 25/45/55/75）、點走勢圖看過去某天時 7 項變灰並提示、7 項存滿 6 天顯示「對一週前」。已刪「拉低最多」那行。標題膠囊靛紫（選 B）、文字置中。
- 「📅 歷史上的 CNN」（版本 1）：2020-07 起走勢圖＋編號事件點＋清單；時間線樣式類別一律 `cq-` 開頭（別用 `ch*`，會撞舊的 `.chn/.chd`）。事件表 `CNN_EV` 共 16 筆（我憑記憶列的，使用者尚未逐筆確認；**使用者要補 2026 年事件，給日期＋一句話即可，我查當天分數**）。台股事件標「同一天的 CNN 美股分數」。
- 規則：不寫預測／買賣字眼（低檔、便宜、機會、反彈、見底、過熱…）；Opus 顧問建議「極度恐懼後 N 日報酬」「跟 VIX 同向」不做。
#### 待辦
- **美股頁還沒套用本次改版**：12/5 KV 已寫 854/1000，不能再跑 us.yml（一次約 +190）。**12/6 台灣 08:01**（鬧鐘見主檔待辦 0），先查 KV 用量，再 `gh api -X POST repos/jrnobleyou-lgtm/tw-stock-pattern/actions/workflows/us.yml/dispatches -f ref=main`；跑完用 Playwright 看線上 `/admin/` 以外的公開頁無法驗美股，請使用者登入看。
- 使用者要增刪事件表時改 `CNN_EV`（index.html），推 main 要走一般流程。
- 12/6 已推 main：歷史圖從 2021-01 起畫（2020 CNN 資料不穩）、點或滑看每日分數、圖固定在視窗上方、`CNN_EV` 加 2025-11-20／2026-03-30／05-01／10-23／11-24（事件文字使用者提供）。美股頁要等 12/6 重跑 us.yml。上線後要抽查線上 grep `cqstk`。

## 原檔 docs/topics/global-idx.md（12/17 整理前）
### 主題：台股頁首第二排（費半 費半ETF／韓國綜合／日經225）與 費半ETF 夜盤（12/7 做好，未推 main）
- **畫面**：`site/index.html` 的 `#idx2`（獨立一排，放在指數排與導覽列之間；CSS 用 order 5／nav 6／p 7，手機 order 4／5／6）。美股頁不用（頁首自己有 費半ETF，`#idx2` 空的就隱藏）。實測各寬度導覽列只往下移新排自己的高度、沒有多餘空白。
- **資料**：費半ETF 走既有 `/api/quote?s=費半ETF&ext=1`；韓國／日經走 `/api/gq?k=KS11|N225`（上游網址在機密設定 `GLB_CFG`，程式碼不寫來源）；每 60 秒；韓日約延遲 20 分，用台灣時間平日 08:00～14:35 判斷「盤中／收盤」。費半ETF 帶盤前／盤後小框（`splitExt`，不再 1 小時消失，框內標台灣時間）。
- **夜盤（登入 adm=1 才有）**：`/api/ovn?s=費半ETF`（worker，要登入，不進 KV、10 秒快取）讀 Worker 機密設定 `OVN_URL`（含 `{s}`）；`parseOvn` 看「成交時間」分時段（美東 20:00～04:00＝夜盤），漲跌幅對正式盤收盤；有夜盤就不顯示盤後框，沒有顯示盤後＋「夜盤 —」；沒登入看不到夜盤格也打不到端點。**來源網站名稱不寫進公開文件**，要看請問使用者。
- **K 線（12/7 使用者要）**：點三格開 10 年日 K（週／月由前端整合）。worker `/api/gidx?k=費半ETF|KS11|N225` 即時向上游抓（網址在機密設定 `GLB_CFG` 的 `h`），快取 1 小時、不進 KV；費半ETF 要登入（美股不公開），所以沒登入時 費半ETF 格不能點。`openIndex` 的 `費半ETF/KS11/N225` 分支；`startLive(…,gl)` 的 `gl.open`（`asiaOpen`／`usMarketOpen`）、`gl.url`。
- **使用者定案**：三個指數與夜盤的來源網址都放機密設定（`GLB_CFG` 為 JSON：`{"KS11":{"name":"…","q":"當日 1 分線網址","h":"10 年日線網址"},"N225":{…},"費半ETF":{"name":"…","h":"…"}}`；`OVN_URL` 單獨一個）、歷史版本不刪；夜盤授權未確認，所以只給登入者；備案：另一家券商的免費行情 API（需註冊）。
- **待上線**：見 `docs/HANDOFF.md` 待辦第 0 項（推 main 步驟、驗證、機密 `OVN_URL`／`GLB_CFG` 12/7 已存；沒存時韓日兩格不顯示、夜盤顯示「夜盤 —」）。
#### 狀態（12/7）
- 已上線：頁首第二排、夜盤（登入才有）、點開 10 年 K；機密 `OVN_URL`、`GLB_CFG` 在 Worker。美股頁 費半ETF 新框要等下次 `us.yml`（週二 08:10）才出現，不為此重跑（KV 額度）。
- 12/7 修過兩次「費半ETF 消失」：①盤前盤後請求失敗要退回一般行情；②只回盤前時要補抓正式盤再合併（前端 `pollIdx2`）。

## 原檔 docs/topics/news-ai-sum.md（12/17 整理前）
### 主題：AI 摘要開放、公司簡介、新聞主角標記 m、營收／EPS 星星（12/6–12/8）
- 12/6 月營收／季營收／EPS 歷史新高星星規則見 `docs/topics/stars-eps.md`。
- **12/8 AI 摘要開放所有人＋公司簡介**：①`summary.py` 加 `p` 公司簡介（`pdt` 日期）
  ②Worker `/api/sum?c=&gen=1`（`sumGen`）：沒有或超過 7 天的台股 4 位數非 ETF，使用者點開「✨AI 摘要」分頁才用 `GEMINI_BOT_KEY` 即時產生（資料取自 `f/<代號>.json` 的營收／EPS＋`holdNews`），全站每天 150 次（DO `sumAi`）、每 IP 20 秒一次、同一檔同時一次，結果存 DO 快取 24 小時（不寫 KV）；③前端台股非 ETF 一律顯示摘要分頁。美股照舊要登入、不即時產生。
- 12/8 簡介改寫「市場現在看的題材」：`site/themes.json`（`{"代號":"最新題材"}`，使用者可請我補；`summary.py` 與 Worker `sumGen` 都優先採用）。已填 2454（Google TPU 客製化 ASIC）。簡介每次摘要重寫，不沿用舊的。
- 12/8 簡介旁「👉 點我看族群」按鈕：按鈕一律照網站自己的族群分類（`s.groups`，最多 3 顆），不讓 AI 另外挑（12/8 使用者定）；AI 只拿到「本股在網站的族群分類」當寫簡介的參考。
- **12/8 新聞「主角」標記 m（已上線，使用者說直接上路、不跑影子期）**：Opus 實測 24,931 筆配對只有 57% 標題有提到該公司；同篇被配給多家時多半是順帶提到（聯發科被配到砷化鎵廠文、盤勢文）。
  `scripts/news.py` 的 `main_flag()`：標題有名稱／代號／簡稱前兩字＝主角；盤勢文（標題沒任何公司）＝否；法人目標價表放行；法說／財報／公告看內文≥2 次。
  同篇≤2 家看內文次數／前 150 字；≥3 家要內文≥3 次且排前 2。每篇強制最多 5 家。非主角寫 `"m":0`（items.json 每筆 ai 都有 m；分包 s/*.json 只有 m=0 才寫）。
  舊資料沒內文，只看標題與同篇家數，由 `save()` 補。`summary.py` 與 Worker 持股日報（`holdNews`）跳過 m=0。回測 8,048 筆（約 32%）非主角；固定檢查 `scripts/tests/test_news_main.py`。
  **網站消息頁尚未隱藏 m=0**（使用者還沒決定；Opus 建議改成摺疊的「順帶提及」區）。回退：把 `summary.py`／`holdNews` 的 m 判斷拿掉，資料沒刪。
  **待觀察**：隔天 19:00 聯發科 AI 判斷不再出現別家內容；有沒有誤殺正當新聞（使用者回報）。

## 原檔 docs/topics/hold-alert.md（12/17 整理前）
### 主題：持股警示（12/7，只給站長）
濃縮前原文 `docs/archive/archive_topics_1210.md`；收盤日報損益與新聞、費率扣費稅、12/7～12/8 細節 `docs/archive/archive_hold_1208b.md`、`archive_hold_1207.md`、`archive_hold_1208.md`；12/9 起日報新聞與盤後籌碼版面見 `docs/topics/hold-fmt.md`。
- **做法**：Worker 用 Google 服務帳戶（機密 `GSA_KEY`）唯讀讀持股試算表（機密 `HOLD_SHEET`），Telegram 機器人（機密 `TG_TOKEN`）通知；持股資料只放 Worker 記憶體，不進 GitHub、不印紀錄。程式 `site/worker.js`「持股警示」段（`loadHold`、`holdEval`、`holdTick`、`holdRoute`），cron `* * * * *`（`ev.cron` 判斷，和 `*/10` 分開）。
- **讀的分頁**（欄位依表頭文字對應）：「即時庫存_台股」（停損／加碼／停利價、股數、成本）、「波段風控框架」（有效停損、下一階停利、達標賣出股數；11/03 以前舊倉沒有價位）、「APP防守決策」（櫃買狀態、建議動作）。
- **台股規則**：平日 09:00–13:30 每分鐘；停損取兩處較高者；跌破停損、接近停損 2% 預警、到停利（兩處取較低）、到加碼價、漲停、跌停；同項一天只通知一次（KV `hold/st`，變化才寫）；12:10 彙整；13:40 收盤日報；今天無成交＝休市不送。署名「桃奈（AI 小助手）」。
- **綁定與測試**：登入後開 `/api/tg-setup`（設 webhook、顯示 `/start 綁定碼`），在 Telegram 傳該指令，chat id 存 KV `hold/chat`；`/api/hold-test` 看日報、`?send=1` 發 TG、`?ping=1` 測試訊息。
- **美股**：另一個機器人（機密 `TG_TOKEN_US`、署名嫣紫，KV `hold/chat_us`）；`holdTickUS` 台灣 21:00–05:30 盯盤，單日漲跌 ±10%＋「即時庫存_美股」停損／停利／加碼價；01:00 前才推，之後只記錄（KV `hold/stus`），週二～六 08:00 送收盤日報（列夜間觸發項目）。綁定 `/api/tg-us-setup`、試跑 `/api/hold-test-us`（`?send=1`、`?ping=1`）。現價用 `SRC_CHART`。
#### 持股盤後籌碼（12/8 上線；原「盤後見解」）
- 最上面 AI 總評，每檔 3 行資料＋1 行 AI 判斷：①價量：量比、5 日漲幅贏輸大盤（`data.js` 的 `vr`／`w5`，大盤＝全市場 `w5` 中位數）。②法人：外資／投信／自營張數、外投連買賣天數（`f/<代號>.json` 的 `inst` 接當天原始檔）、近 5 日占量 `ir`（日期對得上才顯示）。③集保千張大戶 `p[14]` 週增減與股東人數增減（ETF／新股顯示「無」）。
- 程式 `holdChips`（不寫 KV、不呼叫 AI）；`holdInsight` 要 AI 下判斷（結論＋關鍵理由＋明天留意；餵型態、損益、新聞標題；不給買賣指令）；AI 忙碌（逾時／503）先通知「請稍等」，每分鐘重試最多 4 次（`holdAiTry`）。
- 小助手「持股盤後籌碼」鈕：今天還沒產生時用最近有法人資料的日子現場算（標明日期；10 分鐘內重按用 `holdLiveMem`，不重打 AI）。
- 美股不做（沒有法人、集保、空單）。第二版待辦：型態位置（距盤整區間上下緣）、美股盤後看量價／強弱／型態／財報。
#### 小助手按鈕列（台股，登入後）
- 「💼 持股日報」；「📲 TG綁定／測試」合一（沒綁先出步驟，綁過直接送測試）；「📖 說明」在輸入框旁（美股沒有）；「▾ 收合選項」預設展開，localStorage `botc_hide`；AI 見解圖示 🤔。

## 原檔 docs/HANDOFF.md（12/17 整理前）
### 交接文件（主檔，每次自動載入）
最後整理 12/16（索引縮短、待辦更新）；舊全文 `docs/archive/archive_handoff_*.md`、`archive_topics_1210.md`。

#### 主題索引（碰到才讀對應那份，不要整包讀）
| 要處理 | 先讀 |
|---|---|
| Worker API、KV 額度、資料來源、法人／集保、畫線備份、長歷史 | `docs/topics/data.md` |
| 型態、盤整、DMI、強勢、標籤、趨勢通道 | `docs/topics/patterns.md` |
| 網頁畫面、K 線視窗、籌碼分頁、按鈕、導覽 | `docs/topics/frontend.md` |
| 新聞來源、AI 節流、重訊、目標價、月營收／EPS | `docs/topics/news-finance.md` |
| 族群試算表、每週同步、美股、ETF | `docs/topics/groups-us-etf.md` |
| AI 小助手（嫦伊／嫣紫）、網站使用統計 | `docs/topics/bot.md` |
| 法人買賣超篩選、防呆 Hook、手機不用左右滑 | `docs/topics/chips-filter.md` |
| 新聞判讀指令（線上 v5.6）、Gemini 金鑰輪替與額度 | `docs/topics/news-label-lab.md` |
| 大盤融資餘額／維持率 | `docs/topics/margin-mkt.md` |
| 美股新聞系統（**美股一切不可印進公開紀錄**） | `docs/topics/us-news.md` |
| MACD剛翻紅篩選、小助手5日強勢族群 | `docs/topics/macd-strong-groups.md` |
| 小助手族群／全市場排名、問推薦只給硬數據 | `docs/topics/bot-rank.md` |
| 營收／EPS 歷史新高星星 | `docs/topics/stars-eps.md` |
| AI 摘要開放、公司簡介、新聞主角標記 m | `docs/topics/news-ai-sum.md` |
| 台股頁首第二排指數、費半夜盤、點開 10 年 K | `docs/topics/global-idx.md` |
| 持股警示（Telegram、收盤日報、盤後籌碼）、持股日報新聞與版面 | `docs/topics/hold-alert.md`、`docs/topics/hold-fmt.md` |
| 美股槓桿／反向 ETF、美股 AI 摘要即時產生、`us.yml` 蓋掉族群清單的坑 | `docs/topics/us-lev-etf.md`、`docs/topics/us-sum-live.md` |
| 畫線頸線、自訂頸線、站上／跌破自畫頸線 | `docs/topics/draw-neck.md` |
| 12/10 Opus 整體檢視後的改動、之後可做的事 | `docs/topics/opus-review-1210.md` |
| 12/16 改動：五國儀表板紅升綠降／字體／置中、電金小時圖點空白隱藏資訊、持股盤後籌碼「外資連買／連賣總結」 | `docs/topics/chg-1216.md` |
| 市場情緒頁 CNN 恐懼貪婪；手機子頁隱藏指數列、首頁小族群大漲／大跌 | `docs/topics/cnn-fng.md`、`docs/topics/small-groups.md` |
| 大盤週月 KD、Telegram 日報版面（kd-report／hdr-tg-1211）；新聞重複修正、美股頁首／摘要簡介（dup-news-1211） | `docs/topics/kd-report.md`、`hdr-tg-1211.md`、`dup-news-1211.md`（都在 docs/topics/） |
| 12/13 還沒做完的四件事（停損線待推、集保連續週數等；CDS 不做） | `docs/topics/plan-1213.md` |
| 五國聰明錢儀表板（管理者專區；占比、哪國先啟動、台股候選；12/16 加漲跌幅＋3 日窗） | `docs/topics/rotation.md` |
| 台指期「電金強弱（小時）」分頁（12/15 上線）、其翻色提醒試跑（**12/29 小助手會推 ‼️ 提醒；使用者說「電金強弱試跑結果」就照此檔「看成績」做**） | `docs/topics/txh-strength.md`、`docs/topics/txh-signal-trial.md` |
| 電金強弱七種訊號＋盤中即時 Telegram（12/16 使用者要求；Opus 看過；12/16 15:30 已推 main，**待驗收**） | `docs/topics/txh-signal-v2.md` |
| 美股 ETF 專區、高收益債 OAS 卡與「歷史上的 OAS」 | `docs/topics/us-etf-oas.md` |
| 12/16 美股 K 線最新棒漲跌幅不對（即時棒用報價前收、盤中不存未收完 K 棒、`us.yml` 填 ALL 重抓） | `docs/topics/us-bar-fix-1216.md` |
| 12/17 盤中大批「停牌」修正（沿用上一輪、尚無成交）、持股通知加漲跌幅、週月 KD 箭頭 | `docs/topics/intraday-carry-1217.md` |
#### 1. 部署與分支
- 網址 `https://news-findstockpattern-swing-breakout.news-stockpatten.workers.dev/`；GitHub `jrnobleyou-lgtm/tw-stock-pattern`（公開）。`main`＝程式＋台股資料，`deploy`＝自動產生（只有 `site/`）。讀碼、推送一律以 `origin/main` 為準（工作分支可能含未上線改動）。
- 推 main 用乾淨工作樹：`git worktree add /tmp/mainwt origin/main`（**先確認成功再往下**，11/29 失敗過、commit 錯落工作分支），只 checkout 要上線的檔案、commit、`git push origin HEAD:main`；不要在工作分支 `pull --rebase`。
- **推 main 前先單獨 `touch /tmp/claude-push-main-ok`**（細則見 CLAUDE.md 防呆 Hook；指令失敗也會消耗標記，要重 touch；被擋請使用者回「可以推 main」）。
- Cloudflare Workers 專案 `news-findstockpattern-swing-breakout`，Production branch `deploy`，讀 `site/wrangler.jsonc`（KV `US`、Durable Object `QUOTA`）。
- 沒自動建置：API `POST /accounts/{acc}/builds/triggers/{trigger_uuid}/builds` 帶 `{"branch":"deploy"}`（trigger 查 `GET .../builds/workers/{script_tag}/triggers`；金鑰在雲端 network secret）。看門狗：Worker 每 10 分，建置比 deploy 舊 >4 分就補（`CF_BUILD_TOKEN`；KV `deploy/check`、`deploy/last`）。
- 推完比對線上與 deploy，**5～10 分鐘後再 curl 線上 grep 新程式碼一次**（曾被盤中循環舊版蓋掉）；使用者說「沒變」先查線上檔。
- 只改資料檔推 main 不一定觸發 update.yml（只含 `data/rev/**`、`data/eps_*.json`、`data/fin_meta.json`、margin、族群檔），其他要手動觸發。美股頁（存 KV）等 `us.yml` 跑完才更新；`us.yml` 同時只跑一個，新觸發取消排隊中的舊的。不能用：`gh run cancel`、`git push -f`（被擋）。
#### 2. 排程
- 觸發主力＝Worker cron `*/10`（`jobsAt()`，secret `GH_TOKEN` 呼叫 workflow_dispatch）；KV `cron/last` 最後觸發、`cron/newsfail` 新聞失敗。`intraday.yml`、`us.yml` 的 GitHub 排程已移除（會晚 7～9 小時）；`us_intraday.yml`、`update.yml` 仍留 GitHub 排程當備援（concurrency 擋重複）。
- 觸發失敗（非新聞）10 分後補（`cron/retry`，最多 3 次）；盤中 deploy 15 分沒更新→看門狗重啟循環（`intraday/stale`，最多 3 次；今天已有成功結束的循環＝休市不重啟）。
| workflow／任務 | 台灣時間 | 內容 |
|---|---|---|
| `update.yml` | 上櫃 15:10–17:40、上市隔天 06:00–07:30 每 30 分；push main 也跑 | `daily_update.py`→`build_prices.py`→`inst.py`→`analyze.py all`→ETF→市場情緒→固定檢查（失敗不發布）→推 deploy |
| `intraday.yml` | 交易日 08:50 起單一長循環到 13:50 | `intraday_loop.sh`：每輪 `/api/mis`→重算→推 deploy；每輪先取 origin/main 的 index.html／worker.js／scripts；連 10 輪無今日資料且過 09:20＝休市 |
| `us.yml` | 週二～六 08:10 | `us_sync.py pull`→`us_fetch.py`→`us_fin.py`→情緒→`analyze.py us`→`make_us_page.py`→`us_sync.py push`→`us_gapcheck.py` |
| `us_intraday.yml` | Worker 平日 21:30／22:30／03:10 各叫一次 | 美股盤中每 5 分更新漲跌與強弱族群 |
| `news.yml` | Worker 平日 06:00–23:30 每 30 分＋01:00／03:30、週末每小時；GitHub 每小時備援 | 新聞＋重訊＋目標價 |
| `tdcc.yml` | Worker 週六 12:00 起每小時到週日 12:00 | 集保最新一週，抓到就 commit 並叫 update.yml |
| `mgn.yml` | Worker 平日 21:40 起每 30 分到 23:40 | 大盤融資（margin-mkt.md） |
| 摘要 | 平日 19:00 | AI 摘要（同時 2 檔、最多 220 次） |
| `weekly-adjust.yml` | 週日 05:00 | 行情來源 核對除權息（只替換近 2 年） |
| 族群同步 `trig_01C1hrzzY2io3gRmGr7zX3ce` | 週六 15:15 | 照 `weekly-sync` 技能（使用者建，只有他能改） |
| 新聞日報 `trig_01Uhcg4uxGQoczg7zAGxg21B` | 每天 07:47 | Haiku，我能改；alert 第一行、第 5c 步 `/api/bot-daily` |
- **交易日 08:50–13:50 不推 main**（盤中循環會用 main 的檔案）；Hook 已自動擋（平日 08:50–13:50，含休市日），休市日或使用者明說要推，先單獨 `touch /tmp/claude-push-main-intraday-ok` 再照常推。
#### 固定檢查（上線前）
- **美股步驟一律用 `bash scripts/quiet.sh 指令`（輸出丟掉只印成功／失敗）**，新增任何美股相關工作流程步驟都要照做（失敗只看得到「失敗」，要看原因得到本機用假資料重跑，或存 KV 看）。
- `python3 -m unittest discover -s scripts/tests`（含 Worker 管理者路由未登入檢查、新股欄位檢查、index.html 語法檢查）；發布前 `scripts/check_output.py`（股票數 ≥ 線上 95%、日期不比線上舊）不過不發布。
- `python3 scripts/analyze.py all` 後 `NODE_PATH=$(npm root -g) node scripts/ui_check.js`（約 5 分、放背景；`UI_LIVE=<網址>` 讀線上個股檔），pageerror 要 0。`update.yml` 發布前自動跑精簡版 `scripts/ui_quick.js`（約 1 分鐘，網頁錯誤要 0）。截圖用 Playwright（`NODE_PATH=$(npm root -g) node`）；量間距、送圖規則見 CLAUDE.md。
#### 使用者已定、不要再提
- 登入防猜密碼不做；美股新聞／月營收不做；Haiku 不付費；權值股門檻、本週強勢（大型）5%、KD 條件維持；GitHub 資料來源歷史不清；data.js 不再瘦身；NAAIM 不做；美股沒有的功能不要再問；盤後大綱法人說明不改（12/17 使用者說不用，不要再問 inst_seen）。**CDS 不做、不再提（12/13）。**
- 「長榮」＝長榮航 2618。Worker `GH_TOKEN` 不換細部金鑰。Cloudflare 絕不付費（KV 每天寫 1000 次）。`SIGNAL_LIFE` 維持 20。毛玻璃按鈕色已選琥珀金。GPT 畫圖 zip 檔名與角色常對不上，看畫面對。**FinMind 對本雲端一律 402，不要再打**。
#### 待辦（舊原文 `docs/archive/archive_handoff_1210.md`、`_1209`、`_1207`、`_1201`）
##### ⚠️ 新對話第一件事：自己用 `send_later` 設下面這些鬧鐘（鬧鐘只會叫設它的那個對話；換對話前先 list_triggers 取消、寫在這裡；不要叫使用者提醒）
- **12/17 08:30**：美股午間提醒（美東 13:00＝台灣約 01:00／02:00）第一次發出：請使用者看 Telegram 有沒有收到（美股內容我看不到）。
- **12/17 14:00**：電金強弱七種訊號第一個完整交易日驗收（`txh-signal-v2.md`）：日報推播數／被擋數、08:45 夜盤摘要、有無重複；問使用者 Telegram；有問題查 txlive.yml 與 `hClaim txsig`；一併看「即將翻色」（12/16 晚改版）吵不吵、數字對不對。
- **12/29**：小助手推 ‼️，使用者說「電金強弱試跑結果」→照 `txh-signal-trial.md`「看成績」做（`python3 scripts/txh_signal.py --report` 已分七類；去重疊後<30 則＝樣本不足、≥60 則且 Wilson 下限高於基準＋5 點才拿掉「準確度未驗證」）。
- **12/18 08:30**：新聞 AI 忙碌（503）比例連 4 天上升（12/13 約5%→12/16 約34%，門檻 25%），使用者 12/17 同意先觀察一天；看 12/17 日報，仍 >25% 就建議換備援型號（先問使用者）、回穩就回報。
- **工作教訓**：①本專案公開、**工作分支也公開**；新資料來源網址放機密設定，程式／註解／文件不寫來源名稱（data.md 末段），推任何分支前先搜一次來源名稱與網址。②**交接檔、文件、commit 訊息一律不寫美股代號與名稱**（12/9 被擋兩次）。③**使用者 12/16 說窗口現在是 100 萬 token（不是 40 萬），換對話看他給的百分比；他 12/16 在約 27% 時要求換對話**。④**使用者 12/16：交代「整理交接檔、刪已完成待辦、設檢查」都要自己做完，不要等他再講**；他說的小細節（點空白隱藏、紅升綠降、字體大小）要一次做齊。
##### 等使用者確認
- 12/10 起使用者已確認小族群、手機子頁指數列、日報版面、週月 KD、管理者專區、小助手、型態列不捲動等；美股頁靠重跑 `us.yml` 才更新，台股改版面後別忘了一併重跑（先查 KV 寫入量）。
##### 之後再說
- 新聞對到個股、籌碼＋型態預測、族群輪動預測、月營收創高／法說重訊提醒、ETF 成分股連結等，原文見 `docs/archive/archive_handoff_1207.md`。
