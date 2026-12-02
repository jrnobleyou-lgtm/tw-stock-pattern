"""大盤融資餘額／維持率資料檔的單元測試（不連網）。"""
import json, os, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import mgn_mkt as M


class MgnTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        M.DATA, M.SITE = os.path.join(self.tmp, "d.json"), os.path.join(self.tmp, "s.json")

    def test_num(self):
        self.assertEqual(M.num("434,052,438"), 434052438.0)
        self.assertIsNone(M.num(""))

    def test_put_dedupe_and_keep_merge(self):
        db = {"TWII": {}, "OTC": {}}
        M.put(db, "TWII", "2026-12-01", bal=4340.5)
        M.put(db, "TWII", "2026-12-01", keep=184.81)           # 同一天、同一天資料不重複，只補欄位
        M.put(db, "TWII", "2026-12-01", bal=4340.5)
        self.assertEqual(db["TWII"]["2026-12-01"], [4340.5, 184.81])
        M.put(db, "OTC", "2026-12-01")                          # 沒有任何值不寫（不補零）
        self.assertEqual(db["OTC"], {})

    def test_save_sorted_and_site_arrays(self):
        db = {"TWII": {"2026-12-02": [4341.8, 180.56], "2026-12-01": [4340.5, None]}, "OTC": {"2026-12-01": [1310.1, None]}}
        M.save(db)
        j = json.load(open(M.SITE))
        self.assertEqual(j["t"]["TWII"]["d"], ["2026-12-01", "2026-12-02"])
        self.assertEqual(j["t"]["TWII"]["k"], [None, 180.56])
        self.assertEqual(M.load()["TWII"]["2026-12-02"][0], 4341.8)


if __name__ == "__main__":
    unittest.main()
