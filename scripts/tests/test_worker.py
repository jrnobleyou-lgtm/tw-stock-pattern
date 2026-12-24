"""Worker 固定檢查：呼叫 node scripts/tests/worker_check.js（沒有 node 就略過）。"""
import os, shutil, subprocess, unittest

class TestWorker(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "沒有 node")
    def test_worker(self):
        r = subprocess.run(["node", os.path.join(os.path.dirname(__file__), "worker_check.js")], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
    @unittest.skipUnless(shutil.which("node"), "沒有 node")
    def test_admin_routes_locked(self):
        """12/10：每個管理者專用的 API／頁面，沒登入一律被擋（美股資料不外露）"""
        r = subprocess.run(["node", os.path.join(os.path.dirname(__file__), "worker_auth_check.js")], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
    @unittest.skipUnless(shutil.which("node"), "沒有 node")
    def test_sum_cache(self):
        """12/24：即時 AI 摘要留 7 天、有新消息才重寫、失敗先給舊的"""
        r = subprocess.run(["node", os.path.join(os.path.dirname(__file__), "sum_check.js")], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
    @unittest.skipUnless(shutil.which("node"), "沒有 node")
    def test_tx_breaker(self):
        """12/24：期交所連不上時直接用備援，不重複白等"""
        r = subprocess.run(["node", os.path.join(os.path.dirname(__file__), "tx_check.js")], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

if __name__ == "__main__":
    unittest.main()
