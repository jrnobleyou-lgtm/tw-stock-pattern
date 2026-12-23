"""研究快照核心：schema、完整性（台股上市／上櫃獨立）、暫時價不寫入、冪等、舊資料不蓋新版、寫入中斷與最終一致後自我修復、分類異動、對照層、五國紀錄。"""
import copy, datetime, io, json, os, sys, tempfile, unittest, contextlib
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(HERE))
import research_fixtures as F, research_groups as G, research_snapshot as R
from research_store import MemStore, DirStore, Budget, WriteBudgetExceeded

P = G.load_params()
T0 = datetime.datetime(2026, 12, 19, 8, 0, 0, tzinfo=datetime.timezone.utc)
def t(mins): return T0 + datetime.timedelta(minutes=mins)

def full_official(d):
    out = {}
    for s in d["stocks"].values():
        if not s.get("stale"):
            out[s["market"]] = out.get(s["market"], 0) + 1
    return out

def mk(date="2026-12-18", market="tw", mutate=None, now=T0, prev=None, official="full", live=None):
    d = F.edge_data(market, asof=date, live=live)
    if mutate: mutate(d)
    off = full_official(d) if (official == "full" and market == "tw") else (official if isinstance(official, dict) else None)
    rec, prov = R.build_market_record(d, market, P, prev, {"pipeline": "test", "run": "1"}, None, now, official=off)
    return rec, prov, d

def members_of(d, rec): return R.build_members(d, rec["market"], rec["trade_date"], rec["classification"]["version"])

