import sys, os, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__))))
import us_news


class DailyTest(unittest.TestCase):
    def test_merge(self):
        run = {"articles": 5, "withStock": 4, "up": 1, "flat": 2, "down": 1, "busy": 1, "quota": 0,
               "api": {"m": {"calls": 2, "ok": 2, "busy": 0, "quota": 0, "bad": 0, "gone": 0, "secs": 3.0}}, "dirby": {"Gemini m": {"up": 1, "flat": 2, "down": 1}}}
        d = us_news.merge_daily(None, "2026-12-05", run)
        d = us_news.merge_daily(d, "2026-12-05", run)
        x = d["2026-12-05"]
        self.assertEqual((x["runs"], x["articles"], x["up"], x["api"]["m"]["calls"], x["dirby"]["Gemini m"]["flat"]), (2, 10, 2, 4, 4))

    def test_trim_old(self):
        d = us_news.merge_daily({"2026-11-01": {"runs": 1}}, "2026-12-05", {})
        self.assertNotIn("2026-11-01", d)

    def test_only_numbers(self):
        d = us_news.merge_daily(None, "2026-12-05", {"articles": 1})
        self.assertEqual(set(d["2026-12-05"]), {"runs", "articles", "withStock", "up", "flat", "down", "busy", "quota", "api", "dirby"})


if __name__ == "__main__":
    unittest.main()
