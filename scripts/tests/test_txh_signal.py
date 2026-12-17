import datetime, os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import txh_signal as T


def keys(n, start=(2026, 1, 5, 8)):
    t = datetime.datetime(*start)
    return [(t + datetime.timedelta(hours=i)).strftime("%Y%m%d %H") for i in range(n)]


def run(v, px=None, traded=None, start=(2026, 1, 5, 8)):
    ks = keys(len(v), start)
    return T.detect(ks, v, traded or [True] * len(v), px or [100.0] * len(v))


def kinds(ev):
    return [(e["type"], e["to"]) for e in ev]


class TestSignal(unittest.TestCase):
    def test_flat(self):
        # 12/17 走平盤整：最高點 ≥1S 後連 3 根沒再創高、都落在最高點 40%～80%，每段只發一次
        v = [0.4, 0.6, 0.8, 1.0, 0.7, 0.65, 0.7, 0.68, 0.7]
        self.assertEqual([e["type"] for e in run(v) if e["type"] == "flat"], ["flat"])
        e = [e for e in run(v) if e["type"] == "flat"][0]
        self.assertEqual(e["n"], 3)
        self.assertEqual([x for x in run([0.4, 0.6, 0.8, 1.0, 0.9, 0.9, 0.9]) if x["type"] == "flat"], [])    # 回落不到 20%，不算
        self.assertEqual([x for x in run([0.4, 0.6, 0.8, 1.0, 0.7, 0.9, 0.7, 0.7]) if x["type"] == "flat"], [])  # 中間回到 90%，不算

    def test_weak_then_flip(self):
        v = [0.4, 0.6, 0.8, 1.0, 1.0, 0.9, 0.4, 0.2, 0.05, -0.6]
        self.assertEqual(kinds(run(v)), [("weak", "綠")] * 3 + [("flip", "綠")])      # 0.4、0.2、0.05 一次比一次更弱，各發一次

    def test_weak_needs_two_bars_and_drop_to_70pct(self):
        self.assertEqual(kinds(run([0.8, 1.0, 0.5, 0.2])), [("weak", "綠")] * 2)         # 連 2 根、掉到高點 70% 以下
        self.assertEqual(run([0.5, 0.6, 0.8, 1.0, 1.0, 0.9, 0.95, 1.0, 0.9]), [])    # 一直很強：不通知

    def test_weak_repeats_only_when_weaker(self):
        # 12/16 使用者決定：同一段「即將翻色」第一次照發，之後只有比上一次通知更弱才再發（不是每根都發）
        ev = run([0.8, 1.0, 0.5, 0.45, 0.5, 0.4, 0.35])
        self.assertEqual([e["bar"][9:] for e in ev if e["type"] == "weak"], ["10", "11", "13", "14"])   # 0.5、0.45、（0.5 沒更弱不發）、0.4、0.35

    def test_weak_event_carries_strength_ratio(self):
        ev = [e for e in run([0.8, 1.0, 0.5, 0.4]) if e["type"] == "weak"]
        self.assertEqual((ev[0]["peak"], ev[0]["ratio"], ev[0]["prev"], ev[0]["n"]), (1.0, 0.5, None, 1))
        self.assertEqual((ev[1]["ratio"], ev[1]["prev"], ev[1]["n"]), (0.4, 0.5, 2))

    def test_weak_repeat_no_cooldown_and_day_cap_five(self):
        v = [0.8, 1.0] + [0.6 - 0.05 * i for i in range(8)]                # 連續更弱：日盤 08～13 點內不被 3 小時冷卻擋
        ev = [e for e in run(v) if e["type"] == "weak"]
        self.assertTrue(all(e["would_send"] for e in ev[:3]))               # 3 小時內連發也不被冷卻擋
        old = T.WEAK_DAY_CAP
        try:
            T.WEAK_DAY_CAP = 2
            ev = [e for e in run(v) if e["type"] == "weak" and not T.is_night(e["bar"])]
            self.assertEqual(sum(1 for e in ev if e["would_send"]), 2)      # 日盤每天上限（正式值 5，這裡暫改 2 驗證）
        finally:
            T.WEAK_DAY_CAP = old
        self.assertEqual(T.WEAK_DAY_CAP, 5)

    def test_weak_night_not_counted(self):
        v = [0.8, 1.0] + [0.6 - 0.04 * i for i in range(9)]               # 從 15 點起算的夜盤：不受每天 5 則限制
        ev = [e for e in run(v, start=(2026, 1, 5, 15)) if e["type"] == "weak"]
        self.assertTrue(all(e["would_send"] for e in ev))
        self.assertGreaterEqual(len(ev), 7)

    def test_hold_after_flip(self):
        v = [0.4, 0.6, 0.8, 1.0, 1.0, 0.9, 0.4, 0.2, 0.05, -0.6, -0.7, -0.8]
        ev = run(v)
        self.assertEqual(kinds(ev), [("weak", "綠")] * 3 + [("flip", "綠"), ("hold", "綠")])
        self.assertEqual(ev[-1]["bar"], keys(len(v))[10])                  # 翻色那根的下一根（共 2 小時）就確認

    def test_extreme_and_high_merge_into_one(self):
        ev = run([0.2] * 10 + [0.5, 0.5, 0.5])                   # 第 1 根就 ≥2S（極端），第 3 根高位持續：各自一則，但同一根不重複
        self.assertEqual(kinds(ev), [("extreme", "紅"), ("high", "紅")])
        self.assertEqual(len({e["bar"] for e in ev}), 2)

    def test_floor_prevents_quiet_extremes(self):
        v = [0.01] * 30 + [0.05]                                    # 很安靜、突然 5 倍，仍超過地板後才算；結果只要不是每根都觸發
        self.assertLessEqual(len(run(v)), 2)

    def test_untraded_bars_ignored(self):
        v = [0.4, 0.6, 0.8, 1.0, 1.0, 0.9, 0.4, 0.2, 0.05, -0.6, -0.7]
        self.assertEqual(run(v, traded=[False] * len(v)), [])

    def test_flip_back_not_counted(self):
        v = [0.4, 0.6, 0.8, 1.0, 1.0, 0.9, 0.4, 0.2, 0.05, -0.6, -0.7, -0.8, 0.9, 1.0]
        ev = [e for e in run(v) if e["type"] == "flip"]
        self.assertGreaterEqual(len(ev), 2)
        self.assertFalse(ev[-1]["would_send"])                    # 翻色後 3 根內翻回：後一則不通知

    def test_diverge(self):
        # 偏紅、強度沒變弱、台指連跌 3 根且累計 ≥0.4%
        self.assertIn(("diverge", "紅"), kinds(run([0.5, 0.6, 0.7, 0.8, 0.8, 0.8, 0.8], px=[100, 100, 100, 100, 99.8, 99.5, 99.2])))

    def test_night_rules(self):
        self.assertEqual(T.push_mode("high", "20260105 20"), "no")          # 夜盤 15–24：高位持續、背離不推
        self.assertEqual(T.push_mode("weak", "20260105 20"), "now")
        self.assertEqual(T.push_mode("weak", "20260106 03"), "quiet")       # 00–08:44：併入 08:45 夜盤摘要
        self.assertEqual(T.push_mode("weak", "20260106 09"), "now")

    def test_caps_per_type_and_day(self):
        v = ([0.8, 1.0, 0.5, 0.05, -0.8, -1.0, -0.5, -0.05] * 4)
        import collections
        c = collections.Counter(e["day"] for e in run(v) if e["would_send"] and e["type"] != "weak")
        self.assertTrue(c and all(n <= T.DAY_CAP2 for n in c.values()))
        c2 = collections.Counter((e["day"], e["type"]) for e in run(v) if e["would_send"] and e["type"] != "weak")
        self.assertTrue(all(n <= T.TYPE_CAP for n in c2.values()))

    def test_trade_day_night_belongs_next_day(self):
        self.assertEqual(T.trade_day("20260102 15"), "2026-01-03")
        self.assertEqual(T.trade_day("20260103 04"), "2026-01-03")


if __name__ == "__main__":
    unittest.main()
