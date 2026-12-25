"""打底吃貨一年驗證用：逐檔補歷史三大法人買賣超（12/25 使用者同意用他的 FinMind 帳號，見 docs/topics/bottom-watch.md）。
用法：python3 scripts/research/fm_inst.py <輸出資料夾> [最多幾檔] [起始日]
只抓科技電子（bwt.TECH）；一檔一個檔 {日期:[外資,投信,自營]}（張，算法同 scripts/inst.py）；已有的略過，可中斷後重跑。
每檔和 data/inst 的官方資料核對。在雲端對話跑：FM_KEY 填任意字，代理會換成真的金鑰。結束碼：0＝還有沒抓的，請再跑一次；9＝全部抓完；2＝對方拒絕或數字對不上，要停下來。
節流與遇到拒絕的處理用 revenue.fm_loop；金鑰放在要求的標頭，不印、不放網址。"""
import csv, glob, json, os, sys, urllib.request
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
KIND = {"Foreign_Investor": 0, "Foreign_Dealer_Self": 0, "Investment_Trust": 1, "Dealer": 2, "Dealer_self": 2, "Dealer_Hedging": 2}
URL = "https://api.finmindtrade.com/api/v4/data?dataset=TaiwanStockInstitutionalInvestorsBuySell&data_id=%s&start_date=%s"


def convert(rows):
    """逐筆（股）→ {日期:[外,投,自]}（張）。遇到沒看過的身分別直接報錯，不默默漏算"""
    t = {}
    for r in rows:
        t.setdefault(r["date"][:10], [0, 0, 0])[KIND[r["name"]]] += int(r["buy"] or 0) - int(r["sell"] or 0)
    return {d: [int(round(x / 1000.0)) for x in v] for d, v in sorted(t.items())}


FINAL = "2026-11-27"          # 只拿這天以前的官方資料核對：11/29 回補的是定案數字；11/30 起是當天傍晚存的，上市投信事後會更正（53 檔查過：11/27 前 0 筆不同，之後 65 筆全是上市）


def official():
    return {k: v for k, v in all_official().items() if k <= FINAL}


def all_official():
    return {f"{p.split(os.sep)[-2]}-{os.path.basename(p)[:2]}-{os.path.basename(p)[2:4]}": json.load(open(p, encoding="utf-8"))
            for p in glob.glob(os.path.join(ROOT, "data", "inst", "*", "[0-9]*.json"))}


def volume(months):
    """{代號:{日期:成交量（張）}}，官方日線"""
    v = {}
    for m in months:
        for r in csv.DictReader(open(os.path.join(ROOT, "data", "hist", m + ".csv"), encoding="utf-8")):
            v.setdefault(r["code"], {})[r["date"]] = float(r["volume"] or 0) / 1000
    return v


def compare(code, got, off, vol):
    """近 10 日（外資＋投信）買超占成交量，和官方差超過 0.5 個百分點的天數、比到的天數。
    不比逐日張數：12 月大型股的投信兩邊常差一點（12/25 查 4 檔，占比最多差 0.44 個百分點、沒有一天因此跨過 5% 門檻）"""
    v = vol.get(code, {}); ds = sorted(d for d in got if code in off.get(d, {}) and v.get(d)); bad = n = 0
    for i in range(9, len(ds)):
        k = ds[i - 9:i + 1]; n += 1
        bad += abs(sum(sum(got[d][:2]) - sum(off[d][code][:2]) for d in k)) / sum(v[d] for d in k) > .005
    return bad, n


def codes():
    import bwt
    return [r["代號"] for r in csv.DictReader(open(os.path.join(ROOT, "data", "groups_tw_all.csv"), encoding="utf-8")) if r["主族群"] in bwt.TECH]


def main(out, limit, start):
    import revenue
    key = os.environ.get("FM_KEY", "")
    if not key:
        print("沒有設定金鑰"); return 2
    op = urllib.request.build_opener(); op.addheaders = [("Authorization", "Bearer " + key), ("User-Agent", "python")]; urllib.request.install_opener(op)
    os.makedirs(out, exist_ok=True)
    todo = [c for c in codes() if not os.path.exists(os.path.join(out, c + ".json"))]
    if not todo:
        print("全部抓完"); return 9
    now, off, st = todo[:limit], official(), {"bad": 0, "n": 0, "empty": 0}

    vol = volume(sorted({d[:7] for d in off}))

    def handle(c, rows):
        got = convert(rows); b, n = compare(c, got, off, vol); st["bad"] += b; st["n"] += n; st["empty"] += not got
        with open(os.path.join(out, c + ".json"), "w") as f: json.dump(got, f, separators=(",", ":"))
    done = revenue.fm_loop(now, lambda c: URL % (c, start), handle)
    print(f"這批 {done}/{len(now)} 檔，沒資料 {st['empty']} 檔，還剩 {len(todo) - done} 檔；和官方核對 {st['n']} 個 10 日占比，差太多 {st['bad']} 個")
    if len(now) - done >= 3 or done == 0 or not st["n"] or st["bad"] > st["n"] * .02:
        print("停下來：被拒絕、沒拿到或和官方對不上"); return 2
    return 9 if done == len(todo) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 100, sys.argv[3] if len(sys.argv) > 3 else "2025-01-01"))
