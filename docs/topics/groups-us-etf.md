# 主題：族群、美股、ETF

試算表同步、美股更新鏈與限制、ETF 專區。

## 族群
- 台股試算表 `Claude_網站分類_台股`（ID `1wvK-q5yX7jhtqMkZc-Qg4mQphJghomKsUA21am7NKwc`，分頁「族群分類」）。
- 美股試算表 `Claude_網站分類_美股`（ID `1Hhj5ZJ4sui-bI2lT7WzGbW4upBFqUPh_6Y2UZfdO7YM`，分頁「工作表1」）。
- 欄位「代號,名稱,產業別,主族群」，多族群用「+」；「異動紀錄」分頁只看上次「網站同步」之後的新列。
- 套用 `scripts/apply_groups.py tw|us <json>`（美股 `--upload` 直接寫 KV）；台股寫 `data/groups_tw_all.csv`；`gl_of()` 支援「+」「、」。
- 每週六 15:15 排程 `trig_01C1hrzzY2io3gRmGr7zX3ce`（使用者建，只有他能改）照 `.claude/skills/weekly-sync/SKILL.md` 執行。雲端硬碟工具只看得到自己建立的檔案。
- 美股股票池 `scripts/us_universe.py`（NASDAQ 篩選器，約 4,089 檔，含 6 檔 OTC ADR）；使用者 234 檔分類優先，其餘自動對應。美股族群清單、歷史、關注清單都不進版控。

## 美股
- `us_fetch.py`（6 執行緒 行情來源）、`us_fin.py`（SEC，User-Agent 用網站公開信箱；`site/us/fn/<0-31>.json`；失敗 >10% 不更新）、`us_sync.py`（含 `draw-list/US`→`data/us/draw.json`）。
- 美股缺日：`us_fetch.py` 用小時線拼；`us.yml` 手動欄位 `repair`＝代號補舊洞；清單 `scripts/us_gapcheck.py`。
- 美股有：五種型態、DMI、畫線比對、強弱族群、面板（指數＋VIX）、季財報／EPS／三率、本週／今日強勢（含大型）。
- **使用者決定不做**：美股新聞、月營收、重訊、本益比、目標價、權值股、漲跌停判斷。美股關注清單 129 檔只在試算表。

## ETF
- `scripts/etf.py`：`daily`（`data/hist_etf/YYYY-MM.csv`、`data/etf_class.csv`）、`src`（近 1 年，未還原配息）、`build`（`site/etf.json`、`site/s/<代號>.json`）；手動覆寫 `data/etf_override.csv`。
- 不進 `data.js`／族群（1,980 檔統計不變）、不做型態判斷；`intraday_loop.sh` 每輪 `etf.py build`。前端 `#etf`、`#etf-active`、`#e-<代號>`；槓桿反向預設隱藏；美股頁隱藏。
- **12/3 族群拆分（使用者改試算表）**：新族群「電源供應」「散熱」「PCB」「載板」「電池/綠能」，舊「電源/散熱」「PCB/載板」「電池/能源」已全部移除（台股試算表 35 檔、美股 46 檔套用）。試算表沒列的全市場股票用整批改名（電池/能源→電池/綠能；PCB/載板→PCB）與逐檔歸類（電源/散熱 27 檔：電源供應 15、散熱 10、迎廣→AI伺服器、安鈦克→電子零組件，使用者 12/3 確認）；改完舊名稱 0 檔。這類「試算表只列部分股票」的族群改名，之後要同步檢查全市場清單裡有沒有殘留舊名稱。
- 小助手 emoji：電源供應 🪫、電池/綠能 🔋、散熱 ❄️（`BOT_GEM`）。強弱族群（網頁 `swGroups`、小助手 `botGroups`）強弱各最多 8 個（原 5）。
- **12/17 新上市櫃自動加入（使用者決定：不要等他填試算表，隔天才出現也沒關係）**：`scripts/auto_new_listing.py` 由 `daily_update.py` 結尾呼叫；行情裡出現不在 `data/groups_tw_all.csv`、且「後來才新出現」（不是最近兩個月檔一開始就有）的 4 位數代號（不收 00 ETF、91 存託憑證）→ 補一列，主族群「新上市櫃（待分類）」、把握度 U、備註「自動加入」；名稱取兩市場 OpenAPI。
  `apply_groups.py tw` 只更新試算表有的代號，不會洗掉；使用者之後填試算表就改族群。`update.yml` 提交資料已加 `data/groups_tw_all.csv`。測試 `test_auto_new_listing.py`。
- **12/19 新股提醒（使用者要求）**：`auto_new_listing.LAST`→`daily_update` 寫 `site/new_listing.json`（update.yml 有 add）→Worker `newListNotify()`（每分鐘，`scheduled()`）看到新 id 用桃奈發一次 Telegram（KV 旗標 `newlist:<id>`）。使用者說「分類新股」→查業務、建議族群、等同意再改 `data/groups_tw_all.csv`。12/19 已把 9 檔歸族群、待分類歸零。12/22 那檔新股使用者已於 12/23 分類。
