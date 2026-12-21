"""研究快照外洩檢查（12/21）：用「假機密＋假美股資料」當標記，檢查公開輸出、日誌、打包內容與工作流程設定。
標記是假的字串（見 research_fixtures）：只要它們出現在不該出現的地方就是外洩。新增 API 路由字串本身不算外洩（我們找的是標記，不是路由名）。"""
import ast, glob, json, os, re, shutil, subprocess, sys, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(HERE))
import research_fixtures as F

MARKS = [F.FAKE_US_MARK, F.FAKE_US_GROUP, F.FAKE_TOKEN]
SNAP = os.path.join(ROOT, "scripts", "research_snapshot.py")

def run(*args, env_extra=None):
    env = {**os.environ, **(env_extra or {})}
    r = subprocess.run([sys.executable, SNAP, *args], capture_output=True, text=True, env=env, cwd=ROOT)
    return r.returncode, r.stdout + r.stderr

def rd(p):
    try:
        with open(p, encoding="utf-8", errors="ignore") as f: return f.read()
    except OSError:
        return ""

def tree_text(folder):
    out = []
    for dp, _, fs in os.walk(folder):
        for f in fs:
            out.append(rd(os.path.join(dp, f)))
    return "\n".join(out)

def git_state():
    return subprocess.run(["git", "status", "--porcelain"], capture_output=True, text=True, cwd=ROOT).stdout

