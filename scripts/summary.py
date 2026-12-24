"""個股「AI 摘要」（11/29 使用者選定：K 線視窗第三分頁；沒新聞的股票不產生，前端就不顯示）。
每天台灣 19:00 由 Worker 觸發 summary.yml：對優先名單（關注清單＋成交值前 100，要有近 30 天 AI 判過的新聞）＋「我的自選」（12/24 使用者同意加入，沒新聞就只靠財報），
先做沒有摘要的和最舊的；內容沒變、5 天內做過的跳過，把免費額度留給缺的。
把月營收年增、累計 EPS、近期新聞判斷交給 Gemini，寫成 {b 偏多／偏空／中性, r 營收獲利, n 消息重點, j 整體判斷}，存 news-data 的 sum.json。
用法：python3 scripts/summary.py <news-data 資料夾>；環境變數 GEMINI_API_KEY；SUM_FORCE=1 同一天也重做。"""
import csv, hashlib, json, os, re, sys, time, urllib.request, urllib.error
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TW = timezone(timedelta(hours=8))
MODELS = ("gemini-3.5-flash-lite", "gemini-3.5-flash")
MAX_CALLS, GAP, NEWS_DAYS, NEWS_MAX, WORKERS = 220, 5, 30, 10, 2      # 11/29 使用者同意從 150 提高到 220，讓 187 檔一次做完
FRESH, KEEP = 5, 7      # 內容沒變：未滿 5 天不重做；網站上滿 7 天算過期
BUDGET = 20 * 60        # 整批最多跑 20 分鐘（工作流程 25 分鐘會被砍掉，砍掉就什麼都沒存）
BIAS = ("偏多", "偏空", "中性")
PROMPT = ("你是台股資料整理助理。只根據下面資料，用繁體中文輸出 JSON（不要其他文字）：{\"b\":\"偏多、偏空或中性\",\"r\":\"營收與獲利趨勢，一到兩句，要有數字\","
          "\"n\":\"近期消息重點，利多與利空各舉一例；沒有就寫「無」\",\"j\":\"整體判斷與理由，一句話\","
          "\"p\":\"公司簡介（180 字內）：①主要產品與營收主要來自哪些業務（不要寫百分比數字）；②市場現在關注這家公司的題材與成長動能（優先採用資料裡的「最新題材」與近期消息，其次是你對近期產業趨勢的認識，例如客製化 ASIC、AI 伺服器、先進封裝），不要只寫過去的舊業務；③最近轉型或新推出的產品。不確定的不要寫\","
          "\"pu\":[\"利多、成長的重點片語\"],\"pd\":[\"利空、衰退的重點片語\"]}。pu、pd 的片語必須原樣出現在 r、n、j 的文字裡，每個 12 字以內，各最多 4 個，沒有就給空陣列。"
          "規則：不要給買賣建議、不要預測股價、資料沒有的不要編造；b 要依營收獲利與消息的實際方向判斷，偏空就寫偏空。\n\n")


def load_json(p, d):
    try:
        return json.load(open(p, encoding="utf-8"))
    except Exception:
        return d


def _group_of():
    m = {}
    try:
        for r in csv.DictReader(open(os.path.join(ROOT, "data", "groups_tw_all.csv"), encoding="utf-8")):
            m[r["代號"]] = [x for x in [r.get("主族群", "")] + (r.get("副族群") or "").split("+") if x.strip()]
    except Exception:
        pass
    return m


def _biz_of():
    m = {}
    try:
        for r in csv.DictReader(open(os.path.join(ROOT, "data", "groups_tw_all.csv"), encoding="utf-8")):
            if r.get("業務"): m[r["代號"]] = r["業務"]
    except Exception:
        pass
    return m


BIZ_OF = _biz_of()   # 12/21 試算表的產業別（這家做什麼），簡介的依據
GROUP_OF = _group_of()   # 12/8 使用者：簡介旁的族群按鈕一律照網站自己的族群分類，不讓 AI 另外挑
THEMES = load_json(os.path.join(ROOT, "site", "themes.json"), {})   # 12/8 使用者：公司簡介要寫市場現在看的題材；重點個股可在 site/themes.json 手動寫最新題材（優先採用）


def build_ctx(code, name, items, eps, rev_all, months, now):
    """回傳 (給 AI 的資料文字, 近 30 天有 AI 判斷的新聞數)。rev_all＝{YYYY-MM: {代號: 千元}}。"""
    L = [f"股票：{code} {name}"]
    if GROUP_OF.get(code):
        L.append("本股在網站的族群分類：" + "、".join(GROUP_OF[code]))
    if BIZ_OF.get(code):
        L.append(f"產業別／主要業務（站長提供，優先採用）：{BIZ_OF[code]}")
    if THEMES.get(code):
        L.append(f"最新題材（站長提供，優先採用）：{THEMES[code]}")
    for ym in months:
        a = rev_all.get(ym, {}).get(code); b = rev_all.get(f"{int(ym[:4]) - 1}{ym[4:]}", {}).get(code)
        if a:
            L.append(f"{ym} 月營收 {a / 1e5:.1f} 億元" + (f"，年增 {(a / b - 1) * 100:+.1f}%" if b else ""))
    if eps.get(code):
        L.append("累計 EPS：" + "、".join(f"{k} {v}" for k, v in sorted(eps[code].items())[-4:]))
    n = 0
    for it in sorted(items, key=lambda x: -x.get("t", 0)):
        if now - it.get("t", 0) > NEWS_DAYS * 86400 or n >= NEWS_MAX:
            continue
        for a in it.get("ai") or []:
            if a.get("c") == code:
                if a.get("m") == 0:
                    break                            # 12/8：只是順帶提到這家公司的文章不餵 AI（避免判斷被別家新聞污染）
                L.append(f"消息（{'利多' if a['d'] > 0 else '利空' if a['d'] < 0 else '持平'}）：{it['title']}｜{a.get('w', '')}")
                n += 1
                break
    return "\n".join(L), n


