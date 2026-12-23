"""研究快照：從既有運算結果（台股／美股的 data.js、五國 rot.json）組出每日紀錄，存 Cloudflare KV（鍵一律 research/ 開頭）。
不重抓、不重算原始資料；強弱族群規則共用 research_groups.py（與網站規則一致，有一致性測試）。

用法（輸出只印成功／失敗與寫入次數，不印任何族群、個股、日期內容；美股資料不外露）：
  research_snapshot.py tw|us --data <data.js> --store ingest|dir:<資料夾>   [--hist-dir data/hist（台股：用官方日 K 判斷官方資料到齊）] [--run ID] [--commit SHA] [--max-writes N]
  research_snapshot.py rot   --rot-file <rot.json> | --rot-kv   --store cf|dir:<資料夾>
  research_snapshot.py map   --csv <五國CSV資料夾> --store cf|dir:<資料夾> [--overrides <檔>]
  research_snapshot.py verify|repair --market tw|us|rot --store ...
  research_snapshot.py params --store ...        把 data/research_params.json 上傳成 research/params.json（內容沒變不寫）

KV 鍵（正式紀錄＝每市場每交易日一個獨立的鍵；其餘都是由它們重建的衍生資料，壞了或舊了可以隨時重建）：
  research/<m>/day/<YYYY-MM-DD>.json   正式日紀錄（唯一的真相來源）
  research/<m>/m/<YYYY-MM>.json        衍生：當月日紀錄合集（由 day 重建）
  research/<m>/latest.json             衍生：只有標頭（日期、狀態、雜湊、歷史目錄），很小
  research/<m>/members/<版本>.json     完整成分股（內容以分類版本為名，同版本不重寫）、members/latest.json 指標
  research/map.json                    跨市場對照層
冪等與並行：同一市場同一交易日重跑，內容相同就一筆都不寫；兩個寫入者同時跑時，以「完整度與產生時間」較新者為準，
舊的不會蓋掉新的；寫入中途中斷，下次執行會從正式紀錄重建衍生資料（衍生資料永遠可由正式紀錄重建）。"""
import argparse, collections, csv, datetime, glob, hashlib, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import research_groups as G
from research_store import MemStore, DirStore, Budget, WriteBudgetExceeded

SCHEMA = 1
STATUS_RANK = {"ok": 3, "partial": 2, "stale": 1, "missing": 0}
CS = ["TW", "US", "JP", "KR", "CN"]
UNITS = {"chg_pct": "percent", "w5_pct": "percent", "turnover": "currency_units(see currency)", "turnover_share_ratio": "ratio_0_1",
         "share_pct": "percent_0_100", "share_chg_pp": "percentage_points", "vol": "lot_1000_shares"}


# ───────────────────────── 共用小工具 ─────────────────────────
def dumps(o):
    return json.dumps(o, ensure_ascii=False, separators=(",", ":"), sort_keys=True)


def content_hash(rec):
    d = {k: v for k, v in rec.items() if k not in ("generated_at", "source", "content_hash")}
    return hashlib.sha256(dumps(d).encode("utf-8")).hexdigest()[:16]


def load_json(raw):
    if raw is None:
        return None
    return json.loads(raw.decode("utf-8") if isinstance(raw, bytes) else raw)


def load_data_js(path):
    with open(path, encoding="utf-8") as f:
        t = f.read()
    return json.loads(t[t.index("{"):t.rindex("}") + 1])


def utcnow():
    return datetime.datetime.now(datetime.timezone.utc)


def rank_of(rec):
    c = rec.get("completeness") or {}
    return (1 if rec.get("phase") == "final" else 0, STATUS_RANK.get(rec.get("status"), 0), round(c.get("ratio_min") or 0, 4), rec.get("generated_at") or "")


# ───────────────────────── 台股／美股日紀錄 ─────────────────────────
def official_counts(hist_dir, trade_date, codes=None):
    """官方日 K 檔（data/hist/YYYY-MM.csv，只有官方資料、不含盤中暫時價）裡，該交易日各交易所有幾列。
    這是「官方資料真的到齊了」的獨立依據：data.js 的 asofM、live 都可能混入盤中暫時價，不能單獨相信。"""
    out = collections.Counter()
    p = os.path.join(hist_dir, trade_date[:7] + ".csv")
    if os.path.exists(p):
        with open(p, encoding="utf-8", newline="") as f:
            for r in csv.DictReader(f):
                if r.get("date") == trade_date and (codes is None or r.get("code") in codes):
                    out[r.get("market") or "?"] += 1
    return dict(out)


