# 12/7 從 HANDOFF 搬出的舊段落
- **工作教訓（12/6）**：①一天內連推 main 會讓 update.yml 兩次資料提交撞車失敗；要等上一次建置跑完再推，補救用 `gh api -X POST …/workflows/update.yml/dispatches -f ref=main -f "inputs[force]=true"`（只有 force 才會發布）。
②Cloudflare 沒自動部署時用 API 手動觸發建置（script tag 用 `GET /accounts/{acc}/workers/scripts` 查，trigger 用 `GET /accounts/{acc}/builds/workers/{tag}/triggers`）。③Gemini 輸出一定要驗證（它會吐英文思考過程）。④不要靠 `send_later`／睡眠等待，用 `until` 迴圈輪詢。
### 之後再說
- 新聞對到個股（現約 37%）、新聞去重聚合、籌碼＋型態預測、族群輪動預測、月營收創高／法說重訊提醒、個股空單比例（FINRA）、ETF 成分股連結／折溢價／規模。、美股 52 週新高低／相對強度／財報日跳空、`summary.py` 金鑰輪替、index.html 台美分支集中成設定表（不建議現在拆）。
