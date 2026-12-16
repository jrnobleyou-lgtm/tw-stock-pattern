import datetime as dt, os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from us_bar_guard import unfinished_date, ET

class T(unittest.TestCase):
    def test_midsession_today_unfinished(self):
        self.assertEqual(unfinished_date(dt.datetime(2026, 12, 15, 11, 40, tzinfo=ET)), "2026-12-15")
    def test_before_open_today_unfinished(self):
        self.assertEqual(unfinished_date(dt.datetime(2026, 12, 15, 8, 0, tzinfo=ET)), "2026-12-15")
    def test_after_close_ok(self):
        self.assertIsNone(unfinished_date(dt.datetime(2026, 12, 15, 19, 10, tzinfo=ET)))
    def test_weekend_ok(self):
        self.assertIsNone(unfinished_date(dt.datetime(2026, 12, 12, 11, 0, tzinfo=ET)))