class TestRecord(unittest.TestCase):
    def test_schema_and_units(self):
        rec, prov, d = mk()
        self.assertFalse(prov)
        for k in ("schema", "market", "trade_date", "phase", "basis", "generated_at", "source", "status", "completeness", "currency", "vol_unit", "units", "rules_version",
                  "params", "classification", "market_summary", "lists", "groups", "flows", "content_hash"):
            self.assertIn(k, rec)
        self.assertEqual((rec["currency"], rec["vol_unit"], rec["phase"], rec["basis"]), ("TWD", "lot_1000_shares", "final", "live"))
        self.assertEqual(rec["units"]["turnover_share_ratio"], "ratio_0_1"); self.assertEqual(rec["units"]["share_pct"], "percent_0_100"); self.assertEqual(rec["units"]["share_chg_pp"], "percentage_points")
        self.assertTrue(rec["lists"]["strong"] and rec["lists"]["weak"] and rec["lists"]["strong5"])
        self.assertEqual([x["rank"] for x in rec["lists"]["strong"]], list(range(1, len(rec["lists"]["strong"]) + 1)))
        self.assertTrue(all(x["top"] for x in rec["lists"]["strong"] + rec["lists"]["weak"]))        # 代表個股
        self.assertEqual(rec["classification"]["groups"], len(d["groups"])); self.assertIsNone(rec["classification"]["vs_prev"]["changed"])
        self.assertTrue(rec["flows"]["inst_date_match"])
        us, _, _ = mk(market="us"); self.assertEqual((us["currency"], us["flows"]), ("USD", None))
        self.assertEqual(us["params"]["market"]["g5_min_turnover"], 5e6)                              # 台美成交值門檻分開記錄
        self.assertEqual(json.loads(json.dumps(rec)), rec)

    def test_deterministic_hash_ignores_generation_time(self):
        a = mk(now=t(0))[0]; b = mk(now=t(30))[0]
        self.assertNotEqual(a["generated_at"], b["generated_at"]); self.assertEqual(a["content_hash"], b["content_hash"])
        c = mk(mutate=lambda d: d["stocks"][next(iter(d["stocks"]))].update(chg=9.99))[0]; self.assertNotEqual(a["content_hash"], c["content_hash"])

    def test_exchanges_judged_independently(self):
        d = F.edge_data("tw"); off = full_official(d)
        half = dict(off); half["TPEX"] = off["TPEX"] // 2                                             # 上櫃官方資料只到一半
        rec, prov = R.build_market_record(d, "tw", P, None, {}, None, T0, official=half)
        ex = rec["completeness"]["exchanges"]
        self.assertTrue(prov); self.assertEqual((ex["TWSE"]["status"], ex["TPEX"]["status"]), ("ok", "partial")); self.assertEqual(rec["status"], "partial")
        self.assertFalse(ex["TPEX"]["official_ok"]); self.assertTrue(ex["TWSE"]["official_ok"])

    def test_official_ok_but_prices_missing_is_final_partial(self):
        def cut(d):
            for s in list(d["stocks"].values())[:200]:
                if s["market"] == "TPEX": s["chg"] = None
        rec, prov, _ = mk(mutate=cut)
        self.assertFalse(prov); self.assertEqual(rec["phase"], "final"); self.assertEqual(rec["status"], "partial")
        self.assertEqual(rec["completeness"]["exchanges"]["TWSE"]["status"], "ok")

    def test_live_empty_is_not_enough_and_live_present_is_not_always_provisional(self):
        d = F.edge_data("tw", live=None)
        half = full_official(d); half["TWSE"] = 1                                                     # live 為空，但官方日 K 沒到齊
        self.assertTrue(R.build_market_record(d, "tw", P, None, {}, None, T0, official=half)[1])
        d2 = F.edge_data("tw", live={"date": "2026-12-18", "hms": "13:33", "n": 100, "carried": 0})     # live 還在，但官方日 K 已到齊
        self.assertFalse(R.build_market_record(d2, "tw", P, None, {}, None, T0, official=full_official(d2))[1])
        self.assertTrue(R.build_market_record(d2, "tw", P, None, {}, None, T0, official=None)[1])        # 沒有官方列數可查：退回 live 判斷
        self.assertFalse(R.build_market_record(d, "tw", P, None, {}, None, T0, official=None)[1])

    def test_us_live_is_provisional(self):
        d = F.edge_data("us"); d["usLive"] = {"date": "2026-12-18", "hms": "10:00"}
        self.assertTrue(R.build_market_record(d, "us", P, None, {}, None, T0)[1])
        d["usLive"] = {"date": "2026-12-17"}; self.assertFalse(R.build_market_record(d, "us", P, None, {}, None, T0)[1])

    def test_no_data_is_missing_not_weak(self):
        def wipe(d):
            for s in d["stocks"].values(): s["chg"] = None; s["w5"] = None
        rec, _, _ = mk(mutate=wipe)
        self.assertEqual(rec["status"], "missing"); self.assertEqual(rec["lists"], {"strong": [], "weak": [], "strong5": []})
        self.assertTrue(all(g["list"] is None and g["chg_med_pct"] is None for g in rec["groups"]))

    def test_state_inputs_accumulate_facts_only(self):
        r1 = mk("2026-12-17")[0]; r2 = mk("2026-12-18", prev=r1)[0]; r3 = mk("2026-12-21", prev=r2)[0]
        g = lambda r, n: next(x for x in r["groups"] if x["name"] == n)
        self.assertEqual(g(r3, "同分甲")["state"]["inputs"]["streak_strong"], 3); self.assertEqual(g(r3, "同分甲")["state"]["inputs"]["flags20"], "SSS")
        self.assertEqual(g(r3, "弱勢甲")["state"]["inputs"]["streak_weak"], 3)
        self.assertIsNone(g(r3, "四檔不足")["state"]["inputs"]["streak_strong"]); self.assertEqual(g(r3, "四檔不足")["state"]["inputs"]["flags20"], "---")      # 資料不足記 '-'，不是 N／W
        self.assertTrue(all(x["state"]["label"] is None and x["state"]["rule_version"] is None for x in r3["groups"]))                        # 標籤與門檻不寫死
        self.assertEqual(g(r3, "同分甲")["state"]["inputs"]["share_chg_1d_pp"], 0.0)

    def test_classification_changes_detected(self):
        r1 = mk("2026-12-17")[0]
        def edit(d):
            d["groups"][0]["stocks"] = d["groups"][0]["stocks"][:-1]; d["groups"].append({"name": "新族群", "n": 1, "counts": {}, "stocks": [d["groups"][1]["stocks"][0]]}); d["groups"].pop(2)
        r2 = mk("2026-12-18", mutate=edit, prev=r1)[0]
        ch = r2["classification"]["vs_prev"]
        self.assertTrue(ch["changed"]); self.assertIn("新族群", ch["added"]); self.assertIn("同分甲", ch["removed"]); self.assertEqual(ch["resized"][0]["name"], "邊界強勢")
        self.assertNotEqual(r1["classification"]["version"], r2["classification"]["version"])
        r3 = mk("2026-12-21", mutate=edit, prev=r2)[0]; self.assertFalse(r3["classification"]["vs_prev"]["changed"]); self.assertEqual(r2["classification"]["version"], r3["classification"]["version"])
        self.assertTrue(all(g["members_hash"] and g["members"] for g in r3["groups"]))

