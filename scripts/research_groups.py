"""研究快照的族群運算（共用一份，台股、美股都用它）。

規則與網站完全一致，不是新規則：
- 強弱族群＝前端 site/index.html 的 swGroups()、小助手 site/worker.js 的 botGroups()
- 5 日強勢族群＝小助手 site/worker.js 的 botStrong5()
一致性由 scripts/tests/test_research_parity.py 把同一份資料丟進三邊的 JS／Python 比對（名單、順序、數字都要相同）。
單位：close＝元（台股新台幣、美股美元）；vol＝張（千股）；chg、w5＝百分比（3.29＝+3.29%）。
鐵則：這個檔案不印任何東西（美股資料不外露）。"""
import hashlib, json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PARAMS_PATH = os.path.join(ROOT, "data", "research_params.json")


def load_params(path=None):
    with open(path or PARAMS_PATH, encoding="utf-8") as f:
        return json.load(f)


def bval(s):
    """成交值（幣別元）：收盤價 × 張數 × 1000；缺值當 0（同 worker.js bval）。"""
    if s and s.get("close") is not None and s.get("vol") is not None:
        return s["close"] * s["vol"] * 1000
    return 0


def med(a):
    b = sorted(a)
    m = len(b) >> 1
    return b[m] if len(b) % 2 else (b[m - 1] + b[m]) / 2


def _overlap(a, b):
    k = len(a & b)
    return k > 0.5 * min(len(a), len(b))


def _pick(rows, ok, limit):
    out = []
    for r in rows:
        if not ok(r):
            continue
        if any(_overlap(r["set"], o["set"]) for o in out):
            continue
        out.append(r)
        if len(out) >= limit:
            break
    return out


def members_hash(codes):
    return hashlib.sha1(",".join(sorted(codes)).encode("utf-8")).hexdigest()[:10]


def class_version(groups):
    """分類版本：所有族群名稱＋成分股代號的雜湊（成分或名稱任何異動，版本就變）。"""
    canon = sorted((g["name"], sorted(g["stocks"])) for g in groups)
    return hashlib.sha1(json.dumps(canon, ensure_ascii=False, separators=(",", ":")).encode("utf-8")).hexdigest()[:12]


def _rep(s):
    return {"code": s["code"], "name": s.get("name"), "chg_pct": s.get("chg"), "w5_pct": s.get("w5"),
            "turnover": round(bval(s)), "state": s.get("state")}


def strong_weak(data, mp, gp):
    """mp＝該市場參數（min_turnover…），gp＝groups 參數。回傳 {rows, strong, weak}，rows 含所有達門檻族群。"""
    rows = []
    for g in data.get("groups") or []:
        L = [data["stocks"][c] for c in g["stocks"] if c in data["stocks"]]
        L = [s for s in L if s.get("chg") is not None and bval(s) >= mp["min_turnover"]]
        if len(L) < gp["min_n"]:
            continue
        ch = [s["chg"] for s in L]
        rows.append({"name": g["name"], "n": len(L), "med": med(ch), "mean": sum(ch) / len(ch),
                     "up": sum(1 for x in ch if x > 0), "dn": sum(1 for x in ch if x < 0),
                     "set": set(g["stocks"]), "L": L})
    st, wk = gp["strong"], gp["weak"]
    strong = _pick(sorted(rows, key=lambda r: -r["mean"]),
                   lambda r: r["up"] / r["n"] >= st["up_ratio"] and r["med"] > st["med_min"] and r["mean"] >= st["mean_min"], st["limit"])
    weak = _pick(sorted(rows, key=lambda r: r["med"]),
                 lambda r: r["dn"] / r["n"] >= wk["dn_ratio"] and r["med"] < wk["med_max"], wk["limit"])
    return {"rows": rows, "strong": strong, "weak": weak}


def strong5(data, mp, gp):
    """同 botStrong5：5 日累計漲幅中位數前 N 名，上漲過半，代表個股需成交值 ≥ g5_rep_turnover。"""
    s5 = gp["strong5"]
    rows = []
    for g in data.get("groups") or []:
        L = [data["stocks"][c] for c in g["stocks"] if c in data["stocks"]]
        L = [s for s in L if s.get("w5") is not None and bval(s) >= mp["g5_min_turnover"]]
        if len(L) < gp["min_n"]:
            continue
        w = [s["w5"] for s in L]
        up = sum(1 for x in w if x > 0)
        if up / len(L) < s5["up_ratio"] or not (med(w) > s5["med_min"]):
            continue
        rep = sorted([s for s in L if bval(s) >= mp["g5_rep_turnover"]], key=lambda s: -s["w5"])[:gp["top_n"]]
        rows.append({"name": g["name"], "n": len(L), "med": med(w), "up": up, "dn": sum(1 for x in w if x < 0), "set": set(g["stocks"]), "top": rep})
    out = []
    for r in sorted(rows, key=lambda r: -r["med"]):
        if any(_overlap(r["set"], o["set"]) for o in out):
            continue
        out.append(r)
        if len(out) >= s5["limit"]:
            break
    return out