def completeness_market(data, market, params, official=None):
    """各交易所（台股上市／上櫃，美股單一市場）獨立判定完整性，不只看 live 是否為空。
    official＝官方日 K 各交易所列數（台股由 official_counts 提供）；沒提供時退回用 live 判斷（測試或美股）。"""
    stocks, trade_date = data["stocks"], data["asof"]
    asof_m = data.get("asofM") or {}
    min_ratio = params["completeness"]["min_ratio"]
    by_ex = collections.defaultdict(lambda: {"stocks": 0, "suspended": 0, "valid": 0})
    for s in stocks.values():
        ex = s.get("market") or ("US" if market == "us" else "?")
        e = by_ex[ex]
        e["stocks"] += 1
        if s.get("stale"):
            e["suspended"] += 1
        elif s.get("chg") is not None and s.get("close") is not None and s.get("vol") is not None:
            e["valid"] += 1
    ex_out, ratios = {}, []
    for ex, e in sorted(by_ex.items()):
        base = e["stocks"] - e["suspended"]
        ratio = round(e["valid"] / base, 4) if base > 0 else 0.0
        if official is not None:
            orows = official.get(ex, 0)
            oratio = round(orows / base, 4) if base > 0 else 0.0
            off_ok = oratio >= min_ratio
            extra = {"official_rows": orows, "official_ratio": oratio}
        else:
            off_ok = not data.get("live") and (asof_m.get(ex, trade_date) == trade_date)
            extra = {"official_rows": None, "official_ratio": None}
        st = "missing" if e["valid"] == 0 else "ok" if (off_ok and ratio >= min_ratio) else "partial"
        ex_out[ex] = {**e, **extra, "ratio": ratio, "official_ok": off_ok, "status": st}
        ratios.append(ratio)
    if not ex_out:
        return {"status": "missing", "ratio_min": 0.0, "exchanges": {}, "stocks": 0, "valid": 0, "missing_codes": len(data.get("missing") or [])}
    status = "missing" if all(v["status"] == "missing" for v in ex_out.values()) else "ok" if all(v["status"] == "ok" for v in ex_out.values()) else "partial"
    return {"status": status, "ratio_min": min(ratios), "exchanges": ex_out, "stocks": sum(v["stocks"] for v in ex_out.values()),
            "valid": sum(v["valid"] for v in ex_out.values()), "missing_codes": len(data.get("missing") or []),
            "live_carried": (data.get("live") or {}).get("carried")}


def is_provisional(data, market, comp):
    """暫時價（盤中或官方資料還沒到齊）不寫入。
    台股：有官方日 K 列數時，任一交易所官方資料沒到齊（< 門檻）就是暫時；沒有時退回看 live（live 存在且是今天＝暫時）。
    美股：盤中更新程式寫的 usLive 存在且日期不早於 asof。"""
    td = data["asof"]
    if market == "us":
        ul = data.get("usLive")
        return bool(ul) and str(ul.get("date", "")) >= str(td)
    ex = comp["exchanges"]
    if not ex:
        return True
    if any(v.get("official_rows") is not None for v in ex.values()):
        return not all(v["official_ok"] for v in ex.values())
    live = data.get("live")
    return bool(live) and str(live.get("date", "")) == str(td)


def build_members(data, market, trade_date, version):
    stocks = data["stocks"]
    groups = {g["name"]: sorted(g["stocks"]) for g in data.get("groups") or []}
    codes = sorted({c for v in groups.values() for c in v})
    return {"schema": SCHEMA, "market": market, "version": version, "date": trade_date, "groups": groups,
            "stocks": {c: [stocks.get(c, {}).get("name"), stocks.get(c, {}).get("industry"), stocks.get(c, {}).get("market")] for c in codes}}


def class_changes(prev, groups_now):
    """與前一筆紀錄比較分類異動：新增、移除、成分股數量或雜湊變動的族群。"""
    if not prev:
        return {"changed": None, "note": "no_previous_record"}
    old = {g["name"]: (g.get("members"), g.get("members_hash")) for g in prev.get("groups", [])}
    new = {g["name"]: (g["members"], g["members_hash"]) for g in groups_now}
    added, removed = sorted(set(new) - set(old)), sorted(set(old) - set(new))
    resized = sorted([n for n in new if n in old and new[n][0] != old[n][0]])
    rehash = sorted([n for n in new if n in old and new[n][0] == old[n][0] and new[n][1] != old[n][1]])
    ch = bool(added or removed or resized or rehash)
    return {"changed": ch, "added": added[:50], "removed": removed[:50], "resized": [{"name": n, "from": old[n][0], "to": new[n][0]} for n in resized[:50]],
            "same_size_different_members": rehash[:50], "truncated": any(len(x) > 50 for x in (added, removed, resized, rehash))}


