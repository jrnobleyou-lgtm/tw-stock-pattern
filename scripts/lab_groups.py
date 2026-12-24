"""每週六：核對 AI 產業研究室公司的「主族群、產業別」跟使用者的兩份分類試算表是否一致（只比對、不改任何東西）。

用法：
  lab_groups.py                    → 自動取用本對話剛用 get_values 讀到的「族群分類」（台股）與「工作表1」（美股）
  lab_groups.py tw.json us.json    → 自己給兩份二維陣列（第一列是欄位名稱）
只在對話裡執行，不可放進 GitHub Actions（會印出美股代號）。"""
import glob, json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from apply_groups import account, cf

NEED = ("代號", "名稱", "產業別", "主族群")
SHEETS = {"TW": ("族群分類", 300), "US": ("工作表1", 550)}      # 分頁名稱、最少檔數（少於這個數＝沒讀完整，停止）


def from_session(root=os.path.expanduser("~/.claude/projects")):
    """從最近的對話紀錄取出試算表原始內容，不必把整張表再抄一次。同一分頁讀過多次時取最後一次從 A1 開始的。"""
    logs = sorted(glob.glob(os.path.join(root, "*", "*.jsonl")), key=os.path.getmtime)[-1:]
    found, tabs = {}, {v[0]: k for k, v in SHEETS.items()}

    def walk(x):
        if isinstance(x, dict):
            for v in x.values(): walk(v)
        elif isinstance(x, list):
            for v in x: walk(v)
        elif isinstance(x, str) and x.startswith('{"range":"'):
            try: j = json.loads(x)
            except ValueError: return
            tab, _, area = j.get("range", "").partition("!")
            if tab.strip("'") in tabs and area.startswith("A1:") and j.get("values"):
                found[tabs[tab.strip("'")]] = j["values"]
    for path in logs:
        for line in open(path, encoding="utf-8"):
            if '\\"range\\"' in line:
                try: walk(json.loads(line))
                except ValueError: continue
    return found


def table(rows, market):
    head = [str(h).strip() for h in rows[0]]
    if any(h not in head for h in NEED):
        raise ValueError(f"{SHEETS[market][0]} 表頭不對：{head}")
    out, dup = {}, []
    for r in rows[1:]:
        r = dict(zip(head, [str(x).strip() for x in r] + [""] * (len(head) - len(r))))
        if not r["代號"]: continue
        if r["代號"] in out: dup.append(r["代號"])
        out.setdefault(r["代號"], r)
    if len(out) < SHEETS[market][1]:
        raise ValueError(f"{SHEETS[market][0]} 只讀到 {len(out)} 檔，看起來不完整")
    return out, dup


def compare(lab, sheets):
    """回傳 {ok: 對到幾家, diff: [...], custom: [試算表沒有、保留研究室自訂的], nocode: [...], dup: [...]}"""
    res = {"ok": 0, "diff": [], "custom": [], "nocode": [], "dup": []}
    tabs = {}
    for m, rows in sheets.items():
        tabs[m], dup = table(rows, m)
        res["dup"] += [f"試算表重複 {c}" for c in dup]
    seen = set()
    for c in lab:
        name = f'{c["ticker"]} {c["name"]}'
        if c["market"] not in tabs:
            res["nocode"].append(c["name"]); continue
        if (c["market"], c["ticker"]) in seen: res["dup"].append("研究室重複 " + name)
        seen.add((c["market"], c["ticker"]))
        r = tabs[c["market"]].get(c["ticker"])
        if not r:
            res["custom"].append(name); continue
        res["ok"] += 1
        for label, old, new in (("主族群", c.get("sector"), r["主族群"]), ("產業別", c.get("industry"), r["產業別"])):
            if (old or "").strip() != new:
                res["diff"].append(f"{name} {label}：{(old or '').strip() or '（空白）'} → {new or '（空白）'}")
    return res


def lab_companies():
    acc = account()
    ns = [n["id"] for n in json.loads(cf("GET", f"/accounts/{acc}/storage/kv/namespaces?per_page=100"))["result"] if n["title"] == "ai-industry-research-private"]
    page = json.loads(cf("GET", f"/accounts/{acc}/storage/kv/namespaces/{ns[0]}/values/published%2Fstate.json"))["page"]
    return json.JSONDecoder().raw_decode(page[page.index("const DATA=") + 11:].lstrip())[0]


def main(argv):
    sheets = {m: json.load(open(p, encoding="utf-8")) for m, p in zip(("TW", "US"), argv)} if len(argv) == 2 else from_session()
    lack = [SHEETS[m][0] for m in SHEETS if m not in sheets]
    if lack:
        sys.exit("⚠️ 沒有比對：找不到 " + "、".join(lack) + "，請先用 get_values 讀 A1:D3000，或自己給兩個 JSON 檔")
    try:
        r = compare(lab_companies(), sheets)
    except (ValueError, KeyError, IndexError) as e:
        sys.exit(f"⚠️ 沒有比對：{e}")
    print(f"研究室分類核對：對到 {r['ok']} 家，差異 {len(r['diff'])} 項；試算表沒有、保留自訂分類 {len(r['custom'])} 家")
    for title, k in (("差異（研究室 → 試算表）", "diff"), ("無代號", "nocode"), ("重複", "dup"), ("試算表沒有的", "custom")):
        if r[k]: print(title + "：" + "；".join(r[k]))


if __name__ == "__main__":
    main(sys.argv[1:])