class TestPublish(unittest.TestCase):
    def pub(self, store, date="2026-12-18", **kw):
        rec, prov, d = mk(date, **kw)
        return R.publish(store, rec, members_of(d, rec)), rec

    def test_first_publish_keys_and_idempotent_rerun(self):
        s = MemStore(); res, rec = self.pub(s)
        self.assertEqual(res, "written")
        self.assertEqual(sorted(s.log), sorted(["research/tw/day/2026-12-18.json", "research/tw/m/2026-12.json", "research/tw/latest.json", f"research/tw/members/{rec['classification']['version']}.json", "research/tw/members/latest.json"]))
        w = s.writes
        for i in range(3):
            res, _ = self.pub(s, now=t(10 * (i + 1)))                                                  # 同一天重跑（只有產生時間不同）
            self.assertEqual(res, "unchanged")
        self.assertEqual(s.writes, w)                                                                  # 一筆都沒多寫
        self.assertEqual(R.verify(s, "tw"), [])

    def test_changed_content_replaces_same_day_only(self):
        s = MemStore(); self.pub(s)
        res, rec = self.pub(s, now=t(30), mutate=lambda d: d["stocks"][next(iter(d["stocks"]))].update(chg=1.234))
        self.assertEqual(res, "written")
        shard = json.loads(s.d["research/tw/m/2026-12.json"]); self.assertEqual(shard["days"], ["2026-12-18"]); self.assertEqual(len(shard["records"]), 1)
        self.assertEqual(json.loads(s.d["research/tw/day/2026-12-18.json"])["content_hash"], rec["content_hash"])

    def test_old_or_worse_run_never_overwrites_newer(self):
        s = MemStore(); self.pub(s, now=t(60))                                                         # 新的、完整的
        old = mk(now=t(0), mutate=lambda d: d["stocks"][next(iter(d["stocks"]))].update(chg=2.5))[0]     # 較早產生、內容不同
        self.assertEqual(R.publish(s, old), "skipped_older")
        def less(d):
            for x in list(d["stocks"].values())[:300]: x["chg"] = None
        worse = mk(now=t(120), mutate=less, official="full")[0]                                         # 較晚產生、但資料較不完整
        self.assertEqual(worse["status"], "partial"); self.assertEqual(R.publish(s, worse), "skipped_older")
        self.assertEqual(json.loads(s.d["research/tw/day/2026-12-18.json"])["generated_at"], t(60).strftime("%Y-%m-%dT%H:%M:%SZ"))
        newer = mk(now=t(180), mutate=lambda d: d["stocks"][next(iter(d["stocks"]))].update(chg=2.5))[0]
        self.assertEqual(R.publish(s, newer), "written")                                               # 同完整度、較晚產生 → 取代
        self.assertEqual(R.verify(s, "tw"), [])

    def test_more_complete_beats_later_partial(self):
        s = MemStore()
        def less(d):
            for x in list(d["stocks"].values())[:300]: x["chg"] = None
        self.pub(s, now=t(10), mutate=less)
        res, _ = self.pub(s, now=t(5))                                                                 # 較早產生、但完整
        self.assertEqual(res, "written")

    def test_latest_never_regresses(self):
        s = MemStore(); self.pub(s, "2026-12-21", now=t(0)); self.pub(s, "2026-12-18", now=t(5))
        self.assertEqual(json.loads(s.d["research/tw/latest.json"])["trade_date"], "2026-12-21")
        self.assertEqual(json.loads(s.d["research/tw/m/2026-12.json"])["days"], ["2026-12-18", "2026-12-21"]); self.assertEqual(R.verify(s, "tw"), [])

    def test_month_rollover_and_history_directory(self):
        s = MemStore()
        for d in ("2026-11-30", "2026-12-01", "2026-12-02"): self.pub(s, d)
        h = json.loads(s.d["research/tw/latest.json"])
        self.assertEqual(h["history"]["months"], {"2026-11": 1, "2026-12": 2}); self.assertEqual((h["history"]["first_date"], h["history"]["last_date"], h["history"]["days"]), ("2026-11-30", "2026-12-02", 3))
        self.assertEqual(h["recent_dates"], ["2026-11-30", "2026-12-01", "2026-12-02"]); self.assertEqual(R.verify(s, "tw"), [])

    def test_markets_use_independent_keys(self):
        s = MemStore(); self.pub(s, market="tw"); self.pub(s, market="us", official=None)
        keys = {k.split("/")[1] for k in s.d}; self.assertEqual(keys, {"tw", "us"})
        self.assertTrue(all(k.startswith("research/tw/") or k.startswith("research/us/") for k in s.d))

    def test_members_written_once_per_classification_version(self):
        s = MemStore(); self.pub(s, "2026-12-17"); n = sum(1 for k in s.log if "members" in k)
        self.pub(s, "2026-12-18", now=t(5)); self.assertEqual(sum(1 for k in s.log if "members" in k), n)         # 分類沒變：不重寫
        def edit(d): d["groups"][0]["stocks"] = d["groups"][0]["stocks"][:-1]
        self.pub(s, "2026-12-21", mutate=edit); self.assertGreater(sum(1 for k in s.log if "members" in k), n)       # 分類變了：新版本另存
        ptr = json.loads(s.d["research/tw/members/latest.json"]); m = json.loads(s.d[ptr["key"]]); self.assertEqual(m["version"], ptr["version"]); self.assertTrue(m["groups"] and m["stocks"])

    def test_write_interruption_recovers_at_every_step(self):
        for k in range(1, 8):
            s = MemStore(fail_put_at={k})
            try:
                self.pub(s)
            except IOError:
                pass
            s.fail_put_at = set()
            res, rec = self.pub(s, now=t(10))
            self.assertEqual(R.verify(s, "tw"), [], f"第 {k} 次寫入中斷後沒有恢復")
            self.assertIn("research/tw/members/latest.json", s.d)
            w = s.writes; self.assertEqual(self.pub(s, now=t(20))[0], "unchanged"); self.assertEqual(s.writes, w)

    def test_eventual_consistency_lost_shard_record_is_detected_and_repaired(self):
        s = MemStore(lag=100)                                                                           # 寫入後 100 次讀取才看得到（整個第二輪都看不到第一輪剛寫的）
        self.pub(s, "2026-12-17"); self.pub(s, "2026-12-18", now=t(5))                                  # 第二個寫入者讀不到第一個寫入者剛寫的日紀錄
        s.flush()
        probs = R.verify(s, "tw")
        self.assertTrue(probs, "模擬的最終一致情境應該造成月分片漏一天（驗證要抓得到）")
        R.repair(s, "tw"); s.flush(); self.assertEqual(R.verify(s, "tw"), [])
        self.assertEqual(json.loads(s.d["research/tw/m/2026-12.json"])["days"], ["2026-12-17", "2026-12-18"])

    def test_two_writers_different_dates_overlap_converges(self):
        s = MemStore()
        a = mk("2026-12-17")[0]; b = mk("2026-12-18")[0]
        s.put("research/tw/day/2026-12-17.json", R.dumps(a))                                            # A 的日紀錄已寫、衍生資料還沒（B 此時開始）
        R.publish(s, b)                                                                                 # B 重建月分片時讀到 A 的正式紀錄
        R.publish(s, a)                                                                                 # A 接著跑完
        self.assertEqual(json.loads(s.d["research/tw/m/2026-12.json"])["days"], ["2026-12-17", "2026-12-18"])
        self.assertEqual(json.loads(s.d["research/tw/latest.json"])["trade_date"], "2026-12-18"); self.assertEqual(R.verify(s, "tw"), [])

    def test_write_budget_stops_runaway(self):
        s = Budget(MemStore(), 2)
        with self.assertRaises(WriteBudgetExceeded): self.pub(s)

