"""盤中程式（12/25 起只用約晚 20 分的報價）：抓價、沿用上一輪、除權息、ETF、時間標示。全部假資料，不連網。"""
import csv, io, json, os, sys, tempfile, unittest
from contextlib import redirect_stdout
from unittest import mock
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import etf, exref, intraday, live_quotes
from intraday_carry import load_prev, save_prev, order_codes, merge_carry

R = lambda d, c: [d, c, "TWSE", 10, 11, 9, 10.5, 1000]
Q = lambda c, z, o=None, d="20261228", t="10:01:30", ex="tse": {"c": c, "ex": ex, "d": d, "t": t, "o": str(o or z), "h": str(z), "l": str(z), "z": str(z), "v": "12", "y": "1"}

def quiet(f, *a, **k):
    with redirect_stdout(io.StringIO()) as o:
        return f(*a, **k), o.getvalue()

class Carry(unittest.TestCase):
    def test_merge_carries_missing_only(self):
        out, n = merge_carry([R("2026-12-17", "2330")], {"2330": R("2026-12-17", "2330"), "2317": R("2026-12-17", "2317")})
        self.assertEqual(n, 1); self.assertEqual(sorted(r[1] for r in out), ["2317", "2330"])
    def test_prev_only_today(self):
        p = os.path.join(tempfile.mkdtemp(), "p.json")
        save_prev([R("2026-12-16", "1101"), R("2026-12-17", "2330")], "2026-12-17", "10:01", p)
        self.assertEqual(list(load_prev("2026-12-17", p)[0]), ["2330"]); self.assertEqual(load_prev("2026-12-17", p)[1], "10:01")
        self.assertEqual(load_prev("2026-12-18", p), ({}, "")); self.assertEqual(load_prev("2026-12-17", "/nonexistent/x.json"), ({}, ""))
    def test_missing_first(self):
        self.assertEqual(order_codes(["tse_2330.tw", "otc_6488.tw", "tse_2317.tw"], {"2330": 1})[0:2], ["otc_6488.tw", "tse_2317.tw"])

class Fetch(unittest.TestCase):
    chs = [f"tse_{1000 + i}.tw" for i in range(100)]
    def test_batches_and_second_pass(self):
        calls = []
        def get(site, xs):                                # 第一遍每批漏掉最後 5 檔（例如個別逾時），第二遍補得到
            calls.append(len(xs)); return [{"c": x[4:8]} for x in (xs[:-5] if len(calls) <= 3 else xs)]
        out, _ = quiet(live_quotes.fetch_all, "s", self.chs, get=get)
        self.assertEqual(calls, [45, 45, 10, 15]); self.assertEqual(len({m["c"] for m in out}), 100); self.assertEqual(len(out), 100)
    def test_old_server_limit(self):                      # 伺服器還是舊版、一次只回前 20 檔：也補得齊
        out, _ = quiet(live_quotes.fetch_all, "s", self.chs, get=lambda s, xs: [{"c": x[4:8]} for x in xs[:20]]); self.assertEqual(len(out), 100)
    def test_stop_after_failures(self):
        n = []
        def bad(s, xs): n.append(1); raise OSError("x")
        out, log = quiet(live_quotes.fetch_all, "s", self.chs * 5, get=bad); self.assertEqual((out, len(n)), ([], 5)); self.assertIn("來源連續失敗", log)
    def test_budget(self):
        t = [0]
        def slow(s, xs): t[0] += 100; return []
        _, log = quiet(live_quotes.fetch_all, "s", self.chs * 5, get=slow, clock=lambda: t[0]); self.assertIn("時間用完", log); self.assertLessEqual(t[0], 400)
    def test_etf_code_case(self):
        out, _ = quiet(live_quotes.fetch_all, "s", ["tse_00981A.tw"], get=lambda s, xs: [{"c": "00981a"}]); self.assertEqual(len(out), 1)
    def test_bar(self):
        self.assertEqual(live_quotes.bar(Q("2330", 100, 99)), ("2026-12-28", "10:01:30", 99.0, 100.0, 99.0, 100.0, 12000)); self.assertIsNone(live_quotes.bar({**Q("2330", 100), "o": "-"})); self.assertIsNone(live_quotes.bar({}))
    def test_close_label(self):                           # 13:55 前開始抓的那一輪不可以標成收盤價
        f = live_quotes.cap_hms; self.assertEqual(f("13:30", "13:51"), "13:29"); self.assertEqual(f("13:30", "13:55"), "13:30"); self.assertEqual(f("10:01", "10:21"), "10:01"); self.assertEqual(f("13:30", "15:12"), "13:30"); self.assertEqual(f("13:30", "01:10"), "13:30")

