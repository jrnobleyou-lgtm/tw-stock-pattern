"""研究快照的族群運算：邊界條件、缺值、分類版本（規則與網站的一致性在 test_research_parity.py）。"""
import copy, os, sys, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(HERE))
import research_fixtures as F, research_groups as G

P = G.load_params()
TW, GP = P["markets"]["tw"], P["groups"]

def names(rows): return [r["name"] for r in rows]

class TestGroups(unittest.TestCase):
    def setUp(self):
        self.d = F.edge_data("tw")
        self.sw = G.strong_weak(self.d, TW, GP)

    def test_boundaries(self):
        s = names(self.sw["strong"])
        self.assertIn("邊界強勢", s)                                  # 剛好 5 檔、剛好 1,000 萬、剛好 60% 上漲、剛好平均 +2%
        self.assertNotIn("四檔不足", names(self.sw["rows"]))          # 第 5 檔成交值差一點 → 只剩 4 檔
        self.assertIn("重疊未過半", s); self.assertNotIn("重疊過半", s)  # 重疊 2/5 保留、3/5 去除
        self.assertLess(s.index("同分甲"), s.index("同分乙"))          # 同分依定義順序

    def test_missing_values_not_counted(self):
        r = next(x for x in self.sw["rows"] if x["name"] == "缺值族群")
        self.assertEqual(r["n"], 6)                                   # 7 檔裡 1 檔沒有漲跌幅 → 6 檔
        gp2 = copy.deepcopy(GP); gp2["strong5"]["limit"] = 100                 # 放寬名單上限，只為了看這個族群的檔數
        g5 = next(x for x in G.strong5(self.d, TW, gp2) if x["name"] == "缺值族群")
        self.assertEqual(g5["n"], 5)                                  # 5 日強勢另外要求 w5：2 檔沒有 w5 → 5 檔

    def test_empty_inputs(self):
        for d in ({"groups": [], "stocks": {}}, {"groups": None, "stocks": {}}, {}):
            r = G.strong_weak(d, TW, GP); self.assertEqual((r["rows"], r["strong"], r["weak"]), ([], [], []))
            self.assertEqual(G.strong5(d, TW, GP), [])
        self.assertEqual(G.bval(None), 0); self.assertEqual(G.bval({"close": 1}), 0)

    def test_group_entries_no_fake_zero(self):
        g5 = G.strong5(self.d, TW, GP)
        groups, total = G.group_entries(self.d, TW, GP, self.sw, g5)
        by = {g["name"]: g for g in groups}
        small = by["四檔不足"]
        self.assertIsNone(small["chg_med_pct"]); self.assertIsNone(small["up"]); self.assertIsNone(small["list"])     # 資料不足＝None，不是 none／0／weak
        self.assertEqual(small["rank_weak"], None)
        self.assertEqual(by["邊界強勢"]["list"], "strong"); self.assertEqual(by["弱勢甲"]["list"], "weak")
        self.assertTrue(by["邊界強勢"]["top"] and by["弱勢甲"]["bottom"])
        self.assertEqual(len(by["邊界強勢"]["top"]), GP["top_n"])
        self.assertTrue(total > 0 and all(0 <= (g["turnover_share_ratio"] or 0) <= 1 for g in groups))       # 占比是 0～1 的比例

    def test_partial_coverage_group_not_listed(self):
        d = copy.deepcopy(self.d)
        g = next(x for x in d["groups"] if x["name"] == "邊界強勢")
        for c in g["stocks"][:3]:
            d["stocks"][c]["chg"] = None                               # 5 檔裡 3 檔沒資料
        sw = G.strong_weak(d, TW, GP)
        groups, _ = G.group_entries(d, TW, GP, sw, G.strong5(d, TW, GP))
        e = next(x for x in groups if x["name"] == "邊界強勢")
        self.assertEqual(e["data_status"], "partial"); self.assertIsNone(e["list"])        # 缺資料不算轉弱、也不算 none

    def test_suspended_excluded_from_valid(self):
        groups, _ = G.group_entries(self.d, TW, GP, self.sw, G.strong5(self.d, TW, GP))
        e = next(x for x in groups if x["name"] == "含停牌")
        self.assertEqual(e["members_valid"], 0); self.assertEqual(e["data_status"], "partial")

    def test_deterministic_representatives(self):
        a = G.group_entries(self.d, TW, GP, self.sw, G.strong5(self.d, TW, GP))[0]
        b = G.group_entries(copy.deepcopy(self.d), TW, GP, G.strong_weak(copy.deepcopy(self.d), TW, GP), G.strong5(self.d, TW, GP))[0]
        self.assertEqual(a, b)

    def test_class_version_and_hash(self):
        v = G.class_version(self.d["groups"])
        d2 = copy.deepcopy(self.d); d2["groups"][0]["stocks"] = d2["groups"][0]["stocks"][:-1]
        self.assertNotEqual(v, G.class_version(d2["groups"]))
        d3 = copy.deepcopy(self.d); d3["groups"].reverse(); [g["stocks"].reverse() for g in d3["groups"]]
        self.assertEqual(v, G.class_version(d3["groups"]))              # 順序不影響
        self.assertEqual(G.members_hash(["b", "a"]), G.members_hash(["a", "b"]))

    def test_does_not_mutate_input(self):
        d = copy.deepcopy(self.d); G.strong_weak(d, TW, GP); G.strong5(d, TW, GP); self.assertEqual(d, self.d)

if __name__ == "__main__":
    unittest.main()