class FailShardStore(MemStore):
    """月分片一寫就失敗（模擬超過大小上限）。"""
    def put(self, key, data):
        if self.fail_shard and "/m/" in key:
            raise IOError("413")
        super().put(key, data)

class TestReviewFixes(unittest.TestCase):
    def pub(self, store, date="2026-12-18", **kw):
        rec, prov, d = mk(date, **kw)
        return R.publish(store, rec, members_of(d, rec)), rec

    def test_finalized_day_not_rewritten_by_new_classification(self):             # M1：週六族群同步／推 main 觸發重跑
        s = MemStore(); self.pub(s, now=t(0)); day = s.d["research/tw/day/2026-12-18.json"]; lat = s.d["research/tw/latest.json"]
        def edit(d): d["groups"][0]["stocks"] = d["groups"][0]["stocks"][:-1]
        res, rec2 = self.pub(s, now=t(600), mutate=edit)
        self.assertEqual(res, "skipped_class_change"); self.assertEqual(s.d["research/tw/day/2026-12-18.json"], day); self.assertEqual(s.d["research/tw/latest.json"], lat)
        nxt, _ = self.pub(s, "2026-12-21", now=t(700), mutate=edit)                  # 新分類由下一個交易日反映
        self.assertEqual(nxt, "written")
        self.assertEqual(json.loads(s.d["research/tw/day/2026-12-21.json"])["classification"]["vs_prev"]["changed"], None)     # 沒傳 prev，此測試只看寫入；異動偵測見 test_classification_changes_detected

    def test_partial_then_complete_can_change_classification(self):                 # 未定案（partial）的紀錄仍可被完整版取代
        s = MemStore()
        def less(d):
            for x in list(d["stocks"].values())[:300]: x["chg"] = None
        self.pub(s, now=t(0), mutate=less)
        def edit(d): d["groups"][0]["stocks"] = d["groups"][0]["stocks"][:-1]
        self.assertEqual(self.pub(s, now=t(60), mutate=edit)[0], "written")

    def test_rank_puts_phase_first(self):
        a = {"phase": "final", "status": "partial", "completeness": {"ratio_min": 0.5}, "generated_at": "a"}; b = {"phase": "provisional", "status": "ok", "completeness": {"ratio_min": 1.0}, "generated_at": "z"}
        self.assertGreater(R.rank_of(a), R.rank_of(b))

    def test_gap_in_trading_days_is_not_faked_as_consecutive(self):                  # M2
        dates = ["2026-12-15", "2026-12-16", "2026-12-17", "2026-12-18", "2026-12-21"]
        def setd(d): d["dates"] = dates
        r17 = mk("2026-12-17", mutate=lambda d: d.update(dates=dates[:3]))[0]
        r18 = mk("2026-12-18", mutate=lambda d: d.update(dates=dates[:4]), prev=r17)[0]
        self.assertFalse(r18["continuity"]["gap"])
        r21_ok = mk("2026-12-21", mutate=setd, prev=r18)[0]                           # 前一筆就是前一個交易日：連續
        g = lambda r: next(x for x in r["groups"] if x["name"] == "同分甲")["state"]["inputs"]
        self.assertEqual((r21_ok["continuity"]["gap"], g(r21_ok)["streak_strong"], g(r21_ok)["flags20"]), (False, 3, "SSS"))
        r21 = mk("2026-12-21", mutate=setd, prev=r17)[0]                              # 12/18 沒有紀錄
        self.assertTrue(r21["continuity"]["gap"]); self.assertEqual(r21["continuity"]["missing_dates"], ["2026-12-18"]); self.assertEqual(r21["continuity"]["prev_trade_date"], "2026-12-18")
        self.assertEqual((g(r21)["streak_strong"], g(r21)["flags20"], g(r21)["share_chg_1d_pp"]), (1, "S-S", None))          # 連續天數重算、缺的那天補 '-'、1 日變化不偽造

    def test_month_shard_failure_still_updates_latest_and_recovers(self):            # M3
        s = FailShardStore(); s.fail_shard = True
        with self.assertRaises(IOError): self.pub(s)
        h = json.loads(s.d["research/tw/latest.json"]); self.assertTrue(h["month_stale"]); self.assertEqual(h["trade_date"], "2026-12-18"); self.assertIn("research/tw/day/2026-12-18.json", s.d)
        s.fail_shard = False
        self.assertEqual(self.pub(s, now=t(10))[0], "written")                        # 恢復後會補寫月分片並清掉 month_stale
        self.assertNotIn("month_stale", json.loads(s.d["research/tw/latest.json"])); self.assertEqual(R.verify(s, "tw"), []); self.assertEqual(self.pub(s, now=t(20))[0], "unchanged")

    def test_force_requires_local_key(self):
        with tempfile.TemporaryDirectory() as td:
            data = os.path.join(td, "d.js"); F.write_data_js(data, F.edge_data("us")); out = io.StringIO()
            env = dict(os.environ); os.environ.pop("INGEST_KEY", None)
            with contextlib.redirect_stdout(out): rc = R.main(["us", "--data", data, "--store", "dir:" + td, "--force"])
            self.assertEqual(rc, 1); self.assertIn("失敗", out.getvalue())
            os.environ["INGEST_KEY"] = "x"
            try:
                with contextlib.redirect_stdout(io.StringIO()): self.assertEqual(R.main(["us", "--data", data, "--store", "dir:" + td, "--force"]), 0)
            finally:
                os.environ.pop("INGEST_KEY", None)

    def test_rot_without_tw_date_is_not_written(self):                               # S11
        with self.assertRaises(ValueError): R.build_rot_record(F.fake_rot(tw=None), P)

    def test_group_list_follows_site_lists_even_if_coverage_low(self):               # S8
        d = F.edge_data("tw")
        g = next(x for x in d["groups"] if x["name"] == "同分甲")
        for c in g["stocks"][:1]: d["stocks"][c]["stale"] = 1                            # 5 檔裡 1 檔停牌（覆蓋 80%：剛好）
        rec = R.build_market_record(d, "tw", P, None, {}, None, T0, official=full_official(d))[0]
        e = next(x for x in rec["groups"] if x["name"] == "同分甲"); self.assertIn(e["list"], ("strong", None, "none"))
        names_strong = [x["name"] for x in rec["lists"]["strong"]]
        for x in rec["groups"]:
            if x["name"] in names_strong: self.assertEqual(x["list"], "strong")         # 名單裡的一律標 strong

