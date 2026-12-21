"""研究快照測試用的假資料（全部是假的：代號、名稱、機密都帶有明顯標記，外洩測試靠這些標記找）。"""
import csv, os, random

FAKE_TOKEN = "FAKE_RESEARCH_TOKEN_7c1e9a4d52b8f036"        # 假的 RESEARCH_KEY（至少 16 字元）
FAKE_US_MARK = "ZZUSFAKE"                                    # 假美股代號前綴
FAKE_US_GROUP = "假美股族群標記"                              # 假美股族群名稱


def stock(code, name, market, close, vol, chg, w5, state="轉強", **kw):
    s = {"code": code, "name": name, "industry": "測試業", "market": market, "state": state, "close": close, "vol": vol, "chg": chg, "w5": w5}
    s.update(kw)
    return s


def edge_data(market="tw", asof="2026-12-18", live=None, asof_m=None):
    """含邊界條件的假資料：剛好 5 檔、剛好 1,000 萬、剛好 60% 上漲、剛好平均 +2%、同分、重疊剛好 50% 與超過 50%、缺值、停牌。"""
    px = FAKE_US_MARK if market == "us" else "T"
    mk = "US" if market == "us" else "TWSE"
    stocks, groups = {}, []

    def mk_group(name, specs, **kw):
        codes = []
        for i, (chg, w5, close, vol) in enumerate(specs):
            code = f"{px}{len(stocks):04d}"
            stocks[code] = stock(code, f"{name}{i}", mk if i % 3 else ("US" if market == "us" else "TPEX"), close, vol, chg, w5, **kw)
            codes.append(code)
        groups.append({"name": name, "n": len(codes), "counts": {"轉強": len(codes), "弱轉強": 0, "型態好": 0, "盤整": 0, "走弱": 0}, "stocks": codes})
        return codes

    # 剛好 5 檔、剛好 60% 上漲（3/5）、平均剛好 +2.0、成交值剛好 1,000 萬（10 元 × 1000 張 × 1000）→ 強勢
    mk_group("邊界強勢", [(4.0, 6.0, 10, 1000), (4.0, 6.0, 10, 1000), (4.0, 6.0, 10, 1000), (-1.0, 1.0, 10, 1000), (-1.0, 1.0, 10, 1000)])
    # 只有 4 檔達門檻（第 5 檔成交值差 1 元）→ 不列入
    mk_group("四檔不足", [(5.0, 5.0, 10, 1000)] * 4 + [(5.0, 5.0, 9.99999, 1000)])
    # 同分的兩個強勢族群（依定義順序）
    mk_group("同分甲", [(5.0, 8.0, 30, 2000)] * 5)
    mk_group("同分乙", [(5.0, 8.0, 30, 2000)] * 5)
    # 弱勢：60% 下跌、中位 < 0
    mk_group("弱勢乙", [(-3.0, -4.0, 30, 3000), (-2.0, -3.0, 30, 3000), (-1.0, -2.0, 30, 3000), (1.0, 1.0, 30, 3000), (-4.0, -5.0, 30, 3000)])
    mk_group("弱勢甲", [(-5.0, -6.0, 30, 3000)] * 5)
    # 缺值：chg 缺、w5 缺（新股）→ 這幾檔不算
    mk_group("缺值族群", [(None, None, 10, 1000), (3.0, None, 10, 1000), (3.0, 3.0, 10, 1000), (3.0, 3.0, 10, 1000), (3.0, 3.0, 10, 1000), (3.0, 3.0, 10, 1000), (3.0, 3.0, 10, 1000)])
    # 停牌股（stale）：chg 為 None
    mk_group("含停牌", [(2.5, 3.0, 15, 1500)] * 6, stale=1)
    # 只在美股 5 日強勢門檻（500 萬）才夠的族群：成交值 6e6（台股 1,000 萬門檻不夠）
    mk_group("小型成交值", [(6.0, 9.0, 6, 1000)] * 6)
    # 重疊：另一組用「同分甲」的前 3 檔＋2 檔新股（重疊 3/5 > 50% → 被去除）；再一組只重疊 2/5（剛好不超過 → 保留）
    base = groups[2]["stocks"]
    for nm, shared in (("重疊過半", base[:3]), ("重疊未過半", base[:2])):
        extra = mk_group(nm + "新", [(5.0, 8.0, 20, 2000)] * (5 - len(shared)))
        stocks_codes = shared + extra
        groups[-1] = {"name": nm, "n": 5, "counts": groups[-1]["counts"], "stocks": stocks_codes}
    # 隨機大量族群
    rnd = random.Random(20261221)
    for i in range(40):
        n = rnd.randint(3, 25)
        mk_group(f"隨機{i:02d}", [(round(rnd.gauss(0.3, 2.5), 2), round(rnd.gauss(0.5, 4), 2), rnd.choice([8, 12, 25, 60, 120]), rnd.choice([300, 800, 2000, 9000])) for _ in range(n)])
    # 每個族群取一些跨族群個股，製造一對多
    allc = list(stocks)
    for g in groups[-10:]:
        g["stocks"] = g["stocks"] + rnd.sample(allc, 3)
    data = {"asof": asof, "asofM": asof_m if asof_m is not None else ({"TWSE": asof, "TPEX": asof} if market == "tw" else {}), "live": live, "valDate": asof,
            "dates": [asof], "total": {"轉強": 10, "弱轉強": 5, "型態好": 4, "盤整": 3, "走弱": 2}, "groups": groups, "stocks": stocks, "missing": [],
            "index": {}, "inst": {"date": asof, "foreign": 1.0, "trust": 2.0, "dealer": 3.0, "total": 6.0} if market == "tw" else None,
            "fut": {"date": asof, "net": -100, "chg": 5} if market == "tw" else None}
    if market == "us":
        data["market"] = "US"
        data.pop("inst"), data.pop("fut")
    return data


