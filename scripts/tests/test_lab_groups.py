"""研究室分類核對（scripts/lab_groups.py）固定檢查，全部用假資料。"""
import json, os, sys, tempfile, unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import lab_groups as L

HEAD = ["代號", "名稱", "產業別", "主族群"]
TW = [HEAD] + [[str(1000 + i), f"台{i}", "甲", "A"] for i in range(320)]
US = [HEAD] + [[f"X{i}", f"美{i}", "乙", "B"] for i in range(600)]
co = lambda m, t, s, i: {"market": m, "ticker": t, "name": "測試" + t, "sector": s, "industry": i}


class LabGroups(unittest.TestCase):
    def test_same_and_diff(self):
        r = L.compare([co("TW", "1000", " A ", "甲"), co("US", "X1", "舊", "乙"), co("US", "ZZZ", "自訂", ""), co("掛牌待核", "—", "A", "甲")], {"TW": TW, "US": US})
        self.assertEqual((r["ok"], len(r["diff"]), len(r["custom"]), len(r["nocode"])), (2, 1, 1, 1))
        self.assertIn("主族群：舊 → B", r["diff"][0])

    def test_incomplete_or_bad_header_stops(self):
        for bad in (TW[:50], [["代號", "名稱"]] + TW[1:]):
            with self.assertRaises(ValueError):
                L.compare([], {"TW": bad, "US": US})

    def test_duplicates_listed(self):
        r = L.compare([co("TW", "1000", "A", "甲")] * 2, {"TW": TW + [TW[1]], "US": US})
        self.assertEqual(len(r["dup"]), 2)

    def test_from_session(self):
        with tempfile.TemporaryDirectory() as d:
            os.mkdir(os.path.join(d, "p"))
            res = lambda rng, v: json.dumps({"content": [{"text": json.dumps({"range": rng, "values": v}, ensure_ascii=False, separators=(",", ":"))}]}, ensure_ascii=False)
            with open(os.path.join(d, "p", "a.jsonl"), "w", encoding="utf-8") as f:
                f.write("\n".join([res("'族群分類'!A1:D900", TW), res("'族群分類'!A355:D900", TW[:3]), res("'工作表1'!A1:D900", US)]))
            got = L.from_session(d)
        self.assertEqual((len(got["TW"]), len(got["US"])), (len(TW), len(US)))


if __name__ == "__main__":
    unittest.main()