def continuity(data, prev):
    """連續性：data.js 的 dates 是市場實際交易日。前一筆紀錄不是前一個交易日＝中間有缺日，不能把連續天數、1 日變化接起來。"""
    dates = [d for d in (data.get("dates") or []) if d <= data["asof"]]
    exp = dates[-2] if len(dates) >= 2 and dates[-1] == data["asof"] else None
    if not prev:
        return {"prev_trade_date": exp, "prev_record_date": None, "gap": None, "missing_dates": []}
    missing = [d for d in dates if prev["trade_date"] < d < data["asof"]]
    return {"prev_trade_date": exp, "prev_record_date": prev["trade_date"], "gap": bool(missing) if exp else None, "missing_dates": missing[:30]}


def add_state_inputs(groups, prev, cont=None):
    """主流狀態：只存事實輸入（連續天數、近 20 日旗標、占比 1 日變化），標籤與門檻不寫死（label 一律 None）。
    有缺日（cont.gap）時：缺的每一天旗標補 '-'，連續天數從今天重新算，1 日變化給 None（不偽造連續）。"""
    gap, nmiss = bool(cont and cont.get("gap")), len((cont or {}).get("missing_dates") or [])
    pg = {g["name"]: g for g in (prev or {}).get("groups", [])}
    for g in groups:
        p = (pg.get(g["name"]) or {}).get("state", {}).get("inputs", {})
        flag = {"strong": "S", "weak": "W", "none": "N"}.get(g["list"], "-")
        flags = ((p.get("flags20") or "") + ("-" * nmiss if gap else "") + flag)[-20:]
        ps, pw = (None, None) if gap else (p.get("streak_strong"), p.get("streak_weak"))
        g["state"]["inputs"] = {
            "flags20": flags, "days_in_strong_20": flags.count("S"), "days_in_weak_20": flags.count("W"),
            "streak_strong": (None if flag == "-" else (((ps or 0) + 1) if flag == "S" else 0)),
            "streak_weak": (None if flag == "-" else (((pw or 0) + 1) if flag == "W" else 0)),
            "share_chg_1d_pp": (round((g["turnover_share_ratio"] - pg[g["name"]]["turnover_share_ratio"]) * 100, 4)
                                if not gap and g["name"] in pg and g["turnover_share_ratio"] is not None and pg[g["name"]].get("turnover_share_ratio") is not None else None),
            "cross_market": None,
        }


def build_market_record(data, market, params, prev=None, src=None, map_version=None, now=None, official=None):
    """回傳 (紀錄, 是否為暫時價)。暫時價不該被寫入。"""
    mp, gp = params["markets"][market], params["groups"]
    comp = completeness_market(data, market, params, official)
    prov = is_provisional(data, market, comp)
    sw = G.strong_weak(data, mp, gp)
    g5 = G.strong5(data, mp, gp)
    groups, total_turn = G.group_entries(data, mp, gp, sw, g5)
    cont = continuity(data, prev)
    add_state_inputs(groups, prev, cont)
    cv = G.class_version(data.get("groups") or [])
    uniq = {c for g in data.get("groups") or [] for c in g["stocks"]}
    valid_chg = [s["chg"] for s in data["stocks"].values() if s.get("chg") is not None and not s.get("stale")]
    rec = {
        "schema": SCHEMA, "market": market, "trade_date": data["asof"], "phase": "provisional" if prov else "final", "basis": "live",
        "generated_at": (now or utcnow()).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source": {**(src or {}), "data_asof": data["asof"]},
        "status": comp["status"],
        "completeness": comp,
        "currency": mp["currency"], "vol_unit": mp["vol_unit"], "units": UNITS,
        "rules_version": params["rules_version"], "map_version": map_version,
        "params": {"market": mp, "groups": gp},
        "continuity": cont,
        "classification": {"version": cv, "groups": len(data.get("groups") or []), "stocks": len(uniq),
                           "memberships": sum(len(g["stocks"]) for g in data.get("groups") or []), **{"vs_prev": class_changes(prev, groups)}},
        "market_summary": {"total": data.get("total"), "stocks_valid": len(valid_chg), "up": sum(1 for x in valid_chg if x > 0), "dn": sum(1 for x in valid_chg if x < 0),
                           "chg_median_pct": round(G.med(valid_chg), 4) if valid_chg else None, "turnover_total": round(total_turn)},
        "lists": {"strong": G.list_entries(sw["strong"], gp, "strong"), "weak": G.list_entries(sw["weak"], gp, "weak"), "strong5": G.list_entries(g5, gp, "g5")},
        "groups": groups,
        "flows": None,
    }
    if market == "tw":
        inst, fut = data.get("inst"), data.get("fut")
        rec["flows"] = {"inst": inst, "fut": fut, "inst_date_match": bool(inst) and inst.get("date") == data["asof"], "fut_date_match": bool(fut) and fut.get("date") == data["asof"]}
    rec["content_hash"] = content_hash(rec)
    return rec, prov


