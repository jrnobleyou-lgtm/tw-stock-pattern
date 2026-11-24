import os, sys, unittest, datetime
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from bigvol import bigvol_w


def days(nweeks, start=datetime.date(2025, 1, 6)):
    out = []                               # 每週一～五共 5 天，從週一開始
    for w in range(nweeks):
        for k in range(5):
            out.append((start + datetime.timedelta(days=7 * w + k)).isoformat())
    return out


def mk(nweeks=60, base=1_000_000):
    d = days(nweeks); n = len(d)
    return d, [base] * n, [10.0] * n, [9.0] * n, [9.5] * n


class T(unittest.TestCase):
    def test_up(self):
        d, v, h, l, c = mk()
        for i in range(50 * 5, 51 * 5): v[i] = 4_000_000; h[i] = 12; l[i] = 10   # 第 51 週大量，中值 11（用該週最高最低）
        c[-1] = 11.5
        self.assertEqual(bigvol_w(d, v, h, l, c), (d[250], 1))

    def test_down(self):
        d, v, h, l, c = mk()
        for i in range(250, 255): v[i] = 4_000_000; h[i] = 12; l[i] = 10
        c[-1] = 10.5
        self.assertEqual(bigvol_w(d, v, h, l, c), (d[250], -1))

    def test_too_old(self):                # 超過 10 週前的大量不算
        d, v, h, l, c = mk()
        for i in range(200, 205): v[i] = 4_000_000
        self.assertIsNone(bigvol_w(d, v, h, l, c))

    def test_not_enough_ratio(self):       # 不到前 4 週均量 1.5 倍
        d, v, h, l, c = mk()
        for i in range(250, 255): v[i] = 1_400_000
        self.assertIsNone(bigvol_w(d, v, h, l, c))

    def test_unfinished_week_ignored(self):  # 最新一週還沒收完（只有週一、週二）不算
        d, v, h, l, c = mk()
        d, v, h, l, c = d[:-3], v[:-3], h[:-3], l[:-3], c[:-3]
        for i in range(len(v) - 2, len(v)): v[i] = 9_000_000
        self.assertIsNone(bigvol_w(d, v, h, l, c))

    def test_short_week_uses_daily_avg(self):  # 只開 3 天的短週，每天量 2 倍＝日均量夠大就算（總量比一般週還小）
        d, v, h, l, c = mk()
        for i in range(250, 255): v[i] = 1_000_000
        # 把第 51 週（索引 250~254）改成 3 天：刪掉週一、週二，其餘每天 2.5 倍量
        keep = [i for i in range(len(d)) if i not in (250, 251)]
        d, v, h, l, c = [[x[i] for i in keep] for x in (d, v, h, l, c)]
        for i in range(250, 253): v[i] = 2_500_000     # 3 天共 750 萬，一般週共 500 萬；日均 2.5 倍
        self.assertEqual(bigvol_w(d, v, h, l, c)[0], d[250])

    def test_few_weeks(self):
        d, v, h, l, c = mk(20)
        for i in range(90, 95): v[i] = 9_000_000
        self.assertIsNone(bigvol_w(d, v, h, l, c))

    def test_illiquid(self):
        d, v, h, l, c = mk(base=100_000)
        for i in range(250, 255): v[i] = 400_000
        self.assertIsNone(bigvol_w(d, v, h, l, c))

    def test_top5_rank(self):              # 近 26 週量排名要在前 5：前面有 5 週更大就不算
        d, v, h, l, c = mk()
        for w in (30, 31, 32, 33, 34):
            for i in range(w * 5, w * 5 + 5): v[i] = 9_000_000
        for i in range(250, 255): v[i] = 4_000_000
        self.assertIsNone(bigvol_w(d, v, h, l, c))

    def test_us_dollar_gate(self):         # 美股：用日均成交值（美元）當門檻；價格 9.5、日均量 100 萬股＝約 950 萬美元
        d, v, h, l, c = mk()
        for i in range(285, 290): v[i] = 4_000_000
        self.assertIsNotNone(bigvol_w(d, v, h, l, c, mult=2, top=3, look=5, dollar=5_000_000))
        self.assertIsNone(bigvol_w(d, v, h, l, c, mult=2, top=3, look=5, dollar=50_000_000))

    def test_us_strict(self):              # 1.7 倍：台股規則算、美股 2 倍規則不算
        d, v, h, l, c = mk()
        for i in range(285, 290): v[i] = 1_700_000
        self.assertIsNotNone(bigvol_w(d, v, h, l, c))
        self.assertIsNone(bigvol_w(d, v, h, l, c, mult=2, top=3, look=5, dollar=5_000_000))


if __name__ == "__main__":
    unittest.main()
