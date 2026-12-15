"""12/15 電金強弱翻色試跑：日報小段與第 14 天提醒（node 假資料檢查）"""
import os, subprocess, unittest
HERE = os.path.dirname(__file__)

class TxhSignalReport(unittest.TestCase):
    def test_report(self):
        r = subprocess.run(["node", os.path.join(HERE, "txh_signal_report_check.mjs")], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

if __name__ == "__main__":
    unittest.main()
