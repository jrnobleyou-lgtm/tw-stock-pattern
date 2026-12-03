"""把 us_news.json 做成預覽頁（靜態 HTML，只給開發驗收看，不部署）。用法：us_news_preview.py <us_news.json> <輸出.html>"""
import html, json, sys
from datetime import datetime, timedelta, timezone

TW = timezone(timedelta(hours=8))
LV = {"full": "全文", "summary": "摘要", "title": "僅標題"}
ROLE = {"core": "核心", "industry": "產業", "radar": "雷達", "official": "官方公告"}


def esc(s):
    return html.escape(str(s or ""))


def card(x, t):
    d = x["dirs"].get(t, "未判讀")
    cls = {"上修": "up", "下修": "dn", "持平": "fl"}.get(d, "nj")
    why = next((j["why"] for j in x.get("judge", []) if j["code"] == t), "")
    kind = next((j["kind"] for j in x.get("judge", []) if j["code"] == t), "")
    ts = datetime.fromtimestamp(x["t"], TW).strftime("%m/%d %H:%M")
    title = x.get("title_zh") or x["title"]
    orig = f'<div class="orig">{esc(x["title"])}</div>' if x.get("title_zh") else ""
    summ = x.get("sum_zh") or ""
    sen = f'<div class="sum en">（原文摘要，未翻譯）{esc(x.get("sum_en"))}</div>' if x.get("sum_en") else ""
    sm = f'<div class="sum">{esc(summ)}<span class="tag">中文翻譯</span></div>' if summ else ""
    badge = f'<span class="b {x["role"]}">{ROLE[x["role"]]}</span><span class="b lv {x["level"]}">{LV[x["level"]]}</span>'
    if x.get("official"):
        badge = '<span class="b official">官方公告（公司自行發布，非獨立報導）</span>' + badge.split("</span>", 1)[1]
    rel = "".join(f'<span class="rel">{esc(r)}</span>' for r in x.get("rel", [])[:6])
    also = ""
    if x.get("also"):
        also = '<div class="also">同事件另見：' + "；".join(f'<a href="{esc(a["link"])}" target="_blank" rel="noopener">{esc(a["src"])}（{LV[a["level"]]}）</a>' for a in x["also"][:4]) + "</div>"
    why_h = f'<div class="why"><b>{esc(kind)}</b>　{esc(why)}</div>' if why else ""
    return f'''<div class="card"><div class="top"><span class="dir {cls}">{d}</span><a class="ttl" href="{esc(x["link"])}" target="_blank" rel="noopener">{esc(title)}</a></div>{orig}{why_h}{sm}{sen}
<div class="meta">{badge}<span class="src">{esc(x["src"])}</span><span class="tm">{ts}</span>{('<span class="relh">相關：</span>' + rel) if rel else ""}</div>{also}</div>'''


