#!/usr/bin/env python3
"""PreToolUse 防呆（使用者 11/30 同意）：沒有使用者說「可以推」的標記，就擋下推 main。
流程：使用者回「可以推」→ 我執行 `touch /tmp/claude-push-main-ok` → 推 main 時這支放行並刪掉標記（一次有效）。
只看 Bash 指令裡的 `git push ... main`（含 HEAD:main、origin main、refs/heads/main）；其他指令一律放行。純標準函式庫。"""
import json, os, re, sys
from datetime import datetime, timedelta, timezone

MARK = "/tmp/claude-push-main-ok"
OVER = "/tmp/claude-push-main-intraday-ok"   # 盤中例外：使用者明說「盤中也要推」才建立（一次有效）


def over_valid():
    """盤中例外標記 30 分鐘內有效，過期當作沒有（避免忘了刪，之後盤中被默默放行）"""
    try:
        import time
        return time.time() - os.path.getmtime(OVER) < 1800
    except OSError:
        return False


def intraday(now=None):
    """12/10 Opus 建議：台灣時間週一～五 08:50–13:50 不推 main（盤中循環會用 main 的檔案）。休市日也擋，要推請走盤中例外標記。"""
    now = now or datetime.now(timezone(timedelta(hours=8)))
    return now.weekday() < 5 and (8, 50) <= (now.hour, now.minute) < (13, 50)


NOW = os.environ.get("GUARD_NOW")   # 測試用：指定台灣時間，例如 2026-12-10T10:00
try:
    cmd = (json.load(sys.stdin).get("tool_input") or {}).get("command") or ""
except Exception:
    sys.exit(0)
# 每個 git push 片段（到分號／&&／||／換行為止）
for seg in re.findall(r"git\s+(?:-C\s+\S+\s+)?push\b[^;&|\n]*", cmd):
    if re.search(r"(?:^|[\s:/])main(?:\s|$)", seg + " "):
        if intraday(datetime.fromisoformat(NOW) if NOW else None) and not over_valid():
            sys.stderr.write("已擋下：台灣時間交易日 08:50–13:50 不推 main（盤中循環在用）。休市日或使用者明說要推，先 touch /tmp/claude-push-main-intraday-ok 再推（一次有效）。\n")
            sys.exit(2)
        if os.path.exists(MARK):
            if os.path.exists(OVER):
                try:
                    os.remove(OVER)
                except OSError:
                    pass
            try:
                os.remove(MARK)
            except OSError:
                pass
            sys.exit(0)
        sys.stderr.write("已擋下：推 main 需要使用者先說「可以推」。使用者同意後，先執行 touch /tmp/claude-push-main-ok 再推（一次有效）。\n")
        sys.exit(2)
sys.exit(0)
