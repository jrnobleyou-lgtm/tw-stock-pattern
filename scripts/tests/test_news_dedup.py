import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import news


class Dedup1211(unittest.TestCase):
    """12/11 使用者：同一篇新聞被存很多份（連結的 utm_ 追蹤參數每次不同）。假資料。"""
    def test_tracking_params_ignored(self):
        a = "https://x.test/n?a=1-2&utm_source=AAA&utm_medium="
        b = "https://x.test/n?a=1-2&utm_source=BBB&utm_medium="
        self.assertEqual(news.link_key(a), news.link_key(b))
        self.assertNotEqual(news.link_key(a), news.link_key("https://x.test/n?a=9-2&utm_source=AAA"))

    def test_dedupe_items_keeps_first_and_order(self):
        mk = lambda k, l: {"k": k, "link": l, "t": 1}
        out = news.dedupe_items([mk("1", "https://x.test/n?a=1&utm_source=A"), mk("2", "https://x.test/n?a=2"), mk("3", "https://x.test/n?a=1&utm_source=B")])
        self.assertEqual([x["k"] for x in out], ["1", "2"])

    def test_no_param_link_unchanged(self):
        self.assertEqual(news.canon("https://x.test/a/b.html"), "https://x.test/a/b.html")


if __name__ == "__main__":
    unittest.main()
