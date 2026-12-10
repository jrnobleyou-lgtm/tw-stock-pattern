"""12/10 大盤週月 KD＋Telegram 引用框版面（node 假資料檢查）"""
import os, subprocess, unittest
HERE = os.path.dirname(__file__)

class KdReport(unittest.TestCase):
    def test_kd_report(self):
        r = subprocess.run(["node", os.path.join(HERE, "kd_report_check.mjs")], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

if __name__ == "__main__":
    unittest.main()
