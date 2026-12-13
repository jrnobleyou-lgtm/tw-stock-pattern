"""美股資料與 Cloudflare KV 同步（資料不進公開的 GitHub）。
  us_sync.py pull  → 下載 state/hist.csv.gz、state/groups_us.csv 到 data/
  us_sync.py push  → 上傳 site/admin/ 的頁面檔案、歷史資料與狀態
身分：GitHub Actions 用 OIDC（不需要金鑰）；本機用環境變數 INGEST_KEY。"""
import base64, csv, io, datetime, glob, gzip, hashlib, json, os, sys, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.environ.get("SITE_URL", "https://news-findstockpattern-swing-breakout.news-stockpatten.workers.dev").rstrip("/")
API = SITE + "/api/us-ingest"

def headers():
    h = {"User-Agent": "Mozilla/5.0"}
    if os.environ.get("INGEST_KEY"):
        h["X-Ingest-Key"] = os.environ["INGEST_KEY"]
    elif os.environ.get("ACTIONS_ID_TOKEN_REQUEST_URL"):
        req = urllib.request.Request(os.environ["ACTIONS_ID_TOKEN_REQUEST_URL"] + "&audience=tw-stock-us",
                                     headers={"Authorization": "Bearer " + os.environ["ACTIONS_ID_TOKEN_REQUEST_TOKEN"]})
        h["Authorization"] = "Bearer " + json.loads(urllib.request.urlopen(req, timeout=30).read())["value"]
    else:
        sys.exit("沒有上傳身分（INGEST_KEY 或 GitHub OIDC）")
    return h

def get(key):
    try:
        return urllib.request.urlopen(urllib.request.Request(API + "?key=" + key, headers=headers()), timeout=60).read()
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise

def put(key, data):
    import time
    for i in range(4):
        try:
            urllib.request.urlopen(urllib.request.Request(API + "?key=" + key, data=data, method="PUT",
                                   headers={**headers(), "Content-Type": "application/octet-stream"}), timeout=120).read()
            return
        except urllib.error.HTTPError as e:
            if e.code < 500 or i == 3: raise
            time.sleep(3 * (i + 1))

def post(files, meta=None):
    body = json.dumps({"files": {k: base64.b64encode(v).decode() for k, v in files.items()}, **({"meta": meta} if meta else {})}).encode()
    r = urllib.request.urlopen(urllib.request.Request(API, data=body, method="POST", headers={**headers(), "Content-Type": "application/json"}), timeout=120)
    return json.loads(r.read())

NSH, NST = 256, 8                      # 個股 K 線分成 256 包、歷史資料分成 8 包（KV 每筆上限 25MB、每天寫入 1000 次）
def shard(code, n):
    h = 0
    for ch in code:
        h = (h * 31 + ord(ch)) % 1000003
    return h % n

if sys.argv[1:] == ["pull-live"]:                     # 11/21 只重算畫線股：下載目前線上的 data.js 到 live/
    os.makedirs(os.path.join(ROOT, "live"), exist_ok=True)
    b = get("site/data.js")
    if not b: sys.exit("線上沒有美股 data.js")
    open(os.path.join(ROOT, "live", "data.js"), "wb").write(b)
    print("已下載線上 data.js", len(b))
elif sys.argv[1:] == ["push-partial"]:                 # 只上傳補好的 data.js 與比對結果（3 筆 KV 寫入）
    old = json.loads(get("state/manifest.json") or b"{}")
    for k, pth in (("site/data.js", os.path.join(ROOT, "live", "data.js")), ("site/recmp.json", os.path.join(ROOT, "live", "recmp.json"))):
        b = open(pth, "rb").read(); put(k, b); old[k] = hashlib.md5(b).hexdigest()
    put("state/manifest.json", json.dumps(old).encode())
    print("已上傳補好的 data.js 與比對結果")
