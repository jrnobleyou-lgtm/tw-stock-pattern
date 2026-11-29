import sys, os, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__))))
import summary


class SummaryTest(unittest.TestCase):
    def test_parse_ok(self):
        r = summary.parse('前言 {"b":"偏空","r":"營收年增 -5%","n":"無","j":"營收下滑"} 後語')
        self.assertEqual(r["b"], "偏空"); self.assertEqual(r["n"], "無")

    def test_parse_bad(self):
        self.assertIsNone(summary.parse("不是 JSON"))
        self.assertIsNone(summary.parse('{"b":"看漲","r":"x","n":"y","j":"z"}'))     # 偏向用詞不在白名單
        self.assertIsNone(summary.parse('{"b":"偏多","r":"","n":"y","j":"z"}'))

    def test_ctx_counts_only_recent_ai_news(self):
        now = 1_000_000_000
        items = [{"t": now - 86400, "title": "A", "ai": [{"c": "2303", "d": 1, "w": "擴廠"}]},
                 {"t": now - 40 * 86400, "title": "舊", "ai": [{"c": "2303", "d": -1, "w": "x"}]},
                 {"t": now - 86400, "title": "別檔", "ai": [{"c": "2330", "d": 1, "w": "y"}]}]
        ctx, n = summary.build_ctx("2303", "聯電", items, {"2303": {"2026Q3": 6.0}}, {"2026-10": {"2303": 2520000}, "2025-10": {"2303": 2130000}}, ["2026-10"], now)
        self.assertEqual(n, 1); self.assertIn("年增 +18.3%", ctx); self.assertIn("利多", ctx); self.assertNotIn("舊", ctx)

    def test_no_news_gives_zero(self):
        self.assertEqual(summary.build_ctx("2303", "聯電", [], {}, {}, [], 0)[1], 0)


if __name__ == "__main__":
    unittest.main()
