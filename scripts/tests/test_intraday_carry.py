import json, os, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from intraday_carry import load_prev, save_prev, load_prev_ts, use_backup, order_codes, merge_carry, lock_price, load_down, save_down, stale_first

R = lambda d, c: [d, c, "TWSE", 10, 11, 9, 10.5, 1000]

class Lock(unittest.TestCase):
    def test_limit_up_locked(self):
        self.assertEqual(lock_price({"z": "-", "b": "78.4_78.3_", "a": "-", "u": "78.4", "w": "64.2"}), 78.4)
    def test_limit_down_locked(self):
        self.assertEqual(lock_price({"z": "-", "b": "-", "a": "64.2_64.3_", "u": "78.4", "w": "64.2"}), 64.2)
    def test_normal_no_trade_not_filled(self):
        self.assertIsNone(lock_price({"z": "-", "b": "71.1_71.0_", "a": "71.3_", "u": "78.4", "w": "64.2"}))
    def test_has_trade_not_touched(self):
        self.assertIsNone(lock_price({"z": "78.4", "b": "78.4_", "a": "-", "u": "78.4", "w": "64.2"}))
    def test_missing_fields(self):
        self.assertIsNone(lock_price({})); self.assertIsNone(lock_price({"z": "-", "b": "78.4_"}))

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

class TestBackup(unittest.TestCase):
    def test_ts_roundtrip(self):
        import tempfile, os
        p = os.path.join(tempfile.mkdtemp(), "x.json")
        save_prev([["2026-12-21", "2330", "TWSE", 1, 1, 1, 1, 1]], "2026-12-21", p, ts={"2330": 1000.5})
        self.assertEqual(load_prev_ts("2026-12-21", p), {"2330": 1000.5})
        self.assertEqual(load_prev_ts("2026-12-22", p), {})
        self.assertEqual(load_prev_ts("2026-12-21", "/nonexistent/x.json"), {})

    def test_down_flag_today_only(self):
        p = os.path.join(tempfile.mkdtemp(), "d.json")
        self.assertFalse(load_down("2026-12-22", p))
        save_down(True, "2026-12-22", p)
        self.assertTrue(load_down("2026-12-22", p))
        self.assertFalse(load_down("2026-12-23", p))
        save_down(False, "2026-12-22", p)
        self.assertFalse(load_down("2026-12-22", p))

    def test_stale_first(self):
        chs = ["tse_1101.tw", "tse_1102.tw", "otc_1240.tw"]
        self.assertEqual(stale_first(chs, {"1101": 200.0, "1102": 100.0}), ["otc_1240.tw", "tse_1102.tw", "tse_1101.tw"])

    def test_use_backup(self):
        prev = {"2330": ["r"]}
        self.assertTrue(use_backup("1101", 500, prev, {}))                 # 上一輪沒這檔：用備援
        self.assertTrue(use_backup("2330", 500, prev, {"2330": 400}))      # 上一輪那筆比備援舊：用備援
        self.assertFalse(use_backup("2330", 500, prev, {"2330": 600}))     # 上一輪那筆比備援新：不蓋
        self.assertTrue(use_backup("2330", 500, prev, {}))                 # 沒有時間紀錄：視為舊

