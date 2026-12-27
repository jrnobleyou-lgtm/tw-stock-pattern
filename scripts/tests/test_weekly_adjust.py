"""週日除權息核對：已有的事件不可被刪掉或改掉，另一個來源只能補我們缺的（12/27：現金增資除權那個來源不收，每週都被整批刪掉）。"""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from adjmerge import merge


class T(unittest.TestCase):
    def test_keep_missing(self):
        """來源沒有的（例：4562 12/22 現金增資除權）要留著，並列出來"""
        m, notes = merge({"4562": [("2026-12-22", "0.953571")]}, {"4562": []}, {"4562": "2024-12-27"})
        self.assertEqual(m["4562"], [("2026-12-22", "0.953571")]); self.assertEqual(len(notes), 1)

    def test_keep_ours_when_different(self):
        """來源只算到現金股利（例：3260 9/21）時，用我們的"""
        m, notes = merge({"3260": [("2026-09-21", "0.941614")]}, {"3260": [("2026-09-21", "0.954583")]}, {"3260": "2024-12-27"})
        self.assertEqual(m["3260"], [("2026-09-21", "0.941614")]); self.assertEqual(len(notes), 1)

    def test_fill_missing(self):
        m, notes = merge({}, {"1101": [("2026-07-01", "0.950000")]}, {"1101": "2024-12-27"})
        self.assertEqual(m["1101"], [("2026-07-01", "0.950000")]); self.assertEqual(notes, [])

    def test_shifted_date_not_doubled(self):
        """休市順延、日期差幾天＝同一件事，不可以還原兩次"""
        m, _ = merge({"2610": [("2026-07-13", "0.961682")]}, {"2610": [("2026-07-10", "0.961700")]}, {"2610": "2024-12-27"})
        self.assertEqual(m["2610"], [("2026-07-13", "0.961682")])

    def test_old_and_unchecked_kept(self):
        """來源看不到的更早區間、這次沒核對到的股票都原樣保留；兩邊相同不列差異"""
        old = {"1101": [("2023-07-01", "0.95"), ("2026-07-01", "0.950000")], "9999": [("2026-01-05", "0.98")]}
        m, notes = merge(old, {"1101": [("2026-07-01", "0.950100")]}, {"1101": "2024-12-27"})
        self.assertEqual(m, old); self.assertEqual(notes, [])


if __name__ == "__main__":
    unittest.main()
