# 主題：市場情緒頁的 CNN 恐懼貪婪（12/5 改版上線）
資料與畫面都在 `scripts/sentiment.py`（update.yml、us.yml 都會跑）＋ `site/index.html` 的 `sentHTML`／`cnnHist`／`CNN_EV`。台股頁與美股頁共用（同一頁「專業機構多空比及市場情緒」）。
## 資料（`data/sentiment.json`、`site/sentiment.json`、`site/us/sentiment.json`）
- `cnn.hist`＝近 380 天（卡片走勢圖用）；`cnn.long`＝2020-07-15 起每日分數（時間線用；CNN 介面對更早的起始日回空內容，2020 年 3 月新冠股災抓不到，畫面說明有寫）；`cnn.subh`＝7 項分數**每天累積一筆**（CNN 只給今天的，12/4 起存）；`cnn.sub`＝今天 7 項。
- 起始日依序試 2020-07-15 → 2021 → 2022 → 2023，都不行退回 380 天；`long` 少於 300 筆就不沿用 2 小時快取、繼續重試。本雲端連不到 CNN（代理 403），只能靠 GitHub 排程跑；**手動 `workflow_dispatch` 跑 update.yml 不會存檔也不發布，要靠 push main 或排程**。
## 畫面（使用者 12/5 逐項確認）
- 卡片：標題旁「資料日 12/04（美股收盤）」、大數字上方「今日 7 項平均分數」、「前一交易日」、近一年三格（比今天低幾天／極度恐懼天數／極度貪婪天數，只講天數不預測）、7 項改**分數橫條由低到高**（刻線 25/45/55/75）、點走勢圖看過去某天時 7 項變灰並提示、7 項存滿 6 天顯示「對一週前」。已刪「拉低最多」那行。標題膠囊靛紫（選 B）、文字置中。
- 「📅 歷史上的 CNN」（版本 1）：2020-07 起走勢圖＋編號事件點＋清單；事件表 `CNN_EV` 共 16 筆（我憑記憶列的，使用者尚未逐筆確認；**使用者要補 2026 年事件，給日期＋一句話即可，我查當天分數**）。台股事件標「同一天的 CNN 美股分數」。
- 規則：不寫預測／買賣字眼（低檔、便宜、機會、反彈、見底、過熱…）；Opus 顧問建議「極度恐懼後 N 日報酬」「跟 VIX 同向」不做。
## 待辦
- **美股頁還沒套用本次改版**：12/5 KV 已寫 832/1000，不能再跑 us.yml。**12/6 台灣 08:00 過後**，先查 KV 用量（`kvOperationsAdaptiveGroups` write），再 `gh api -X POST repos/jrnobleyou-lgtm/tw-stock-pattern/actions/workflows/us.yml/dispatches -f ref=main`；跑完用 Playwright 看線上 `/admin/` 以外的公開頁無法驗美股，請使用者登入看。
- 使用者要增刪事件表時改 `CNN_EV`（index.html），推 main 要走一般流程。
