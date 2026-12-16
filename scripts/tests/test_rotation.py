"""12/14 五國資金輪動（rotation.py）：用假資料檢查占比、啟動日、候選與已確認判斷、壞檔略過、同日覆蓋。"""
import csv, os, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import rotation as R

HEAD = ["date", "country", "rank", "code", "name", "turnover_local", "currency", "fx_to_usd", "turnover_usd", "pct_change", "sector", "market_total_usd", "note"]


def write(folder, d, c, big, total=1000.0, rows=100, pct=None):
    """big＝{族群: 成交值}；其餘列填 'X'（一般）族群湊滿 rows 列。pct＝{族群: 漲跌%}，沒給＝+1。"""
    pct = pct or {}
    with open(os.path.join(folder, f"{d}_{c}.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f); w.writerow(HEAD); n = 0
        for s, v in big.items():
            n += 1; w.writerow([d, c, n, f"A{n}", "n", 0, "USD", 1, v, pct.get(s, 1.0), s, total, ""])
        while n < rows:
            n += 1; w.writerow([d, c, n, f"B{n}", "n", 0, "USD", 1, 1.0, 1.0, "X", total, ""])


class T(unittest.TestCase):
    def test_lead_and_candidates(self):
        with tempfile.TemporaryDirectory() as d:
            days = ["2026-01-05", "2026-01-06", "2026-01-07", "2026-01-08", "2026-01-09"]
            for i, day in enumerate(days):
                write(d, day, "KR", {"甲": 10 if i < 2 else 80, "乙": 10})      # 韓：甲 第 3 天暴增
                write(d, day, "TW", {"甲": 10, "乙": 10 if i < 3 else 80})       # 台：甲不動、乙較晚動
                for c in ("US", "JP", "CN"):
                    write(d, day, c, {"甲": 5, "乙": 5})
            hist = R.merge({}, R.parse(d)); res = R.build(hist)
            c = {x["s"]: x for x in res["cands"]}; ok = {x["s"]: x for x in res["confirmed"]}
            self.assertIn("甲", c)                                    # 韓國先動、台股沒跟：候選
            self.assertEqual(c["甲"]["order"][0]["c"], "KR")
            self.assertNotIn("乙", c)                                  # 乙只有台股自己動，不是他國帶動
            self.assertEqual(res["asof"]["TW"], "2026-01-09")

    def test_confirmed_with_lag(self):
        with tempfile.TemporaryDirectory() as d:
            days = [f"2026-01-0{i}" for i in range(5, 10)]
            for i, day in enumerate(days):
                write(d, day, "KR", {"甲": 10 if i < 2 else 80})
                write(d, day, "TW", {"甲": 10 if i < 3 else 80})
                for c in ("US", "JP", "CN"):
                    write(d, day, c, {"甲": 5})
            res = R.build(R.merge({}, R.parse(d)))
            self.assertEqual([x["s"] for x in res["confirmed"]], ["甲"])
            self.assertEqual(res["confirmed"][0]["lag"], 1)

    def test_bad_file_skipped_and_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            write(d, "2026-01-05", "TW", {"甲": 10}, rows=20)          # 少於 50 列：略過
            self.assertEqual(len(R.parse(d)), 0)
            write(d, "2026-01-05", "TW", {"甲": 10}); h = R.merge({}, R.parse(d))
            write(d, "2026-01-05", "TW", {"甲": 50}); h = R.merge(h, R.parse(d))   # 同日重新產出：覆蓋
            self.assertAlmostEqual(h["2026-01-05|TW"]["sec"]["甲"], 50.0)

    def test_missing_total_flag(self):
        with tempfile.TemporaryDirectory() as d:
            write(d, "2026-01-05", "JP", {"甲": 10}, total="")
            h = R.merge({}, R.parse(d))
            self.assertEqual(h["2026-01-05|JP"]["flag"], 1)


class TA(unittest.TestCase):
    def _days(self, d, n, kr_jump_from=2, tw_jump_from=99):
        for i in range(n):
            day = f"2026-01-0{5 + i}"
            write(d, day, "KR", {"甲": 10 if i < kr_jump_from else 80})
            write(d, day, "TW", {"甲": 10 if i < tw_jump_from else 80})
            for c in ("US", "JP", "CN"):
                write(d, day, c, {"甲": 5})

    def test_alerts_new_candidate_then_follow(self):
        with tempfile.TemporaryDirectory() as d:
            self._days(d, 5)
            hist = R.merge({}, R.parse(d)); first = R.build(hist)           # 第一次沒有上一次：不提醒
            self.assertEqual(first["alerts"], [])
            pre = {"asof": {}, "cands": [], "confirmed": [{"s": "已有", "order": []}], "alerts": []}
            res = R.build(hist, pre)
            self.assertIn(("new", "甲"), [(a["t"], a["s"]) for a in res["alerts"]])
            self.assertIn(("no1", "甲"), [(a["t"], a["s"]) for a in res["alerts"]])
            same = R.build(hist, {**res, "alerts": res["alerts"]})          # 同一份資料重跑：保留當天提醒，不洗掉
            self.assertEqual(len(same["alerts"]), len(res["alerts"]))


class TwMap(unittest.TestCase):
    def test_twmap_latest_only(self):
        with tempfile.TemporaryDirectory() as d:
            for day in ("2026-01-05", "2026-01-06"):
                write(d, day, "TW", {"甲": 10, "乙": 20})
            h = R.merge({}, R.parse(d)); res = R.build(h)
            self.assertEqual(res["twmap"]["A1"], "甲"); self.assertEqual(res["twmap"]["A2"], "乙")
            self.assertNotIn("map", h["2026-01-05|TW"]); self.assertIn("map", h["2026-01-06|TW"])


class Chg(unittest.TestCase):
    """12/16 漲跌幅＋3 日窗：占比啟動但累計下跌不列候選。"""
    def _run(self, kr_pct, n=5, jump=2, extra=None):
        d = tempfile.mkdtemp()
        for i in range(n):
            day = f"2026-01-{5 + i:02d}"
            write(d, day, "KR", {"甲": 10 if i < jump else 80}, pct={"甲": kr_pct(i)})
            write(d, day, "TW", {"甲": 10})
            for c in ("US", "JP", "CN"):
                write(d, day, c, {"甲": 5})
        return R.build(R.merge({}, R.parse(d)))

    def test_rise_is_candidate(self):
        res = self._run(lambda i: 2.0)
        self.assertEqual([x["s"] for x in res["cands"]], ["甲"]); self.assertGreater(res["cands"][0]["order"][0]["g"], 0)

    def test_fall_not_candidate_and_noted(self):
        res = self._run(lambda i: -3.0)
        self.assertEqual(res["cands"], []); self.assertEqual(res["drops"], ["甲"])

    def test_compound_includes_start_day(self):
        res = self._run(lambda i: 5.0 if i == 2 else (-6.0 if i == 3 else 0.0), n=4)   # +5% 再 −6% ＝ −1.3%
        self.assertEqual(res["cands"], [])

    def test_old_start_dropped_by_window(self):
        res = self._run(lambda i: 2.0, n=12, jump=2)       # 第 3 天啟動，高檔持平 9 天後基準追上，窗內已無新啟動
        self.assertEqual(res["cands"], [])

    def test_stale_country_ignored(self):
        d = tempfile.mkdtemp()
        for i in range(5):
            day = f"2026-01-{5 + i:02d}"
            write(d, day, "KR", {"甲": 10 if i < 2 else 80}); write(d, day, "TW", {"甲": 10})
        for i in range(5, 14):
            write(d, f"2026-01-{5 + i:02d}", "TW", {"甲": 10})      # 韓國停在 1/9，台股到 1/18
        self.assertEqual(R.build(R.merge({}, R.parse(d)))["cands"], [])

    def test_missing_chg_is_unknown(self):
        d = tempfile.mkdtemp()
        for i in range(5):
            day = f"2026-01-{5 + i:02d}"
            write(d, day, "KR", {"甲": 10 if i < 2 else 80}); write(d, day, "TW", {"甲": 10})
        h = R.merge({}, R.parse(d))
        for v in h.values(): v.pop("chg", None)
        res = R.build(h); self.assertEqual(res["cands"], []); self.assertEqual(res["drops"], [])
        self.assertEqual(R.build(h)["cands"], res["cands"])

    def test_last_day_big_drop_excluded(self):
        res = self._run(lambda i: 9.0 if i < 4 else -4.0)       # 累計仍正，但最新一天 −4%
        self.assertEqual(res["cands"], [])

    def test_tw_price_fall_not_confirmed(self):
        d = tempfile.mkdtemp()
        for i in range(5):
            day = f"2026-01-{5 + i:02d}"
            write(d, day, "KR", {"甲": 10 if i < 2 else 80})
            write(d, day, "TW", {"甲": 10 if i < 3 else 80}, pct={"甲": -2.0})
        self.assertEqual(R.build(R.merge({}, R.parse(d)))["confirmed"], [])

    def test_drop_alert_and_no1_top3(self):
        res = {"cands": [{"s": "乙", "order": []}], "confirmed": []}
        prev = {"cands": [{"s": "甲", "order": []}, {"s": "乙", "order": []}], "confirmed": []}
        t = [(a["t"], a["s"]) for a in R.alerts(res, prev)]
        self.assertIn(("drop", "甲"), t); self.assertNotIn(("no1", "乙"), t)

    def test_dirty_pct_clamped(self):
        d = tempfile.mkdtemp(); write(d, "2026-01-05", "KR", {"甲": 10}, pct={"甲": -85.0})
        h = R.parse(d); self.assertNotIn("甲", h[("2026-01-05", "KR")].get("chg", {}))


if __name__ == "__main__":
    unittest.main()
