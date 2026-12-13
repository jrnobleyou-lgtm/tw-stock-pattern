"""集保千張大戶「連續幾週增加／減碼」（12/13 使用者要求）：同方向連續的週數，正＝連增、負＝連減，持平或方向改變就中斷。"""
import json, os, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import tdcc


class BigStreak(unittest.TestCase):
    def test_up(self):
        self.assertEqual(tdcc.big_streak([50.0, 50.1, 50.3, 50.4]), 3)

    def test_down(self):
        self.assertEqual(tdcc.big_streak([58.33, 57.99, 57.95]), -2)

    def test_direction_change_breaks(self):
        self.assertEqual(tdcc.big_streak([50, 51, 52, 51.5]), -1)

    def test_flat_last_week_is_zero(self):
        self.assertEqual(tdcc.big_streak([50, 51, 51.0]), 0)

    def test_flat_in_middle_breaks(self):
        self.assertEqual(tdcc.big_streak([50, 50, 51, 52]), 2)

    def test_short(self):
        self.assertEqual(tdcc.big_streak([]), 0)
        self.assertEqual(tdcc.big_streak([50]), 0)

    def test_rounding_noise_is_flat(self):
        self.assertEqual(tdcc.big_streak([50.0, 50.004]), 0)

    def test_write_big_has_streak(self):
        def week(big):                      # 30 欄：偶數位＝人數、奇數位＝股數，第 29 欄＝千張以上股數
            a = [0] * 30; a[1] = 100 - big; a[29] = big; return a
        with tempfile.TemporaryDirectory() as d:
            for dt, v in (("2026-11-27", 60), ("2026-12-04", 59), ("2026-12-11", 58)):
                json.dump({"1234": week(v), "9999": week(10)}, open(os.path.join(d, dt + ".json"), "w"))
            old = (tdcc.DIR, tdcc.SITE_BIG)
            tdcc.DIR, tdcc.SITE_BIG = d, os.path.join(d, "big.json")
            try:
                tdcc.write_big()
                r = json.load(open(tdcc.SITE_BIG))
            finally:
                tdcc.DIR, tdcc.SITE_BIG = old
        self.assertEqual(r["d"], ["2026-12-04", "2026-12-11"])
        self.assertEqual(r["s"]["1234"], [59.0, 58.0, -2])
        self.assertEqual(r["s"]["9999"], [10.0, 10.0, 0])


if __name__ == "__main__":
    unittest.main()
