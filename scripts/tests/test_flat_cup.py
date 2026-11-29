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
        self.assertEqual(g[0]["kind"], "杯柄"); self.assertTrue(g[0]["flat"])
        self.assertGreaterEqual(g[0]["base"], 0.4)

    def test_2610_kept_after_conflicts(self):
        # 使用者 11/29：2610 要留下杯柄（同級打架時平底杯優先於雙重頂）
        B = load("2610"); T = len(B) - 1
        g = PT.detect_geometry(B, T)
        self.assertEqual([x["kind"] for x in g], ["杯柄"])
        self.assertTrue(g[0]["flat"])

    def test_deep_handle_rejected(self):
        # 柄深 >12% 不算（2939、4807 實驗時柄深 18～19%）
        B = load("2610"); T = len(B) - 1
        PT.FLAT_CUP_HMAX = 0.10
        try:
            self.assertEqual(PT.flat_cup(B, T), [])
        finally:
            PT.FLAT_CUP_HMAX = 0.12

    def test_no_cup_in_steady_downtrend(self):
        B = [{"d": str(i), "o": 100 - i * .3, "h": 101 - i * .3, "l": 99 - i * .3, "c": 100 - i * .3, "v": 1} for i in range(150)]
        self.assertEqual(PT.flat_cup(B, len(B) - 1), [])


if __name__ == "__main__":
    unittest.main()
