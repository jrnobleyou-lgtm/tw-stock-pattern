import os, sys, time, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import us_news as U

M = U.Matcher()
U.N.GAP = 0


class FakeAI:
    ok = True; err = ""; calls = 0; prov = [("x", "u", "k", "m")]
    def __init__(self, reply=None): self.reply = reply
    def json(self, prompt): return self.reply


def item(i, title, src="CNBC", lang="en", level="full", main=("NVDA",), pri=2, t=None, desc="", text="x" * 700):
    return {"id": i, "src": src, "sid": src, "role": "core", "priority": pri, "lang": lang, "title": title, "link": "http://a/" + i, "t": t or int(time.time()),
            "level": level, "main": list(main), "rel": [], "desc": desc, "_text": text, "official": False, "market_wide": False}


class Config(unittest.TestCase):
    def test_config_valid(self):
        cfg = U.load_cfg()
        on = {s["id"] for s in cfg["sources"] if s["enabled"]}
        for need in ("cnyes_us", "cnbc_top", "moneydj_us", "tomshw", "semieng", "sth", "techcrunch", "bloomberg_mkt", "reuters_gn", "ft", "benzinga",
                     "eetimes", "blocksfiles", "theregister", "nextplatform", "prnewswire", "nvidia_news", "fed"):
            self.assertIn(need, on)
        for s in cfg["sources"]:                                  # 只有標題／摘要的來源不可抓文章頁
            if s["caps"] != "full":
                self.assertFalse(s.get("fetch_body"), s["id"])
        self.assertFalse([s for s in cfg["sources"] if s["id"] in ("sec_8k", "ap_business", "globenewswire") and s["enabled"]])

    def test_prompt_keeps_rules(self):                            # 判讀規則沿用台股：只換三句
        p = U.us_prompt()
        self.assertIn("下修觸發", p); self.assertIn("法人預估", p); self.assertNotIn("4～6 碼台股代號", p)
        self.assertIn("美國上市公司", p)

    def test_backlog_is_flat_rule(self):                         # 12/3 在手訂單金額被判上修，補規則
        p = U.us_prompt()
        self.assertIn("積壓訂單", p); self.assertIn("單獨出現時一律判持平", p)


class Matching(unittest.TestCase):
    def test_title_main(self):
        m, r = M.match("Nvidia's H200 chips helped train a satellite", "Nvidia said. Micron also supplies HBM3E memory.")
        self.assertEqual(m[0], "NVDA"); self.assertIn("MU", m + r)
        self.assertNotIn("MU", m)

    def test_body_only_is_related(self):
        m, r = M.match("Stocks slip as bitcoin falls", "Investors watched Tesla shares drop.")
        self.assertEqual(m, []); self.assertIn("TSLA", r)

    def test_ticker_pattern(self):
        m, _ = M.match("Why shares are surging", "SailPoint (NASDAQ: SAIL) rose. Also (NYSE: JPM) fell.")
        self.assertIn("JPM", m)

    def test_zh_alias_and_cnyes_symbols(self):
        m, _ = M.match("黃仁勳聽證會倒數 輝達走弱", "輝達股價下跌", ["NVDA", "MSTR"])
        self.assertEqual(m[0], "NVDA")

    def test_ambiguous_needs_cue(self):
        self.assertEqual(M.match("Apple pie recipe", "Bake the apple slowly.")[0], [])
        m, _ = M.match("Apple unveils iPhone", "Apple shares rose after the iPhone launch.")
        self.assertEqual(m[0], "AAPL")

    def test_single_letter_ticker_not_matched_loosely(self):
        m, r = M.match("A new plan for V and F", "nothing about companies")
        self.assertEqual(m + r, [])

    def test_product_in_title_main(self):
        m, _ = M.match("Blackwell shipments slip a quarter", "supply chain notes")
        self.assertEqual(m, ["NVDA"])


