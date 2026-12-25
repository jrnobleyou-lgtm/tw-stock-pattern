"""登入版即時價的追蹤名單（analyze.py 的 live_list → site/ll.json）"""
import os, re, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import analyze


class LiveList(unittest.TestCase):
    def test_order_and_count(self):
        bar = lambda v, c=100: {f"2026-12-{d:02d}": {"v": v, "c": c} for d in range(10, 20)}
        j = analyze.live_list({"2330": bar(9e6), "6488": bar(2e5), "1101": bar(1e3), "7777": {"2026-12-19": {"v": 5e5, "c": 100}}, "9999": bar(9e9)}, {"2330": "TWSE", "6488": "TPEX", "1101": "TWSE", "7777": "TPEX"}, ["2330", "6488", "1101", "7777", "0000"], "2026-12-24")
        self.assertEqual(j, {"d": "2026-12-24", "n": 3, "l": "t2330,o7777,o6488,t1101"})
        self.assertTrue(all(re.fullmatch(r"[to][0-9A-Z]{4,6}", x) for x in j["l"].split(",")))          # 後端只收這種寫法


if __name__ == "__main__":
    unittest.main()
