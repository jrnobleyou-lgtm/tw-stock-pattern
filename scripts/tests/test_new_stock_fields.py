"""12/10 Opus 建議：新股（IPO，不到 40 根）的欄位要和一般股一致，或明確列在「允許缺少」名單。
以後 analyze.py 幫一般股新增欄位，若新股分支沒補、也沒列進名單，這裡會失敗，提醒前端要防呆（11/16 新股沒有 candle 整頁掛掉就是這一類）。
需要先跑過 analyze.py（site/data.js）；沒有 data.js 或沒有新股就略過。"""
import collections, json, os, unittest

DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "site", "data.js")
# 目前新股刻意沒有的欄位（前端都用 (s.x||…) 防呆）；新增欄位前請先確認前端防呆，再決定補進新股分支或加到這裡
ALLOWED_MISSING = {"a20", "dmi", "ir", "iv", "rebound", "tr", "vd", "vr", "w5", "pq"}   # pq＝本益比的「近四季」註記，前端寫 s.pq? 防呆


class TestNewStockFields(unittest.TestCase):
    @unittest.skipUnless(os.path.exists(DATA), "還沒產生 site/data.js")
    def test_new_stock_fields(self):
        t = open(DATA, encoding="utf-8").read()
        stocks = list(json.loads(t[len("window.DATA="):].rstrip().rstrip(";"))["stocks"].values())
        new = [s for s in stocks if s.get("new")]
        norm = [s for s in stocks if not s.get("new") and s.get("state") != "停牌"]
        if not new or len(norm) < 100:
            self.skipTest("目前沒有新股或資料不完整")
        cnt = collections.Counter(k for s in norm for k in s)
        common = {k for k, v in cnt.items() if v >= 0.5 * len(norm)}
        for s in new:
            missing = common - set(s) - ALLOWED_MISSING
            self.assertFalse(missing, f"新股缺少一般股常見欄位 {sorted(missing)}：請補進 analyze.py 新股分支，或確認前端防呆後加進 ALLOWED_MISSING")

if __name__ == "__main__":
    unittest.main()
