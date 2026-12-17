"""12/17 早盤五國聰明錢通知（node 假資料檢查）"""
import os, subprocess, unittest
HERE = os.path.dirname(__file__)

class RotMorning(unittest.TestCase):
    def test_rot_morning(self):
        r = subprocess.run(["node", os.path.join(HERE, "rot_morning_check.mjs")], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

if __name__ == "__main__":
    unittest.main()
