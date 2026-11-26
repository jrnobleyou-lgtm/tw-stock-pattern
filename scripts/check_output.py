"""發布前檢查產出的資料（11/26，Opus 架構檢查）：上游只抓到一部分時不要上線。
用法：python3 scripts/check_output.py [site 資料夾，預設 site]；失敗（結束碼 1）就不要發布。
規則：股票數至少是「線上目前那版」的 95%（讀不到線上就用族群檔代號數的 85%）；asof 不能比線上舊。"""
import json, os, sys, subprocess, csv
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
site = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "site")

def load(txt):
    return json.loads(txt[len("window.DATA="):].rstrip().rstrip(";"))

new = load(open(os.path.join(site, "data.js"), encoding="utf-8").read())
n, asof = len(new.get("stocks") or {}), new.get("asof") or ""
base_n, base_asof = None, ""
try:
    subprocess.run(["git", "fetch", "-q", "origin", "deploy"], cwd=ROOT, timeout=60, capture_output=True)
    old = load(subprocess.run(["git", "show", "origin/deploy:data.js"], cwd=ROOT, capture_output=True, timeout=60, check=True).stdout.decode("utf-8"))
    base_n, base_asof = len(old.get("stocks") or {}), old.get("asof") or ""
except Exception as e:
    print("讀不到線上版（改用族群檔門檻）：", repr(e)[:80])
if base_n is None:
    try:
        codes = {r["代號"] for r in csv.DictReader(open(os.path.join(ROOT, "data", "groups_tw_all.csv"), encoding="utf-8"))}
        floor = int(len(codes) * 0.85)
    except Exception:
        floor = 1000
else:
    floor = int(base_n * 0.95)
ok = True
if n < floor:
    print(f"::error::股票數 {n} 低於門檻 {floor}（線上 {base_n}），上游資料可能只抓到一部分，不發布"); ok = False
if base_asof and asof < base_asof:
    print(f"::error::資料日期 {asof} 比線上 {base_asof} 舊，不發布"); ok = False
print(f"檢查資料：股票 {n}、日期 {asof}、門檻 {floor}、線上 {base_n}／{base_asof} → {'通過' if ok else '失敗'}")
sys.exit(0 if ok else 1)
