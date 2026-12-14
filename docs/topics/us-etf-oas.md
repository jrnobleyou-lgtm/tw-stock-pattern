# 主題：美股 ETF 專區＋高收益債 OAS 卡（12/13 使用者逐項看過畫面同意，連同停損線一起推 main）
**鐵則：美股代號、名稱不寫進文件／commit／公開紀錄；工作流程步驟一律 `scripts/quiet.sh`。**
## 美股 ETF 專區
- 清單＝使用者試算表（美股那份）分頁「ETF清單_美股」（代號／名稱／分類／備註；約 109 檔、15 類）。每週六由 `weekly-sync` 技能步驟 2c 執行 `python3 scripts/apply_etf_us.py <values.json>` 寫進 KV `state/etf_us.csv`（少於 30 檔拒絕；輸出不印代號）。12/13 已先手動寫入一次。
- 每天 `us.yml`：`us_sync.py pull` 下載清單到 `data/etf_us.csv`（gitignore）→ `us_etf.py build`（日 K 近 2 年、不還原、只留對得上美股總表日期的）→ `site/us/etf.json`（清單＋`cats` 分類順序）、`etfk.json`（K 線合併）→ `us_sync.py push` 多寫 2 筆 KV。抓到不到 7 成不寫檔，KV 沿用上次的。
- 前端 `site/index.html` 的 `etfPageUS`／`openEtf`（美股分支）；導覽「ETF專區」美股也顯示；頁首搜尋美股也找得到 ETF。不進個股統計與族群、不做型態。盤中不更新清單（只有打開 K 線時最後一根跟即時價）。
- 增減 ETF：使用者改試算表，等週六同步或叫 `weekly-sync`。
## 高收益債 OAS 卡
- `scripts/hyoas.py`（來源網址在 GitHub 機密 `SRC_HYOAS`，us.yml 帶入）→ `site/us/oas.json` → push 多寫 1 筆 KV。資料條款只限內部使用：只放管理者頁、不進公開 GitHub／紀錄。
- 畫面：「盤後一眼看懂」收合標題列旁顯示數字（超過 3.5% 金黃＋⚠️、5% 以上紅）；展開後有卡片（3 年走勢、虛線 3.5%／5%、連續超標天數、最高最低）；「📅 歷史上的 OAS」＝事件對照（沿用 `CNN_EV`，28 筆；紅色直條＝超標期間）。350 bp（3.5%）是信用風險防線（使用者定）；不寫預測字眼。
- 事件表補充 2024-08-02、2025-04-03、2025-05-12、2026-11-05、2026-11-20，修正 2025-04-04、2026-12-04、2026-12-10 文字（Opus 顧問核對）；2023-12～2024-02 初那幾段超標沒有單一事件，不補。
## 測試與保護
- `scripts/tests/test_us_etf.py`（假代號）；`worker_auth_check.js` LOCKED 加 `/admin/etf.json`、`etfk.json`、`oas.json`。
## 待辦
- OAS 步驟 `hyoas.py` 不包 quiet（沒有個股資料），失敗只印類別（HTTP 碼或例外名）。12/13 第一次在 GitHub 上跑失敗（約 60 秒逾時，原因未明），已改成逾時 90 秒、重試 3 次、只抓近 3 年，並**手動把 `site/oas.json` 寫進 KV 一次**（所以頁面有資料）。
  **12/15（週二）08:10 的 us.yml 要驗收（週一不跑）**：看「高收益債 OAS 利差」步驟的 log 有沒有「OAS 786 筆」；仍失敗就看印出的失敗類別再處理（注意 `continue-on-error` 的步驟 API 結論仍顯示 success，要看 log）。
- 推 main 後重跑一次 `us.yml`（停損線＋ETF＋OAS 一起生效），完成後請使用者登入看：ETF 專區、OAS 卡、歷史上的 OAS。
- 第一次跑若 ETF 或 OAS 步驟失敗（log 只顯示「失敗」）：本機用假資料重現，或確認機密 `SRC_HYOAS`、`SRC_CHART`。
