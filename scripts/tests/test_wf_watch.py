"""12/25 排程失敗叫醒 Claude（node 假資料檢查）"""
import os, subprocess, unittest
HERE = os.path.dirname(__file__)

class WfWatch(unittest.TestCase):
    def test_wf_watch(self):
        r = subprocess.run(["node", os.path.join(HERE, "wf_watch_check.mjs")], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

if __name__ == "__main__":
    unittest.main()
