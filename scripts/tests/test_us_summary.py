"""美股 AI 摘要：組給 AI 的文字（假資料，不連網）。"""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import us_summary as U


class BuildCtxTest(unittest.TestCase):
    def test_only_judged_items_for_this_ticker(self):
        now = 1_000_000
        items = [
            {"t": now - 100, "title": "甲", "judge": [{"code": "AAA", "dir": 1, "why": "訂單大增"}]},
            {"t": now - 200, "title": "乙", "judge": [{"code": "BBB", "dir": -1, "why": "別家"}]},
            {"t": now - 300, "title": "丙", "judge": []},
        ]
        ctx, n = U.build_ctx("AAA", "公司A", items, None, now)
        self.assertEqual(n, 1)
        self.assertIn("利多", ctx)
        self.assertNotIn("別家", ctx)

    def test_no_news_gives_zero(self):
        self.assertEqual(U.build_ctx("AAA", "公司A", [], None, 1)[1], 0)


if __name__ == "__main__":
    unittest.main()
