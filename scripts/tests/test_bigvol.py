import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from bigvol import bigvol


def mk(n=100, base=1_000_000):
    return [base] * n, [10.0] * n, [9.0] * n, [9.5] * n


class T(unittest.TestCase):
    def test_basic_up(self):
        v, h, l, c = mk()
        v[90] = 4_000_000; h[90] = 12; l[90] = 10          # 中值 11
        c[-1] = 11.5
        self.assertEqual(bigvol(v, h, l, c), (90, 1))

    def test_down(self):
        v, h, l, c = mk()
        v[90] = 4_000_000; h[90] = 12; l[90] = 10
        c[-1] = 10.5
        self.assertEqual(bigvol(v, h, l, c), (90, -1))

    def test_mid_equal_counts_as_above(self):
        v, h, l, c = mk()
        v[90] = 4_000_000; h[90] = 12; l[90] = 10; c[-1] = 11.0
        self.assertEqual(bigvol(v, h, l, c), (90, 1))

    def test_pick_largest_volume_not_latest(self):
        v, h, l, c = mk()
        v[85] = 5_000_000; v[95] = 3_000_000; h[85] = 12; l[85] = 10; c[-1] = 12
        self.assertEqual(bigvol(v, h, l, c)[0], 85)

    def test_old_record_volume_not_required(self):       # 歷史天量不擋：近 60 根前 5 即可
        v, h, l, c = mk(100)
        v[20] = 50_000_000                                # 60 根之外的天量
        v[90] = 3_000_000; c[-1] = 12; h[90] = 12; l[90] = 10
        self.assertEqual(bigvol(v, h, l, c)[0], 90)

    def test_not_top5(self):
        v, h, l, c = mk()
        for i in range(70, 76):
            v[i] = 9_000_000                              # 6 根更大的量
        v[90] = 3_000_000
        r = bigvol(v, h, l, c)
        self.assertTrue(r is None or r[0] != 90)

    def test_below_1_5x(self):
        v, h, l, c = mk()
        v[90] = 1_400_000
        self.assertIsNone(bigvol(v, h, l, c))

    def test_low_liquidity(self):
        v, h, l, c = mk(base=200_000)
        v[90] = 2_000_000
        self.assertIsNone(bigvol(v, h, l, c))

    def test_new_stock(self):
        v, h, l, c = mk(60)
        v[50] = 9_000_000
        self.assertIsNone(bigvol(v, h, l, c))

    def test_zero_volume_ignored(self):
        v, h, l, c = mk()
        v[90] = 0
        self.assertIsNone(bigvol(v, h, l, c))

    def test_window_20(self):
        v, h, l, c = mk()
        v[75] = 4_000_000                                 # 在 20 根之外
        self.assertIsNone(bigvol(v, h, l, c))

    def test_1802_real(self):                             # 使用者範例：台玻 2026-11-12，高 84.30 低 78.20，之後跌破
        p = "/tmp/s1802.json"
        if not os.path.exists(p):
            self.skipTest("沒有 1802 資料")
        import json
        b = json.load(open(p))["bars"]
        v = [x[5] * 1000 for x in b]          # 個股檔量單位是張，分析程式內是股
        h = [x[2] for x in b]; l = [x[3] for x in b]; c = [x[4] for x in b]
        r = bigvol(v, h, l, c)
        self.assertIsNotNone(r)
        self.assertEqual((h[r[0]], l[r[0]]), (84.3, 78.2))
        self.assertEqual(r[1], -1)   # 1802 11/23 收 58.10；中值 81.25 → 跌破


if __name__ == "__main__":
    unittest.main()