class Filters(unittest.TestCase):
    def test_skip_reviews(self):
        src = {"skip_title": [r"\breview\b", r"unbox"], "skip_url": ["/reviews/"]}
        self.assertTrue(U.skipped({"title": "RTX 5090 review", "link": "http://a/b"}, src))
        self.assertTrue(U.skipped({"title": "Nvidia earnings", "link": "http://a/reviews/x"}, src))
        self.assertFalse(U.skipped({"title": "Nvidia earnings beat", "link": "http://a/news/x"}, src))

    def test_level(self):
        src = {"caps": "full", "lang": "en"}
        self.assertEqual(U.level_of({"text": "x" * 800, "desc": ""}, src), "full")
        self.assertEqual(U.level_of({"text": "", "desc": "d" * 100}, src), "summary")
        self.assertEqual(U.level_of({"text": "", "desc": ""}, src), "title")
        self.assertEqual(U.level_of({"text": "x" * 900, "desc": "d" * 100}, {"caps": "summary", "lang": "en"}), "summary")   # 摘要來源不可升成全文
        self.assertEqual(U.level_of({"text": "x" * 900, "desc": "d" * 100}, {"caps": "title", "lang": "en"}), "title")


class Dedup(unittest.TestCase):
    def test_same_language_rule(self):
        a = item("1", "Nvidia chips helped train Chinese satellite that Iran used to attack US", level="full")
        b = item("2", "Nvidia chips helped train a Chinese satellite then Iran used it to attack the U.S.", src="Bloomberg", level="summary", pri=4)
        kept, d1, d2 = U.dedup([b, a], FakeAI())
        self.assertEqual(len(kept), 1); self.assertEqual(kept[0]["id"], "1")          # 保留資訊較完整（全文）者
        self.assertEqual(kept[0]["also"][0]["src"], "Bloomberg")

    def test_different_events_not_merged(self):
        a = item("1", "Nvidia posts record quarterly revenue of $57 billion")
        b = item("2", "Nvidia faces House hearing over China chip exports", src="Reuters", level="title", pri=4)
        kept, _, _ = U.dedup([a, b], FakeAI(reply=[]))
        self.assertEqual(len(kept), 2)

    def test_cross_language_via_ai(self):
        a = item("1", "Nvidia lawyer says Alibaba, ByteDance weighed in on H200 China terms", level="full")
        b = item("2", "輝達法務長閉門說明阿里、字節曾對H200銷中條件提意見", src="鉅亨網美股", lang="zh", pri=1)
        kept, d1, d2 = U.dedup([a, b], FakeAI(reply=[{"ids": ["1", "2"]}]))
        self.assertEqual(len(kept), 1); self.assertEqual(d2, 1); self.assertEqual(kept[0]["id"], "2")   # 中文全文、優先度高者留下
        kept, d1, d2 = U.dedup([item("1", "Nvidia lawyer says Alibaba weighed in on H200 terms"), item("2", "輝達法務長說明阿里意見", src="鉅亨網美股", lang="zh", pri=1)], type("A", (), {"ok": False})())
        self.assertEqual(len(kept), 2)                                               # AI 不可用：不做跨語言去重（降級），也不會報錯


class Judge(unittest.TestCase):
    def setUp(self):
        U.MATCH = M

    def test_only_full_judged_rest_unjudged(self):
        full = item("1", "Nvidia raises guidance", level="full")
        summ = item("2", "Nvidia tops estimates", level="summary", src="Bloomberg", pri=4)
        titl = item("3", "Nvidia shares jump", level="title", src="Reuters", pri=4, text="")
        seen = []

        def fake(batch, prov):
            seen.extend(a["id"] for a in batch)
            return [{"id": "A1", "stocks": [{"name": "Nvidia", "code": "NVDA", "dir": "上修", "kind": "事件", "why": "提高財測"},
                                            {"name": "X", "code": "ZZZZ", "dir": "上修", "kind": "事件", "why": "不在名單"}]}], "fake"
        n, why = U.judge_items([full, summ, titl], FakeAI(), prov_fn=fake)
        self.assertEqual(n, 1); self.assertEqual(len(seen), 1)
        self.assertEqual(full["judge"], [{"code": "NVDA", "dir": "上修", "kind": "事件", "why": "提高財測"}])   # 名單外的代號被丟掉
        self.assertNotIn("judge", summ); self.assertNotIn("judge", titl)

    def test_ai_down_all_unjudged(self):
        full = item("1", "Nvidia raises guidance")
        ai = FakeAI(); ai.ok = False; ai.err = "額度用完"
        n, why = U.judge_items([full], ai)
        self.assertEqual(n, 0); self.assertIn("AI", why); self.assertNotIn("judge", full)


