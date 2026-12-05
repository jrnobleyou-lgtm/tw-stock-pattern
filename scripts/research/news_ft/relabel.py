"""離線重標註實驗：拿 sample.json（mk_sample.py 產生，含新聞內文，不可推 GitHub）用 prompt_v2 重標一次，和舊標籤（gemini 欄）比較。
用法：python3 scripts/research/news_ft/relabel.py [--in sample.json] [--out relabel.json] [--n 90]
只用 Gemini 免費額度（雲端環境金鑰由代理自動帶入）；一批 8 篇；不改線上 news.py。輸出：新舊一致率、各類轉移矩陣、抽查清單 relabel.json（人工看 50 篇用）。"""
import argparse, json, os, sys, random, collections, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
import news  # noqa: E402
from prompt_v2 import PROMPT_V2  # noqa: E402
from prompt_v3 import PROMPT_V3  # noqa: E402
from prompt_v4 import PROMPT_V4  # noqa: E402
from prompt_v5 import PROMPT_V5  # noqa: E402
from prompt_v54 import PROMPT_V54  # noqa: E402
from prompt_v55 import PROMPT_V55  # noqa: E402
from prompt_v56 import PROMPT_V56  # noqa: E402
from prompt_v57 import PROMPT_V57  # noqa: E402
from prompt_v58 import PROMPT_V58  # noqa: E402
from prompt_v59 import PROMPT_V59  # noqa: E402
from prompt_v510 import PROMPT_V510  # noqa: E402
from prompt_v511 import PROMPT_V511  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--in", dest="inp", default=os.path.join(HERE, "sample.json"))
ap.add_argument("--out", default=os.path.join(HERE, "relabel.json"))
ap.add_argument("--n", type=int, default=90)
ap.add_argument("--strict-code", dest="strict_code", action="store_true")   # 只認指定代號；AI 沒回該代號＝「無個股」（new=None），用來驗 v5.5 的「移除標的」
ap.add_argument("--prompt", default="v2", choices=["v2", "v3", "v4", "v5", "v54", "v55", "v56", "v57", "v58", "v59", "v510", "v511", "live"])   # live＝不覆蓋，直接用線上 news.PROMPT（現為 v5.3）
a = ap.parse_args()
S = json.load(open(a.inp, encoding="utf-8"))
random.seed(7); random.shuffle(S)
S = S[:a.n]
if a.prompt != "live":
    news.PROMPT = {"v2": PROMPT_V2, "v3": PROMPT_V3, "v4": PROMPT_V4, "v5": PROMPT_V5, "v54": PROMPT_V54, "v55": PROMPT_V55, "v56": PROMPT_V56, "v57": PROMPT_V57, "v58": PROMPT_V58, "v59": PROMPT_V59, "v510": PROMPT_V510, "v511": PROMPT_V511}[a.prompt]
prov = news.providers()
D = {"上修": 1, "持平": 0, "下修": -1}
out, mat = [], collections.Counter()
if os.path.exists(a.out):                       # 續跑：已重標過的（用連結比對）不再重做，額度用完隔天可接著做
    out = json.load(open(a.out, encoding="utf-8"))
    for y in out:
        mat[(y["old"], y["new"])] += 1
    done = {y["link"] for y in out}
    S = [x for x in S if x["link"] not in done]
    print("續跑：已有", len(out), "篇，剩", len(S), "篇", flush=True)
for i in range(0, len(S), 8):
    b = S[i:i + 8]
    batch = [{"id": f"A{j}", "src": x["src"], "title": x["title"], "text": x["text"]} for j, x in enumerate(b)]
    try:
        try:
            res, who = news.judge(batch, prov)
        except news.BadBatch:                    # 回傳格式壞掉：拆成兩半各送一次（和線上做法一致）
            res, who = [], ""
            for half in (batch[:len(batch) // 2], batch[len(batch) // 2:]):
                try:
                    r2, who = news.judge(half, prov)
                    res += r2
                except news.BadBatch:
                    pass                          # 這幾篇放棄，結果會標成「沒回」
    except news.Quota:
        print("Gemini 額度用完，先存已做的，明天（台灣約 15:00 後額度重置）再執行同一指令會接著做", flush=True)
        break
    byid = {str(r.get("id")).strip(): r for r in res}
    for j, x in enumerate(b):
        ss = (byid.get(f"A{j}") or {}).get("stocks") or []
        pick = next((s for s in ss if str(s.get("code", "")) == str(x["code"])), (None if a.strict_code else (ss[0] if ss else None)))
        nd = D.get(pick.get("dir")) if pick else None
        mat[(x["gemini"], nd)] += 1
        out.append({"title": x["title"], "link": x["link"], "code": x["code"], "old": x["gemini"], "new": nd, "kind": pick.get("kind") if pick else None, "why_old": x["why"], "why_new": pick.get("why") if pick else None, "text": x["text"]})
    print(i + len(b), "/", len(S), who, flush=True)
    time.sleep(news.GAP)                        # 和線上一樣每批之間等幾秒，避免被每分鐘上限擋下
    json.dump(out, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
json.dump(out, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
n = len(out); same = sum(v for (o, nw), v in mat.items() if o == nw)
print(f"一致 {same}/{n} = {same / max(n, 1):.0%}")
nm = {1: "上修", 0: "持平", -1: "下修", None: "沒回/不是主要"}
for (o, nw), v in sorted(mat.items(), key=lambda kv: -kv[1]):
    print(f"舊{nm[o]} → 新{nm[nw]}：{v}")
