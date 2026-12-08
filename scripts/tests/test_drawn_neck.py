"""管理者自己畫的頸線（12/8 使用者）：用最新一根收盤對頸線的價位，標「站上／接近／跌破自畫頸線」。"""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import analyze as A

def bars(n, f):
    return [{"d": "2026-%02d-%02d" % (1 + i // 28, 1 + i % 28), "c": f(i)} for i in range(n)]

class DrawnNeck(unittest.TestCase):
    def mk(self, last, y0=100, y1=100):
        raw = bars(60, lambda i: 90 if i < 59 else last)
        ds = [b["d"] for b in raw]
        return raw, [{"kind": "neck", "name": "頸線", "pts": [[ds[10], y0], [ds[40], y1]]}]

    def test_above(self):
        r = A.drawn_necks(*self.mk(105))
        self.assertEqual(r[0]["status"], "above")

    def test_near_below_within_3pct(self):
        r = A.drawn_necks(*self.mk(98))
        self.assertEqual(r[0]["status"], "near")

    def test_below_far(self):
        r = A.drawn_necks(*self.mk(90))
        self.assertEqual(r[0]["status"], "below")

    def test_slanted_extends_to_latest(self):
        # 斜頸線：第 10 根 100、第 40 根 130（每根 +1），最新（第 59 根）延伸到 149；收 150 → 站上，收 140 → 跌破
        self.assertEqual(A.drawn_necks(*self.mk(150, 100, 130))[0]["status"], "above")
        self.assertEqual(A.drawn_necks(*self.mk(140, 100, 130))[0]["status"], "below")

    def test_ignores_other_kinds_and_bad_data(self):
        raw, dr = self.mk(105)
        dr += [{"kind": "line", "pts": [["2026-01-02", 1], ["2026-01-09", 2]]}, {"kind": "neck", "pts": [["x", "y"]]}, "舊格式"]
        self.assertEqual(len(A.drawn_necks(raw, dr)), 1)

if __name__ == "__main__":
    unittest.main()


class NeckOverride(unittest.TestCase):
    def test_override_applies_to_pattern_started_before(self):
        raw = bars(60, lambda i: 90 if i < 59 else 105)
        ds = [b["d"] for b in raw]
        geo = [{"neck": 94.0, "pts": [(20, 80), (30, 94)]}]
        ov = [{"kind": "neckov", "pts": [[ds[59], 100]]}]
        r = A.drawn_necks(raw, ov, geo, raw)
        self.assertEqual(r[0]["status"], "above")

    def test_override_ignored_when_pattern_is_newer_or_gone(self):
        raw = bars(60, lambda i: 105)
        ds = [b["d"] for b in raw]
        ov = [{"kind": "neckov", "pts": [[ds[30], 100]]}]
        self.assertEqual(A.drawn_necks(raw, ov, [], raw), [])                                   # 形態已不存在
        self.assertEqual(A.drawn_necks(raw, ov, [{"neck": 94.0, "pts": [(40, 80)]}], raw), [])   # 形態是畫完之後才開始的新形態
