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

    def test_group_numbers_and_reference(self):
        a1 = row(0, "威剛300億元永續聯貸簽約 9家金融機構超額認購", src="MoneyDJ")
        b1 = row(2 * H, "威剛300億元永續聯貸案簽約 9家金融機構超額認購", src="經濟")
        a2 = row(3 * H, "鴻海取得輝達AI工廠首家製造夥伴資格 法人上調獲利", src="工商")
        b2 = row(4 * H, "鴻海取得輝達AI工廠首家製造夥伴資格 法人看好獲利", src="鉅亨")
        c = row(5 * H, "某完全不同的新聞標題講別的事情")
        news.mark_dup([c, b2, a2, b1, a1])
        self.assertEqual((a1["g"], b1["g"], a2["g"], b2["g"]), (1, 1, 2, 2))
        self.assertEqual(b1["dr"][1], "MoneyDJ")
        self.assertNotIn("g", c)


if __name__ == "__main__":
    unittest.main()
