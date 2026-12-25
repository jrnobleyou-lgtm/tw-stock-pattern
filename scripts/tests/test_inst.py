"""個股法人（scripts/inst.py）：當天傍晚存的先記為「還沒定案」，隔天早上重抓換成定案數字（12/25 使用者同意）。假資料，不連網"""
import contextlib, datetime, io, json, os, sys, tempfile, unittest
from unittest import mock
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import inst as I
D = datetime.date


class T(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory(); self.addCleanup(self.t.cleanup); self.calls = []
        self.tw = {str(i): [1, 1, 1] for i in range(100)}; self.tp = {"9001": [5, 5, 5]}
        for p in (mock.patch.object(I, "DIR", self.t.name), mock.patch.object(I.time, "sleep", lambda s: None),
                  mock.patch.object(I, "fetch_twse", lambda d: self.calls.append(d) or (dict(self.tw) if self.tw and d.weekday() < 5 and d not in self.off else None)), mock.patch.object(I, "fetch_tpex", lambda d: dict(self.tp) if self.tp else None)):
            p.start(); self.addCleanup(p.stop)
        self.off = set()

    def go(self, y, m, d, h, mi=30, **k):
        with mock.patch.object(I, "tw_now", lambda: datetime.datetime(y, m, d, h, mi)), contextlib.redirect_stdout(io.StringIO()):
            self.calls.clear(); return I.run(**k)

    def day(self, d):
        with open(I.path(d)) as f: return json.load(f)

    def prelim(self): return I.load(I.PRELIM)

    def test_evening_then_morning(self):
        self.go(2026, 12, 23, 16, days=0); self.assertEqual(self.day(D(2026, 12, 23))["0"], [1, 1, 1]); self.assertEqual(self.prelim(), ["2026-12-23"])
        self.tw["0"] = [1, 9, 1]
        self.go(2026, 12, 23, 17, days=0); self.assertEqual(self.calls, [], "當天晚一點不重抓"); self.assertEqual(self.day(D(2026, 12, 23))["0"], [1, 1, 1])
        self.go(2026, 12, 24, 6, days=0); self.assertEqual(self.day(D(2026, 12, 23))["0"], [1, 9, 1], "隔天早上換成定案"); self.assertEqual(self.day(D(2026, 12, 23))["9001"], [5, 5, 5]); self.assertNotIn("2026-12-23", self.prelim())
        self.go(2026, 12, 24, 7, days=0); self.assertEqual(self.calls, [], "定案後不再重抓，早上也不問今天的")

    def test_failure_keeps_old(self):
        self.go(2026, 12, 23, 16, days=0); old = self.day(D(2026, 12, 23)); full = self.tw
        self.tw = None; self.go(2026, 12, 24, 6, days=0); self.assertEqual(self.day(D(2026, 12, 23)), old); self.assertEqual(self.prelim(), ["2026-12-23"], "沒抓到就留著下一輪再試")
        self.tw = {str(i): [7, 7, 7] for i in range(50)}; self.go(2026, 12, 24, 6, days=0); self.assertEqual(self.day(D(2026, 12, 23)), old, "只回一半不可蓋掉"); self.assertEqual(self.prelim(), ["2026-12-23"])
        self.tw = {**full, "0": [2, 2, 2]}; self.tp = None; self.go(2026, 12, 24, 7, days=0); self.assertEqual(self.day(D(2026, 12, 23)), old, "上櫃沒回也不換")

    def test_old_days_are_final(self):
        self.off = {D(2026, 12, 21)}; self.go(2026, 12, 23, 16, days=2); self.assertEqual(self.prelim(), ["2026-12-23"], "補更早的日子抓到的就是定案")

    def test_cap(self):
        ds = [D(2026, 12, i) for i in range(1, 19) if D(2026, 12, i).weekday() < 5]
        for d in ds: I.save(d, {**self.tw, **self.tp})
        I.dump(I.PRELIM, [d.isoformat() for d in ds]); self.go(2026, 12, 26, 6, days=0, cap=5); self.assertEqual(len(self.calls), 5, "一輪有上限，分幾輪補"); self.assertEqual(len(self.prelim()), len(ds) - 5)
        self.assertEqual(self.calls[0], ds[-1], "最近的先補")


if __name__ == "__main__": unittest.main()
