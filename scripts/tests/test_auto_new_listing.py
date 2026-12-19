import csv, os, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import auto_new_listing as A


def hist(dirp, name, rows):
    with open(os.path.join(dirp, name), "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f); w.writerow(["date", "code", "market", "open", "high", "low", "close", "volume"]); w.writerows(rows)


class T(unittest.TestCase):
    def test_flow(self):
        d = tempfile.mkdtemp()
        hist(d, "2026-12.csv", [["2026-12-01", c, "TWSE", 1, 1, 1, 1, 1] for c in ("1101", "0050", "9103", "2330")]
             + [["2026-12-02", c, "TWSE", 1, 1, 1, 1, 1] for c in ("1101", "0050", "9103", "2330", "8058")]
             + [["2026-12-03", c, "TPEX", 1, 1, 1, 1, 1] for c in ("1101", "0050", "9103", "2330", "8058", "7001", "6666")])
        g = os.path.join(tempfile.mkdtemp(), "g.csv")
        with open(g, "w", encoding="utf-8", newline="") as f:
            f.write("代號,名稱,官方產業別,主族群,把握度,市場,審核,備註,建議新增細族,副族群\r\n1101,台泥,水泥工業,營建/工程,U,TWSE,,,,\r\n2330,台積電,半導體業,晶圓代工,H,TWSE,,,,\r\n")
        ad = A.run({"8058": "新公司", "7001": "乙公司"}, d, g)      # 6666 查不到名稱先不加；0050 是 ETF、9103 是存託憑證不收
        self.assertEqual(ad, ["7001 乙公司", "8058 新公司"])
        self.assertEqual(A.LAST, [{"c": "7001", "n": "乙公司", "m": "TPEX"}, {"c": "8058", "n": "新公司", "m": "TPEX"}])   # 提醒檔用
        rows = list(csv.DictReader(open(g, encoding="utf-8")))
        r = [x for x in rows if x["代號"] == "8058"][0]
        self.assertEqual((r["主族群"], r["把握度"], r["市場"], r["名稱"]), ("新上市櫃（待分類）", "U", "TPEX", "新公司"))
        self.assertEqual(A.run({"8058": "新公司", "7001": "乙公司", "6666": "丙"}, d, g), ["6666 丙"])         # 已加的不重複
        self.assertIn(b"\r\n", open(g, "rb").read())                                                         # 保留原本換行格式


if __name__ == "__main__":
    unittest.main()
