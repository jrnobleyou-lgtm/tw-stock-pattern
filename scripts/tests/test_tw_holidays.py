"""12/25 台股休市日：官方表的解析（scripts/tw_holidays.py）＋Worker 的判斷（node 假資料）"""
import contextlib, io, json, os, subprocess, sys, tempfile, unittest
from unittest import mock
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
import tw_holidays as H


class T(unittest.TestCase):
    def test_parse(self):
        r = [{"Name": "中華民國開國紀念日", "Date": "1160101"}, {"Name": "國曆新年開始交易日", "Date": "1160104"}, {"Name": "農曆春節前最後交易日", "Date": "1160201"}, {"Name": "市場無交易，僅辦理結算交割作業。", "Date": "1160202"}, {"Name": "國慶日", "Date": "1161010"}, {"Name": "壞掉", "Date": "x"}]
        self.assertEqual(H.parse(r), {"2027-01-01": "元旦", "2027-02-02": "春節前封關", "2027-10-10": "國慶日"}, "開始交易／最後交易那天有開盤")

    def test_run_keeps_old(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(H, "OUT", os.path.join(d, "h.json")), contextlib.redirect_stdout(io.StringIO()):
            rows = [{"Name": "國慶日", "Date": f"11601{i:02d}"} for i in range(1, 13)]
            with open(H.OUT, "w") as f: json.dump({"2026-12-25": "行憲紀念日"}, f)
            self.assertTrue(H.run(lambda: rows))
            with open(H.OUT) as f: m = json.load(f)
            self.assertEqual((len(m), m["2026-12-25"]), (13, "行憲紀念日"))
            self.assertFalse(H.run(lambda: rows[:3])); self.assertFalse(H.run(lambda: 1 / 0))
            with open(H.OUT) as f: self.assertEqual(json.load(f), m, "抓不到或不完整不可動到舊的")

    def test_worker(self):
        r = subprocess.run(["node", os.path.join(HERE, "tw_hol_check.mjs")], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


if __name__ == "__main__": unittest.main()
