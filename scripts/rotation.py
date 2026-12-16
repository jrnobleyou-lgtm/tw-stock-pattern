"""五國資金輪動（管理者專區）：讀「五國成交值前 100 名」CSV，算各國各族群占全市場成交值的比例，
判斷「哪國先啟動」與「台股還沒跟上的候選族群」，輸出 rot.json 存 Cloudflare KV（site/rot.json），不進公開 GitHub。
用法：
  rotation.py <CSV資料夾> [--local 輸出.json]   不加 --local＝讀 KV 舊歷史、合併新檔、寫回 KV
CSV 檔名 YYYY-MM-DD_國家碼.csv（TW/US/JP/KR/CN），欄位見 docs/topics/rotation.md。
鐵則：輸出只印筆數與成敗，不印個股或族群內容（美股資料不外露）。"""
import csv, glob, json, os, re, sys, datetime
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CS = ["TW", "US", "JP", "KR", "CN"]
KEEP = 40                      # 每國最多保留最近 40 個交易日
UP_PP, UP_X, HOLD_PP = 0.3, 1.4, 0.15   # 啟動：比前 5 日均值多 0.3 個百分點且（1.4 倍或多 0.8 個百分點以上）；至今仍高於基準 0.15 以上才算沒立刻消退
BIG_PP = 0.8                    # 占比本來就高的族群：多 0.8 個百分點以上也算（不要求 1.4 倍）
EXCL = {"傳產/其他", ""}        # 不列候選的族群
TW_MIN = 0.3                   # 候選：台股要有對應個股（占比 ≥ 0.3%）


def parse(folder):
    """回傳 {(日期,國家): {"total":美元, "sec":{族群:美元}}}；只算主族群（A+B 只算 A）。"""
    out = {}
    for f in sorted(glob.glob(os.path.join(folder, "*.csv"))):
        m = re.match(r"(\d{4}-\d\d-\d\d)_([A-Z]{2})\.csv$", os.path.basename(f))
        if not m or m.group(2) not in CS:
            continue
        with open(f, encoding="utf-8-sig", newline="") as fh:
            rows = list(csv.DictReader(fh))
        if len(rows) < 50 or "turnover_usd" not in rows[0]:
            continue                          # 少於 50 列視為壞檔，略過
        tot = next((float(r["market_total_usd"]) for r in rows if r.get("market_total_usd")), None)
        if not tot:
            tot = sum(float(r["turnover_usd"]) for r in rows)   # 沒有全市場總額：退而求其次用名單合計（會標記）
            flag = 1
        else:
            flag = 0
        sec, cmap = {}, {}
        for r in rows:
            s = (r.get("sector") or "").split("+")[0].strip()
            sec[s] = sec.get(s, 0.0) + float(r["turnover_usd"])
            if m.group(2) == "TW" and s not in EXCL and r.get("code"):
                cmap[str(r["code"]).strip()] = s          # 12/16：台股「代號→主族群」，給儀表板台股欄盤中估算用（台股公開資料）
        out[(m.group(1), m.group(2))] = {"total": tot, "sec": sec, "n": len(rows), "flag": flag}
        if cmap:
            out[(m.group(1), m.group(2))]["map"] = cmap
    return out


def merge(hist, new):
    """hist: {"日期|國家": {"total","sec","n","flag"}}；新檔覆蓋同日舊資料。每國只留最近 KEEP 天。"""
    for (d, c), v in new.items():
        hist[f"{d}|{c}"] = v
    for c in CS:
        ds = sorted(k.split("|")[0] for k in hist if k.endswith("|" + c))
        for d in ds[:-KEEP]:
            hist.pop(f"{d}|{c}", None)
    tds = sorted(k for k in hist if k.endswith("|TW"))
    for k in tds[:-1]:
        hist[k].pop("map", None)                          # 對照表只留最新一天，省 KV 空間
    return hist


def series(hist, c, s):
    ds = sorted(k.split("|")[0] for k in hist if k.endswith("|" + c))
    return [(d, hist[f"{d}|{c}"]["sec"].get(s, 0.0) / hist[f"{d}|{c}"]["total"] * 100) for d in ds]


def start_day(ser):
    """啟動日：第一個「占比比前 5 日均值多 UP_PP 且 UP_X 倍」的日子，且最新值仍高於當時基準 HOLD_PP。"""
    if len(ser) < 3:
        return None
    v = [x for _, x in ser]
    for i in range(2, len(v)):
        base = sum(v[max(0, i - 5):i]) / len(v[max(0, i - 5):i])
        d = v[i] - base
        if d >= UP_PP and (v[i] >= UP_X * max(base, 0.05) or d >= BIG_PP) and v[-1] >= base + HOLD_PP:
            return i, ser[i][0], round(base, 2), round(v[i], 2)
    return None


def alerts(res, prev):
    """重點提醒（之後可直接接 Telegram）：和上一次結果比，有什麼新變化。沒有上一次就不提醒。"""
    if not prev or not prev.get("cands") and not prev.get("confirmed"):
        return []
    out, pc = [], {x["s"]: x for x in prev.get("cands", [])}
    pf = {x["s"] for x in prev.get("confirmed", [])}
    ps = set(pc) | pf
    po = {(x["s"], o["c"]) for x in prev.get("cands", []) + prev.get("confirmed", []) for o in x["order"]}
    if res["cands"] and (not prev.get("cands") or prev["cands"][0]["s"] != res["cands"][0]["s"]):
        out.append({"t": "no1", "s": res["cands"][0]["s"]})
    for x in res["cands"]:
        if x["s"] not in pc:
            out.append({"t": "new", "s": x["s"]})
    for x in res["confirmed"]:
        if x["s"] not in pf:
            out.append({"t": "follow", "s": x["s"], "lag": x.get("lag")})
    for x in res["cands"] + res["confirmed"]:
        for o in x["order"]:
            if (x["s"], o["c"]) not in po and x["s"] in ps and not (o["c"] == "TW" and x in res["confirmed"]):   # 台股跟上已有「跟上」提醒，不重複
                out.append({"t": "start", "s": x["s"], "c": o["c"]})
    return out


