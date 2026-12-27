"""12/27 寫入額度用完／恢復通知（node 假資料檢查）"""
import os, subprocess, unittest
HERE = os.path.dirname(__file__)

class Kvq(unittest.TestCase):
    def test_kvq(self):
        r = subprocess.run(["node", os.path.join(HERE, "kvq_check.mjs")], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

if __name__ == "__main__":
    unittest.main()
