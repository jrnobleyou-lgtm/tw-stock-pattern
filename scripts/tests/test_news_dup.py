import sys, os, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__))))
import news

H = 3600


def row(t, title, d=1, **k):
    return {"t": t, "title": title, "d": d, **k}


class DupTest(unittest.TestCase):
    def test_same_event_second_becomes_flat(self):
        a = row(0, "威剛300億元永續聯貸簽約 9家金融機構超額認購")
        b = row(5 * H, "《半導體》威剛300億元永續聯貸案簽約 9家金融機構超額認購")
        c = row(9 * H, "威剛300億元永續聯貸案簽約 9家金融機構超額認購")
        news.mark_dup([b, a, c])
        self.assertEqual((a["d"], a.get("dup")), (1, None))
        self.assertEqual((b["d"], b["dup"], b["d0"]), (0, 1, 1))
        self.assertEqual(c["d"], 0)

    def test_after_72h_counts_again(self):
        a = row(0, "威剛300億元永續聯貸簽約 9家金融機構超額認購")
        b = row(80 * H, "威剛300億元永續聯貸簽約 9家金融機構超額認購")
        news.mark_dup([a, b])
        self.assertEqual((a["d"], b["d"]), (1, 1))

    def test_different_month_revenue_not_dup(self):
        a = row(0, "汎銓營收／10月2.5億元創高、年增30%")
        b = row(24 * H, "汎銓營收／11月2.76億元創新高 年增33%")
        news.mark_dup([a, b])
        self.assertEqual((a["d"], b["d"]), (1, 1))

    def test_only_up_and_not_mops(self):
        a = row(0, "某公司接獲大單 營收看增", d=-1)
        b = row(H, "某公司接獲大單 營收看增", d=-1)
        m = row(2 * H, "某公司接獲大單 營收看增", d=1, mo=1)
        news.mark_dup([a, b, m])
        self.assertEqual((a["d"], b["d"], m["d"]), (-1, -1, 1))
        self.assertNotIn("dup", b)


if __name__ == "__main__":
    unittest.main()