# ───────────────────────── 五國日紀錄 ─────────────────────────
def build_rot_record(rot, params, src=None, now=None):
    asof = rot.get("asof") or {}
    dates = [d for d in asof.values() if d]
    if not dates:
        raise ValueError("rot 沒有任何資料日")
    if not asof.get("TW"):
        raise ValueError("台股沒有資料日：不寫五國紀錄（避免用別國日期當鍵，與台股日期對不齊）")
    trade_date = asof["TW"]
    td = datetime.date.fromisoformat(trade_date)
    stale_days = params["completeness"]["stale_days"]["rot"]
    flagged = set(rot.get("flag") or [])
    countries = {}
    for c in CS:
        a = asof.get(c)
        if not a:
            countries[c] = {"asof": None, "status": "missing", "ndays": (rot.get("ndays") or {}).get(c, 0)}
            continue
        lag = (td - datetime.date.fromisoformat(a)).days
        countries[c] = {"asof": a, "status": "ok" if lag <= stale_days else "stale", "lag_days": lag, "ndays": (rot.get("ndays") or {}).get(c), "total_estimated": c in flagged}
    hist = rot.get("hist") or {}
    sectors = []
    for s, per in sorted((rot.get("share") or {}).items()):
        row = {"sector": s, "share_pct": {}, "share_chg_1d_pp": {}, "share_chg_5d_pp": {}, "chg_pct": {}}
        for c in CS:
            ser = per.get(c) or []
            if countries[c]["status"] == "missing" or not ser:
                row["share_pct"][c] = row["share_chg_1d_pp"][c] = row["share_chg_5d_pp"][c] = row["chg_pct"][c] = None
                continue
            row["share_pct"][c] = ser[-1]
            row["share_chg_1d_pp"][c] = round(ser[-1] - ser[-2], 4) if len(ser) >= 2 else None
            row["share_chg_5d_pp"][c] = round(ser[-1] - sum(ser[-6:-1]) / 5, 4) if len(ser) >= 6 else None
            row["chg_pct"][c] = ((hist.get(f"{countries[c]['asof']}|{c}") or {}).get("chg") or {}).get(s)
        sectors.append(row)
    st = "missing" if countries["TW"]["status"] == "missing" else "ok" if all(v["status"] == "ok" for v in countries.values()) else "partial"
    rec = {
        "schema": SCHEMA, "market": "rot", "trade_date": trade_date, "phase": "final", "basis": "live",
        "generated_at": (now or utcnow()).strftime("%Y-%m-%dT%H:%M:%SZ"), "source": {**(src or {}), "rot_gen": rot.get("gen")},
        "status": st, "completeness": {"status": st, "ratio_min": sum(1 for v in countries.values() if v["status"] == "ok") / len(CS), "countries": countries},
        "rules_version": params["rules_version"], "units": UNITS,
        "share_semantics": "share_pct＝該族群占該國 Top100 個股成交值合計對全市場成交值的百分比；0 代表當天不在該國 Top100，不是缺資料；缺資料為 null",
        "countries": countries, "sectors": sectors,
        "dates": {c: sorted(k.split("|")[0] for k in hist if k.endswith("|" + c))[-10:] for c in CS},      # 各國最近 10 個資料日：研究室判斷「近 3 個交易日內兩國以上啟動」要用
        "cands": rot.get("cands") or [], "confirmed": rot.get("confirmed") or [], "drops": rot.get("drops") or [], "alerts": rot.get("alerts") or [],
    }
    rec["content_hash"] = content_hash(rec)
    return rec