class TestCli(unittest.TestCase):
    def run_cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = R.main(list(args))
        return rc, out.getvalue() + err.getvalue()

    def test_cli_tw_us_and_skip_provisional(self):
        with tempfile.TemporaryDirectory() as td:
            data, hist, store = os.path.join(td, "data.js"), os.path.join(td, "hist"), "dir:" + os.path.join(td, "kv")
            d = F.edge_data("tw"); F.write_data_js(data, d); F.write_hist_csv(hist, d, "2026-12-18", ratio=1.0)
            rc, out = self.run_cli("tw", "--data", data, "--store", store, "--hist-dir", hist); self.assertEqual(rc, 0); self.assertIn("written", out)
            rc, out = self.run_cli("tw", "--data", data, "--store", store, "--hist-dir", hist); self.assertIn("unchanged", out)
            F.write_hist_csv(hist, d, "2026-12-18", ratio=0.3)                                          # 官方日 K 只到 3 成
            rc, out = self.run_cli("tw", "--data", data, "--store", store, "--hist-dir", hist); self.assertIn("略過", out)
            u = F.edge_data("us"); F.write_data_js(os.path.join(td, "us.js"), u)
            rc, out = self.run_cli("us", "--data", os.path.join(td, "us.js"), "--store", store); self.assertEqual(rc, 0)
            rc, out = self.run_cli("verify", "--market", "us", "--store", store); self.assertEqual(rc, 0)
            rc, out = self.run_cli("tw", "--data", os.path.join(td, "nope.js"), "--store", store); self.assertEqual(rc, 1); self.assertIn("失敗", out)
            rc, out = self.run_cli("tw", "--data", data, "--store", store, "--hist-dir", hist, "--max-writes", "1")                # 這一輪是略過所以不會寫；改用全新資料夾測上限
            with tempfile.TemporaryDirectory() as td2:
                rc, out = self.run_cli("us", "--data", os.path.join(td, "us.js"), "--store", "dir:" + td2, "--max-writes", "1"); self.assertEqual(rc, 1); self.assertIn("上限", out)