def top_by_chg(L, n, worst=False):
    """代表個股：依漲跌幅排序取前 n（worst＝取最弱）；同漲幅依成交值大者在前，再依代號，結果固定。"""
    key = (lambda s: (s["chg"], -bval(s), s["code"])) if worst else (lambda s: (-s["chg"], -bval(s), s["code"]))
    return [_rep(s) for s in sorted(L, key=key)[:n]]


def group_entries(data, mp, gp, sw, g5):
    """每個族群一筆完整紀錄（不只是名單裡的）；資料不足一律 None，不當成轉弱。"""
    stocks = data["stocks"]
    total_turn = sum(bval(s) for s in stocks.values() if s.get("chg") is not None and not s.get("stale"))
    strong_rank = {r["name"]: i + 1 for i, r in enumerate(sw["strong"])}
    weak_rank = {r["name"]: i + 1 for i, r in enumerate(sw["weak"])}
    g5_rank = {r["name"]: i + 1 for i, r in enumerate(g5)}
    rows = {r["name"]: r for r in sw["rows"]}
    out = []
    for g in data.get("groups") or []:
        mem = [stocks[c] for c in g["stocks"] if c in stocks]
        valid = [s for s in mem if s.get("chg") is not None and not s.get("stale")]
        r = rows.get(g["name"])
        turn = sum(bval(s) for s in valid)
        ok_cov = len(g["stocks"]) > 0 and len(valid) / len(g["stocks"]) >= gp.get("group_min_valid", 0.8)
        e = {
            "name": g["name"], "members": len(g["stocks"]), "members_valid": len(valid), "members_hash": members_hash(g["stocks"]),
            "n_eligible": r["n"] if r else sum(1 for s in valid if bval(s) >= mp["min_turnover"]),
            "data_status": "ok" if ok_cov else "partial",
            "chg_med_pct": round(r["med"], 4) if r else None, "chg_mean_pct": round(r["mean"], 4) if r else None,
            "up": r["up"] if r else None, "dn": r["dn"] if r else None,
            "turnover": round(turn), "turnover_share_ratio": round(turn / total_turn, 6) if total_turn > 0 else None,
            "counts": g.get("counts"),
            "list": None, "rank_strong": strong_rank.get(g["name"]), "rank_weak": weak_rank.get(g["name"]), "rank_strong5": g5_rank.get(g["name"]),
        }
        if g["name"] in strong_rank:                       # 名單裡的族群照名單給（與網站一致）；覆蓋不足另由 data_status 表示
            e["list"] = "strong"
        elif g["name"] in weak_rank:
            e["list"] = "weak"
        elif r is not None and ok_cov:
            e["list"] = "none"
        if r is not None:
            e["top"] = top_by_chg(r["L"], gp["top_n"])
            if g["name"] in weak_rank:
                e["bottom"] = top_by_chg(r["L"], gp["top_n"], worst=True)
        w5s = [s["w5"] for s in valid if s.get("w5") is not None and bval(s) >= mp["g5_min_turnover"]]
        e["w5_med_pct"] = round(med(w5s), 4) if len(w5s) >= gp["min_n"] else None
        e["state"] = {"label": None, "rule_version": None, "inputs": {}}
        out.append(e)
    return out, total_turn


def list_entries(rows, gp, kind):
    """名單輸出（含排名、代表個股）；kind＝strong／weak／g5；排名從 1 開始。強勢列最強 N 檔，弱勢列最弱 N 檔，5 日強勢列 botStrong5 的代表個股。"""
    out = []
    for i, r in enumerate(rows):
        if kind == "g5":
            out.append({"rank": i + 1, "name": r["name"], "n_eligible": r["n"], "w5_med_pct": round(r["med"], 4), "up": r["up"], "dn": r["dn"],
                        "top": [_rep(s) for s in r["top"]]})
        else:
            out.append({"rank": i + 1, "name": r["name"], "n_eligible": r["n"], "chg_med_pct": round(r["med"], 4), "chg_mean_pct": round(r["mean"], 4),
                        "up": r["up"], "dn": r["dn"], "top": top_by_chg(r["L"], gp["top_n"], worst=(kind == "weak"))})
    return out
