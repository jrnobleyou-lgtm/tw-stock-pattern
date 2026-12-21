"""研究快照的族群規則必須和網站一致：同一份假資料丟進前端 swGroups、小助手 botGroups／botStrong5、Python 版，名單、順序、數字要完全相同。
前端規則一改，這個測試會先紅燈（要有人決定研究快照是否跟著改，不能悄悄不一致）。"""
import json, os, shutil, subprocess, sys, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(HERE))
import research_fixtures as F, research_groups as G

def run_js(data, market):
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False); p = f.name
    try:
        r = subprocess.run(["node", os.path.join(HERE, "research_parity.js"), p, market], capture_output=True, text=True)
        assert r.returncode == 0, r.stderr
        return json.loads(r.stdout)
    finally:
        os.unlink(p)

def norm(rows, mean=True):
    return [(x["name"], x["n"], round(x["med"], 9), round(x["mean"], 9) if mean else None, x["up"], x["dn"]) for x in rows]

@unittest.skipUnless(shutil.which("node"), "沒有 node")
class TestParity(unittest.TestCase):
    def check(self, market):
        d = F.edge_data(market)
        j = run_js(d, market)
        p = G.load_params(); mp, gp = p["markets"][market], p["groups"]
        sw, g5 = G.strong_weak(d, mp, gp), G.strong5(d, mp, gp)
        want_s, want_w = norm(sw["strong"]), norm(sw["weak"])
        self.assertTrue(want_s and want_w and g5, "假資料要同時有強勢、弱勢、5 日強勢，否則比對沒意義")
        for src in ("sw", "bot"):
            self.assertEqual(norm(j[src]["strong"]), want_s, src + " 強勢名單不一致")
            self.assertEqual(norm(j[src]["weak"]), want_w, src + " 弱勢名單不一致")
            self.assertEqual(j[src]["rows"], len(sw["rows"]), src + " 達門檻族群數不一致")
        self.assertEqual([(x["name"], x["n"], x["top"]) for x in j["g5"]], [(x["name"], x["n"], [s["code"] for s in x["top"]]) for x in g5], "5 日強勢名單（含排名、代表個股）不一致")
        return d, sw, g5

    def test_tw(self):
        d, sw, g5 = self.check("tw")
        self.assertTrue(any(x["top"] for x in g5), "台股假資料要有代表個股，否則沒測到")

    def test_us(self):
        d, sw, g5 = self.check("us")
        self.assertIn("小型成交值", [x["name"] for x in g5], "美股 5 日強勢門檻（500 萬美元）要比台股（1,000 萬）低")

    def test_us_and_tw_differ_where_expected(self):
        _, _, g5_tw = self.check("tw")
        self.assertNotIn("小型成交值", [x["name"] for x in g5_tw])

    def test_default_params_equal_site_constants(self):
        """參數檔預設值要等於網站現行常數（這些常數寫在網站程式裡，改了這裡也要改）。"""
        p = G.load_params(); gp = p["groups"]
        self.assertEqual((gp["min_n"], gp["overlap"], gp["strong"]["up_ratio"], gp["strong"]["mean_min"], gp["strong"]["limit"], gp["weak"]["dn_ratio"], gp["weak"]["limit"], gp["strong5"]["up_ratio"], gp["strong5"]["limit"]),
                         (5, 0.5, 0.6, 2.0, 8, 0.6, 8, 0.5, 5))
        self.assertEqual((p["markets"]["tw"]["min_turnover"], p["markets"]["us"]["min_turnover"], p["markets"]["tw"]["g5_min_turnover"], p["markets"]["us"]["g5_min_turnover"]), (1e7, 1e7, 1e7, 5e6))
        self.assertEqual((p["markets"]["tw"]["g5_rep_turnover"], p["markets"]["us"]["g5_rep_turnover"]), (5e7, 2.5e7))

if __name__ == "__main__":
    unittest.main()