def rev_facts(code, rev_all):
    """11/29 使用者：摘要要有「月營收創歷史新高」星星＋對比上月（月增）、去年同月（年增）的升降箭頭。全部用 data/rev 直接算，不靠 AI。
    歷史新高＝最新一個月的營收 ≥ 這檔所有更早月份（資料從 data/rev 最早月份起，至少 13 個月才標）。回傳 None＝沒有資料。"""
    ms = [m for m in sorted(rev_all) if rev_all[m].get(code)]
    if not ms:
        return None
    ym = ms[-1]; v = rev_all[ym][code]
    y, mo = int(ym[:4]), int(ym[5:7]); pm = f"{y - (mo == 1)}-{(mo - 2) % 12 + 1:02d}"
    pv, yv = rev_all.get(pm, {}).get(code), rev_all.get(f"{y - 1}-{mo:02d}", {}).get(code)
    return {"m": ym, "v": round(v / 1e5, 1), "mom": round((v / pv - 1) * 100, 1) if pv else None, "yoy": round((v / yv - 1) * 100, 1) if yv else None,
            "hi": len(ms) >= 13 and all(v >= rev_all[m][code] for m in ms[:-1]), "since": ms[0]}


def parse(txt):
    """把 AI 回的文字整理成 {b,r,n,j}；格式不對回 None。"""
    try:
        m = re.search(r"\{.*\}", txt, re.S)
        d = json.loads(m.group(0))
        out = {k: str(d.get(k, "")).strip() for k in ("b", "r", "n", "j")}
        if out["b"] not in BIAS or not out["r"] or not out["j"]:
            return None
        out["n"] = out["n"] or "無"
        out = {k: v[:300] for k, v in out.items()}
        pf = str(d.get("p", "")).strip()[:300]              # 12/8 使用者：摘要多一段公司簡介（主要產品、營收來源、近期轉型）；含買賣建議字眼的不收
        if pf and not re.search(r"建議|買進|賣出|看漲|看跌|目標價|可望|飆", pf):
            out["p"] = pf
        body = out["r"] + out["n"] + out["j"]
        for k in ("pu", "pd"):                     # 11/29 紅字（利多）綠字（利空）重點：只收真的出現在文字裡、長度合理的片語
            v = d.get(k) if isinstance(d.get(k), list) else []
            out[k] = [x.strip() for x in v if isinstance(x, str) and 2 <= len(x.strip()) <= 20 and x.strip() in body][:4]
        return out
    except Exception:
        return None


class Quota(Exception):
    """額度用完；daily=False 是「這一分鐘太多」，等一下就能再問。"""
    def __init__(self, model, daily=True):
        super().__init__(model); self.daily = daily


def sig(ctx):
    """這檔資料的指紋：營收、EPS、分類＋最新一則消息；沒變就不用重寫。"""
    L = ctx.split("\n"); nw = [x for x in L if x.startswith("消息（")]
    return hashlib.md5("\n".join([x for x in L if not x.startswith("消息（")] + nw[:1]).encode()).hexdigest()[:10]


def age_of(x, today):
    try:
        return (datetime.strptime(today, "%Y-%m-%d") - datetime.strptime(x["d"], "%Y-%m-%d")).days
    except Exception:
        return 999


def plan(cand, old, today, fav=()):
    """cand＝[(代號, 資料文字)]。回傳今晚要做的，照順序：沒有摘要或快過期的 → 其餘有新內容的，都是最舊的先做，同天自選先做。"""
    todo = []
    for c, ctx in cand:
        x = old.get(c) or {}; a = age_of(x, today)
        if a < FRESH and x.get("k") == sig(ctx):
            continue
        todo.append(((-a, c not in fav, c), c, ctx))
    return [(c, ctx) for _, c, ctx in sorted(todo)]


def keep_old(old, today):
    return {c: x for c, x in old.items() if age_of(x, today) < KEEP}


