#!/usr/bin/env python3
"""交接檔容量檢查（使用者 11/30 定）：主檔 docs/HANDOFF.md ≤80 行、≤12KB；主題檔 docs/topics/*.md ≤50 行、≤5KB；任何一行 ≤300 字。
超過就印警告並以 exit 1 結束（不放進發布用的固定檢查，交接檔太長不該擋網站更新）。超標由 Claude 直接整理（舊內容搬 docs/archive/），不必先問使用者。"""
import glob, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
bad = []
for p, ml, mb in [("docs/HANDOFF.md", 80, 12 * 1024)] + [(f, 50, 5 * 1024) for f in sorted(glob.glob(os.path.join(ROOT, "docs/topics/*.md")))]:
    f = p if os.path.isabs(p) else os.path.join(ROOT, p)
    t = open(f, encoding="utf-8").read()
    n, b = len(t.split("\n")), len(t.encode("utf-8"))
    ln = [i + 1 for i, l in enumerate(t.split("\n")) if len(l) > 300]
    name = os.path.relpath(f, ROOT)
    msg = []
    if n > ml: msg.append(f"{n} 行（上限 {ml}）")
    if b > mb: msg.append(f"{b} 位元組（上限 {mb}）")
    if ln: msg.append("第 " + "、".join(map(str, ln)) + " 行超過 300 字")
    print(("⚠️ " if msg else "✅ ") + name + "：" + ("；".join(msg) if msg else f"{n} 行、{b} 位元組"))
    if msg: bad.append(name)
sys.exit(1 if bad else 0)
