import os, sys, unittest, datetime
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import analyze

def mk(code, f):
    d0 = datetime.date(2025, 1, 6); by = {}
    for i in range(300):
        dt = (d0 + datetime.timedelta(days=i)).isoformat()
        c = f(i); by[dt] = {"d": dt, "o": c, "h": c * 1.01, "l": c * .99, "c": c, "v": 1000, "f": 1.0}
    return by

class TrendRank(unittest.TestCase):
    def test_rank_order(self):
        by, stocks = {}, {}
        for k in range(120):                               # 120 檔：斜率由負到正，最後一檔最強
            by[f"{1000+k}"] = mk(k, lambda i, k=k: 100 * (1 + (k - 60) / 6000) ** i)
            stocks[f"{1000+k}"] = {}
        analyze.trend_rank(stocks, by)
        self.assertGreaterEqual(stocks["1119"]["tr"], 95); self.assertLessEqual(stocks["1000"]["tr"], 5)   # 52 週高點那項同分，不要求嚴格遞增
        self.assertTrue(all(0 <= s["tr"] <= 100 for s in stocks.values()))
    def test_short_history_skipped(self):
        by = {"2000": mk(1, lambda i: 100)}; by["2000"] = dict(list(by["2000"].items())[:50])
        st = {"2000": {}}; analyze.trend_rank(st, by); self.assertNotIn("tr", st["2000"])
if __name__ == "__main__": unittest.main()