# ───────────────────────── 發布（冪等、可重建）─────────────────────────
def _month_dates(month):
    y, m = int(month[:4]), int(month[5:7])
    d = datetime.date(y, m, 1)
    out = []
    while d.month == m:                       # 含週末：台股偶爾有週六補班補行情，五國資料日也不一定是平日
        out.append(d.isoformat())
        d += datetime.timedelta(days=1)
    return out


def rebuild_month(store, market, month, extra=None):
    """由當月的正式日紀錄重建月分片（extra＝剛寫入、尚未保證讀得到的紀錄，直接採用，不依賴剛寫入就讀回）。"""
    recs = []
    for d in _month_dates(month):
        if extra and extra.get("trade_date") == d:
            recs.append(extra)
            continue
        r = load_json(store.get(f"research/{market}/day/{d}.json"))
        if r:
            recs.append(r)
    shard = {"schema": SCHEMA, "market": market, "month": month, "days": [r["trade_date"] for r in recs],
             "derived_from": hashlib.sha256("".join(r["content_hash"] for r in recs).encode()).hexdigest()[:16], "records": recs}
    store.put(f"research/{market}/m/{month}.json", dumps(shard))
    return shard


def _header(rec, shard, old):
    months = dict((old or {}).get("history", {}).get("months") or {})
    months[shard["month"]] = len(shard["days"])
    recent = sorted(set(((old or {}).get("recent_dates") or []) + shard["days"]))[-25:]
    first = min([d for d in [(old or {}).get("history", {}).get("first_date"), min(shard["days"])] if d])
    return {"schema": SCHEMA, "market": rec["market"], "trade_date": rec["trade_date"], "generated_at": rec["generated_at"], "status": rec["status"], "phase": rec["phase"],
            "ratio_min": (rec.get("completeness") or {}).get("ratio_min"), "content_hash": rec["content_hash"], "rules_version": rec.get("rules_version"),
            "class_version": (rec.get("classification") or {}).get("version"), "map_version": rec.get("map_version"),
            "day_key": f"research/{rec['market']}/day/{rec['trade_date']}.json", "month_key": f"research/{rec['market']}/m/{shard['month']}.json",
            "recent_dates": recent, "history": {"first_date": first, "last_date": max(recent), "months": dict(sorted(months.items())), "days": sum(months.values())},
            "derived_from": shard["derived_from"]}


def publish(store, rec, members=None, force=False):
    """回傳結果字串：unchanged／written／skipped_older／skipped_class_change。寫入順序：正式日紀錄 → 月分片 → latest → 成分股；任何一步中斷，下次執行都會補齊。
    已定案（final＋ok）的前一交易日紀錄不會被「分類不同」的重跑改寫（週六族群同步、除權息調整、推 main 都會觸發重跑；新分類由下一個交易日的紀錄反映）。
    force＝本機金鑰手動修正用（略過排序與分類保護）。"""
    m, d = rec["market"], rec["trade_date"]
    day_key, latest_key = f"research/{m}/day/{d}.json", f"research/{m}/latest.json"
    existing = load_json(store.get(day_key))
    same = bool(existing) and existing.get("content_hash") == rec["content_hash"]
    if existing and not same and not force:
        if existing.get("phase") == "final" and existing.get("status") == "ok" and (existing.get("classification") or {}).get("version") != (rec.get("classification") or {}).get("version"):
            return "skipped_class_change"
        if rank_of(existing) > rank_of(rec):
            return "skipped_older"
    latest = load_json(store.get(latest_key))
    if same and latest and latest.get("trade_date") == d and latest.get("content_hash") == rec["content_hash"] and not latest.get("month_stale"):
        res = "unchanged"
    else:
        res = "written"
        if not same:
            store.put(day_key, dumps(rec))
        shard, shard_err = None, None
        try:
            shard = rebuild_month(store, m, d[:7], extra=rec)
        except Exception as e:                   # 月分片寫失敗（例如超過大小上限）：日紀錄已是正式來源，仍要更新 latest，並標 month_stale，最後再把錯誤丟出去讓步驟顯示失敗
            shard_err = e
            shard = {"month": d[:7], "days": sorted({x for x in ((latest or {}).get("recent_dates") or []) if x[:7] == d[:7]} | {d}), "derived_from": (latest or {}).get("derived_from")}
        if not latest or latest.get("trade_date", "") <= d:          # 最新日期不倒退：補寫舊日期時不能把 latest 改回去
            h = _header(rec, shard, latest)
            if shard_err:
                h["month_stale"] = True
            store.put(latest_key, dumps(h))
        if shard_err:
            raise shard_err
    if members is not None:
        ptr = load_json(store.get(f"research/{m}/members/latest.json"))
        if not ptr or ptr.get("version") != members["version"]:
            if not store.get(f"research/{m}/members/{members['version']}.json"):
                store.put(f"research/{m}/members/{members['version']}.json", dumps(members))
            store.put(f"research/{m}/members/latest.json", dumps({"schema": SCHEMA, "market": m, "version": members["version"], "date": d,
                                                                   "key": f"research/{m}/members/{members['version']}.json",
                                                                   "groups": len(members["groups"]), "stocks": len(members["stocks"])}))
            res = "written"
    return res


