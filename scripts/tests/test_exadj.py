import contextlib, io, os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import exadj

PREV = {"2330": ("2026-11-17", 100.0), "1101": ("2026-11-17", 40.0), "2344": ("2026-11-17", 110.5), "9999": ("2026-11-17", 50.0)}


def row(c, cl, ch):
    return {"Code": c, "ClosingPrice": str(cl), "Change": str(ch)}


class TestExAdj(unittest.TestCase):
    def test_exdiv(self):                       # 昨收 100、今天參考價 96（除息 4 元）、收 97 → 漲跌價差 +1
        r = exadj.twse_adjust([row("2330", 97, 1)], PREV, "2026-11-18")
        self.assertEqual(r, [["2330", "2026-11-18", 0.96]])

    def test_normal_day(self):                  # 沒除權息：昨收 40、收 41、漲 1
        self.assertEqual(exadj.twse_adjust([row("1101", 41, 1)], PREV, "2026-11-18"), [])

    def test_zero_change(self):                 # 除權息當天官方的漲跌價差一律是 0：要用預告表算參考價，不可把當天收盤當參考價
        rows = [row("2344", 108.0, 0.0)]
        self.assertEqual(exadj.twse_adjust(rows, PREV, "2026-11-18"), [])                                  # 預告表沒列：資料異常，不動
        t = {("2344", "2026-11-18"): [{"CashDividend": "2.5"}]}
        self.assertEqual(exadj.twse_adjust(rows, PREV, "2026-11-18", t), [["2344", "2026-11-18", round(108.0 / 110.5, 6)]])
        t = {("2344", "2026-11-18"): [{"SubscriptionRatio": "0.2", "SubscriptionPricePerShare": "尚未公告"}]}
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(exadj.twse_adjust(rows, PREV, "2026-11-18", t), [])                          # 算不出來就不寫，等週日核對

    def test_official_results(self):            # 官方「除權除息計算結果表」2026-12-21～12-23：前收、當天收盤、參考價
        for c, pc, cl, want, r in [("1817", 40.8, 39.3, 39.0, {"CashDividend": "1.8"}), ("1727", 62.4, 60.1, 60.99, {"SubscriptionRatio": "0.10779602", "SubscriptionPricePerShare": "48"}),
                                   ("4562", 28.0, 28.15, 26.70, {"SubscriptionRatio": "0.14906449", "SubscriptionPricePerShare": "18"}), ("2474", 193.5, 190.0, 190.17, {"CashDividend": "3.321435"}),
                                   ("5434", 418.0, 397.0, 416.75, {"SubscriptionRatio": "0.01288606", "SubscriptionPricePerShare": "320"})]:
            out = exadj.twse_adjust([row(c, cl, 0)], {c: ("2026-12-22", pc)}, "2026-12-23", {(c, "2026-12-23"): [r]})
            self.assertAlmostEqual(out[0][2] * pc, want, delta=0.011, msg=c)

    def test_already_have_and_stale(self):
        self.assertEqual(exadj.twse_adjust([row("2330", 97, 1)], PREV, "2026-11-18", {}, {("2330", "2026-11-18")}), [])
        self.assertEqual(exadj.twse_adjust([row("2330", 97, 1)], PREV, "2026-11-17"), [])      # 同一天不比
        self.assertEqual(exadj.twse_adjust([row("0050", 97, 1)], PREV, "2026-11-18"), [])      # ETF／不在清單

    def test_bad_values(self):
        self.assertEqual(exadj.twse_adjust([{"Code": "2330", "ClosingPrice": "--", "Change": " "}], PREV, "2026-11-18"), [])


if __name__ == "__main__":
    unittest.main()
