import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__))))
import revenue as RV


def months(n, start=(2023, 1)):
    y, m = start
    out = []
    for _ in range(n):
        out.append(f"{y:04d}-{m:02d}")
        m += 1
        if m > 12:
            y, m = y + 1, 1
    return out


class RevAthTest(unittest.TestCase):
    def test_each_month_flag(self):
        ms = months(40)
        v = {m: 100 + i for i, m in enumerate(ms)}          # 一路創高
        v[ms[-3]] = 90                                       # 倒數第 3 個月低一點
        r = RV.summary({"1111": v})["1111"]["rev"]           # 最新在前
        self.assertEqual([x[0] for x in r][:3], [ms[-1], ms[-2], ms[-3]])
        self.assertEqual([x[3] for x in r][:4], [1, 1, 0, 1])   # 最新、前一月創高；低的那月 0；再前一月（比之前都高）仍創高

    def test_short_history_no_star(self):
        ms = months(20)
        r = RV.summary({"2222": {m: 100 + i for i, m in enumerate(ms)}})["2222"]["rev"]
        self.assertTrue(all(x[3] == 0 for x in r))           # 不滿 36 個月不標，避免資料太短亂標


if __name__ == "__main__":
    unittest.main()


class QuarterAth(unittest.TestCase):
    def test_each_quarter_flagged(self):
        import margins as M
        mm, y, m = {}, 2022, 1
        for i in range(42):
            mm[f"{y}-{m:02d}"] = 100 if i < 36 else (i - 35) * 50 + 100
            m += 1
            if m > 12:
                y, m = y + 1, 1
        r = M.summary(cum={}, fm={}, months={"9999": mm})["9999"]["q"]
        self.assertEqual([x[-1] for x in r], [True, True, False])
