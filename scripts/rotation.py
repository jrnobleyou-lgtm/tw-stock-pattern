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
LAST_MIN = -3.0               # 最新一天加權漲幅至少 −3%，已大跌就不列候選
WIN = 3                        # 12/16：只算最近 3 個交易日內啟動的訊號（舊訊號降級）
CLAMP = 40.0                   # 單檔漲跌幅超過 ±40% 視為壞值（未還原／髒資料）
STALE_DAYS = 5                 # 某國最新資料比台股早超過 5 個日曆天：該國整個不算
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
        sec, cmap, pw = {}, {}, {}
        for r in rows:
            s = (r.get("sector") or "").split("+")[0].strip()
            sec[s] = sec.get(s, 0.0) + float(r["turnover_usd"])
            try:                                           # 12/16：族群漲跌幅＝成交值加權平均（單檔限 ±40%，空白略過）
                pc = float(r["pct_change"]); w = float(r["turnover_usd"])
                if abs(pc) <= CLAMP and w > 0:
                    a = pw.setdefault(s, [0.0, 0.0, 0]); a[0] += pc * w; a[1] += w; a[2] += 1
            except (KeyError, TypeError, ValueError):
                pass
            if m.group(2) == "TW" and s not in EXCL and r.get("code"):
                cmap[str(r["code"]).strip()] = s          # 12/16：台股「代號→主族群」，給儀表板台股欄盤中估算用（台股公開資料）
        out[(m.group(1), m.group(2))] = {"total": tot, "sec": sec, "n": len(rows), "flag": flag}
        chg = {k: round(a[0] / a[1], 3) for k, a in pw.items() if a[1] > 0 and (a[2] >= 2 or sec[k] / tot * 100 >= 0.5)}
        if chg:
            out[(m.group(1), m.group(2))]["chg"] = chg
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


def cum_chg(hist, c, s, start):
    """啟動日（含）起到最新一天的累計漲幅（%，每天加權漲幅連乘）；任何一天缺資料＝None（未知，不當 0）。"""
    p = 1.0
    for d in sorted(k.split("|")[0] for k in hist if k.endswith("|" + c)):
        if d < start:
            continue
        r = (hist[f"{d}|{c}"].get("chg") or {}).get(s)
        if r is None:
            return None
        p *= 1 + r / 100
    return (p - 1) * 100


def start_day(ser, win=None):
    """啟動日：第一個「占比比前 5 日均值多 UP_PP 且 UP_X 倍」的日子，且最新值仍高於當時基準 HOLD_PP。
    win＝只看最近 win 個資料日內的啟動日（取其中最早的）。"""
    if len(ser) < 3:
        return None
    v = [x for _, x in ser]
    for i in range(max(2, len(v) - win) if win else 2, len(v)):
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
    if res["cands"] and (not prev.get("cands") or res["cands"][0]["s"] not in [x["s"] for x in prev["cands"][:3]]):
        out.append({"t": "no1", "s": res["cands"][0]["s"]})
    for x in res["cands"]:
        if x["s"] not in pc:
            out.append({"t": "new", "s": x["s"]})
    now_s = {x["s"] for x in res["cands"] + res["confirmed"]}
    for x in prev.get("cands", []):
        if x["s"] not in now_s:
            out.append({"t": "drop", "s": x["s"]})            # 原本的候選轉弱退出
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
    share, cands, confirmed, drops = {}, [], [], []
    tw_last = dates["TW"][-1] if dates["TW"] else None
    def fresh(c):                                    # 該國資料落後台股太多：整國不算
        if c == "TW" or not tw_last or not dates[c]:
            return True
        dd = (datetime.date.fromisoformat(tw_last) - datetime.date.fromisoformat(dates[c][-1])).days
        return dd <= STALE_DAYS
    for s in secs:
        row = {c: series(hist, c, s) for c in CS}
        share[s] = {c: [round(x, 2) for _, x in row[c]] for c in CS}
        st = {c: start_day(row[c]) for c in CS}
        order = sorted([(st[c][1], c) for c in CS if st[c]])
        tw_now = row["TW"][-1][1] if row["TW"] else 0
        ups = [c for c in CS if c != "TW" and st[c]]
        if not ups:
            continue
        sw = {c: start_day(row[c], WIN) for c in CS if c != "TW" and fresh(c)}
        cc = {c: cum_chg(hist, c, s, x[1]) for c, x in sw.items() if x}
        last = {c: (hist[f"{dates[c][-1]}|{c}"].get("chg") or {}).get(s) for c in cc}
        good = [c for c in cc if cc[c] is not None and cc[c] > 0 and last[c] is not None and last[c] >= LAST_MIN]
        fell = [c for c in cc if cc[c] is not None and (cc[c] <= 0 or (last[c] is not None and last[c] < LAST_MIN))]
        twc = cum_chg(hist, "TW", s, st["TW"][1]) if st["TW"] else None
        item = {"s": s, "order": [{"c": c, "d": d, "f": st[c][2], "t": st[c][3]} for d, c in order],
                "tw": round(tw_now, 2), "now": {c: round(row[c][-1][1], 2) if row[c] else None for c in CS}}
        if st["TW"] and twc is not None and twc <= 0:
            continue                                   # 台股占比啟動但價格下跌：不算已確認
        if st["TW"] and min(d for d, c in order if c != "TW") <= st["TW"][1]:
            first = min(d for d, c in order if c != "TW")
            lead = [i for i, d in enumerate(dates["TW"]) if first <= d]
            item["lag"] = len([d for d in dates["TW"] if first <= d <= st["TW"][1]]) - 1
            confirmed.append(item)
        elif not st["TW"] and tw_now >= TW_MIN:
            if good:
                item["order"] = [{"c": c, "d": sw[c][1], "f": sw[c][2], "t": sw[c][3], "g": round(cum_chg(hist, c, s, sw[c][1]), 1)} for c in sorted(good, key=lambda c: sw[c][1])]
                item["score"] = round(sum(sw[c][3] - sw[c][2] for c in good), 2)
                cands.append(item)
            elif fell:
                drops.append({"s": s, "c": fell, "x": round(sum(sw[c][3] - sw[c][2] for c in fell), 2)})
    cands.sort(key=lambda x: (-len(x["order"]), -x["score"]))
    res = {"v": 1, "asof": {c: (dates[c][-1] if dates[c] else None) for c in CS}, "ndays": {c: len(dates[c]) for c in CS},
            "flag": sorted({k.split("|")[1] for k, v in hist.items() if v.get("flag")}),
            "cands": cands, "confirmed": confirmed, "drops": [x["s"] for x in sorted(drops, key=lambda x: -x["x"])[:3]], "share": share, "dates": {c: [d[5:] for d in dates[c]] for c in CS},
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
