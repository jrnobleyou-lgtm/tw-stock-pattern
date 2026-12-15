"""12/15 台指期／電子期／金融期小時 K（fetch_txh.py）：用假逐筆資料檢查合成規則。"""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import fetch_txh as F


def L(d, c, m, t, p, q):
    return f"{d},{c:<7},{m:<11},{t},{p},{q},-,-, "


class TestTxh(unittest.TestCase):
    def test_ohlc_and_nearest_month(self):
        r = F.parse_lines([L("20261214", "TX", "202612", "090000", 100, 1), L("20261214", "TX", "202612", "093000", 110, 2),
                           L("20261214", "TX", "202612", "095959", 95, 1), L("20261214", "TX", "202701", "091000", 999, 5)])
        self.assertEqual(r[("TX", "20261214 09")], [100.0, 110.0, 95.0, 95.0, 4, "202612"])   # 遠月 999 不算

    def test_skip_weekly_spread_and_bad(self):
        r = F.parse_lines([L("20261214", "TX", "202612W2", "090000", 1, 1), L("20261214", "TX", "202612/202703", "090000", 2, 1),
                           L("20261214", "TX", "202612", "09xx00", 3, 1), L("20261214", "TX", "202612", "090000", "abc", 1),
                           L("20261214", "BRF", "202612", "090000", 5, 1), "垃圾行"])
        self.assertEqual(r, {})

    def test_night_session_zero_padded(self):
        r = F.parse_lines([L("20261215", "TE", "202612", "5959", 50, 1)])            # 成交時間不足 6 碼
        self.assertIn(("TE", "20261215 00"), r)

    def test_build_site_forward_fill(self):
        raw = {"TX": {"20261214 09": [1, 2, 0, 1, 1, "x"], "20261214 10": [1, 2, 0, 2, 1, "x"], "20261214 11": [1, 2, 0, 3, 1, "x"]},
               "TE": {"20261214 09": [10, 10, 10, 10, 1, "x"], "20261214 11": [12, 12, 12, 12, 1, "x"]}, "TF": {}}
        s = F.build_site(raw)
        self.assertEqual(s["te"], [10, 10, 12])            # 10 點沒成交，沿用上一筆
        self.assertEqual(s["tf"], [None, None, None])       # 金融期完全沒資料
        self.assertEqual(s["t"][0], "1214 09")


if __name__ == "__main__":
    unittest.main()