class Degrade(unittest.TestCase):
    def test_one_source_failure_does_not_stop_others(self):
        cfg = {"default_age_hours": 48, "sources": [
            {"id": "bad", "name": "壞", "enabled": True, "role": "core", "priority": 1, "method": "boom", "urls": [], "caps": "full", "fetch_body": False},
            {"id": "ok", "name": "好", "enabled": True, "role": "radar", "priority": 4, "method": "fake", "urls": [], "caps": "summary", "fetch_body": False, "lang": "en"}]}
        now = int(time.time())
        U.FETCHERS["boom"] = lambda s: (_ for _ in ()).throw(RuntimeError("連不上"))
        U.FETCHERS["fake"] = lambda s: [{"title": "Nvidia shares jump on AI demand", "link": "http://a/1", "t": now, "desc": "d" * 120},
                                        {"title": "Weather in Paris", "link": "http://a/2", "t": now, "desc": "d" * 120}]
        items, st = U.collect(cfg, M, now)
        self.assertIn("連不上", st["bad"]["error"]); self.assertEqual(st["ok"]["kept"], 1); self.assertEqual(st["ok"]["nomatch"], 1)
        self.assertEqual(items[0]["level"], "summary"); self.assertEqual(items[0]["main"], ["NVDA"])

    def test_save_marks_unjudged(self):
        import tempfile, json
        x = item("1", "Nvidia shares jump", level="title", text="")
        d = U.save(tempfile.mkdtemp(), [x], {}, {})
        self.assertEqual(d["items"][0]["dirs"], {"NVDA": "未判讀"})
        self.assertNotIn("_text", d["items"][0])


if __name__ == "__main__":
    unittest.main()


class RealCases(unittest.TestCase):
    """12/3 實測發現的錯誤，固定成回歸檢查（用的是實際標題的改寫，不含任何美股新聞內容）"""
    def test_constellation_word_not_company(self):
        m, r = M.match("Meta weighs a phone-like device in a hardware constellation", "The constellation of devices built around Muse.")
        self.assertNotIn("CEG", m + r)

    def test_ambiguous_name_in_title_counts(self):
        m, _ = M.match("Meta weighs new device for its hardware lineup", "plans are early")
        self.assertIn("META", m)

    def test_cnyes_tag_needs_real_mentions(self):
        m, r = M.match("ChatGPT paid users top 100 million", "OpenAI said. Apple and Microsoft also have large subscriber bases.", ["AAPL", "MSFT", "GOOGL"])
        self.assertEqual(m, [])

    def test_deal_article_skipped(self):
        src = U.load_cfg()
        t = next(s for s in src["sources"] if s["id"] == "tomshw")
        self.assertTrue(U.skipped({"title": "Buy a Ryzen bundle with 32GB RAM at Newegg", "link": "http://a/b"}, t))
        self.assertFalse(U.skipped({"title": "AMD says memory shortage will cut client volumes", "link": "http://a/b"}, t))

    def test_judge_only_main_codes(self):
        U.MATCH = M
        x = item("1", "Nvidia news"); x["rel"] = ["GOOGL"]
        U.judge_items([x], FakeAI(), prov_fn=lambda b, p: ([{"id": "A1", "stocks": [{"code": "GOOGL", "dir": "持平", "kind": "事件", "why": "x"}, {"code": "NVDA", "dir": "持平", "kind": "事件", "why": "y"}]}], "f"))
        self.assertEqual([j["code"] for j in x["judge"]], ["NVDA"])