class ExRef(unittest.TestCase):
    """數字取自官方「除權除息計算結果表」2026-12-21～12-23"""
    def ref(self, prev, **k): return exref.ref_price(prev, [k])
    def test_official(self):
        for prev, want, row in [(40.8, 39.0, {"CashDividend": "1.800000"}), (193.5, 190.17, {"CashDividend": "3.321435"}), (62.4, 60.99, {"CashDividend": "0", "SubscriptionRatio": "0.10779602", "SubscriptionPricePerShare": "48.0000"}),
                                (28.0, 26.70, {"SubscriptionRatio": "0.14906449", "SubscriptionPricePerShare": "18.0000"}), (119.5, 117.33, {"SubscriptionRatio": "0.07903413", "SubscriptionPricePerShare": "90.0000"}), (418.0, 416.75, {"SubscriptionRatio": "0.01288606", "SubscriptionPricePerShare": "320.0000"})]:
            self.assertAlmostEqual(self.ref(prev, **row), want, delta=0.0101)
        self.assertAlmostEqual(self.ref(110, CashDividend="2", StockDividendRatio="0.08"), 100)
    def test_unknown(self):
        self.assertIsNone(self.ref(50, SubscriptionRatio="0.2", SubscriptionPricePerShare="尚未公告")); self.assertIsNone(self.ref(50, CashDividend=""))
        self.assertIsNone(self.ref(50, SubscriptionRatio="0.2", SubscriptionPricePerShare="60"))                        # 認購價高於市價：不影響
    def mk(self):
        t = quiet(exref.twse_table, lambda: [{"Date": "1151228", "Code": "2474", "CashDividend": "3.5"}, {"Date": "1151230", "Code": "1707", "CashDividend": "1.9"}, {"Date": "1151228", "Code": "2025", "SubscriptionRatio": "0.2", "SubscriptionPricePerShare": "尚未公告"}], os.path.join(tempfile.mkdtemp(), "x.json"))[0]
        return exref.Ref(t, {"6629": ("2026-12-24", 0.952941), "8888": ("2026-12-21", 0.9)}, {"TWSE": "2026-12-24", "TPEX": "2026-12-24"})
    def test_k(self):
        k = lambda *a: quiet(self.mk().k, *a)[0]
        self.assertEqual(k("2474", "TWSE", "2026-12-28", "2026-12-24", 100), 0.965); self.assertEqual(k("1707", "TWSE", "2026-12-28", "2026-12-24", 100), 1.0); self.assertEqual(k("2025", "TWSE", "2026-12-28", "2026-12-24", 100), 1.0)
        self.assertEqual(k("6629", "TPEX", "2026-12-28", "2026-12-24", 85), 0.952941); self.assertEqual(k("6629", "TPEX", "2026-12-24", "2026-12-23", 85), 1.0); self.assertEqual(k("8888", "TPEX", "2026-12-28", "2026-12-24", 85), 1.0)
        self.assertEqual(k("3333", "TWSE", "2026-12-28", "2026-12-10", 20, 30), 1.5)                                 # 停牌多日後恢復：用開盤價
        self.assertEqual(k("3333", "TWSE", "2026-12-28", "2026-12-10", 20, 21.5), 1.0); self.assertEqual(k("3333", "TWSE", "2026-12-28", "2026-12-24", 20, 30), 1.0)
    def test_table_falls_back_to_cache(self):
        p = os.path.join(tempfile.mkdtemp(), "x.json"); quiet(exref.twse_table, lambda: [{"Date": "1151228", "Code": "2474", "CashDividend": "3.5"}], p)
        def bad(): raise OSError("x")
        self.assertIn(("2474", "2026-12-28"), quiet(exref.twse_table, bad, p)[0]); self.assertEqual(quiet(exref.twse_table, bad, p + "no")[0], {})

