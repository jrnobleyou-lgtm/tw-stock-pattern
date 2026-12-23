"""12/23 趨勢通道多核心計算：結果必須和一檔一檔算完全相同；檔數少或失敗時要退回單核。"""
import glob, json, os, sys, unittest
from unittest import mock
HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, ".."))
import analyze as A
import patterns as PT


def load_all():
    by = {}
    for f in glob.glob(os.path.join(HERE, "fixtures", "*.json")):
        rows = json.load(open(f))
        if isinstance(rows, list) and rows and isinstance(rows[0], list) and len(rows[0]) == 7 and len(rows) >= 40:
            by[os.path.basename(f)[:-5]] = {r[0]: dict(d=r[0], o=r[1], h=r[2], l=r[3], c=r[4], v=r[5], f=r[6]) for r in rows}
    return by


class ChannelParallel(unittest.TestCase):
    def setUp(self):
        by = load_all()
        self.assertTrue(by)
        self.by = {"%s_%d" % (c, i): s for i in range(50 // len(by) + 1) for c, s in by.items()}      # 複製到 50 檔以上才會走平行

    def test_same_as_serial(self):
        got = A.channels_parallel(self.by, sorted(self.by), workers=2)
        self.assertEqual(set(got), set(self.by))
        want = {}
        for c, s in self.by.items():
            k = c.rsplit("_", 1)[0]
            if k not in want:
                b = A.adj_bars([s[d] for d in sorted(s)]); want[k] = PT.detect_channels(b, len(b) - 1)
            self.assertEqual(got[c], want[k], c)
        self.assertTrue(any(want.values()))

    def test_fallback(self):
        self.assertEqual(A.channels_parallel(self.by, sorted(self.by)[:3], workers=2), {})
        self.assertEqual(A.channels_parallel(self.by, sorted(self.by), workers=1), {})
        with mock.patch("concurrent.futures.ProcessPoolExecutor", side_effect=OSError("x")):
            self.assertEqual(A.channels_parallel(self.by, sorted(self.by), workers=2), {})


if __name__ == "__main__":
    unittest.main()
