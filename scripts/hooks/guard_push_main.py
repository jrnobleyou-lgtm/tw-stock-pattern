#!/usr/bin/env python3
"""PreToolUse 防呆（使用者 11/30 同意）：沒有使用者說「可以推」的標記，就擋下推 main。
流程：使用者回「可以推」→ 我執行 `touch /tmp/claude-push-main-ok` → 推 main 時這支放行並刪掉標記（一次有效）。
只看 Bash 指令裡的 `git push ... main`（含 HEAD:main、origin main、refs/heads/main）；其他指令一律放行。純標準函式庫。"""
import json, os, re, sys

MARK = "/tmp/claude-push-main-ok"
try:
    cmd = (json.load(sys.stdin).get("tool_input") or {}).get("command") or ""
except Exception:
    sys.exit(0)
# 每個 git push 片段（到分號／&&／||／換行為止）
for seg in re.findall(r"git\s+(?:-C\s+\S+\s+)?push\b[^;&|\n]*", cmd):
    if re.search(r"(?:^|[\s:/])main(?:\s|$)", seg + " "):
        if os.path.exists(MARK):
            try:
                os.remove(MARK)
            except OSError:
                pass
            sys.exit(0)
        sys.stderr.write("已擋下：推 main 需要使用者先說「可以推」。使用者同意後，先執行 touch /tmp/claude-push-main-ok 再推（一次有效）。\n")
        sys.exit(2)
sys.exit(0)
