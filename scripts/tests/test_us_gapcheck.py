import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from us_gapcheck import find_gaps

class T(unittest.TestCase):
    def test_gap_and_stale(self):
        days = ["2026-11-02", "2026-11-03", "2026-11-04", "2026-11-05"]
        rows = [(d, c) for c in "ABC" for d in days]
        rows = [r for r in rows if r != ("2026-11-03", "A")]       # A 缺中間一天
        rows = [r for r in rows if not (r[1] == "B" and r[0] == "2026-11-05")]   # B 最後一天落後
        cal, gaps, last = find_gaps(rows)
        self.assertEqual(gaps, {"A": ["2026-11-03"]})
        self.assertEqual(last["B"], "2026-11-04")
    def test_new_ipo_not_gap(self):
        days = ["2026-11-02", "2026-11-03", "2026-11-04"]
        rows = [(d, c) for c in "ABC" for d in days] + [("2026-11-04", "N")]
        self.assertEqual(find_gaps(rows)[1], {})
if __name__ == "__main__":
    unittest.main()
