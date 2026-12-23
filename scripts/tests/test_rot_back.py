"""12/23 五國聰明錢大卡盤中狀態（node 假資料檢查）"""
import os, subprocess, unittest
HERE = os.path.dirname(__file__)

class RotBack(unittest.TestCase):
    def test_rot_live(self):
        r = subprocess.run(["node", os.path.join(HERE, "rot_back_check.mjs")], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

if __name__ == "__main__":
    unittest.main()
