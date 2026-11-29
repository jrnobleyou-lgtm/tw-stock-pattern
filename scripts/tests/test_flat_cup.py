"""平底杯實驗版固定檢查（11/29）：華航 2610 肉眼是杯柄、圓弧規則抓不到；實驗版要抓到，且預設不影響上線輸出。"""
import json, os, sys, unittest
HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, ".."))
import patterns as PT


def load(code):
    rows = json.load(open(os.path.join(HERE, "fixtures", code + ".json")))
    return [{"d": r[0], "o": r[1] * r[6], "h": r[2] * r[6], "l": r[3] * r[6], "c": r[4] * r[6], "v": r[5]} for r in rows]


class FlatCup(unittest.TestCase):
    def test_2610_detected(self):
        B = load("2610"); T = len(B) - 1
        g = PT.flat_cup(B, T)
        self.assertEqual(len(g), 1)
        self.assertEqual(g[0]["kind"], "平底杯")
        self.assertGreaterEqual(g[0]["base"], 0.4)

    def test_off_by_default(self):
        B = load("2610"); T = len(B) - 1
        self.assertFalse(PT.FLAT_CUP)
        self.assertNotIn("平底杯", [g["kind"] for g in PT.detect_geometry(B, T)])

    def test_enabled_flag_keeps_2610(self):
        # 2610 同時有「雙重頂（成形中）」共用轉折點；使用者 11/29 選 B：同級時平底杯優先
        B = load("2610"); T = len(B) - 1
        PT.FLAT_CUP = True
        try:
            self.assertIn("平底杯", [g["kind"] for g in PT.detect_geometry(B, T)])
        finally:
            PT.FLAT_CUP = False

    def test_no_cup_in_steady_downtrend(self):
        B = [{"d": str(i), "o": 100 - i * .3, "h": 101 - i * .3, "l": 99 - i * .3, "c": 100 - i * .3, "v": 1} for i in range(150)]
        self.assertEqual(PT.flat_cup(B, len(B) - 1), [])


if __name__ == "__main__":
    unittest.main()