class TestParamsCmd(unittest.TestCase):
    def test_params_upload_idempotent(self):
        with tempfile.TemporaryDirectory() as td:
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(R.main(["params", "--store", "dir:" + td]), 0); self.assertEqual(R.main(["params", "--store", "dir:" + td]), 0)
            self.assertIn("written", out.getvalue()); self.assertIn("unchanged", out.getvalue())
            self.assertEqual(json.load(open(os.path.join(td, "research", "params.json"), encoding="utf-8"))["rules_version"], P["rules_version"])

class TestRot(unittest.TestCase):
    def test_rot_record_missing_is_null_not_zero(self):
        rec = R.build_rot_record(F.fake_rot(jp=None), P, {}, T0)
        self.assertEqual(rec["trade_date"], "2026-12-19"); self.assertEqual(rec["countries"]["JP"]["status"], "missing"); self.assertEqual(rec["status"], "partial")
        s = next(x for x in rec["sectors"] if x["sector"] == "資安")
        self.assertIsNone(s["share_pct"]["JP"]); self.assertIsNone(s["share_chg_5d_pp"]["JP"]); self.assertEqual(s["share_pct"]["TW"], 2.0)
        self.assertAlmostEqual(s["share_chg_1d_pp"]["TW"], 0.4); self.assertAlmostEqual(s["share_chg_5d_pp"]["TW"], 2.0 - (1.1 + 1.0 + 1.2 + 1.3 + 1.6) / 5, places=4)
        z = next(x for x in rec["sectors"] if x["sector"] == F.FAKE_US_GROUP); self.assertEqual(z["share_pct"]["TW"], 0.5)
        self.assertEqual(rec["countries"]["KR"]["lag_days"], 1); self.assertEqual(rec["countries"]["KR"]["status"], "ok")
        self.assertEqual(rec["cands"][0]["s"], "資安"); self.assertEqual(s["chg_pct"]["TW"], 1.5)
        self.assertEqual(rec["dates"]["KR"], ["2026-12-18"]); self.assertEqual(rec["dates"]["JP"], [])
        many = F.fake_rot(); many["hist"].update({f"2026-11-{d:02d}|TW": {} for d in range(1, 21)}); ds = R.build_rot_record(many, P, {}, T0)["dates"]["TW"]
        self.assertEqual(len(ds), 10); self.assertEqual(ds[-1], "2026-12-19"); self.assertEqual(ds, sorted(ds))

    def test_rot_stale_country_and_idempotent_publish(self):
        rec = R.build_rot_record(F.fake_rot(kr="2026-12-10"), P, {}, T0)
        self.assertEqual(rec["countries"]["KR"]["status"], "stale"); self.assertEqual(rec["status"], "partial")
        s = MemStore(); self.assertEqual(R.publish(s, rec), "written"); w = s.writes
        self.assertEqual(R.publish(s, R.build_rot_record(F.fake_rot(kr="2026-12-10"), P, {}, t(10))), "unchanged"); self.assertEqual(s.writes, w)
        better = R.build_rot_record(F.fake_rot(kr="2026-12-19", jp="2026-12-19"), P, {}, t(60)); self.assertEqual(R.publish(s, better), "written")       # 韓國晚到：同一天更新成較完整的版本
        self.assertEqual(json.loads(s.d["research/rot/day/2026-12-19.json"])["status"], "ok"); self.assertEqual(R.verify(s, "rot"), [])

    def test_rot_without_data_raises(self):
        with self.assertRaises(ValueError): R.build_rot_record({"asof": {}}, P)

