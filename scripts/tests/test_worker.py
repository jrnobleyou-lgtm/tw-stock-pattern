"""Worker 固定檢查：呼叫 node scripts/tests/worker_check.js（沒有 node 就略過）。"""
import os, re, shutil, subprocess, unittest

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
    def test_live_collector(self):
        """12/25：登入版即時價——整個交易日快轉、被拒絕就停、訪客拿不到"""
        ps = [subprocess.Popen(["node", os.path.join(os.path.dirname(__file__), "live_check.js"), f"{i}/6"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) for i in range(6)]      # 分 6 份同時跑
        out = [p.communicate()[0] for p in ps]
        self.assertTrue(all(p.returncode == 0 for p in ps), "\n".join(out)); self.assertGreaterEqual(sum(int(re.search(r"(\d+) 組通過", o).group(1)) for o in out), 21)
    @unittest.skipUnless(shutil.which("node"), "沒有 node")
    def test_live_front(self):
        """12/25：網頁套用即時價的條件，算法和後端一致"""
        r = subprocess.run(["node", os.path.join(os.path.dirname(__file__), "live_front_check.js")], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
    @unittest.skipUnless(shutil.which("node"), "沒有 node")
    def test_tx_breaker(self):
        """台指期：訪客一律備援；登入先問主來源，連不上時 5 分鐘內直接用備援"""
        r = subprocess.run(["node", os.path.join(os.path.dirname(__file__), "tx_check.js")], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

if __name__ == "__main__":
    unittest.main()
