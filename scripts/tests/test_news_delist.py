import sys, os, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__))))
import news

CODES = {"2314": "台揚", "6674": "鋐寶", "4930": "燦坤", "2890": "永豐金", "1538": "正峰", "3593": "力銘", "9958": "世紀鋼"}


def it(title, *cs):
    return {"title": title, "ai": [{"c": c} for c in cs]}


class DelistTitleTest(unittest.TestCase):
    def test_hits(self):
        r = news.delisted_from_titles([
            it("台揚獲利／即將終止上市 股價連續重挫", "2314"),
            it("鋐寶科技 公告臺灣證券交易所核准本公司股票終止上市", "6674"),
            it("「世紀鋼八永」116/1/22起終止櫃檯買賣", "9958"),
        ], CODES)
        self.assertEqual(r, {"2314", "6674", "9958"})

    def test_not_hits(self):
        r = news.delisted_from_titles([
            it("燦星網 代子公司廈門燦坤公告股票可能被終止上市風險提示", "4930"),
            it("永豐金現增股6.4億股將12/8起上市買賣，原股款繳納憑證同日終止上市", "2890"),
            it("證交所Q3財報審閱出爐：力銘、正峰11/19起列全額交割 台揚12/21下市", "1538", "3593", "2314"),
            it("這三家公司第3季財報出包 證交所祭出全額交割、加重處置到下市手段", "1538"),
        ], CODES)
        self.assertEqual(r, {"2314"})            # 只有台揚；力銘、正峰只是全額交割

    def test_resolve_skips_delisted(self):
        news.DELISTED.clear(); news.DELISTED.add("2314")
        a = {"title": "台揚第三季虧損", "text": "台揚 2314"}
        try:
            self.assertIsNone(news.resolve({"name": "台揚", "code": "2314"}, a, {"台揚": "2314"}, {"2314": "台揚"}))
            news.DELISTED.clear()
            self.assertEqual(news.resolve({"name": "台揚", "code": "2314"}, a, {"台揚": "2314"}, {"2314": "台揚"}), "2314")
        finally:
            news.DELISTED.clear()


if __name__ == "__main__":
    unittest.main()