def verify(store, market):
    """檢查衍生資料與正式紀錄一致；回傳問題清單（空＝一致）。"""
    probs = []
    latest = load_json(store.get(f"research/{market}/latest.json"))
    if not latest:
        return ["latest 不存在"]
    day = load_json(store.get(latest["day_key"]))
    if not day:
        probs.append("latest 指向的正式日紀錄不存在")
    elif day.get("content_hash") != latest.get("content_hash"):
        probs.append("latest 與正式日紀錄雜湊不同")
    for month in latest["history"]["months"]:
        shard = load_json(store.get(f"research/{market}/m/{month}.json"))
        want = [d for d in _month_dates(month) if store.get(f"research/{market}/day/{d}.json")]
        if not shard:
            probs.append(f"{month} 分片不存在")
        elif shard["days"] != want:
            probs.append(f"{month} 分片日期與正式日紀錄不一致")
    return probs


def repair(store, market):
    latest = load_json(store.get(f"research/{market}/latest.json"))
    months = list(((latest or {}).get("history") or {}).get("months") or [])
    cur = utcnow().strftime("%Y-%m")
    if cur not in months:
        months.append(cur)
    last = None
    for mo in sorted(months):
        shard = rebuild_month(store, market, mo)
        if shard["records"]:
            last = shard["records"][-1]
    if last:
        shard = load_json(store.get(f"research/{market}/m/{last['trade_date'][:7]}.json"))
        store.put(f"research/{market}/latest.json", dumps(_header(last, shard, latest)))
    return "repaired"


# ───────────────────────── 跨國對照層 ─────────────────────────
def read_csv_window(folder, window_days):
    """讀五國 CSV：每國取最近 window_days 個資料日。代號一律當文字（韓、陸有前導 0）。"""
    files = collections.defaultdict(list)
    for f in sorted(glob.glob(os.path.join(folder, "*.csv"))):
        m = re.match(r"(\d{4}-\d\d-\d\d)_([A-Z]{2})\.csv$", os.path.basename(f))
        if m and m.group(2) in CS:
            files[m.group(2)].append((m.group(1), f))
    out = {}
    for c, fl in files.items():
        fl = sorted(fl)[-window_days:]
        cnt = collections.defaultdict(collections.Counter)
        rows = 0
        for d, f in fl:
            with open(f, encoding="utf-8-sig", newline="") as fh:
                for r in csv.DictReader(fh):
                    code, sec = str(r.get("code") or "").strip(), (r.get("sector") or "").split("+")[0].strip()
                    if code and sec:
                        cnt[code][sec] += 1
                        rows += 1
        out[c] = {"dates": [fl[0][0], fl[-1][0]], "n_dates": len(fl), "rows": rows, "code_sector": {k: v.most_common(1)[0][0] for k, v in cnt.items()}}
    return out


def wilson_low(k, n, z=1.96):
    """比例的 Wilson 信賴區間下限（樣本小時比直接用比例保守）。"""
    if n <= 0:
        return 0.0
    p = k / n
    return (p + z * z / (2 * n) - z * ((p * (1 - p) + z * z / (4 * n)) / n) ** 0.5) / (1 + z * z / n)


def _conf(sample_n, coverage, top_w, mp):
    h, md = mp["high"], mp["medium"]
    if sample_n >= h["sample"] and coverage >= h["coverage"] and top_w >= h["weight"]:
        return "high"
    if sample_n >= md["sample"] and top_w >= md["weight"]:
        return "medium"
    return "low"


