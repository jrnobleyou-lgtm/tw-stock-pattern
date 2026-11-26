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


if __name__ == "__main__":
    unittest.main()
