"""市場情緒（11/21 使用者要求：VIX 波動率情緒＋CNN 恐懼貪婪指數，放在「專業機構多空比」頁下面）。
資料：
  - VIX、VIX3M（三個月期）、SKEW：行情來源 日資料近 3 年（跟網站其他 行情來源 資料同一個來源）。
  - CNN 恐懼貪婪指數：production.dataviz.cnn.io 的非官方介面（總分＋ 7 項子指標）。這個介面隨時可能改版或擋人，
    抓不到或格式不對就沿用上次的、完全沒有就設 null，頁面只顯示 VIX，不能讓整頁壞掉。
輸出 data/sentiment.json、site/sentiment.json、site/us/sentiment.json（內容相同）：
  {"asof","fetched","t","vix":[[日期,收盤]…],"vix3m":[…],"skew":[…],"cnn":{"score","rating","prev":{…},"hist":[[日期,分數]…近 380 天],"long":[[日期,分數]…2020 起],"subh":{日期:{key:分數}}（每天累積）,"sub":{key:{"score","rating"}}}|null}
2 小時內抓過就只複製檔案（update.yml 一天跑很多輪）。失敗不覆蓋舊檔、結束代碼 0。"""
import datetime, json, os, subprocess, sys, time
import sys as _s, os as _o; _s.path.insert(0, _o.path.dirname(_o.path.abspath(__file__))); from srcs import base as _src

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTS = [os.path.join(ROOT, "data", "sentiment.json"), os.path.join(ROOT, "site", "sentiment.json"), os.path.join(ROOT, "site", "us", "sentiment.json")]
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"
SUBS = ("market_momentum_sp500", "stock_price_strength", "stock_price_breadth", "put_call_options", "market_volatility_vix", "junk_bond_demand", "safe_haven_demand")


def curl(url, extra=()):
    r = subprocess.run(["curl", "-sS", "-m", "40", "-A", UA, *extra, url], capture_output=True, check=True)
    return json.loads(r.stdout)


def merge_long(old, new):
    """舊的 long（[[日期,分數]…]）跟這次抓到的合併、同日以新的為準、依日期排序。"""
    m = {d: v for d, v in (old or [])}
    m.update({d: v for d, v in new})
    return [[d, m[d]] for d in sorted(m)]


def chart_rows(sym):
    j = curl(f"{_src('SRC_CHART')}{sym}?range=3y&interval=1d")["chart"]["result"][0]
    out = []
    for t, c in zip(j["timestamp"], j["indicators"]["quote"][0]["close"]):
        if c is not None:
            out.append([datetime.datetime.fromtimestamp(t, datetime.timezone.utc).strftime("%Y-%m-%d"), round(c, 2)])
    return out


LONG_START = "2020-07-15"            # 12/5 使用者：「歷史上的 CNN」時間線從 2020 年起累積；實測 CNN 介面最早只給到 2020-07-15（更早回空內容）


def cnn(old=None):
    hdr = ("-H", "Referer: https://edition.cnn.com/", "-H", "Origin: https://edition.cnn.com")
    base = "https://production.dataviz.cnn.io/index/fearandgreed/graphdata/"
    j = None
    for st in (LONG_START, "2020-07-15", "2021-01-01", "2022-01-01", "2023-01-01"):        # 由舊到新，用第一個抓得到的（介面對太舊的起始日會回空內容）
        try:
            j = curl(base + st, hdr)
            n = len((j.get("fear_and_greed_historical") or {}).get("data", []))
            if n < 300:
                raise ValueError("只有 %d 筆" % n)
            print("市場情緒：CNN 歷史從", st, "起抓到", n, "筆")
            break
        except Exception as e:
            print("市場情緒：CNN 起始日", st, "不行", repr(e)[:60])
            j = None
    if j is None:                                           # 全都不行：退回近 380 天，頁面照常
        j = curl(base + (datetime.date.today() - datetime.timedelta(days=380)).isoformat(), hdr)
    fg = j["fear_and_greed"]
    hist = []
    for x in (j.get("fear_and_greed_historical") or {}).get("data", []):
        d = datetime.datetime.fromtimestamp(x["x"] / 1000, datetime.timezone.utc).strftime("%Y-%m-%d")
        hist.append([d, round(float(x["y"]), 1)])
    dedup = {}
    for d, v in hist:
        dedup[d] = v
    hist = sorted(dedup.items())
    sub = {}
    for k in SUBS:
        s = j.get(k)
        if isinstance(s, dict) and s.get("score") is not None:
            sub[k] = {"score": round(float(s["score"]), 1), "rating": s.get("rating")}
    full = merge_long((old or {}).get("long"), hist)      # 2020 起的每日分數（跟舊檔合併，介面哪天少給也不會丟）
    subh = dict((old or {}).get("subh") or {})              # 7 項分數每天各存一筆（CNN 只給今天的），之後顯示「對一週前」
    if sub and hist:
        subh[hist[-1][0]] = {k: v["score"] for k, v in sub.items()}
    cut = hist[-380:]
    return {"score": round(float(fg["score"]), 1), "rating": fg.get("rating"),
            "prev": {k: (round(float(fg[k]), 1) if fg.get(k) is not None else None) for k in ("previous_close", "previous_1_week", "previous_1_month", "previous_1_year")},
            "hist": [[d, v] for d, v in cut], "long": full, "subh": dict(sorted(subh.items())), "sub": sub}


def write(obj):
    for p in OUTS:
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            json.dump(obj, f, ensure_ascii=False, separators=(",", ":"))


def main():
    old = None
    try:
        old = json.load(open(OUTS[0], encoding="utf-8"))
        oc = old.get("cnn") or {}
        if time.time() - old.get("t", 0) < (2 * 3600 if oc and len(oc.get("long") or []) >= 300 else 15 * 60):          # CNN 還沒抓到過就每 15 分鐘再試
            write(old)
            print("市場情緒：2 小時內抓過，沿用")
            return
    except (OSError, ValueError):
        pass
    out = {}
    try:
        for key, sym in (("vix", "%5EVIX"), ("vix3m", "%5EVIX3M"), ("skew", "%5ESKEW")):
            rows = chart_rows(sym)
            if len(rows) < 100:
                raise ValueError(f"{key} 只有 {len(rows)} 筆")
            out[key] = rows
    except Exception as e:
        print("市場情緒：行情來源 抓不到，沿用舊檔", repr(e)[:100])
        if old:
            write(old)
        return
    try:
        out["cnn"] = cnn((old or {}).get("cnn"))
        print("市場情緒：CNN 恐懼貪婪", out["cnn"]["score"], out["cnn"]["rating"])
    except Exception as e:
        print("市場情緒：CNN 抓不到（沿用上次的）", repr(e)[:100])
        out["cnn"] = (old or {}).get("cnn")
    out["asof"] = out["vix"][-1][0]
    out["fetched"] = time.strftime("%Y-%m-%d", time.gmtime(time.time() + 8 * 3600))
    out["t"] = int(time.time())
    write(out)
    print("市場情緒：VIX", out["vix"][-1], "VIX3M", out["vix3m"][-1], "SKEW", out["skew"][-1])


if __name__ == "__main__":
    main()