def write_data_js(path, data):
    import json
    with open(path, "w", encoding="utf-8") as f:
        f.write("window.DATA=" + json.dumps(data, ensure_ascii=False) + ";")


def write_hist_csv(hist_dir, data, trade_date, ratio=1.0):
    """官方日 K 假檔：依比例寫入各交易所的列（ratio<1 模擬官方資料沒到齊）。"""
    os.makedirs(hist_dir, exist_ok=True)
    p = os.path.join(hist_dir, trade_date[:7] + ".csv")
    by = {}
    for c, s in data["stocks"].items():
        by.setdefault(s["market"], []).append(c)
    with open(p, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["date", "code", "market", "open", "high", "low", "close", "volume"])
        for ex, codes in by.items():
            for c in codes[:int(len(codes) * ratio)]:
                w.writerow([trade_date, c, ex, 1, 1, 1, 1, 1])


def fake_rot(tw="2026-12-19", us="2026-12-19", kr="2026-12-18", jp=None):
    """假的 rot.json（只含研究快照會讀的欄位）。"""
    ser = [1.0, 1.1, 1.0, 1.2, 1.3, 1.6, 2.0]
    asof = {"TW": tw, "US": us, "JP": jp, "KR": kr, "CN": "2026-12-19"}
    share = {"資安": {c: ser if asof.get(c) else [] for c in ("TW", "US", "JP", "KR", "CN")},
             "假美股族群標記": {c: [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.5] if asof.get(c) else [] for c in ("TW", "US", "JP", "KR", "CN")}}
    hist = {f"{d}|{c}": {"total": 1.0, "sec": {}, "chg": {"資安": 1.5}} for c, d in asof.items() if d}
    return {"v": 1, "asof": asof, "ndays": {c: 7 for c in asof}, "flag": [], "cands": [{"s": "資安", "order": [{"c": "US", "d": "12-18", "f": 1.0, "t": 2.0, "g": 3.0}], "tw": 1.2, "score": 1.0}],
            "confirmed": [], "drops": [], "alerts": [{"t": "no1", "s": "資安", "d": "2026-12-19"}], "share": share, "dates": {}, "gen": "2026-12-19 12:20", "hist": hist}


def write_csv_folder(folder, tw_codes, us_codes, dates=("2026-12-17", "2026-12-18", "2026-12-19")):
    """假的五國 Top100 CSV：每國每天 100 列，台美的代號取自給定的成分股，sector 依序分配。"""
    os.makedirs(folder, exist_ok=True)
    for c, codes in (("TW", tw_codes), ("US", us_codes), ("KR", [f"{i:06d}" for i in range(100)])):
        for d in dates:
            with open(os.path.join(folder, f"{d}_{c}.csv"), "w", encoding="utf-8", newline="") as f:
                w = csv.writer(f)
                w.writerow(["code", "name", "sector", "turnover_usd", "market_total_usd", "pct_change"])
                for i in range(100):
                    code = codes[i] if i < len(codes) else f"X{c}{i}"
                    w.writerow([code, "n", ["資安", "半導體", "傳產/其他"][i % 3] if c != "KR" else "資安", 1e6 + i, 1e9, 1.0])
