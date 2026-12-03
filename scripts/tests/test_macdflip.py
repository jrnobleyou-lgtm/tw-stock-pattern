"""日 MACD 剛翻紅固定檢查。執行：python3 -m unittest discover -s scripts/tests"""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from macdflip import macd_flip, macd_hist


def series(down, up, n_flat=40):
    """先平盤 n_flat 根，再跌 down 根（每根 -1%），再漲 up 根（每根 +2%）"""
    c = [100.0] * n_flat
    for _ in range(down):
        c.append(c[-1] * 0.99)
    for _ in range(up):
        c.append(c[-1] * 1.02)
    return c


class MacdFlip(unittest.TestCase):
    def test_hist_matches_frontend_definition(self):
        c = [100.0, 102.0] + [100 + i % 7 for i in range(78)]
        dif, h = macd_hist(c)
        k12, k26, k9 = 2 / 13, 2 / 27, 2 / 10
        e12 = e26 = c[0]; dea = 0.0
        for i, v in enumerate(c):
            if i:
                e12 = v * k12 + e12 * (1 - k12); e26 = v * k26 + e26 * (1 - k26)
            d = e12 - e26
            dea = d if i == 0 else d * k9 + dea * (1 - k9)
        self.assertAlmostEqual(h[-1], d - dea)

    def test_short_history_none(self):
        self.assertIsNone(macd_flip([100.0] * 59))

    def test_flat_never_flips(self):
        self.assertIsNone(macd_flip([100.0] * 100))

    def test_find_flip_within_3_days(self):
        # 長跌後反彈，掃過各根；一定有某根是「第 1 天」，且不會有 >3 的天數
        base = series(30, 0)
        seen = set()
        for u in range(1, 25):
            c = base + [base[-1] * (1.02 ** i) for i in range(1, u + 1)]
            r = macd_flip(c)
            if r:
                seen.add(r[0])
        self.assertIn(1, seen)
        self.assertTrue(seen <= {1, 2, 3})

    def test_after_flip_days_increase(self):
        base = series(30, 0)
        days = []
        for u in range(1, 25):
            c = base + [base[-1] * (1.02 ** i) for i in range(1, u + 1)]
            r = macd_flip(c)
            if r:
                days.append(r[0])
        self.assertEqual(days, sorted(days))
        self.assertEqual(days[0], 1)

    def test_dif_below_zero_after_long_decline(self):
        base = series(30, 0)
        for u in range(1, 25):
            c = base + [base[-1] * (1.02 ** i) for i in range(1, u + 1)]
            r = macd_flip(c)
            if r and r[0] == 1:
                self.assertEqual(r[1], 0)      # 長跌後剛翻紅，DIF 還在零軸下
                return
        self.fail("沒有找到剛翻紅")

    def test_volume_ratio(self):
        base = series(30, 0)
        for u in range(1, 25):
            c = base + [base[-1] * (1.02 ** i) for i in range(1, u + 1)]
            v = [1000] * (len(c) - 1) + [2000]
            r = macd_flip(c, v, 1)
            if r:
                self.assertEqual(r[2], 2.0)
                self.assertEqual(r[3], 1)
                return
        self.fail("沒有找到剛翻紅")

    def test_choppy_near_zero_excluded(self):
        # 零軸附近來回抖動：翻紅前 5 天柱不全 ≤0 的情況不上榜
        c = [100 + (1 if i % 2 else -1) * 0.3 for i in range(120)]
        for t in range(60, 120):
            r = macd_flip(c[:t + 1])
            if r:
                dif, h = macd_hist(c[:t + 1])
                k = len(h) - r[0]
                self.assertTrue(all(x <= 0 for x in h[k - 5:k]))


if __name__ == "__main__":
    unittest.main()