elif sys.argv[1:] == ["push-wm"]:                     # 11/24 個股 10 年週K／月K（us_wm.py wm 產生，128 包；內容沒變就不寫）
    old = json.loads(get("state/wm_manifest.json") or b"{}"); man = {}; n = 0
    H = headers(); headers = lambda: H
    for pth in sorted(glob.glob(os.path.join(ROOT, "data", "us", "wm", "*.json"))):
        k = "site/mw/" + os.path.basename(pth); b = open(pth, "rb").read(); man[k] = hashlib.md5(b).hexdigest()
        if old.get(k) != man[k]:
            put(k, b); n += 1
    put("state/wm_manifest.json", json.dumps(man).encode())
    print("週月K 上傳", n, "包（共", len(man), "包）")
elif sys.argv[1:] == ["pull"]:
    os.makedirs(os.path.join(ROOT, "data", "us"), exist_ok=True)
    for name in ("groups_us.csv", "groups_us_all.csv"):
        g = get("state/" + name)
        if g: open(os.path.join(ROOT, "data", name), "wb").write(g)
    try:                                             # 12/13 美股 ETF 專區清單（試算表「ETF清單_美股」，apply_etf_us.py 寫入 KV）
        eb = get("state/etf_us.csv")
        if eb and eb.startswith("代號".encode()):
            open(os.path.join(ROOT, "data", "etf_us.csv"), "wb").write(eb)
        print("ETF 清單", bool(eb))
    except Exception as e:
        print("ETF 清單略過", repr(e)[:60])
    try:                                             # 12/9 庫存的槓桿／反向 ETF 清單（Worker 寫入 state/groups_us_lev.csv）：併入全市場清單，推回 KV 前會濾掉（見 push）
        lv = get("state/groups_us_lev.csv")
        pa = os.path.join(ROOT, "data", "groups_us_all.csv")
        if lv and lv.startswith("代號".encode()) and os.path.exists(pa):
            have = {r["代號"] for r in csv.DictReader(open(pa, encoding="utf-8"))}
            add_ = [r for r in csv.DictReader(io.StringIO(lv.decode("utf-8"))) if r["代號"] not in have]
            if add_:
                with open(pa, "a", newline="", encoding="utf-8") as f:
                    w = csv.writer(f)
                    for r in add_: w.writerow([r["代號"], r["名稱"], r["產業別"], r["主族群"], r["把握度"]])
            print("槓桿／反向 ETF 併入", len(add_), "檔")
    except Exception as e:
        print("槓桿清單略過", repr(e)[:60])
    try:                                             # 管理者在美股畫的線（分析時比對系統形態用）
        dl = get("draw-list/US")
        if dl: open(os.path.join(ROOT, "data", "us", "draw.json"), "wb").write(dl)
    except Exception as e:
        print("讀不到美股畫線（略過）", repr(e)[:80])
    parts = [get(f"state/hist_{k}.csv.gz") for k in range(NST)]
    if all(parts):
        with open(os.path.join(ROOT, "data", "us", "hist.csv"), "wb") as f:
            for k, b in enumerate(parts):
                t = gzip.decompress(b)
                f.write(t if k == 0 else t.split(b"\n", 1)[1])
    print("下載：歷史", all(parts))
