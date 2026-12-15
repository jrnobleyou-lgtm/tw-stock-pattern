import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import txh_signal as T


def keys(n, start_hour=9):
    ks = []
    d, h = 20260102, start_hour
    for _ in range(n):
        ks.append(f"{d} {h:02d}")
        h += 1
        if h > 13:
            h, d = 9, d + 1
    return ks


def run(v, traded=None):
    ks = keys(len(v))
    return T.detect(ks, v, traded or [True] * len(v), [100.0] * len(v))


class TestSignal(unittest.TestCase):
    def test_weak_then_flip(self):
        v = [0.4, 0.6, 0.8, 1.0, 1.0, 0.9, 0.4, 0.2, 0.05, -0.6, -0.7]
        ev = run(v)
        self.assertEqual([(e["type"], e["to"]) for e in ev], [("weak", "綠"), ("flip", "綠")])

    def test_green_to_red(self):
        v = [-0.4, -0.6, -0.8, -1.0, -1.0, -0.9, -0.4, -0.2, -0.05, 0.6, 0.7]
        ev = run(v)
        self.assertEqual([(e["type"], e["to"]) for e in ev], [("weak", "紅"), ("flip", "紅")])

    def test_no_signal_when_strong_stays(self):
        v = [0.5, 0.6, 0.8, 1.0, 1.0, 0.9, 0.95, 1.0, 0.9]
        self.assertEqual(run(v), [])

    def test_short_run_no_weak(self):
        v = [0.6, 0.9, 0.05, 0.04, -0.5, -0.6]      # 只連 2 根同色，不算「即將翻色」也不算「已翻色」
        self.assertEqual(run(v), [])

    def test_untraded_bars_ignored(self):
        v = [0.4, 0.6, 0.8, 1.0, 1.0, 0.9, 0.4, 0.2, 0.05, -0.6, -0.7]
        self.assertEqual(run(v, traded=[False] * len(v)), [])

    def test_flip_back_not_counted(self):
        v = [0.4, 0.6, 0.8, 1.0, 1.0, 0.9, 0.4, 0.2, 0.05, -0.6, -0.7, -0.8, 0.9, 1.0]
        ev = [e for e in run(v) if e["type"] == "flip"]
        self.assertGreaterEqual(len(ev), 2)
        self.assertFalse(ev[-1]["would_send"])        # 翻色後 3 根內翻回：後一則不通知

    def test_trade_day_night_belongs_next_day(self):
        self.assertEqual(T.trade_day("20260102 15"), "2026-01-03")
        self.assertEqual(T.trade_day("20260103 04"), "2026-01-03")


if __name__ == "__main__":
    unittest.main()
