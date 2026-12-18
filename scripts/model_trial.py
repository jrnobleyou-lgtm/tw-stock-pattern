"""12/18 臨時：實測 Gemini 型號（成功率／忙碌／秒數／與 3.5-flash-lite 判讀一致度）。只台股新聞，不印金鑰與內文；看完刪。
用法：python3 scripts/model_trial.py <news-data 資料夾> 型號1,型號2,..."""
import sys, os, json, time, collections
sys.path.insert(0, os.path.dirname(__file__))
import news as N

d, models = sys.argv[1], sys.argv[2].split(",")
key = os.environ["GEMINI_API_KEY"].strip()
items = json.load(open(os.path.join(d, "items.json"), encoding="utf-8"))
items = [x for x in items if x.get("src") in ("鉅亨網", "經濟日報") and x.get("ai")]
items.sort(key=lambda x: -x["t"])
arts = []
for x in items[:80]:
    a = {"id": str(len(arts) + 1), "src": x["src"], "title": x["title"], "link": x["link"], "t": x["t"], "text": ""}
    txt, st = N.fulltext(a)
    if st == "ok" and N.good(txt):
        a["text"] = txt
        arts.append(a)
    if len(arts) >= 20:
        break
print("可用文章數", len(arts))
batches = [arts[i:i + 5] for i in range(0, len(arts), 5)]
ROUNDS = 3
stat = {}
dirs = {}
for m in models:
    s = stat[m] = {"calls": 0, "ok": 0, "busy": 0, "quota": 0, "bad": 0, "secs": [], "short": 0}
    ok, n = N.self_check(("t", N.GEMINI, key, m))
    print(m, "自我檢查", "通過" if ok else "未過", n, "/8")
    for r in range(ROUNDS):
        for bi, b in enumerate(batches):
            body = N.PROMPT + "".join(f"\n=== {a['id']}（{a['src']}）\n標題：{a['title']}\n內文：{a['text'][:N.TEXT_MAX]}\n" for a in b)
            s["calls"] += 1
            t0 = time.time()
            try:
                res = N.call(N.GEMINI, key, m, body)
                s["ok"] += 1
                s["secs"].append(time.time() - t0)
                if len(res) < len(b) * 0.8:
                    s["short"] += 1
                for x in res:
                    ss = x.get("stocks") or []
                    dd = ss[0].get("dir") if ss and isinstance(ss[0], dict) else None
                    dirs.setdefault((m, str(x.get("id"))), []).append(dd)
            except N.Busy:
                s["busy"] += 1
            except N.Quota:
                s["quota"] += 1
            except Exception:
                s["bad"] += 1
            time.sleep(3)
for m, s in stat.items():
    avg = sum(s["secs"]) / len(s["secs"]) if s["secs"] else 0
    print(f"{m}: 呼叫{s['calls']} 成功{s['ok']}（{s['ok']*100//max(1,s['calls'])}%） 忙碌503 {s['busy']} 額度429 {s['quota']} 格式錯 {s['bad']} 篇數不足 {s['short']} 平均{avg:.1f}秒")
base = models[0]
for m in models[1:]:
    same = tot = 0
    for (mm, i), v in dirs.items():
        if mm == m and (base, i) in dirs and v and dirs[(base, i)]:
            tot += 1
            same += collections.Counter(v).most_common(1)[0][0] == collections.Counter(dirs[(base, i)]).most_common(1)[0][0]
    print(f"{m} 與 {base} 判讀方向一致：{same}/{tot}")
