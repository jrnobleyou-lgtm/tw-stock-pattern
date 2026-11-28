"""機器人大盤走勢（site/worker.js 的 botTrend／botIdx／botWeek）固定檢查：假 K 線階段判斷＋禁用預測字眼。需要 node，沒有就略過。"""
import os, shutil, subprocess, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class BotTrend(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "沒有 node")
    def test_trend(self):
        r = subprocess.run(["node", os.path.join(ROOT, "scripts", "tests", "bot_trend_check.mjs")], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
