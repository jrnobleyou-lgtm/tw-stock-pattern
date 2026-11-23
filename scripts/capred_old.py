"""補 2016～2024-11-10 的「減資」還原事件 → data/adjust_cap.csv（code,exdate,k；k＝減資恢復買賣參考價÷停止買賣前收盤價，exdate＝恢復買賣日）。
（使用者 11/24：減資造成的價格斷崖要補。）上市 exchangeReport/TWTAUU、上櫃 bulletin/revivt，各年一次請求；證交所間隔 35 秒。
原始回應存 data/capred/<市場>_<年>.json（可續跑）。只留 4 位數代號、恢復買賣日 < 2024-11-11（之後的事件由 adjust.csv 負責）。"""
import csv, json, os, time, urllib.request
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "capred"); os.makedirs(RAW, exist_ok=True)
CUT = "2024-11-11"; YEARS = range(2016, 2025)
def get(url):
    for i in range(3):
        try:
            return json.loads(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read().decode("utf-8"))
        except Exception as e:
            print("  失敗", repr(e)[:80], flush=True); time.sleep(60 * (i + 1))
def roc(s):
    s = str(s).replace("年", "/").replace("月", "/").replace("日", "").strip()
    if "/" not in s and len(s) == 7: s = f"{s[:3]}/{s[3:5]}/{s[5:]}"
    y, m, d = s.split("/"); return f"{int(y) + 1911}-{int(m):02d}-{int(d):02d}"
def num(x):
    try: return float(str(x).replace(",", ""))
    except ValueError: return None
last = 0.0
for mk, tmpl in (("TWSE", "https://www.twse.com.tw/exchangeReport/TWTAUU?response=json&startDate={y}0101&endDate={y}1231"),
                 ("TPEX", "https://www.tpex.org.tw/www/zh-tw/bulletin/revivt?startDate={y}/01/01&endDate={y}/12/31&response=json")):
    for y in YEARS:
        p = os.path.join(RAW, f"{mk}_{y}.json")
        if os.path.exists(p): continue
        w = 35 - (time.time() - last)
        if mk == "TWSE" and w > 0: time.sleep(w)
        j = get(tmpl.format(y=y)); last = time.time()
        if j: json.dump(j, open(p, "w", encoding="utf-8"), ensure_ascii=False); print("已抓", mk, y, flush=True)
out = {}
for mk in ("TWSE", "TPEX"):
    for y in YEARS:
        p = os.path.join(RAW, f"{mk}_{y}.json")
        if not os.path.exists(p): continue
        j = json.load(open(p, encoding="utf-8"))
        rows = j.get("data", []) if mk == "TWSE" else (j.get("tables") or [{}])[0].get("data", [])
        for r in rows:
            d, code, a, b = r[0], str(r[1]).strip(), num(r[3]), num(r[4])
            if not (len(code) == 4 and code.isdigit()) or not a or not b: continue
            ex = roc(d)
            if ex >= CUT: continue
            k = round(b / a, 6)
            if abs(k - 1) < 1e-6: continue
            out[(code, ex)] = k
with open(os.path.join(ROOT, "data", "adjust_cap.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["code", "exdate", "k"])
    for (c, e), k in sorted(out.items()): w.writerow([c, e, k])
print("減資事件", len(out), "筆")