class Prod(unittest.TestCase):
    """正式版：只處理新文章，舊文章原樣保留；過 72 小時的丟掉（全用假資料）"""
    def setUp(self):
        self.now = int(time.time())
        self.cfg = {"default_age_hours": 48, "sources": [{"id": "ok", "name": "好", "enabled": True, "role": "radar", "priority": 4, "method": "fake2",
                    "urls": [], "caps": "summary", "fetch_body": False, "lang": "en"}]}
        U.FETCHERS["fake2"] = lambda s: [{"title": "Nvidia shares jump on AI demand", "link": "http://a/1", "t": self.now, "desc": "d" * 120},
                                         {"title": "Micron expands HBM output", "link": "http://a/2", "t": self.now, "desc": "d" * 120}]
        self._ai = U.AI; U.AI = lambda: FakeAI(None)

    def tearDown(self):
        U.AI = self._ai

    def test_first_run_then_second_run_adds_nothing(self):
        d1 = U.run_prod(None, self.now, self.cfg)
        self.assertEqual(d1["new"], 2); self.assertEqual(len(d1["items"]), 2)
        d2 = U.run_prod(d1, self.now, self.cfg)
        self.assertEqual(d2["new"], 0); self.assertEqual(len(d2["items"]), 2)          # 舊的原樣保留、不重複

    def test_redo_no_change_keeps_everything(self):
        d1 = U.run_prod(None, self.now, self.cfg)
        d2 = U.run_prod(d1, self.now, self.cfg, redo=True)
        self.assertEqual(d2["new"], 0); self.assertEqual(sorted(d["id"] for d in d2["items"]), sorted(d["id"] for d in d1["items"]))

    def test_redo_only_replaces_items_with_new_company(self):
        d1 = U.run_prod(None, self.now, self.cfg)
        for d in d1["items"]:
            if d["main"] == ["MU"] or "MU" in d["main"]:
                d["main"] = []; d["rel"] = []                   # 假裝當時比對表還沒有這家公司
        n_old = len(d1["items"])
        d2 = U.run_prod(d1, self.now, self.cfg, redo=True)
        self.assertEqual(d2["new"], 1); self.assertEqual(len(d2["items"]), n_old)

    def test_old_items_dropped_after_72h(self):
        d1 = U.run_prod(None, self.now, self.cfg)
        d2 = U.run_prod(d1, self.now + 73 * 3600, {**self.cfg, "sources": []})
        self.assertEqual(d2["items"], [])


class Mark(unittest.TestCase):
    """使用者 12/3：重複新聞標記要和台股一樣（第一則標首、之後的上修改持平標 NG）"""
    def test_first_and_dup(self):
        now = int(time.time())
        mk = lambda i, t, ti, dr: {"id": i, "t": t, "src": "A", "title": ti, "title_zh": ti, "main": ["NVDA"], "dirs": {"NVDA": dr}}
        pub = U.mark_us([mk("1", now - 7200, "輝達獲得微軟數十億美元新訂單 資料中心需求強勁", "上修"),
                         mk("2", now - 3600, "輝達獲得微軟數十億美元新訂單，資料中心需求強勁", "上修"),
                         mk("3", now, "輝達股價今日小幅整理", "持平"), mk("4", now, "輝達財測 財報說明", "未判讀")])
        m = {d["id"]: d["mk"]["NVDA"] for d in pub}
        self.assertEqual(m["1"]["d"], 1); self.assertEqual(m["1"]["g"], 1); self.assertNotIn("dup", m["1"])
        self.assertEqual(m["2"]["d"], 0); self.assertEqual(m["2"]["dup"], 1); self.assertEqual(m["2"]["g"], 1)
        self.assertEqual(m["3"]["d"], 0); self.assertIsNone(m["4"]["d"])


class Dedup1211(unittest.TestCase):
    """12/11 使用者：同一篇新聞被存很多份（連結的 utm_ 追蹤參數每次不同 → id 不同）。全部用假資料。"""
    def test_tracking_params_do_not_change_id(self):
        a = "https://x.test/news?a=111-222&utm_source=AAA&utm_medium="
        b = "https://x.test/news?a=111-222&utm_source=BBB&utm_medium="
        self.assertEqual(U.make_id(a), U.make_id(b))
        self.assertNotEqual(U.make_id(a), U.make_id("https://x.test/news?a=999-222&utm_source=AAA"))   # 文章編號不同＝不同篇

    def test_dedupe_old_keeps_judged_copy(self):
        mk = lambda i, link, why: {"id": i, "link": link, "src": "S", "title": "T", "t": 100, "judge": [{"why": why}] if why else []}
        old = [mk("1", "https://x.test/n?a=1&utm_source=A", ""), mk("2", "https://x.test/n?a=1&utm_source=B", "有判讀"), {**mk("3", "https://x.test/n?a=2", ""), "title": "另一篇"}]
        out = U.dedupe_old(old)
        self.assertEqual([d["id"] for d in out], ["2", "3"])

    def test_dedupe_same_title_same_time(self):
        mk = lambda i, link: {"id": i, "link": link, "src": "S", "title": "同標題", "t": 5, "judge": []}
        self.assertEqual(len(U.dedupe_old([mk("1", "https://a.test/1"), mk("2", "https://a.test/2")])), 1)
