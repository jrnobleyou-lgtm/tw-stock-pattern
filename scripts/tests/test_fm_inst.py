"""補歷史法人（scripts/research/fm_inst.py）：換算、核對、中斷續抓、被拒絕就停。假資料，不連網"""
import io, json, os, sys, tempfile, unittest, contextlib
from unittest import mock
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [R, os.path.join(R, "research")]
import fm_inst as F, revenue


def row(name, buy, sell, d="2026-12-24"): return {"date": d, "name": name, "buy": buy, "sell": sell}


class T(unittest.TestCase):
    def test_convert(self):
        r = [row("Foreign_Investor", 5000, 1000), row("Foreign_Dealer_Self", 1600, 0), row("Investment_Trust", 0, 2000), row("Dealer_self", 1000, 0), row("Dealer_Hedging", 0, 3000)]
        self.assertEqual(F.convert(r), {"2026-12-24": [6, -2, -2]}); self.assertEqual(F.convert([]), {})
        with self.assertRaises(KeyError): F.convert([row("沒看過", 1, 0)])

    def test_compare(self):
        off = {"2026-12-24": {"1": [6, -2, 0]}, "2026-12-23": {"1": [50, 0, 0]}}
        self.assertEqual(F.compare("1", {"2026-12-24": [7, -2, 9], "2026-12-23": [10, 0, 0], "2026-12-22": [1, 1, 1]}, off), (1, 2))

    def go(self, out, ok, val=6):
        def loop(todo, url, handle):
            got = [c for c in todo if ok(c)]
            for c in got: handle(c, [row("Foreign_Investor", val * 1000, 0)])
            return len(got)
        b = io.StringIO()
        with mock.patch.object(F, "codes", lambda: list("ABCDE")), mock.patch.object(F, "official", lambda: {"2026-12-24": {c: [6, 0, 0] for c in "ABCDE"}}), \
                mock.patch.object(revenue, "fm_loop", loop), mock.patch.dict(os.environ, {"FM_KEY": "secret-x"}), mock.patch("urllib.request.install_opener"), contextlib.redirect_stdout(b):
            r = F.main(out, 3, "2025-01-01")
        self.assertNotIn("secret-x", b.getvalue()); return r

    def test_resume(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(self.go(d, lambda c: c != "B"), 0); self.assertEqual(sorted(os.listdir(d)), ["A.json", "C.json"])
            self.assertEqual(self.go(d, lambda c: True), 9); self.assertEqual(len(os.listdir(d)), 5); self.assertEqual(self.go(d, lambda c: True), 9)
            self.assertEqual(json.load(open(os.path.join(d, "A.json"))), {"2026-12-24": [6, 0, 0]})

    def test_stop(self):
        with tempfile.TemporaryDirectory() as d: self.assertEqual(self.go(d, lambda c: False), 2, "全被拒絕要停")
        with tempfile.TemporaryDirectory() as d: self.assertEqual(self.go(d, lambda c: True, 99), 2, "和官方對不上要停")


if __name__ == "__main__": unittest.main()
