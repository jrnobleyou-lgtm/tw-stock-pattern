import json, os, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from intraday_carry import load_prev, save_prev, order_codes, merge_carry

R = lambda d, c: [d, c, "TWSE", 10, 11, 9, 10.5, 1000]

class T(unittest.TestCase):
    def test_merge_carries_missing_only(self):
        rows = [R("2026-12-17", "2330")]
        prev = {"2330": R("2026-12-17", "2330"), "2317": R("2026-12-17", "2317")}
        out, n = merge_carry(rows, prev)
        self.assertEqual(n, 1); self.assertEqual(sorted(r[1] for r in out), ["2317", "2330"])
    def test_prev_only_today(self):
        p = os.path.join(tempfile.mkdtemp(), "p.json")
        save_prev([R("2026-12-16", "1101"), R("2026-12-17", "2330")], "2026-12-17", p)
        self.assertEqual(list(load_prev("2026-12-17", p)), ["2330"])
        self.assertEqual(load_prev("2026-12-18", p), {})
    def test_missing_first(self):
        chs = ["tse_2330.tw", "otc_6488.tw", "tse_2317.tw"]
        self.assertEqual(order_codes(chs, {"2330": 1})[0:2], ["otc_6488.tw", "tse_2317.tw"])
    def test_bad_file(self):
        self.assertEqual(load_prev("2026-12-17", "/nonexistent/x.json"), {})
