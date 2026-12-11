"""12/4 美股個股「AI 摘要」（使用者 12/4 同意：和台股一樣有偏多／偏空／中性、紅綠重點）。
鐵則（使用者 12/3）：美股一切不可印進公開紀錄、不可上傳 artifact、不可推公開分支。→ 本程式完全不印內容，只印成功／失敗與數量；結果存 Cloudflare KV `state/us_sum.json`。
資料：KV `state/us_news.json`（近 72 小時、有 AI 判讀的新聞）＋ data/us/fin.json（SEC 季財報）。每檔一次 Gemini 呼叫，專用金鑰 GEMINI_API_KEY_5。
用法：python3 scripts/us_summary.py（由 us.yml 在產生頁面後執行，輸出全部丟掉）；US_SUM_FORCE=1 同一天也重做。"""
import json, os, sys, time, urllib.request, urllib.error
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TW = timezone(timedelta(hours=8))
import summary as S          # 沿用台股摘要的 parse／ask／Quota／型號
import us_news as UN         # 沿用 KV 讀寫身分
import us_fin

KV_SUM = "state/us_sum.json"
MAX_CALLS, GAP = 150, 5
DIRW = {1: "利多", 0: "持平", -1: "利空"}
PROMPT = ("你是美股資料整理助理。只根據下面資料，用繁體中文輸出 JSON（不要其他文字）：{\"b\":\"偏多、偏空或中性\",\"r\":\"營收與獲利趨勢，一到兩句\","
          "\"n\":\"近期消息重點，利多與利空各舉一例；沒有就寫「無」\",\"j\":\"整體判斷與理由，一句話\","
          "\"p\":\"公司簡介（180 字內，2～3 句事實）：主要產品與營收來源、市場現在關注這家公司的題材；不確定的不要寫，不要有買賣建議或看法\","
          "\"pu\":[\"利多、成長的重點片語\"],\"pd\":[\"利空、衰退的重點片語\"]}。pu、pd 的片語必須原樣出現在 r、n、j 的文字裡，每個 12 字以內，各最多 4 個。"
          "規則：不要給買賣建議、不要預測股價、資料沒有的不要編造；b 要依營收獲利與消息的實際方向判斷，偏空就寫偏空。\n\n")


def kv_url(key):
    return os.environ.get("SITE_URL", "https://news-findstockpattern-swing-breakout.news-stockpatten.workers.dev").rstrip("/") + "/api/us-ingest?key=" + key


def kv_get(key):
    try:
        return json.loads(urllib.request.urlopen(urllib.request.Request(kv_url(key), headers=UN.kv_headers()), timeout=60).read())
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise


def kv_put(key, data):
    b = json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode()
    urllib.request.urlopen(urllib.request.Request(kv_url(key), data=b, method="PUT", headers={**UN.kv_headers(), "Content-Type": "application/octet-stream"}), timeout=120).read()


def fin_lines(v):
    """把 us_fin.view 的結果轉成給 AI 的文字（單季 EPS、累計 EPS、季營收年增／季增、三率）。"""
    L = []
    if v.get("eps"):
        L.append("單季 EPS（美元，新到舊）：" + "、".join(f"{k} {e}" for k, e in v["eps"]))
    ey = v.get("ey")
    if ey and ey[2] is not None:
        L.append(f"{ey[0]} 年累計 EPS（Q1～Q{ey[1]}）{ey[2]}；去年同期 {ey[3]}；去年全年 {ey[4]}")
    for r in (v.get("q") or [])[:3]:
        if r[1] is None:
            continue
        L.append(f"{r[0]} 營收 {r[1] / 1e6:.1f} 十億美元，季增 {r[2]}%，年增 {r[3]}%；毛利率 {r[4]}%、營益率 {r[5]}%、淨利率 {r[6]}%")
    return L


def build_ctx(t, name, items, fin, now, days=30, nmax=10):
    L = [f"股票：{t} {name}"] + (fin_lines(fin) if fin else [])
    n = 0
    for it in sorted(items, key=lambda x: -x.get("t", 0)):
        if now - it.get("t", 0) > days * 86400 or n >= nmax:
            continue
        j = next((k for k in it.get("judge", []) if k.get("code") == t and k.get("why")), None)
        if not j:
            continue
        L.append(f"消息（{DIRW.get(j.get('dir'), '持平')}）：{it.get('title_zh') or it.get('title')}｜{j['why']}")
        n += 1
    return "\n".join(L), n


def main():
    key = os.environ.get("GEMINI_API_KEY_5", "")
    if not key:
        print("沒有 GEMINI_API_KEY_5"); return 1
    today = datetime.now(TW).strftime("%Y-%m-%d")
    prev = kv_get(KV_SUM) or {}
    if prev.get("d") == today and os.environ.get("US_SUM_FORCE") != "1":
        print("今天已經做過，略過"); return 0
    news = kv_get(UN.KV_KEY) or {}
    items = news.get("items") or []
    fin_all = json.load(open(os.path.join(ROOT, "data", "us", "fin.json")))
    names = {c["t"]: c["n"] for c in json.load(open(os.path.join(ROOT, "data", "us_alias.json"), encoding="utf-8"))["companies"]}
    now = time.time()
    tickers = sorted({t for it in items for t in it.get("main", [])})
    cand = []
    for t in tickers:
        ctx, n = build_ctx(t, names.get(t, t), [it for it in items if t in it.get("main", [])], us_fin.view(fin_all[t]) if t in fin_all else None, now)
        if n > 0:
            cand.append((t, ctx))
    old, res, calls = prev.get("s", {}), {}, 0
    for t, ctx in cand:
        if calls >= MAX_CALLS:
            break
        got = None
        for model in S.MODELS:
            calls += 1
            try:
                got = S.parse(S.ask(key, model, PROMPT + ctx))
                time.sleep(GAP)
                if got:
                    break
            except S.Quota:
                time.sleep(GAP)
                if model == S.MODELS[0]:
                    calls = MAX_CALLS
                break
            except Exception:
                time.sleep(GAP)
        if got:
            res[t] = {**got, "d": today}
        elif t in old:
            res[t] = old[t]
    if cand and len(res) < len(cand) * 0.5 and old:
        print("成功不到一半，不覆蓋舊的"); return 1
    kv_put(KV_SUM, {"d": today, "s": res})
    print(f"完成：{len(res)} 檔，呼叫 {calls} 次")
    return 0


if __name__ == "__main__":
    sys.exit(main())
