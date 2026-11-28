"""財報／消息摘要試做（研究，11/28 使用者要求）：挑幾檔個股，把「近 30 天新聞判斷、最近月營收年增、累計 EPS」交給 Gemini，請它寫三句話摘要。
只印出結果給使用者看效果，不寫進網站、不存檔。用法（GitHub 工作 summary_trial.yml 跑，金鑰用 GEMINI_API_KEY）：python3 scripts/research/summary_trial.py 2330 2610 …"""
import csv, json, os, sys, time, urllib.request
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
KEY = os.environ.get("GEMINI_API_KEY", ""); codes = sys.argv[1:] or ["2330", "2317", "2610", "2645", "3037"]
nm = {r["代號"]: r["名稱"] for r in csv.DictReader(open(os.path.join(ROOT, "data", "groups_tw_all.csv"), encoding="utf-8"))}
items = json.loads(urllib.request.urlopen("https://raw.githubusercontent.com/jrnobleyou-lgtm/tw-stock-pattern/news-data/items.json", timeout=60).read().decode())
eps = json.load(open(os.path.join(ROOT, "data", "eps_cum.json"), encoding="utf-8"))
months = sorted(f[:-5] for f in os.listdir(os.path.join(ROOT, "data", "rev")))[-3:]
def rev(code, ym):
    try: return json.load(open(os.path.join(ROOT, "data", "rev", ym + ".json")))[code]
    except Exception: return None
def ctx(code):
    L = [f"股票：{code} {nm.get(code, '')}"]
    for ym in months:
        a, b = rev(code, ym), rev(code, f"{int(ym[:4]) - 1}{ym[4:]}")
        if a: L.append(f"{ym} 月營收 {a / 1e5:.1f} 億元" + (f"，年增 {(a / b - 1) * 100:+.1f}%" if b else ""))
    if eps.get(code): L.append("累計 EPS：" + "、".join(f"{k} {v}" for k, v in sorted(eps[code].items())[-4:]))
    now = time.time(); n = 0
    for it in sorted(items, key=lambda x: -x.get("t", 0)):
        if now - it.get("t", 0) > 30 * 86400 or n >= 10: continue
        for a in it.get("ai") or []:
            if a.get("c") == code: L.append(f"消息（{'利多' if a['d'] > 0 else '利空' if a['d'] < 0 else '持平'}）：{it['title']}｜{a.get('w', '')}"); n += 1; break
    return "\n".join(L)
P = "你是台股分析助理。根據下面資料，用繁體中文寫三句話摘要：①營收與獲利趨勢 ②近期消息重點（利多利空各舉一例，沒有就說沒有）③一句整體偏多／偏空／中性的判斷與理由。只能用提供的資料，不要編造數字；資料不足就直接說資料不足。\n\n"
for code in codes:
    c = ctx(code); print("=" * 60); print(c); print("-" * 20, "Gemini 摘要")
    for model in ("gemini-3.5-flash-lite", "gemini-3.5-flash"):
        try:
            req = urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent", data=json.dumps({"contents": [{"parts": [{"text": P + c}]}]}).encode(), headers={"content-type": "application/json", "x-goog-api-key": KEY})
            r = json.loads(urllib.request.urlopen(req, timeout=90).read().decode()); print(f"[{model}]", r["candidates"][0]["content"]["parts"][0]["text"].strip()); break
        except Exception as e: print(f"[{model}] 失敗：{str(e)[:100]}")
