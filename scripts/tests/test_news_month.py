import sys, os, json, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__))))
import news_month


def day(a, up=1, down=0, **kw):
    return {"runs": 20, "articles": a, "withStock": a // 2, "up": up, "flat": a - up - down, "down": down, "pri": a // 2, "non": a - a // 2, "busy": 1, "quota": 0, "usd": 0.1, "shadow": {"n": 9}, **kw}


class MonthTest(unittest.TestCase):
    def test_archive_previous_months_only_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as out:
            daily = {"2026-10-30": day(100, up=10), "2026-10-31": day(300, up=30), "2026-11-01": day(200, up=20), "2026-11-02": day(250, up=50), "2026-12-01": day(50)}
            self.assertEqual(news_month.archive(out, daily, "2026-12-01"), ["2026-10", "2026-11"])
            m10 = json.load(open(os.path.join(out, "month", "2026-10.json"), encoding="utf-8"))
            m11 = json.load(open(os.path.join(out, "month", "2026-11.json"), encoding="utf-8"))
            self.assertEqual(set(m10["days"]), {"2026-10-30", "2026-10-31"}); self.assertNotIn("shadow", m10["days"]["2026-10-30"])
            self.assertEqual(m10["hi"]["articles"], 300); self.assertEqual(m11["hi"]["articles"], 300)      # 歷史最高跨月延續
            self.assertEqual(m11["hi"]["up"], 50)
            self.assertEqual(json.load(open(os.path.join(out, "month", "index.json"))), ["2026-10", "2026-11"])
            self.assertEqual(news_month.archive(out, daily, "2026-12-01"), [])                                # 已存在不覆寫
            self.assertEqual(news_month.archive(out, daily, "2026-11-15"), [])                                # 本月未結束不存

    def test_none_fields_become_zero(self):
        self.assertEqual(news_month.slim({"articles": 5, "pri": None})["pri"], 0)


if __name__ == "__main__":
    unittest.main()