class Whole(unittest.TestCase):
    """整支 intraday.py、etf.py live 跑一遍（假專案資料夾）"""
    def setUp(self):
        self.td = tempfile.mkdtemp(); D = os.path.join(self.td, "data"); os.makedirs(os.path.join(D, "hist")); os.makedirs(os.path.join(D, "hist_etf")); self.D = D
        codes = [str(1101 + i) for i in range(150)]; self.codes = codes
        w = lambda p, head, rows: csv.writer(open(os.path.join(D, p), "w", newline="", encoding="utf-8")).writerows([head] + rows)
        w("groups_tw_all.csv", ["代號", "名稱", "市場"], [[c, c, "TWSE" if i % 2 else "TPEX"] for i, c in enumerate(codes)])
        w("hist/2026-12.csv", ["date", "code", "market", "open", "high", "low", "close", "volume"], [["2026-12-24", c, "TWSE" if i % 2 else "TPEX", 100, 100, 100, 100, 1] for i, c in enumerate(codes)])
        w("adjust.csv", ["code", "exdate", "k"], []); w("etf_class.csv", ["代號", "名稱", "市場", "主被動", "分類"], [[f"00{700 + i}", "x", "TWSE", "被動", "主題"] for i in range(30)])
        w("hist_etf/2026-12.csv", ["date", "code", "name", "market", "open", "high", "low", "close", "volume"], [["2026-12-24", f"00{700 + i}", "x", "TWSE", 50, 50, 50, 50, 1] for i in range(30)])
        self.ref = exref.Ref({("1102", "2026-12-28"): [{"CashDividend": "5"}], ("00701", "2026-12-28"): [{"CashDividend": "1"}]}, {"1101": ("2026-12-24", 0.9)}, {"TWSE": "2026-12-24", "TPEX": "2026-12-24"}); self.prev = os.path.join(self.td, "prev.json")
    def go(self, quotes, today="2026-12-28"):
        lp, sp = intraday.load_prev, intraday.save_prev
        with mock.patch.object(intraday, "ROOT", self.td), mock.patch.dict(os.environ, {"SITE_URL": "https://x.test"}), mock.patch.object(intraday, "tw_today", lambda: today), mock.patch.object(intraday.live_quotes, "fetch_all", lambda *a, **k: quotes), \
             mock.patch.object(intraday.exref, "load", lambda m: self.ref), mock.patch.object(intraday, "load_prev", lambda t: lp(t, self.prev)), mock.patch.object(intraday, "save_prev", lambda r, d, h: sp(r, d, h, self.prev)):
            try: quiet(intraday.main); return 0
            except SystemExit as e: return e.code if isinstance(e.code, int) else 1
    def rd(self, f): return list(csv.DictReader(open(os.path.join(self.D, f), encoding="utf-8")))
    def meta(self): return json.load(open(os.path.join(self.D, "intraday_meta.json")))
    def test_intraday(self):
        qs = [Q(c, 101, ex="tse" if i % 2 else "otc") for i, c in enumerate(self.codes)]
        self.assertEqual(self.go(qs), 0); self.assertEqual(len(self.rd("intraday.csv")), 150); self.assertEqual({r["code"]: r["k"] for r in self.rd("intraday_adjust.csv")}, {"1101": "0.9", "1102": "0.95"}); self.assertEqual(self.meta()["date"], "2026-12-28")
        self.assertEqual(self.go(qs[2:]), 0); self.assertEqual(self.meta()["carried"], 2); self.assertEqual(len(self.rd("intraday_adjust.csv")), 2, "沿用上一輪的除權息股票也要有係數")
        self.assertEqual(self.go([]), 0); m = self.meta(); self.assertEqual((m["n"], m["carried"], m["hms"]), (150, 150, "10:01"), "整輪沒抓到就沿用上一輪，時間也是上一輪的")
        self.assertEqual(self.go([], "2026-12-29"), 1, "來源沒回應不可當成休市"); self.assertFalse(os.path.exists(os.path.join(self.D, "intraday.csv")), "隔天不可沿用前一天的")
    def test_holiday(self):                               # 休市：報價還停在上一個交易日
        self.assertEqual(self.go([Q(c, 101, d="20261224") for c in self.codes]), 3)
    def test_etf(self):
        p = os.path.join(self.D, "etf_live.json"); qs = [Q(f"00{700 + i}", 51) for i in range(30)]
        def run(quotes, today="2026-12-28"):
            with mock.patch.object(etf, "ROOT", self.td), mock.patch.object(etf, "HIST", os.path.join(self.D, "hist_etf")), mock.patch.object(etf, "CLASS", os.path.join(self.D, "etf_class.csv")), mock.patch.object(etf, "tw_today", lambda: today), mock.patch.dict(os.environ, {"SITE_URL": "https://x.test"}), \
                 mock.patch.object(etf.live_quotes, "fetch_all", lambda *a, **k: quotes), mock.patch.object(etf.exref, "load", lambda m: self.ref): quiet(etf.live)
            return json.load(open(p)) if os.path.exists(p) else None
        j = run(qs); self.assertEqual(len(j["q"]), 30); self.assertEqual((j["q"]["00701"]["y"], j["q"]["00702"]["y"], j["hms"]), (49, 50, "10:01"))
        self.assertEqual(len(run(qs[:3])["q"]), 30, "沒拿到的沿用今天上一次的"); self.assertEqual(len(run([])["q"]), 30); self.assertIsNone(run([], "2026-12-29"))

if __name__ == "__main__":
    unittest.main()
