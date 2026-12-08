import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import news

NAMES = {"聯發科": "2454", "台積電": "2330", "宏捷科": "8086", "台達電": "2308"}
CODES = {v: k for k, v in NAMES.items()}


def flag(c, title, n=1, idx=0, text=None, k="事件", w=""):
    return news.main_flag({"c": c, "k": k, "w": w}, idx, n, title, text, NAMES, CODES)


class MainFlag(unittest.TestCase):
    def test_title_mentions_company(self):
        self.assertEqual(flag("2454", "Q3 全球手機晶片市占 研調：聯發科以 28% 居首"), 1)

    def test_short_name_in_title(self):
        self.assertEqual(flag("2330", "台積罕見信心喊話：先進製程仍供不應求", n=3), 1)

    def test_market_wide_article_is_not_main(self):
        self.assertEqual(flag("2454", "傳產股強勢 台股收漲90.53點量縮至6000億元", n=14), 0)

    def test_list_article_with_many_companies(self):
        self.assertEqual(flag("2454", "台股震盪爆台積電收黑！「這砷化鎵廠」跳空漲停鎖死 10月EPS年增316.67%", n=7, idx=5), 0)

    def test_target_price_table_kept(self):
        self.assertEqual(flag("2308", "目標價1表看》外資下一波布局ASIC", n=6, k="法人", w="投顧預估2027年EPS達169.9元"), 1)

    def test_body_count_rules(self):
        self.assertEqual(flag("2454", "半導體大廠動態", n=1, text="聯發科" * 2 + "其他"), 1)
        self.assertEqual(flag("2454", "半導體大廠動態", n=4, idx=3, text="聯發科" * 5), 0)
        self.assertEqual(flag("2454", "半導體大廠動態", n=4, idx=1, text="聯發科" * 3), 1)


if __name__ == "__main__":
    unittest.main()
