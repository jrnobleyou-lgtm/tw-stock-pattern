"""給已存好的 sample.json 補上發布時間 t（對照公開的 items.json 的網址）。用法：python add_time.py sample.json"""
import json, sys, urllib.request
URL = "https://raw.githubusercontent.com/jrnobleyou-lgtm/tw-stock-pattern/news-data/items.json"
items = json.loads(urllib.request.urlopen(urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read().decode("utf-8"))
tm = {x["link"]: x["t"] for x in items}
p = sys.argv[1]
d = json.load(open(p, encoding="utf-8"))
miss = 0
for x in d:
    x["t"] = tm.get(x["link"], 0)
    miss += x["t"] == 0
json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False)
print("補好", len(d), "篇，找不到時間", miss)