def build_map(csv_info, members, params, prev=None, overrides=None, now=None):
    """members＝{'tw': members檔內容或 None, 'us': ...}。低可信度不歸類，只列在 low_confidence；保留一對多與原始分類。"""
    mp = params["map"]
    links, low, unmapped, skipped = [], [], [], []
    for m in ("tw", "us"):
        c = m.upper()
        mem, info = members.get(m), csv_info.get(c)
        if not mem or not info:
            skipped.append(m)
            continue
        cs = info["code_sector"]
        for gname, codes in sorted(mem["groups"].items()):
            sample = [x for x in codes if x in cs]
            if not sample:
                unmapped.append({"market": m, "group": gname, "group_n": len(codes), "reason": "no_overlap_with_top100"})
                continue
            cnt = collections.Counter(cs[x] for x in sample)
            mc = cnt.most_common()
            top_s, top_n = mc[0]
            top_w = wilson_low(top_n, len(sample))                      # 可信度用 Wilson 下限，不直接用比例（樣本小時比例會虛高）
            cov = len(sample) / len(codes)
            conf = _conf(len(sample), cov, top_w, mp)
            base = {"sample_n": len(sample), "group_n": len(codes), "coverage": round(cov, 4)}
            tie = len(mc) > 1 and mc[1][1] == top_n
            if conf == "low" or tie:
                low.append({"market": m, "group": gname, **base, "candidates": [{"sector": s, "weight": round(n / len(sample), 4)} for s, n in mc[:3]],
                            "reason": "ambiguous_tie_not_assigned" if tie else "low_confidence_not_assigned"})
                continue
            for i, (s, n) in enumerate(cnt.most_common()):
                w = n / len(sample)
                if i == 0:
                    kind = "primary"
                elif w >= mp["secondary_weight"] and n >= mp.get("secondary_min_overlap", 2):
                    kind = "secondary"
                else:
                    continue
                links.append({"market": m, "group": gname, "sector": s, "kind": kind, "weight": round(w, 4), "weight_wilson_low": round(wilson_low(n, len(sample)), 4), "n_overlap": n, **base, "confidence": conf,
                              "basis": "stock_overlap_top100", "source": {"country": c, "csv_dates": info["dates"], "n_dates": info["n_dates"], "top100_biased": True}})
    ov = list(overrides or [])
    keep = {(o["market"], o["group"]) for o in ov}
    links = [l for l in links if (l["market"], l["group"]) not in keep]
    links += [{"market": o["market"], "group": o["group"], "sector": o["sector"], "kind": o.get("kind", "primary"), "weight": None, "confidence": "manual",
               "basis": "manual", "source": {"by": o.get("by", "manual"), "at": o.get("at")}} for o in ov]
    links.sort(key=lambda l: (l["market"], l["group"], 0 if l["kind"] == "primary" else 1, l["sector"]))
    sectors = sorted({s for i in csv_info.values() for s in i["code_sector"].values()})
    body = {"schema": SCHEMA, "basis": "stock_overlap_top100", "sectors": sectors, "links": links, "overrides": ov, "low_confidence": low, "unmapped": unmapped, "skipped_markets": skipped,
            "sources": {c: {k: v for k, v in i.items() if k != "code_sector"} for c, i in sorted(csv_info.items())},
            "members_versions": {m: (members.get(m) or {}).get("version") for m in ("tw", "us")}, "params": mp}
    body["version"] = hashlib.sha1(dumps({"links": links, "overrides": ov, "m": body["members_versions"], "s": body["sources"]}).encode()).hexdigest()[:12]
    body["generated_at"] = (now or utcnow()).strftime("%Y-%m-%dT%H:%M:%SZ")
    return body


def publish_map(store, body):
    old = load_json(store.get("research/map.json"))
    if old and old.get("version") == body["version"]:
        return "unchanged"
    store.put("research/map.json", dumps(body))
    return "written"


# ───────────────────────── 命令列 ─────────────────────────
def open_store(spec):
    if spec.startswith("dir:"):
        return DirStore(spec[4:])
    if spec == "ingest":
        from research_store import IngestStore
        return IngestStore()
    if spec == "cf":
        from research_store import CfStore
        return CfStore()
    raise SystemExit("不認得的 --store")


def read_map_version(store):
    try:
        m = load_json(store.get("research/map.json"))
        return (m or {}).get("version")
    except Exception:
        return None


