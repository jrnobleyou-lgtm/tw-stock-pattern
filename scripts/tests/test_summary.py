import sys, os, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__))))
import summary


class SummaryTest(unittest.TestCase):
    def test_parse_ok(self):
        r = summary.parse('前言 {"b":"偏空","r":"營收年增 -5%","n":"無","j":"營收下滑"} 後語')
        self.assertEqual(r["b"], "偏空"); self.assertEqual(r["n"], "無")

    def test_parse_keeps_only_phrases_found_in_text(self):
        r = summary.parse('{"b":"偏多","r":"營收年增 30%","n":"利多：擴廠","j":"整體偏多","pu":["年增 30%","編造的詞","擴廠"],"pd":"不是陣列"}')
        self.assertEqual(r["pu"], ["年增 30%", "擴廠"]); self.assertEqual(r["pd"], [])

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

    def test_rev_facts(self):
        rv = {f"2025-{m:02d}": {"A": 100 + m} for m in range(1, 13)}
        rv.update({"2026-01": {"A": 130}, "2026-02": {"A": 90}})
        f = summary.rev_facts("A", rv)
        self.assertEqual(f["m"], "2026-02"); self.assertEqual(f["mom"], -30.8); self.assertEqual(f["yoy"], -11.8); self.assertFalse(f["hi"])   # 2026-02 低於 2026-01
        rv["2026-03"] = {"A": 200}
        f = summary.rev_facts("A", rv); self.assertTrue(f["hi"]); self.assertEqual(f["since"], "2025-01"); self.assertEqual(f["mom"], 122.2)
        rv2 = {"2026-01": {"A": 5}, "2026-02": {"A": 9}}; self.assertFalse(summary.rev_facts("A", rv2)["hi"])      # 不到 13 個月不標新高
        self.assertIsNone(summary.rev_facts("Z", rv))
        self.assertEqual(summary.rev_facts("A", {"2026-01": {"A": 3e5}, "2025-12": {"A": 1e5}})["mom"], 200.0)      # 跨年的上個月

    def test_no_news_gives_zero(self):
        self.assertEqual(summary.build_ctx("2303", "聯電", [], {}, {}, [], 0)[1], 0)


if __name__ == "__main__":
    unittest.main()
