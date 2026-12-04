"""抽新聞樣本（在使用者電腦上跑）：從 news-data 分支讀已判過的新聞，抓內文，存成 sample.json。
用法：python scripts/research/news_ft/mk_sample.py [--down 190 --up 400 --flat 400] [--out sample.json]
需要：pip install trafilatura（不需要 git；items.json 直接從公開網址下載）。
  程式要放在專案的 scripts/research/news_ft/ 底下（會引用 scripts/news.py）。
sample.json 含新聞內文，不可推上 GitHub（.gitignore 已排除）。
"""
import argparse, json, random, subprocess, sys, os
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
import news  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--down", type=int, default=190)
ap.add_argument("--up", type=int, default=400)
ap.add_argument("--flat", type=int, default=400)
ap.add_argument("--out", default="sample.json")
ap.add_argument("--since", type=int, default=0)   # 只取這個時間（秒）之後的新聞；v5.3 上線＝1796200500（台灣 12/2 16:35）
ap.add_argument("--src", default="")               # 本機 items.json 路徑（省略＝從公開網址下載）
a = ap.parse_args()

URL = "https://raw.githubusercontent.com/jrnobleyou-lgtm/tw-stock-pattern/news-data/items.json"   # 公開，不需要 git
import urllib.request
d = json.loads(open(a.src, encoding="utf-8").read() if a.src else urllib.request.urlopen(urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read().decode("utf-8"))
random.seed(1)
pool = {-1: [], 0: [], 1: []}
for x in d:
    ai = x.get("ai") or []
    if len(ai) != 1 or ai[0].get("k") not in ("事件", "法人"):
        continue                       # 只取「一篇一檔、事件或法人」的乾淨標籤
    if x.get("t", 0) < a.since:
        continue
    ai[0] = dict(ai[0], d=ai[0].get("d0", ai[0]["d"]))   # 重複標記改過的，用原始 AI 判斷
    pool[ai[0]["d"]].append(x)
print("可用：", {k: len(v) for k, v in pool.items()}, flush=True)


def grab(x):
    txt, st = news.fulltext({"link": x["link"], "title": x["title"], "t": x["t"]})
    if st != "ok" or not news.good(txt):
        return None
    ai = x["ai"][0]
    return {"title": x["title"], "src": x["src"], "link": x["link"], "code": ai["c"],
            "t": x["t"], "gemini": ai["d"], "kind": ai["k"], "why": ai["w"], "text": txt[:1500]}


out = []
for dd, n in ((-1, a.down), (1, a.up), (0, a.flat)):
    random.shuffle(pool[dd])
    got = []
    i = 0
    with ThreadPoolExecutor(8) as ex:
        while len(got) < n and i < len(pool[dd]):
            chunk = pool[dd][i:i + 40]
            i += 40
            for r in ex.map(grab, chunk):
                if r and len(got) < n:
                    got.append(r)
            print(dd, len(got), "/", n, flush=True)
    out += got
json.dump(out, open(a.out, "w", encoding="utf-8"), ensure_ascii=False)
print("存好", a.out, len(out), flush=True)
