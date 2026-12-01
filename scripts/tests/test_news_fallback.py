import sys, os, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__))))
import news


class FallbackTest(unittest.TestCase):
    def setUp(self):
        self.calls = []
        self.o_call, self.o_sleep = news.call, news.time.sleep
        news.time.sleep = lambda s: None

    def tearDown(self):
        news.call, news.time.sleep = self.o_call, self.o_sleep

    def run_judge(self, behave):
        def fake(url, key, model, body):
            self.calls.append(model)
            return behave(model)
        news.call = fake
        prov = [("Gemini", "u", "k", "lite"), ("Gemini", "u", "k", "flash")]
        batch = [{"id": "1", "src": "x", "title": "t", "text": "x"}]
        try:
            r = news.judge(batch, prov)
        except news.Quota as e:
            r = e
        return r, prov

    def test_lite_busy_then_flash_ok(self):
        def b(m):
            if m == "lite": raise news.Busy("503")
            return [{"id": "1"}]
        r, prov = self.run_judge(b)
        self.assertEqual(r[1], "Gemini flash"); self.assertEqual(len(prov), 2)    # lite 沒被排除

    def test_both_busy_returns_to_lite_then_gives_up(self):
        def b(m): raise news.Busy("503")
        r, prov = self.run_judge(b)
        self.assertIsInstance(r, news.Quota); self.assertFalse(r.real)
        self.assertEqual(self.calls[0], "lite"); self.assertIn("flash", self.calls); self.assertEqual(self.calls[-1], "lite")
        self.assertEqual(len(prov), 2)

    def test_quota_removes_model(self):
        def b(m):
            if m == "lite": raise news.Quota("429")
            return [{"id": "1"}]
        r, prov = self.run_judge(b)
        self.assertEqual(r[1], "Gemini flash"); self.assertEqual([p[3] for p in prov], ["flash"])



class KeyRotationTest(unittest.TestCase):
    def setUp(self):
        self.o_call, self.o_sleep, self.o_lm = news.call, news.time.sleep, news.list_models
        self.sleeps = []
        news.time.sleep = lambda s: self.sleeps.append(s)
        news.list_models = lambda k: []
        self.env = {k: os.environ.get(k) for k in ("GEMINI_API_KEY", "GEMINI_API_KEY_2", "GEMINI_API_KEY_3", "CI")}

    def tearDown(self):
        news.call, news.time.sleep, news.list_models = self.o_call, self.o_sleep, self.o_lm
        for k, v in self.env.items():
            if v is None: os.environ.pop(k, None)
            else: os.environ[k] = v

    def test_providers_reads_backup_keys(self):
        os.environ["GEMINI_API_KEY"], os.environ["GEMINI_API_KEY_2"] = "a", "b"
        os.environ.pop("GEMINI_API_KEY_3", None)
        ks = [p[2] for p in news.providers()]
        self.assertEqual(ks[0], "a"); self.assertIn("b", ks); self.assertEqual(len(set(ks)), 2)

    def test_daily_quota_switches_key_without_waiting(self):
        used = []
        def fake(url, key, model, body):
            used.append(key)
            if key == "k1":
                q = news.Quota("per day"); q.daily = True; raise q
            return [{"id": "1"}]
        news.call = fake
        prov = [("Gemini", "u", "k1", "lite"), ("Gemini#2", "u", "k2", "lite")]
        r = news.judge([{"id": "1", "src": "x", "title": "t", "text": "x"}], prov)
        self.assertEqual(r[1], "Gemini#2 lite"); self.assertEqual(used, ["k1", "k2"])
        self.assertEqual(self.sleeps, [])                      # 每日額度用完不該等 50 秒
        self.assertEqual([p[2] for p in prov], ["k2"])         # 用完的第 1 把本輪排除

    def test_minute_limit_still_waits(self):
        n = {"c": 0}
        def fake(url, key, model, body):
            n["c"] += 1
            if n["c"] == 1: raise news.Quota("429 per minute")
            return [{"id": "1"}]
        news.call = fake
        r = news.judge([{"id": "1", "src": "x", "title": "t", "text": "x"}], [("Gemini", "u", "k1", "lite")])
        self.assertEqual(r[1], "Gemini lite"); self.assertEqual(self.sleeps, [news.WAIT_429])


if __name__ == "__main__":
    unittest.main()