def build(data):
    by = {}
    for x in data["items"]:
        for t in x["main"]:
            by.setdefault(t, []).append(x)
    order = sorted(by, key=lambda t: -len(by[t]))
    srows = ""
    for sid, s in data["stats"].items():
        lv = s["levels"]
        state = '<span class="bad">失敗：' + esc(s["error"]) + "</span>" if s["error"] else '<span class="okk">正常</span>'
        srows += f'<tr><td>{esc(s["name"])}</td><td>{ROLE[s["role"]]}</td><td>{s["caps"]}</td><td>{s["raw"]}</td><td>{s["kept"]}</td><td>{lv["full"]}/{lv["summary"]}/{lv["title"]}</td><td>{s["nomatch"]}</td><td>{s["skipped"]}</td><td>{state}</td></tr>'
    secs = "".join(f'<section><h2>{esc(t)} <small>{len(by[t])} 則</small></h2>{"".join(card(x, t) for x in by[t][:6])}</section>' for t in order[:14])
    n = len(data["items"])
    nj = sum(1 for x in data["items"] if any(v != "未判讀" for v in x["dirs"].values()))
    return f'''<!doctype html><html lang="zh-Hant"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>美股新聞預覽（開發驗收用）</title>
<style>:root{{--bg:#0b1020;--card:#141b34;--line:#26305a;--tx:#e6e9f5;--mute:#8d97bb;--up:#f87171;--dn:#4ade80;--gold:#fbbf24}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--tx);font:15px/1.55 -apple-system,"Noto Sans TC","PingFang TC",sans-serif;padding:16px;max-width:1100px;margin:auto}}
h1{{font-size:20px;margin:6px 0}}h2{{font-size:17px;margin:22px 0 8px;color:#c7d2fe}}h2 small{{color:var(--mute);font-weight:400}}.mute{{color:var(--mute);font-size:13px}}
.note{{background:#1b2347;border:1px solid var(--line);border-radius:10px;padding:10px 14px;margin:10px 0;font-size:13px;color:#cbd5f5}}
table{{width:100%;border-collapse:collapse;font-size:12.5px;margin:8px 0}}th,td{{padding:5px 7px;border-bottom:1px solid var(--line);text-align:left}}th{{color:var(--mute);font-weight:600}}
.okk{{color:var(--dn)}}.bad{{color:var(--up)}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:10px 12px;margin:8px 0}}
.top{{display:flex;gap:8px;align-items:flex-start}}.ttl{{color:var(--tx);font-weight:700;text-decoration:none}}.ttl:hover{{text-decoration:underline}}
.dir{{flex:none;font-size:12px;font-weight:800;padding:2px 9px;border-radius:999px;border:1px solid}}.dir.up{{color:var(--up);border-color:var(--up)}}.dir.dn{{color:var(--dn);border-color:var(--dn)}}.dir.fl{{color:#9aa5c0;border-color:#9aa5c0}}.dir.nj{{color:var(--mute);border-color:var(--line);background:#10162b}}
.orig{{color:var(--mute);font-size:12px;margin:2px 0 0 0}}.why{{margin:6px 0 0;color:#fde68a;font-size:13.5px}}.sum{{margin:6px 0 0;color:#cfd6f3;font-size:13.5px}}.sum.en{{color:var(--mute)}}.tag{{margin-left:8px;font-size:11px;color:var(--gold)}}
.meta{{display:flex;flex-wrap:wrap;gap:6px 8px;align-items:center;margin-top:8px;font-size:12px;color:var(--mute)}}.b{{padding:1px 8px;border-radius:999px;border:1px solid var(--line);font-size:11.5px}}
.b.official{{color:#fbbf24;border-color:#a16207;background:#2a2108}}.b.lv.full{{color:#86efac;border-color:#166534}}.b.lv.summary{{color:#93c5fd;border-color:#1e40af}}.b.lv.title{{color:var(--mute)}}
.rel{{padding:0 7px;border:1px dashed var(--line);border-radius:6px;font-size:11.5px}}.also{{margin-top:6px;font-size:12px;color:var(--mute)}}.also a{{color:#a5b4fc}}</style></head><body>
<h1>美股新聞預覽（開發驗收用，未部署）</h1><div class="mute">產生時間 {esc(data["generated"])}（台灣時間）　共 {n} 篇，其中 {nj} 篇有判讀；其餘為「未判讀」（只有標題或摘要，不推測方向）</div>
<div class="note">AI：{"可用" if data["ai"]["ok"] else "不可用"}，呼叫 {data["ai"]["calls"]} 次{('，' + esc(data["ai"]["err"])) if data["ai"]["err"] else ""}；翻譯成功 {data["translate"][0]}／{data["translate"][1]}；去重：規則合併 {data["dedup"]["rule"]}、AI 跨語言合併 {data["dedup"]["ai"]}；判讀 {data["judged"]} 篇{('（' + esc(data["judge_err"]) + '）') if data["judge_err"] else ""}。<br>每則只存標題、中文判讀理由、短摘要翻譯與原文連結，不轉載全文。</div>
<table><tr><th>來源</th><th>類型</th><th>能力</th><th>抓到</th><th>留下</th><th>全文/摘要/標題</th><th>無關公司</th><th>排除</th><th>狀態</th></tr>{srows}</table>
{secs}</body></html>'''


if __name__ == "__main__":
    d = json.load(open(sys.argv[1], encoding="utf-8"))
    open(sys.argv[2], "w", encoding="utf-8").write(build(d))
