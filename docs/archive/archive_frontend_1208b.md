# 自 frontend.md 搬出（12/8）
## 大量K棒、週K趨勢排名、使用統計
- `scripts/bigvol.py`：日K近 20 根內、60 根量前 5、≥前 20 均量 1.5 倍；週K近 10 週、26 週前 5、≥前 4 週 1.5 倍。欄位 `bv`／`bvd`、`bw`／`bwd`。美股用成交值，不改回股數。
- `analyze.py trend_rank()` 欄位 `tr`（0～100）＝26 週報酬排名×0.5＋收盤÷52 週高排名×0.5；`trChip`、篩選 `tr20`、排序 `tr`；美股待驗證。
- 使用統計 `trk(e,k,n)`／`trkPage(h)`：sendBeacon `/api/track`（pg／fl／st／sk），pg 60 秒、其餘 10 秒內不重送，美股不送。