elif sys.argv[1:] == ["push"]:
    old = json.loads(get("state/manifest.json") or b"{}")
    files, man = {}, {}
    def add(k, b):
        man[k] = hashlib.md5(b).hexdigest()
        if old.get(k) != man[k]:
            files[k] = b                              # 只上傳有變動的
    for name in ("index.html", "data.js"):
        add("site/" + name, open(os.path.join(ROOT, "site", "us", name), "rb").read())
    fp_ = os.path.join(ROOT, "site", "us", "funds.json")      # 11/20 專業資金期貨部位（cftc_funds.py 產生；沒有就略過）
    if os.path.exists(fp_):
        add("site/funds.json", open(fp_, "rb").read())
    sp_ = os.path.join(ROOT, "site", "us", "sentiment.json")  # 11/21 市場情緒（sentiment.py 產生；沒有就略過）
    if os.path.exists(sp_):
        add("site/sentiment.json", open(sp_, "rb").read())
    ip_ = os.path.join(ROOT, "site", "us", "idx.json")        # 11/24 美股指數與期貨 10 年日K（us_wm.py idx 產生；沒有就略過）
    if os.path.exists(ip_):
        add("site/idx.json", open(ip_, "rb").read())
    for nm_ in ("etf.json", "etfk.json", "oas.json"):         # 12/13 ETF 專區清單與 K 線（us_etf.py）、高收益債利差（hyoas.py）；沒有就略過，KV 沿用上次的
        pp_ = os.path.join(ROOT, "site", "us", nm_)
        if os.path.exists(pp_):
            add("site/" + nm_, open(pp_, "rb").read())
    rp_ = os.path.join(ROOT, "site", "us", "recmp.json")      # 11/21 全市場比對結果（analyze.py 產生）
    if os.path.exists(rp_):
        add("site/recmp.json", open(rp_, "rb").read())
    fnd = os.path.join(ROOT, "site", "us", "fn")      # 11/18 美股季財報（us_fin.py 產生，32 包；內容沒變就不寫）
    for pth in sorted(glob.glob(os.path.join(fnd, "*.json"))) if os.path.isdir(fnd) else []:
        add("site/fn/" + os.path.basename(pth), open(pth, "rb").read())
    # 個股 K 線：方案 B（底包＋近期包，見 us_store.py），只寫有變動的
    import us_store
    D0 = json.loads(open(os.path.join(ROOT, "site", "us", "data.js"), encoding="utf-8").read()[len("window.DATA="):-1])
    stocks = {os.path.basename(p)[:-5]: us_store.to_rows(json.load(open(p))["bars"], D0["dates"])
              for p in glob.glob(os.path.join(ROOT, "site", "us", "s", "*.json"))}
    tw_wd = (datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8)))).weekday()
    kw, kman = us_store.plan(D0["dates"], stocks, old.get("kline", {}), tw_wd)
    files.update(kw)
    lines = open(os.path.join(ROOT, "data", "us", "hist.csv"), "rb").read().split(b"\n")
    head, parts = lines[0], [[] for _ in range(NST)]
    for ln in lines[1:]:
        if ln:
            parts[shard(ln.split(b",", 2)[1].decode(), NST)].append(ln)
    for k in range(NST):
        files[f"state/hist_{k}.csv.gz"] = gzip.compress(b"\n".join([head] + parts[k]) + b"\n")
    for name in ("groups_us.csv", "groups_us_all.csv"):
        pth = os.path.join(ROOT, "data", name)
        if os.path.exists(pth):
            raw = open(pth, "rb").read()
            if name == "groups_us_all.csv":           # 槓桿／反向 ETF 列（把握度＝槓桿）不推回 KV，免得週六同步比對到
                ls = raw.decode("utf-8").split("\n"); raw = "\n".join(l for l in ls if not l.rstrip("\r").endswith(",槓桿")).encode("utf-8")
            add("state/" + name, raw)
    man["kline"] = kman
    files["state/manifest.json"] = json.dumps(man).encode()
    us_store.check_cap(files)                       # 超過上限就停，一筆都不寫
    print("本次寫入", len(files), "筆：底包", sum(k.startswith("site/sh/") for k in files), "、近期包", sum(k.startswith("site/rc/") for k in files),
          "、K 線底包截止", kman["base"]["cutoff"])
    D = json.loads(open(os.path.join(ROOT, "site", "us", "data.js"), encoding="utf-8").read()[len("window.DATA="):-1])
    meta = {"asof": D["asof"], "stocks": len(D["stocks"]), "missing": D.get("missing", [])[:50], "missingN": len(D.get("missing", [])),
            "updated": datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).strftime("%Y-%m-%d %H:%M（台灣時間）")}
    H = headers()                                    # 取一次身分（GitHub OIDC 有效期約 5 分鐘以上，足夠）
    headers = lambda: H
    keys = sorted(files, key=lambda k: k == "state/manifest.json")   # manifest 最後寫，中途失敗下次會重傳
    for k in keys:
        put(k, files[k])
    put("meta", json.dumps(meta, ensure_ascii=False).encode())
    n = len(keys)
    print("上傳", n, "個檔案；資料日期", meta["asof"], "；股票", meta["stocks"])
else:
    sys.exit("用法：us_sync.py pull|push")
