"""12/23 主來源不通時，盤中不等 ETF 即時報價；今天抓到過的價留著"""
import json, os, sys, tempfile, unittest
from unittest import mock
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import etf

class EtfSkip(unittest.TestCase):
    def run_live(self, date):
        with tempfile.TemporaryDirectory() as td:
            os.makedirs(os.path.join(td, "data")); p = os.path.join(td, "data", "etf_live.json")
            if date: json.dump({"date": date, "hms": "10:00", "q": {}}, open(p, "w"))
            with mock.patch.object(etf, "ROOT", td), mock.patch.object(etf, "load_down", return_value=True), mock.patch.object(etf, "tw_today", return_value="2026-12-23"), \
                 mock.patch.dict(os.environ, {"SITE_URL": "https://x.test"}), mock.patch.object(etf.urllib.request, "urlopen", side_effect=AssertionError("不該連網")), mock.patch("builtins.print"):
                etf.live()
            return os.path.exists(p)
    def test_skip(self):
        self.assertTrue(self.run_live("2026-12-23")); self.assertFalse(self.run_live("2026-12-22")); self.assertFalse(self.run_live(None))

if __name__ == "__main__":
    unittest.main()