class TestLeak(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.mkdtemp()
        self.kv = os.path.join(self.td, "kv")
        self.us_js = os.path.join(self.td, "us.js"); F.write_data_js(self.us_js, F.edge_data("us"))
        self.rot = os.path.join(self.td, "rot.json"); self._w(self.rot, json.dumps(F.fake_rot(), ensure_ascii=False))
        self.csv = os.path.join(self.td, "csv")
        us = [f"{F.FAKE_US_MARK}{i:04d}" for i in range(100)]
        F.write_csv_folder(self.csv, [f"T{i:04d}" for i in range(100)], us)

    def _w(self, p, t):
        with open(p, "w", encoding="utf-8") as f: f.write(t)

    def tearDown(self): shutil.rmtree(self.td, ignore_errors=True)

    def test_commands_print_no_marked_content(self):
        before = git_state()
        outs = []
        outs.append(run("us", "--data", self.us_js, "--store", "dir:" + self.kv, env_extra={"RESEARCH_KEY": F.FAKE_TOKEN, "INGEST_KEY": F.FAKE_TOKEN}))
        outs.append(run("us", "--data", self.us_js, "--store", "dir:" + self.kv))                                   # 重跑（不重寫）
        outs.append(run("rot", "--rot-file", self.rot, "--store", "dir:" + self.kv))
        outs.append(run("map", "--csv", self.csv, "--store", "dir:" + self.kv))
        outs.append(run("verify", "--market", "us", "--store", "dir:" + self.kv)); outs.append(run("repair", "--market", "us", "--store", "dir:" + self.kv))
        outs.append(run("us", "--data", os.path.join(self.td, "missing.js"), "--store", "dir:" + self.kv))             # 失敗路徑
        self._w(os.path.join(self.td, "bad.js"), "window.DATA={\"asof\":\"2026-12-18\"," + F.FAKE_US_MARK + "}")
        outs.append(run("us", "--data", os.path.join(self.td, "bad.js"), "--store", "dir:" + self.kv))                # 壞檔：例外訊息不可帶內容
        for rc, text in outs:
            for m in MARKS: self.assertNotIn(m, text, "指令輸出外洩了標記：" + m)
            self.assertLess(len(text), 400)                                                                          # 只印簡短成功／失敗
        self.assertEqual([o[0] for o in outs[:6]], [0] * 6); self.assertEqual([o[0] for o in outs[6:]], [1, 1])
        self.assertEqual(git_state(), before, "快照不可在專案資料夾留下任何檔案")
        private = tree_text(self.kv)
        for m in (F.FAKE_US_MARK, F.FAKE_US_GROUP): self.assertIn(m, private, "測試無效：私人儲存區裡本來就該有標記")      # 確認標記真的有走過整條流程

    def test_public_bundle_and_repo_have_no_marks(self):
        run("us", "--data", self.us_js, "--store", "dir:" + self.kv)
        pub = os.path.join(self.td, "pub"); shutil.copytree(os.path.join(ROOT, "site"), pub, ignore=shutil.ignore_patterns("us", "admin", "*.webp", "*.png", "*.jpg"))   # 同 update.yml 發布前複製 site/
        text = tree_text(pub)
        for m in MARKS: self.assertNotIn(m, text)
        tracked = subprocess.run(["git", "ls-files"], capture_output=True, text=True, cwd=ROOT).stdout.split("\n")
        for f in tracked:
            if not f or f.startswith("scripts/tests/") or not os.path.isfile(os.path.join(ROOT, f)) or f.endswith((".webp", ".png", ".jpg", ".gz", ".ico")): continue
            body = rd(os.path.join(ROOT, f))
            for m in (F.FAKE_TOKEN, F.FAKE_US_MARK): self.assertNotIn(m, body, f + " 含測試標記")

    def test_worker_never_echoes_or_logs_token(self):
        if not shutil.which("node"): self.skipTest("沒有 node")
        r = subprocess.run(["node", os.path.join(HERE, "research_api_check.js")], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        for m in MARKS: self.assertNotIn(m, r.stdout + r.stderr)
        w = rd(os.path.join(ROOT, "site", "worker.js"))
        for m in MARKS: self.assertNotIn(m, w)
        self.assertNotRegex(w, r"RESEARCH_KEY\s*=\s*[\"'][^\"']{8,}", "Token 不可寫死在程式裡")

    def test_workflow_steps_are_quiet_and_do_not_upload_artifacts(self):
        for f, quiet in ((".github/workflows/us.yml", True), (".github/workflows/update.yml", False)):
            text = rd(os.path.join(ROOT, f))
            steps = re.split(r"\n      - name:", text)
            mine = [s for s in steps if "research_snapshot.py" in s]
            self.assertEqual(len(mine), 1, f + " 應該剛好一個快照步驟")
            self.assertNotIn("upload-artifact", mine[0]); self.assertIn("continue-on-error: true", mine[0])          # 失敗不影響其他
            if quiet: self.assertIn("bash scripts/quiet.sh python3 scripts/research_snapshot.py", mine[0])           # 美股：輸出全丟掉
            self.assertIn("--store ingest", mine[0])
            if quiet: self.assertTrue(all("quiet.sh" in x for x in steps if "research" in x.lower()), "us.yml 所有含 research 的步驟都必須經過 quiet.sh")
            self.assertNotIn("secrets.", mine[0])                                                                      # 快照步驟不需要任何金鑰

    def test_only_safe_prints_in_research_scripts(self):
        """研究腳本裡每個 print 只能印固定句子與計數／結果代碼，不能印資料變數。"""
        allowed = {"args", "res", "store", "probs", "type", "e", "a", "len", "str"}
        for f in ("research_snapshot.py", "research_groups.py", "research_store.py"):
            tree = ast.parse(rd(os.path.join(ROOT, "scripts", f)))
            for node in ast.walk(tree):
                if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "print":
                    names = {n.id for n in ast.walk(node) if isinstance(n, ast.Name)} - {"print"}
                    self.assertLessEqual(names, allowed, f"{f} 第 {node.lineno} 行 print 了資料變數：{names - allowed}")
                    if f != "research_snapshot.py": self.fail(f + " 不該有 print")

    def test_ignore_local_output_dir(self):
        self.assertIn("research_out/", rd(os.path.join(ROOT, ".gitignore")))

if __name__ == "__main__":
    unittest.main()