def ask(key, model, prompt):
    req = urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
        data=json.dumps({"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"responseMimeType": "application/json"}}).encode(),
        headers={"Content-Type": "application/json", "x-goog-api-key": key})
    try:
        r = json.loads(urllib.request.urlopen(req, timeout=90).read().decode())
        return r["candidates"][0]["content"]["parts"][0]["text"]
    except urllib.error.HTTPError as e:
        if e.code == 429:
            try:
                body = e.read().decode("utf-8", "replace")
            except Exception:
                body = ""
            raise Quota(model, not re.search(r"PerMinute", body) or "PerDay" in body)
        raise


def main(nd):
    key = os.environ.get("GEMINI_API_KEY", "")
    today = datetime.now(TW).strftime("%Y-%m-%d")
    prev = load_json(os.path.join(nd, "sum.json"), {})
    if prev.get("d") == today and os.environ.get("SUM_FORCE") != "1":
        print("今天已經做過，略過"); return
    import news
    pri = news.priority_codes()
    if len(pri) < 50:
        print("優先名單讀不到（<50 檔），這輪不做，保留舊的"); return
    nm = {r["代號"]: r["名稱"] for r in csv.DictReader(open(os.path.join(ROOT, "data", "groups_tw_all.csv"), encoding="utf-8"))}
    items = load_json(os.path.join(nd, "items.json"), [])
    eps = load_json(os.path.join(ROOT, "data", "eps_cum.json"), {})
    rd = os.path.join(ROOT, "data", "rev")
    names = sorted(f[:-5] for f in os.listdir(rd))
    rev_all = {ym: load_json(os.path.join(rd, ym + ".json"), {}) for ym in names}
    last3 = names[-3:]
    now = time.time(); old = prev.get("s", {}); cand = []
    try:                                        # 12/24 使用者同意：我的自選也預先做（只印檔數，代號不進公開紀錄）
        fav = {c for c in json.loads(news.kv_read("fav/TW")) if re.fullmatch(r"[1-9]\d{3}", str(c))}
    except Exception as e:
        fav = set(); print("我的自選讀不到（略過）：", type(e).__name__, getattr(e, "code", ""))
    for c in sorted(pri | fav):
        ctx, n = build_ctx(c, nm.get(c, ""), items, eps, rev_all, last3, now)
        if n > 0 or (c in fav and c in nm and ("月營收" in ctx or "累計 EPS" in ctx)):
            cand.append((c, ctx))
    todo = plan(cand, old, today, fav)
    print(f"優先 {len(pri)} 檔、自選 {len(fav)} 檔，可做 {len(cand)} 檔；內容沒變跳過 {len(cand) - len(todo)} 檔，這次要做 {len(todo)} 檔")
    done, calls = run(key, todo)
    res = keep_old(old, today)
    for c, got in done.items():
        if not got.get("p") and BIZ_OF.get(c):          # 12/21 保底：AI 沒寫簡介時，用試算表的產業別與族群組一句（簡介日期 pdt 一樣記，下次摘要會重寫）
            got["p"] = f"{nm.get(c, c)}：{BIZ_OF[c]}" + ("；本站歸類" + "、".join(GROUP_OF[c]) if GROUP_OF.get(c) else "") + "。"
        if got.get("p"):
            got["pdt"] = today
        res[c] = {**got, "d": today, "rv": rev_facts(c, rev_all)}
    if todo and not done:
        print("一檔都沒做成，不覆蓋舊的"); return
    json.dump({"d": today, "s": res}, open(os.path.join(nd, "sum.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print(f"完成：新做 {len(done)} 檔，現有共 {len(res)} 檔，呼叫 {calls} 次；可做的還缺 {sum(c not in res for c, _ in cand)} 檔")


def run(key, todo, prompt=PROMPT, max_calls=MAX_CALLS, workers=WORKERS, ask_fn=None, sleep=time.sleep, budget=BUDGET):
    """依序問 AI，回傳 ({代號: 摘要}, 呼叫次數)。某型號今天額度用完就只用另一個型號，全部用完才停；「一分鐘太多」等 60 秒再問（整批最多等 3 次）。"""
    import threading, concurrent.futures as cf
    ask_fn = ask_fn or ask; end = time.time() + budget
    lock = threading.Lock(); st = {"calls": 0, "dead": set(), "waits": 0}

    def one(item):                              # 11/29 使用者同意：同時問 2 檔，每個工人每次呼叫後仍等 GAP 秒，整體每分鐘次數不超過限制
        c, ctx = item
        for model in MODELS:
            for _ in range(2):
                with lock:
                    if model in st["dead"]:
                        break
                    if st["calls"] >= max_calls or time.time() > end:
                        return c, None
                    st["calls"] += 1
                try:
                    got = parse(ask_fn(key, model, prompt + ctx)); sleep(GAP)
                    if got:
                        return c, {**got, "k": sig(ctx)}
                    break
                except Quota as q:
                    with lock:
                        wait = not q.daily and st["waits"] < 3
                        if wait: st["waits"] += 1
                        else: st["dead"].add(model)
                    print("這分鐘太多，等 60 秒" if wait else "今天額度用完", model)
                    if not wait: break
                    sleep(60)
                except Exception as e:
                    print(model, "失敗", type(e).__name__, getattr(e, "code", "")); sleep(GAP); break
        return c, None

    with cf.ThreadPoolExecutor(workers) as ex:
        return {c: g for c, g in ex.map(one, todo) if g}, st["calls"]


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "nd")
