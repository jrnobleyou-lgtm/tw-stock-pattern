"""防呆 Hook（scripts/hooks/guard_push_main.py）：沒有標記擋、盤中擋、其他放行。用環境變數 GUARD_NOW 指定時間。"""
import json, os, subprocess, sys, unittest

HOOK = os.path.join(os.path.dirname(os.path.dirname(__file__)), "hooks", "guard_push_main.py")
MARK, OVER = "/tmp/claude-push-main-ok", "/tmp/claude-push-main-intraday-ok"


def run(cmd, now):
    env = {**os.environ, "GUARD_NOW": now}
    return subprocess.run([sys.executable, HOOK], input=json.dumps({"tool_input": {"command": cmd}}), capture_output=True, text=True, env=env).returncode


class TestGuard(unittest.TestCase):
    def setUp(self):
        self.keep = {p: os.path.exists(p) for p in (MARK, OVER)}
        for p in (MARK, OVER):
            if os.path.exists(p): os.remove(p)

    def tearDown(self):
        for p in (MARK, OVER):
            if os.path.exists(p): os.remove(p)
            if self.keep[p]: open(p, "w").close()

    def test_no_mark_blocks(self):
        self.assertEqual(run("git push origin HEAD:main", "2026-12-12T10:00"), 2)

    def test_mark_allows_off_hours_and_is_one_shot(self):
        open(MARK, "w").close()
        self.assertEqual(run("git push origin HEAD:main", "2026-12-10T20:00"), 0)
        self.assertEqual(run("git push origin HEAD:main", "2026-12-10T20:00"), 2)

    def test_intraday_blocks_even_with_mark(self):
        open(MARK, "w").close()
        self.assertEqual(run("git push origin HEAD:main", "2026-12-10T10:00"), 2)       # 週四 10:00
        self.assertTrue(os.path.exists(MARK))                                           # 沒消耗標記

    def test_intraday_override(self):
        open(MARK, "w").close(); open(OVER, "w").close()
        self.assertEqual(run("git push origin HEAD:main", "2026-12-10T10:00"), 0)

    def test_intraday_override_expires(self):
        open(MARK, "w").close(); open(OVER, "w").close()
        old = os.path.getmtime(OVER) - 3600; os.utime(OVER, (old, old))                  # 1 小時前建的例外標記已過期
        self.assertEqual(run("git push origin HEAD:main", "2026-12-10T10:00"), 2)

    def test_weekend_and_edges_allowed(self):
        for t in ("2026-12-12T10:00", "2026-12-10T08:49", "2026-12-10T13:50"):
            open(MARK, "w").close()
            self.assertEqual(run("git push origin HEAD:main", t), 0, t)

    def test_other_commands_pass(self):
        self.assertEqual(run("git push -u origin claude/x", "2026-12-10T10:00"), 0)
        self.assertEqual(run("ls", "2026-12-10T10:00"), 0)

if __name__ == "__main__":
    unittest.main()
