"""盤中更新：向網站取全市場報價（約晚 20 分鐘，見 live_quotes.py），組成「今天的暫時日 K」寫到 data/intraday.csv（不進版控），
build_prices.py 會把它接在歷史後面一起分析。今天除權息的股票另寫 data/intraday_adjust.csv，讓漲跌與還原價正確（見 exref.py）。
輸出 data/intraday_meta.json（資料時間、檔數）；沒有新資料就不產生檔案。"""
import csv, glob, json, os, sys, datetime as dt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import exref, live_quotes
from intraday_carry import tw_today, load_prev, save_prev, order_codes, merge_carry


def last_closes(root):
    """每檔歷史最後一筆 {代號: (日期, 收盤)}、每個市場的最後資料日"""
    last, mkt = {}, {}
    for f in sorted(glob.glob(os.path.join(root, "data", "hist", "*.csv")))[-2:]:
        for r in csv.DictReader(open(f, encoding="utf-8")):
            if r["code"] not in last or r["date"] >= last[r["code"]][0]:
                last[r["code"]] = (r["date"], float(r["close"]))
            mkt[r["market"]] = max(mkt.get(r["market"], ""), r["date"])
    return last, mkt


def make_rows(quotes, last):
    """報價列 → 日 K 列；官方資料已經有的那天不重複做"""
    rows = []
    for m in quotes:
        code, b = str(m.get("c", "")), live_quotes.bar(m)
        if b and code in last and b[0] > last[code][0]:
            rows.append([b[0], code, "TWSE" if m.get("ex") == "tse" else "TPEX", *b[2:]])
    return rows


def make_adjust(rows, last, ref, have=()):
    """今天除權息的 → 係數列（沿用上一輪的那幾檔也要算，不然會變成大跌）"""
    out = []
    for date, code, market, o, *_ in rows:
        k = ref.k(code, market, date, last[code][0], last[code][1], o) if code in last and (code, date) not in have else 1.0
        if k != 1.0:
            out.append([code, date, k])
    return out


def main():
    site = os.environ.get("SITE_URL", "").rstrip("/")
    if not site:
        sys.exit("缺少 SITE_URL")
    data = os.path.join(ROOT, "data")
    for f in ("intraday.csv", "intraday_adjust.csv", "intraday_meta.json"):
        if os.path.exists(os.path.join(data, f)): os.remove(os.path.join(data, f))
    groups = list(csv.DictReader(open(os.path.join(data, "groups_tw_all.csv"), encoding="utf-8")))
    last, mkt = last_closes(ROOT)
    ap = os.path.join(data, "adjust.csv")
    have = {(r["code"], r["exdate"]) for r in csv.DictReader(open(ap, encoding="utf-8"))} if os.path.exists(ap) else set()
    chs = [("tse_" if (g.get("市場") or "").upper().startswith("TWSE") else "otc_") + g["代號"] + ".tw" for g in groups if g["代號"].isdigit() and len(g["代號"]) == 4]
    today = tw_today(); prev, prev_hms = load_prev(today)
    now_hm = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=8)).strftime("%H:%M")
    quotes = live_quotes.fetch_all(site, order_codes(chs, prev))                   # 上一輪沒抓到的排前面
    rows = make_rows(quotes, last)
    dmax = max((r[0] for r in rows), default=today if prev else "")               # 整輪都抓不到：用上一輪的資料，網站不要變空
    hms = max((b[1][:5] for b in map(live_quotes.bar, quotes) if b and b[0] == dmax), default="")
    carried = 0
    if dmax == today:
        rows, carried = merge_carry(rows, prev)                                    # 12/17 這輪沒抓到的沿用上一輪的價，不要變成停牌
        hms = live_quotes.cap_hms(hms, now_hm) or prev_hms
    adjs = make_adjust(rows, last, exref.load(mkt), have)
    print("盤中資料：", len(rows), "檔（沿用上一輪", carried, "檔）；日期", dmax, "時間", hms, "；今日除權息", len(adjs), "檔", [a[0] for a in adjs][:20])
    if len(rows) < 100:
        if len(quotes) >= 100:
            print("報價還停在上一個交易日（休市，或還沒開盤）"); sys.exit(3)      # 結束碼 3：intraday_loop.sh 用來判斷休市
        sys.exit("報價沒拿到，不更新")
    with open(os.path.join(data, "intraday.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["date", "code", "market", "open", "high", "low", "close", "volume"]); w.writerows(rows)
    with open(os.path.join(data, "intraday_adjust.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["code", "exdate", "k"]); w.writerows(adjs)
    save_prev(rows, dmax, hms)
    json.dump({"date": dmax, "hms": hms, "n": len(rows), "carried": carried}, open(os.path.join(data, "intraday_meta.json"), "w"))


if __name__ == "__main__":
    main()
