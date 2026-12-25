"""補歷史法人（scripts/research/fm_inst.py）：換算、核對、中斷續抓、被拒絕就停。假資料，不連網"""
import io, json, os, sys, tempfile, unittest, contextlib
from unittest import mock
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [R, os.path.join(R, "research")]
import fm_inst as F, revenue


DS = [f"2026-12-{i:02d}" for i in range(13, 25)]


def row(name, buy, sell, d="2026-12-24"): return {"date": d, "name": name, "buy": buy, "sell": sell}


class T(unittest.TestCase):
    def test_convert(self):
        r = [row("Foreign_Investor", 5000, 1000), row("Foreign_Dealer_Self", 1600, 0), row("Investment_Trust", 0, 2000), row("Dealer_self", 1000, 0), row("Dealer_Hedging", 0, 3000)]
        self.assertEqual(F.convert(r), {"2026-12-24": [6, -2, -2]}); self.assertEqual(F.convert([]), {})
        with self.assertRaises(KeyError): F.convert([row("沒看過", 1, 0)])

    def test_compare(self):
        ds = [f"2026-12-{i:02d}" for i in range(1, 13)]; off = {d: {"1": [50, 0, 0]} for d in ds}; vol = {"1": {d: 1000 for d in ds}}
        self.assertEqual(F.compare("1", {d: [50, 4, 99] for d in ds}, off, vol), (0, 3), "差 0.4 個百分點算符合，自營不比")
        self.assertEqual(F.compare("1", {d: [50, 6, 0] for d in ds}, off, vol), (3, 3)); self.assertEqual(F.compare("2", {d: [1, 1, 1] for d in ds}, off, vol), (0, 0))

    def go(self, out, ok, val=6):
        def loop(todo, url, handle):
            got = [c for c in todo if ok(c)]
            for c in got: handle(c, [row("Foreign_Investor", val * 1000, 0, d) for d in DS])
            return len(got)
        b = io.StringIO()
        with mock.patch.object(F, "codes", lambda: list("ABCDE")), mock.patch.object(F, "official", lambda: {d: {c: [6, 0, 0] for c in "ABCDE"} for d in DS}), mock.patch.object(F, "volume", lambda m: {c: {d: 1000 for d in DS} for c in "ABCDE"}), \
                mock.patch.object(revenue, "fm_loop", loop), mock.patch.dict(os.environ, {"FM_KEY": "secret-x"}), mock.patch("urllib.request.install_opener"), contextlib.redirect_stdout(b):
            r = F.main(out, 3, "2025-01-01")
        self.assertNotIn("secret-x", b.getvalue()); return r

    def test_resume(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(self.go(d, lambda c: c != "B"), 0); self.assertEqual(sorted(os.listdir(d)), ["A.json", "C.json"])
            self.assertEqual(self.go(d, lambda c: True), 9); self.assertEqual(len(os.listdir(d)), 5); self.assertEqual(self.go(d, lambda c: True), 9)
            self.assertEqual(json.load(open(os.path.join(d, "A.json"))), {d: [6, 0, 0] for d in DS})

    def test_stop(self):
        with tempfile.TemporaryDirectory() as d: self.assertEqual(self.go(d, lambda c: False), 2, "全被拒絕要停")
        with tempfile.TemporaryDirectory() as d: self.assertEqual(self.go(d, lambda c: True, 99), 2, "和官方對不上要停")


if __name__ == "__main__": unittest.main()
