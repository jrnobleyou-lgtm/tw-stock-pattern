"""小助手 5 日強勢族群固定檢查（需要已跑過 analyze.py all 產生 site/data.js，沒有就略過）"""
import os, subprocess, unittest
HERE = os.path.dirname(__file__)
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))


class BotG5(unittest.TestCase):
    def test_g5(self):
        if not os.path.exists(os.path.join(ROOT, "site", "data.js")):
            self.skipTest("沒有 site/data.js")
        r = subprocess.run(["node", os.path.join(HERE, "bot_g5_check.mjs")], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
