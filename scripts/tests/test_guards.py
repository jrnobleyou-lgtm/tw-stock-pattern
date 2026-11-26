"""11/26 Opus 架構檢查後補的檢查：發布前資料檢查、GitHub 身分憑證小工具、盤中循環腳本語法。"""
import json, os, subprocess, sys, tempfile, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "scripts"))


class OidcTest(unittest.TestCase):
    def test_no_env_returns_empty(self):
        import oidc
        for k in ("ACTIONS_ID_TOKEN_REQUEST_URL", "ACTIONS_ID_TOKEN_REQUEST_TOKEN"):
            os.environ.pop(k, None)
        self.assertEqual(oidc.auth_headers(), {})


class CheckOutputTest(unittest.TestCase):
    def run_check(self, stocks, asof):
        d = tempfile.mkdtemp()
        open(os.path.join(d, "data.js"), "w", encoding="utf-8").write("window.DATA=" + json.dumps({"stocks": {str(i): {} for i in range(stocks)}, "asof": asof}) + ";")
        return subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "check_output.py"), d], capture_output=True, text=True).returncode

    def test_tiny_output_fails(self):
        self.assertEqual(self.run_check(10, "2099-01-01"), 1)      # 股票數遠低於門檻


class LoopScriptTest(unittest.TestCase):
    def test_bash_syntax(self):
        r = subprocess.run(["bash", "-n", os.path.join(ROOT, "scripts", "intraday_loop.sh")], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)


if __name__ == "__main__":
    unittest.main()