def build(hist, prev=None):
    secs = sorted({s for k, v in hist.items() for s in v["sec"] if s not in EXCL})
    dates = {c: sorted(k.split("|")[0] for k in hist if k.endswith("|" + c)) for c in CS}
    share, cands, confirmed = {}, [], []
    for s in secs:
        row = {c: series(hist, c, s) for c in CS}
        share[s] = {c: [round(x, 2) for _, x in row[c]] for c in CS}
        st = {c: start_day(row[c]) for c in CS}
        order = sorted([(st[c][1], c) for c in CS if st[c]])
        tw_now = row["TW"][-1][1] if row["TW"] else 0
        ups = [c for c in CS if c != "TW" and st[c]]
        if not ups:
            continue
        item = {"s": s, "order": [{"c": c, "d": d, "f": st[c][2], "t": st[c][3]} for d, c in order],
                "tw": round(tw_now, 2), "now": {c: round(row[c][-1][1], 2) if row[c] else None for c in CS}}
        if st["TW"] and min(d for d, c in order if c != "TW") <= st["TW"][1]:
            first = min(d for d, c in order if c != "TW")
            lead = [i for i, d in enumerate(dates["TW"]) if first <= d]
            item["lag"] = len([d for d in dates["TW"] if first <= d <= st["TW"][1]]) - 1
            confirmed.append(item)
        elif not st["TW"] and tw_now >= TW_MIN:
            item["score"] = round(sum(st[c][3] - st[c][2] for c in ups), 2)
            cands.append(item)
    cands.sort(key=lambda x: (-len(x["order"]), -x["score"]))
    res = {"v": 1, "asof": {c: (dates[c][-1] if dates[c] else None) for c in CS}, "ndays": {c: len(dates[c]) for c in CS},
            "flag": sorted({k.split("|")[1] for k, v in hist.items() if v.get("flag")}),
            "cands": cands, "confirmed": confirmed, "share": share, "dates": {c: [d[5:] for d in dates[c]] for c in CS},
            "gen": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M"),
            "twmap": next((hist[k]["map"] for k in sorted((k for k in hist if k.endswith("|TW")), reverse=True) if hist[k].get("map")), None)}
    today = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=8)).strftime("%Y-%m-%d")
    keep = [a for a in (prev or {}).get("alerts", []) if a.get("d") == today]     # 同一天重跑（例如韓國檔晚到）不要把早上的提醒洗掉
    seen = {(a["t"], a["s"], a.get("c")) for a in keep}
    for a in alerts(res, prev if (prev or {}).get("asof") != res["asof"] else None):
        if (a["t"], a["s"], a.get("c")) not in seen:
            keep.append({**a, "d": today})
    res["alerts"] = keep
    return res


def read_kv(AG, acc):
    """讀 KV 上一次的結果。key 不存在＝第一次（回傳 None）；其他錯誤重試 3 次，仍失敗就停止（不能拿空歷史覆蓋）。"""
    import time
    for i in range(4):
        old = AG.cf("GET", f"/accounts/{acc}" + AG.kv_key("site/rot.json"))
        if old.startswith(b"{"):
            try:
                j = json.loads(old)
            except Exception:
                j = None
            if j and "hist" in j:
                return j
            if j and any(e.get("code") == 10009 for e in j.get("errors", [])):
                return None                      # key not found：第一次建立
        time.sleep(5 * (i + 1))
    sys.exit("讀不到 KV 上的舊資料（非「不存在」），為避免覆蓋歷史，停止")


def main():
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    if not a:
        sys.exit(__doc__)
    local = sys.argv[sys.argv.index("--local") + 1] if "--local" in sys.argv else None
    if local:
        a = [x for x in a if x != local]
    new = parse(a[0])
    hist, prev = {}, None
    if not local:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import apply_groups as AG
        acc = AG.account()
        prev = read_kv(AG, acc)
        hist = (prev or {}).get("hist", {})
    elif os.path.exists(local):
        prev = json.load(open(local, encoding="utf-8")); hist = prev.get("hist", {})
    hist = merge(hist, new)
    res = build(hist, prev); res["hist"] = hist
    data = json.dumps(res, ensure_ascii=False, separators=(",", ":"))
    if local:
        open(local, "w", encoding="utf-8").write(data)
        print(f"讀 {len(new)} 份新檔，歷史 {len(hist)} 份；候選 {len(res['cands'])}、已確認 {len(res['confirmed'])}、提醒 {len(res['alerts'])}；輸出 {len(data)//1024} KB")
        return
    d = json.loads(AG.cf("PUT", f"/accounts/{acc}" + AG.kv_key("site/rot.json"), data.encode("utf-8")))
    if not d.get("success"):
        sys.exit("寫入 KV 失敗")
    print(f"讀 {len(new)} 份新檔，歷史 {len(hist)} 份；候選 {len(res['cands'])}、已確認 {len(res['confirmed'])}、提醒 {len(res['alerts'])}；已寫入 KV（{len(data)//1024} KB）")


if __name__ == "__main__":
    main()