def prev_record(store, market, trade_date):
    latest = load_json(store.get(f"research/{market}/latest.json"))
    if not latest:
        return None
    earlier = [d for d in latest.get("recent_dates", []) if d < trade_date]
    return load_json(store.get(f"research/{market}/day/{earlier[-1]}.json")) if earlier else None


def run_market(args, params):
    store = Budget(open_store(args.store), args.max_writes)
    data = load_data_js(args.data)
    prev = prev_record(store, args.cmd, data["asof"])
    src = {"pipeline": args.pipeline, "run": args.run, "commit": args.commit}
    official = official_counts(args.hist_dir, data["asof"], set(data["stocks"])) if (args.hist_dir and args.cmd == "tw") else None
    rec, prov = build_market_record(data, args.cmd, params, prev, src, read_map_version(store), official=official)
    if prov:
        print(f"研究快照 {args.cmd}：略過（盤中暫時價不寫入）")
        return 0
    members = build_members(data, args.cmd, rec["trade_date"], rec["classification"]["version"])
    if args.force and not os.environ.get("INGEST_KEY"):
        raise RuntimeError("--force 只限本機金鑰（INGEST_KEY）使用")
    res = publish(store, rec, members, force=args.force)
    print(f"研究快照 {args.cmd}：{res}（寫入 {store.writes} 次）")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["tw", "us", "rot", "map", "verify", "repair", "params"])
    ap.add_argument("--data"); ap.add_argument("--rot-file"); ap.add_argument("--rot-kv", action="store_true")
    ap.add_argument("--csv"); ap.add_argument("--overrides"); ap.add_argument("--market")
    ap.add_argument("--store", required=True)
    ap.add_argument("--run", default=os.environ.get("GITHUB_RUN_ID")); ap.add_argument("--commit", default=(os.environ.get("GITHUB_SHA") or "")[:7] or None)
    ap.add_argument("--pipeline", default=None); ap.add_argument("--max-writes", type=int, default=10)
    ap.add_argument("--params"); ap.add_argument("--hist-dir"); ap.add_argument("--force", action="store_true")
    a = ap.parse_args(argv)
    params = G.load_params(a.params)
    try:
        if a.cmd in ("tw", "us"):
            a.pipeline = a.pipeline or ("update.yml" if a.cmd == "tw" else "us.yml")
            return run_market(a, params)
        store = Budget(open_store(a.store), a.max_writes)
        if a.cmd == "rot":
            rot = json.load(open(a.rot_file, encoding="utf-8")) if a.rot_file else load_json(store.get("site/rot.json"))
            rec = build_rot_record(rot, params, {"pipeline": "rotation", "run": a.run})
            res = publish(store, rec)
            print(f"研究快照 rot：{res}（寫入 {store.writes} 次）")
        elif a.cmd == "map":
            info = read_csv_window(a.csv, params["map"]["window_days"])
            mem = {}
            for m in ("tw", "us"):
                ptr = load_json(store.get(f"research/{m}/members/latest.json"))
                mem[m] = load_json(store.get(ptr["key"])) if ptr else None
            prev = load_json(store.get("research/map.json"))
            ov = (prev or {}).get("overrides", []) if not a.overrides else json.load(open(a.overrides, encoding="utf-8"))
            res = publish_map(store, build_map(info, mem, params, prev, ov))
            print(f"研究快照 map：{res}（寫入 {store.writes} 次）")
        elif a.cmd == "params":                       # 把門檻參數上傳到 KV（Worker 的 status 會讀 stale 天數）；內容沒變就不寫
            body = dumps(params)
            old = store.get("research/params.json")
            if old is not None and old.decode("utf-8") == body:
                res = "unchanged"
            else:
                store.put("research/params.json", body)
                res = "written"
            print(f"研究快照 params：{res}（寫入 {store.writes} 次）")
        elif a.cmd == "verify":
            probs = verify(store, a.market)
            print(f"研究快照 verify {a.market}：{'一致' if not probs else '有 ' + str(len(probs)) + ' 項不一致'}")
            return 0 if not probs else 1
        elif a.cmd == "repair":
            res = repair(store, a.market)
            print(f"研究快照 repair {a.market}：{res}（寫入 {store.writes} 次）")
        return 0
    except WriteBudgetExceeded:
        print("研究快照：失敗（寫入次數超過上限）")
    except Exception as e:                           # 只印例外類型，不印內容（可能含美股資料）
        print(f"研究快照：失敗（{type(e).__name__}）")
    return 1


if __name__ == "__main__":
    sys.exit(main())
