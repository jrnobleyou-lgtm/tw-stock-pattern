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
# 12/25 使用者：過時的要去檢查 → ①提到的本專案檔案不存在 ②待辦表的日期已過還沒刪 ③主題檔沒列進主檔索引
import datetime, re, subprocess
have = {os.path.basename(x) for x in subprocess.run(["git", "-C", ROOT, "ls-files", "-co", "--exclude-standard"], capture_output=True, text=True).stdout.split("\n")}
read = lambda p: open(os.path.join(ROOT, p), encoding="utf-8").read()
today = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=8))
stale, index = [], read("docs/HANDOFF.md")
for p in ["CLAUDE.md", "docs/HANDOFF.md"] + sorted("docs/topics/" + os.path.basename(x) for x in glob.glob(os.path.join(ROOT, "docs/topics/*.md"))):
    if p.startswith("docs/topics/") and os.path.basename(p) not in index: stale.append(f"{p} 沒列進主檔索引")
    if re.search("research-(lab|home)", p): continue                       # 這幾份講的是研究室私人專案的檔案
    for i, l in enumerate(read(p).split("\n"), 1):
        if "研究室專案" in l or "私人專案" in l: continue
        for f in re.findall(r"`(?:[\w./-]*/)?([\w.-]+\.(?:py|yml|mjs|sh|md))(?=[` ])", l):
            if f not in have and "還沒" not in l and "刪" not in l: stale.append(f"{p} 第 {i} 行提到的 {f} 不存在")
        m = re.match(r"\| (\d+)/(\d+) (\d+):(\d+) \|", l)               # 待辦表：「| 12/26 08:10 | …」
        if m:
            t = datetime.datetime(today.year, *map(int, m.groups()), tzinfo=today.tzinfo)
            if (today - t).days > 180: t = t.replace(year=today.year + 1)
            if today - t > datetime.timedelta(hours=2): stale.append(f"{p} 第 {i} 行的待辦時間已過，確認做完就刪")
for x in stale: print("⚠️ 過時：" + x)
sys.exit(1 if bad or stale else 0)
