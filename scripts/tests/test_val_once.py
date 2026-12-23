"""12/23 本益比盤中只抓一次：同一天剛存好的完整檔才沿用，其他情況一律照舊去抓。"""
import json, os, sys, tempfile, time, unittest
from unittest import mock
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import analyze as A


class ValOnce(unittest.TestCase):
    def run_case(self, n, live, age=0, raw=None):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(A, "ROOT", d):
            if n is not None:
                os.makedirs(os.path.join(d, "site", "cache"))
                p = os.path.join(d, "site", "cache", "val.json")
                with open(p, "w", encoding="utf-8") as f:
                    f.write(raw or json.dumps({"date": "2026-12-22", "m": {str(i): [1, 1, 1, ""] for i in range(n)}}))
                t = time.time() - age; os.utime(p, (t, t))
            return A.val_same_run(live)

    def test_all(self):
        today = time.strftime("%Y-%m-%d", time.gmtime(time.time() + 8 * 3600))
        self.assertEqual(len(self.run_case(1900, today)["m"]), 1900)       # 盤中、今天、完整 → 沿用
        self.assertIsNone(self.run_case(1900, None))                       # 不是盤中（收盤後更新）→ 重抓
        self.assertIsNone(self.run_case(1000, today))                      # 只抓到上市 → 下一輪再抓
        self.assertIsNone(self.run_case(1900, today, age=86400))           # 昨天的檔 → 重抓
        self.assertIsNone(self.run_case(None, today))                      # 沒有檔 → 抓
        self.assertIsNone(self.run_case(1, today, raw="壞掉"))             # 檔案壞掉 → 抓


if __name__ == "__main__":
    unittest.main()
