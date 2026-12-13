"""美股 ETF 專區與高收益債利差的資料處理（12/13）。只用假代號，輸出不含任何真實美股資料。"""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import us_etf, hyoas, apply_etf_us


def fake_chart(n, start=100.0, gm=-18000):
    ts = [1700000000 + 86400 * i for i in range(n)]
    c = [start + i for i in range(n)]
    return {"chart": {"result": [{"meta": {"gmtoffset": gm}, "timestamp": ts,
            "indicators": {"quote": [{"open": c, "high": [x + 1 for x in c], "low": [x - 1 for x in c], "close": c, "volume": [2000000] * n}]}}]}}


class T(unittest.TestCase):
    def test_build(self):
        import datetime
        ch = fake_chart(60); bars = us_etf.parse_bars(ch)
        dates = [b[0] for b in bars]
        fetch = lambda code: ch if code != "BAD" else None
        E, K, n = us_etf.build([("AAA", "測試一", "大盤"), ("BBB", "測試二", "債券"), ("BAD", "壞的", "其他")], dates, fetch)
        self.assertEqual(n, 2)
        self.assertEqual(E["cats"], ["大盤", "債券"])           # 沒抓到的分類不出現
        r = E["list"][0]
        self.assertEqual(r[0], "AAA"); self.assertEqual(r[2], "US"); self.assertEqual(r[4], "大盤")
        self.assertAlmostEqual(r[6], round((159 / 158 - 1) * 100, 2)); self.assertEqual(r[8], 2000)
        self.assertEqual(K["AAA"][-1][:2], [59, 159.0]); self.assertEqual(len(K["AAA"]), 60)

    def test_missing_dates_dropped(self):
        ch = fake_chart(60); E, K, n = us_etf.build([("AAA", "x", "大盤")], [b[0] for b in us_etf.parse_bars(ch)][:10], lambda c: ch)
        self.assertEqual(n, 0)                                    # 只對得上 10 天（< 20 根）→ 不收

    def test_oas_parse(self):
        rows = hyoas.parse("observation_date,X\n2026-12-08,3.7\n2026-12-09,.\n2026-12-10,3.76\n")
        self.assertEqual(rows, [["2026-12-08", 3.7], ["2026-12-10", 3.76]])

    def test_etf_sheet_parse(self):
        rows = [["代號", "名稱", "分類"], ["aaa", "甲", "大盤"], ["AAA", "重複", "大盤"], ["", "空"], ["BB.B", "乙"], ["不是代號", "x", "y"]]
        self.assertEqual(apply_etf_us.parse(rows), [("AAA", "甲", "大盤"), ("BB.B", "乙", "其他")])


if __name__ == "__main__":
    unittest.main()
