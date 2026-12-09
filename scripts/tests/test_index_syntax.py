"""12/10 Opus 建議：site/index.html 內嵌的 JavaScript 不能有語法錯誤（盤中循環與發布前都會跑固定檢查，改壞的網頁不會上線）。沒有 node 就略過。"""
import os, re, shutil, subprocess, tempfile, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

class TestIndexSyntax(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "沒有 node")
    def test_inline_scripts_parse(self):
        html = open(os.path.join(ROOT, "site", "index.html"), encoding="utf-8").read()
        blocks = [b for b in re.findall(r"<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>", html, re.S) if b.strip()]
        self.assertTrue(blocks, "找不到內嵌的程式")
        for i, b in enumerate(blocks):
            with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as f:
                f.write(b); name = f.name
            try:
                r = subprocess.run(["node", "--check", name], capture_output=True, text=True)
                self.assertEqual(r.returncode, 0, f"第 {i + 1} 段內嵌程式語法錯誤：\n" + r.stderr[:500])
            finally:
                os.unlink(name)

if __name__ == "__main__":
    unittest.main()