class TestMap(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.mkdtemp()
        tw = [f"T{i:04d}" for i in range(100)]                                   # 假台股代號，第 i 列的 sector＝資安／半導體／傳產/其他 輪流（見 fixtures）
        us = [f"{F.FAKE_US_MARK}{i:04d}" for i in range(100)]
        F.write_csv_folder(self.td, tw, us)
        self.tw, self.us = tw, us
        a = [tw[i] for i in range(0, 60, 3)]                                      # 20 檔全是「資安」列
        self.members = {"tw": {"version": "v1", "groups": {
            "高可信": a[:10], "中可信": a[:5], "低可信": a[:3], "一對多": [tw[i] for i in range(0, 36, 3)] + [tw[1], tw[4], tw[7], tw[10]] + [f"N{i}" for i in range(14)],        # 12 檔資安列＋4 檔半導體列
            "同票": [tw[i] for i in range(0, 15, 3)] + [tw[i] for i in range(1, 16, 3)],                                       # 5 檔資安列＋5 檔半導體列
            "沒重疊": [f"N{i}" for i in range(20, 30)], "覆蓋低": a[:8] + [f"N{i}" for i in range(40, 80)]}, "stocks": {}},
            "us": {"version": "u1", "groups": {F.FAKE_US_GROUP: [us[i] for i in range(0, 30, 3)]}, "stocks": {}}}
        self.info = R.read_csv_window(self.td, 20)

    def build(self, **kw): return R.build_map(self.info, kw.get("members", self.members), P, None, kw.get("overrides"), T0)

    def test_confidence_levels_and_low_not_assigned(self):
        m = self.build(); by = {}
        for l in m["links"]: by.setdefault((l["market"], l["group"]), []).append(l)
        self.assertEqual(by[("tw", "高可信")][0]["confidence"], "high"); self.assertEqual(by[("tw", "中可信")][0]["confidence"], "medium")
        self.assertNotIn(("tw", "低可信"), by); self.assertIn("低可信", [x["group"] for x in m["low_confidence"]])            # 低可信度不強行歸類
        low = next(x for x in m["low_confidence"] if x["group"] == "低可信"); self.assertEqual((low["sample_n"], low["group_n"]), (3, 3)); self.assertTrue(low["candidates"])
        self.assertIn("沒重疊", [x["group"] for x in m["unmapped"]])
        e = by[("tw", "高可信")][0]; self.assertEqual((e["sample_n"], e["group_n"], e["coverage"], e["weight"], e["n_overlap"]), (10, 10, 1.0, 1.0, 10)); self.assertEqual(e["source"]["country"], "TW")
        self.assertEqual(e["source"]["csv_dates"], ["2026-12-17", "2026-12-19"]); self.assertTrue(e["source"]["top100_biased"])
        w = by[("tw", "覆蓋低")][0]; self.assertLess(w["coverage"], 0.5); self.assertNotEqual(w["confidence"], "high")           # 覆蓋率低不給高可信

    def test_one_to_many_kept(self):
        m = self.build(); l = [x for x in m["links"] if x["group"] == "一對多"]
        self.assertEqual([(x["sector"], x["kind"]) for x in l], [("資安", "primary"), ("半導體", "secondary")]); self.assertAlmostEqual(l[1]["weight"], 4 / 16, places=3)
        self.assertLess(l[0]["weight_wilson_low"], l[0]["weight"])                                  # 可信度用 Wilson 下限，比單純比例保守
        self.assertTrue(all(x["n_overlap"] >= 2 for x in l))
        tie = [x for x in m["low_confidence"] if x["group"] == "同票"]; self.assertEqual(tie[0]["reason"], "ambiguous_tie_not_assigned"); self.assertFalse([x for x in m["links"] if x["group"] == "同票"])   # 同票不歸類

    def test_overrides_win_and_are_marked_manual(self):
        m = self.build(overrides=[{"market": "tw", "group": "低可信", "sector": "半導體", "kind": "primary", "by": "manual", "at": "2026-12-21"}])
        l = [x for x in m["links"] if x["group"] == "低可信"]; self.assertEqual((l[0]["sector"], l[0]["basis"], l[0]["confidence"]), ("半導體", "manual", "manual"))

    def test_does_not_modify_inputs_and_version_stable(self):
        before = copy.deepcopy(self.members)
        a, b = self.build(), R.build_map(self.info, self.members, P, None, None, t(30))
        self.assertEqual(self.members, before); self.assertEqual(a["version"], b["version"]); self.assertNotEqual(a["generated_at"], b["generated_at"])
        s = MemStore(); self.assertEqual(R.publish_map(s, a), "written"); self.assertEqual(R.publish_map(s, b), "unchanged")
        self.assertEqual(self.build(members={**self.members, "tw": {**self.members["tw"], "version": "v2"}})["version"] == a["version"], False)

    def test_missing_members_skipped_not_failed(self):
        m = self.build(members={"tw": self.members["tw"], "us": None}); self.assertEqual(m["skipped_markets"], ["us"])
        self.assertTrue(all(x["market"] == "tw" for x in m["links"]))

    def test_codes_keep_leading_zeros_and_sectors_listed(self):
        self.assertIn("000007", self.info["KR"]["code_sector"]); self.assertEqual(self.info["TW"]["n_dates"], 3)
        self.assertIn("資安", self.build()["sectors"])

    def test_map_cli_end_to_end(self):
        with tempfile.TemporaryDirectory() as td:
            store = "dir:" + td; st = DirStore(td)
            st.put("research/tw/members/latest.json", json.dumps({"key": "research/tw/members/v1.json"})); st.put("research/tw/members/v1.json", json.dumps(self.members["tw"]))
            out = io.StringIO()
            with contextlib.redirect_stdout(out): rc = R.main(["map", "--csv", self.td, "--store", store])
            self.assertEqual(rc, 0); self.assertTrue(os.path.exists(os.path.join(td, "research", "map.json"))); self.assertNotIn("資安", out.getvalue())

if __name__ == "__main__":
    unittest.main()
