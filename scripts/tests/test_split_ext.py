"""盤前／盤後框算法（site/worker.js 的 splitExt）固定檢查：呼叫 split_ext_check.mjs（假資料）。"""
import os, shutil, subprocess, unittest


class SplitExt(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "沒有 node")
    def test_split_ext(self):
        r = subprocess.run(["node", os.path.join(os.path.dirname(os.path.abspath(__file__)), "split_ext_check.mjs")], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
