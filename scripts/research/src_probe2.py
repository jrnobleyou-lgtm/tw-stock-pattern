"""暫時測試（第二輪）：美股新聞來源可用性。只印結果、不寫檔、不碰 KV／main。
規則：每個網站每 2 秒最多 1 個請求；遵守 robots.txt；遇 401／403／429 就記錄、不換身分重試、不繞過付費牆。"""
import json, re, sys, time, html as H, urllib.request, urllib.error, urllib.parse, urllib.robotparser
import xml.etree.ElementTree as ET
from collections import Counter

UA = "Mozilla/5.0 (compatible; StockPatternResearch/1.0; +https://github.com/jrnobleyou-lgtm/tw-stock-pattern)"
# SEC 規定 User-Agent 要含公司／專案名與聯絡方式；這裡用 GitHub 無信箱的通知地址，不放使用者個資
SEC_UA = "StockPatternResearch research-contact noreply@users.noreply.github.com"
LAST = {}


def polite(host):
    w = 2 - (time.time() - LAST.get(host, 0))
    if w > 0:
        time.sleep(w)
    LAST[host] = time.time()


def get(u, ua=UA, t=25, accept="*/*"):
    polite(urllib.parse.urlsplit(u).netloc)
    r = urllib.request.Request(u, headers={"User-Agent": ua, "Accept": accept, "Accept-Language": "en-US,en;q=0.9"})
    try:
        with urllib.request.urlopen(r, timeout=t) as f:
            return f.status, f.read(), dict(f.headers)
    except urllib.error.HTTPError as e:
        try:
            body = e.read()
        except Exception:
            body = b""
        return e.code, body, dict(e.headers or {})
    except Exception as e:
        return 0, ("%s: %s" % (type(e).__name__, str(e)[:80])).encode(), {}


ROB = {}


def allowed(u):
    p = urllib.parse.urlsplit(u)
    base = f"{p.scheme}://{p.netloc}"
    if base not in ROB:
        rp = urllib.robotparser.RobotFileParser()
        st, b, _ = get(base + "/robots.txt")
        if st == 200:
            rp.parse(b.decode("utf-8", "ignore").splitlines())
            ROB[base] = rp
        else:
            ROB[base] = None            # 沒有 robots.txt 或讀不到：視為未限制，但報告會註明
    rp = ROB[base]
    return True if rp is None else rp.can_fetch(UA, u)


# ───────── 解析 ─────────
def strip(s):
    s = re.sub(r"<!\[CDATA\[(.*?)\]\]>", r"\1", s or "", flags=re.S)
    return re.sub(r"\s+", " ", H.unescape(re.sub(r"<[^>]+>", " ", s))).strip()


def feed_items(b):
    """回傳 [{title, link, time, desc, src, tickers}]，RSS／Atom 皆可，非 XML 回傳 None"""
    try:
        root = ET.fromstring(b)
    except Exception:
        return None
    out = []
    for it in root.iter():
        tag = it.tag.split("}")[-1]
        if tag not in ("item", "entry"):
            continue
        d = {"title": "", "link": "", "time": "", "desc": "", "src": "", "tk": ""}
        for c in it:
            ct = c.tag.split("}")[-1]
            txt = c.text or ""
            if ct == "title":
                d["title"] = strip(txt)
            elif ct == "link":
                d["link"] = (txt or c.get("href") or "").strip()
            elif ct in ("pubDate", "updated", "published", "date"):
                d["time"] = d["time"] or txt.strip()
            elif ct in ("description", "summary", "encoded", "content"):
                v = strip(txt)
                if len(v) > len(d["desc"]):
                    d["desc"] = v
            elif ct == "source":
                d["src"] = strip(txt) or c.get("url", "")
            elif ct in ("creator", "author") and not d["src"]:
                d["src"] = "作者:" + strip("".join(c.itertext()))[:30]
            elif ct in ("ticker", "tickers", "category") and ct != "category":
                d["tk"] = strip(txt)
        out.append(d)
    return out


TK_RES = [r"\((?:NASDAQ|NYSE|AMEX|NYSE American|Nasdaq|OTC)[:\s]+([A-Z][A-Z.\-]{0,5})\)", r"\$([A-Z]{1,5})\b",
          r"\b(?:NASDAQ|NYSE)[:\s]+([A-Z]{1,5})\b", r"USS:([A-Z.]+):STOCK"]


def tickers(*texts):
    s = set()
    for t in texts:
        for rx in TK_RES:
            s.update(re.findall(rx, t or ""))
    return sorted(s)[:6]


BOILER = re.compile(r"subscribe|sign up|sign in|log in|cookie|advertis|newsletter|all rights reserved|copyright|read more|related|"
                    r"follow us|privacy|terms of|click here|share this|訂閱|登入|廣告|延伸閱讀|版權|相關新聞|加入.*好友", re.I)
PAY = re.compile(r"subscribe to (continue|read|unlock)|subscribers only|for subscribers|sign in to (read|continue)|"
                 r"already a subscriber|unlock this article|premium content|paywall|訂閱.{0,6}(閱讀|全文)|付費.{0,4}(閱讀|會員)|VIP", re.I)


def body_of(h):
    """取出主要正文：只算 <article>／<main> 內長度足夠、不像導覽或廣告的段落"""
    h = re.sub(r"<(script|style|noscript|nav|header|footer|aside|form|figure|iframe|svg)[\s\S]*?</\1>", " ", h, flags=re.I)
    m = re.search(r"<article[\s\S]*?</article>", h, re.I) or re.search(r"<main[\s\S]*?</main>", h, re.I)
    seg = m.group(0) if m else h
    paras, seen = [], set()
    for p in re.findall(r"<p[^>]*>([\s\S]*?)</p>", seg, re.I):
        t = strip(p)
        if len(t) < 40 or BOILER.search(t) or t in seen:
            continue
        seen.add(t)
        paras.append(t)
    return paras, bool(m)


def meta(h, *names):
    for n in names:
        m = re.search(r'<meta[^>]+(?:property|name)=["\']%s["\'][^>]*content=["\']([^"\']*)' % re.escape(n), h, re.I) or \
            re.search(r'<meta[^>]+content=["\']([^"\']*)["\'][^>]*(?:property|name)=["\']%s["\']' % re.escape(n), h, re.I)
        if m:
            return H.unescape(m.group(1))
    return ""


def jsonld_flags(h):
    free = None
    pub = ""
    for blk in re.findall(r'<script[^>]+application/ld\+json[^>]*>([\s\S]*?)</script>', h, re.I):
        if re.search(r'"isAccessibleForFree"\s*:\s*"?false', blk, re.I):
            free = False
        m = re.search(r'"datePublished"\s*:\s*"([^"]+)"', blk)
        if m and not pub:
            pub = m.group(1)
    return free, pub


def probe_article(link, feed_desc):
    r = {"link": link[:90]}
    if not link.startswith("http"):
        r.update(kind="title", note="無連結")
        return r
    if "news.google.com" in link:
        r.update(kind="title", note="Google 轉址連結（不解碼、不抓內文）")
        return r
    if not allowed(link):
        r.update(kind="title", note="robots.txt 不允許，未抓")
        return r
    st, b, hd = get(link)
    r["http"] = st
    if st != 200:
        r["kind"] = "summary" if len(feed_desc) >= 80 else "title"
        r["note"] = "內文頁 %s%s" % (st, "（限流 Retry-After=%s）" % hd.get("Retry-After") if st == 429 else "")
        return r
    h = b.decode("utf-8", "ignore")
    paras, art = body_of(h)
    chars = sum(len(p) for p in paras)
    free, jpub = jsonld_flags(h)
    txt = strip(re.sub(r"<(script|style)[\s\S]*?</\1>", " ", h))
    paywall = (free is False) or bool(PAY.search(txt[:60000])) and chars < 1500
    r.update(paras=len(paras), chars=chars, art=art, paywall=paywall,
             pub=meta(h, "article:published_time", "og:updated_time", "date", "pubdate") or jpub,
             site=meta(h, "og:site_name", "application-name"), tk=tickers(txt[:80000]))
    if chars >= 600 and len(paras) >= 3 and not paywall:
        r["kind"] = "full"
    elif chars >= 150 or len(feed_desc) >= 80:
        r["kind"] = "summary"
    else:
        r["kind"] = "title"
    return r


RESULTS = []


def test_feed(group, name, urls, ua=UA, nsample=5):
    """urls：一個或多個候選網址，用第一個成功的"""
    res = {"group": group, "name": name, "tried": []}
    items = None
    for u in ([urls] if isinstance(urls, str) else urls):
        st, b, hd = get(u, ua=ua)
        res["tried"].append((u[:80], st))
        if st == 200:
            its = feed_items(b)
            if its is None:                      # JSON 類
                try:
                    j = json.loads(b)
                    res.update(url=u, http=st, fmt="JSON", note=str(j)[:100])
                except Exception:
                    res.update(url=u, http=st, fmt="非RSS/JSON(多半是網頁)", note=b[:60].decode("utf-8", "ignore").replace("\n", " "))
                    continue
                break
            if its:
                items = its
                res.update(url=u, http=st, fmt="RSS/Atom", count=len(its), latest=its[0]["time"], rl={k: v for k, v in hd.items() if "limit" in k.lower() or k.lower() == "retry-after"})
                break
        res["http"] = st
    if not items:
        res.setdefault("fmt", "-")
        res["kind"] = "unavailable"
        RESULTS.append(res)
        return res
    samp = []
    for it in items[:nsample]:
        a = probe_article(it["link"], it["desc"])
        a["title"] = it["title"][:70]
        a["feed_desc"] = len(it["desc"])
        a["src"] = it["src"][:30]
        a["ftk"] = tickers(it["title"], it["desc"]) or ([it["tk"]] if it["tk"] else [])
        samp.append(a)
    res["samples"] = samp
    kinds = Counter(a["kind"] for a in samp)
    res["kinds"] = dict(kinds)
    res["kind"] = ("full" if kinds["full"] >= 3 else "summary" if kinds["full"] + kinds["summary"] >= 3 else "title")
    RESULTS.append(res)
    return res


def show(res):
    print(f"\n■ [{res['group']}] {res['name']}  分類={res['kind']}  HTTP={res.get('http')} 格式={res.get('fmt')} 篇數={res.get('count', '-')} 最新={res.get('latest', '-')}")
    if res.get("rl"):
        print("   限流標頭:", res["rl"])
    if res["kind"] == "unavailable":
        print("   試過:", res["tried"], res.get("note", ""))
        return
    print("   抽測:", res.get("kinds"))
    for a in res["samples"]:
        print("   -", a["kind"], "|", a["title"], "| http", a.get("http", "-"), "| 字", a.get("chars", "-"), "段", a.get("paras", "-"),
              "| 付費牆" if a.get("paywall") else "", "| 代號", a.get("tk") or a.get("ftk") or "-", "| 來源", a.get("site") or a.get("src") or "-",
              "| 時間", (a.get("pub") or "")[:25] or "-", "|", a.get("note", ""))


def main():
    G = "綜合財經"
    F = [
        (G, "Reuters(Google News 轉載標題)", ["https://news.google.com/rss/search?q=site:reuters.com+stocks+when:1d&hl=en-US&gl=US&ceid=US:en"]),
        (G, "MoneyDJ 國際頭條(MB010000)", ["https://www.moneydj.com/KMDJ/RssCenter.aspx?svc=NR&fno=1&arg=MB010000"]),
        (G, "MoneyDJ 美股(猜 MB020000)", ["https://www.moneydj.com/KMDJ/RssCenter.aspx?svc=NR&fno=1&arg=MB020000"]),
        (G, "Financial Times", ["https://www.ft.com/markets?format=rss", "https://www.ft.com/rss/home"]),
        (G, "Investor's Business Daily", ["https://www.investors.com/feed/", "https://www.investors.com/category/market-trend/feed/"]),
        (G, "Business Insider Markets", ["https://markets.businessinsider.com/rss/news", "https://feeds.businessinsider.com/custom/all"]),
        (G, "AP Business", ["https://apnews.com/hub/business.rss", "https://feeds.apnews.com/rss/apf-business", "https://apnews.com/news-sitemap-content.xml"]),
        (G, "經濟日報 國際(12017猜)", ["https://money.udn.com/rssfeed/news/1001/5588/12017?ch=money"]),
        ("AI/半導體", "Blocks & Files", ["https://blocksandfiles.com/feed/"]),
        ("AI/半導體", "The Register", ["https://www.theregister.com/headlines.atom"]),
        ("AI/半導體", "Tom's Hardware", ["https://www.tomshardware.com/feeds/all"]),
        ("AI/半導體", "The Next Platform", ["https://www.nextplatform.com/feed/"]),
        ("AI/半導體", "Semiconductor Engineering", ["https://semiengineering.com/feed/"]),
        ("AI/半導體", "EE Times", ["https://www.eetimes.com/feed/"]),
        ("AI/半導體", "ServeTheHome", ["https://www.servethehome.com/feed/"]),
        ("AI/半導體", "SemiAnalysis", ["https://newsletter.semianalysis.com/feed"]),
        ("AI/半導體", "TechCrunch", ["https://techcrunch.com/feed/"]),
        ("官方公告", "PR Newswire(財經)", ["https://www.prnewswire.com/rss/financial-services-latest-news/financial-services-latest-news-list.rss", "https://www.prnewswire.com/rss/news-releases-list.rss"]),
        ("官方公告", "GlobeNewswire(上市公司)", ["https://www.globenewswire.com/RssFeed/orgclass/1/feedTitle/GlobeNewswire%20-%20News%20about%20Public%20Companies"]),
        ("官方公告", "NVIDIA Newsroom", ["https://nvidianews.nvidia.com/releases.xml", "https://blogs.nvidia.com/feed/"]),
        ("官方公告", "Fed 官方 RSS(新聞稿)", ["https://www.federalreserve.gov/feeds/press_all.xml"]),
    ]
    for g, n, u in F:
        try:
            show(test_feed(g, n, u))
        except Exception as e:
            print("■", n, "程式錯誤", type(e).__name__, e)
        sys.stdout.flush()

    # SEC EDGAR：官方要求有聯絡資訊的 User-Agent，且每秒不超過 10 次（這裡遠低於）
    try:
        show(test_feed("官方公告", "SEC EDGAR 8-K(最新)", ["https://www.sec.gov/cgi-bin/browse-edgar?action=getcurrent&type=8-K&count=10&output=atom"], ua=SEC_UA, nsample=3))
        st, b, _ = get("https://data.sec.gov/submissions/CIK0001045810.json", ua=SEC_UA)
        print("   SEC data.sec.gov 提交紀錄(NVDA) HTTP", st, len(b), "B", (json.loads(b)["filings"]["recent"]["form"][:5] if st == 200 else b[:80]))
    except Exception as e:
        print("■ SEC 錯誤", e)

    # 經濟日報／MoneyDJ 的分類探索（找彭博專區與美股分類）
    print("\n■ 探索：經濟日報 RSS 清單、MoneyDJ RSS 中心")
    for u in ("https://money.udn.com/rssfeed/lists/1001?ch=money", "https://www.moneydj.com/KMDJ/RssCenter.aspx"):
        st, b, _ = get(u)
        h = b.decode("utf-8", "ignore")
        print("  ", u, "HTTP", st, len(b), "B")
        if st == 200:
            for m in re.findall(r'<a[^>]+href="([^"]*(?:rssfeed/news|RssCenter)[^"]*)"[^>]*>([^<]{1,30})', h)[:60]:
                if re.search(r"彭博|國際|美股|Bloomberg|全球|海外|頭條", m[1]):
                    print("     ", m[1].strip(), m[0][:100])

    # Bloomberg 雷達：標題在其他合法可讀來源有沒有同事件
    print("\n■ Bloomberg 雷達")
    st, b, _ = get("https://feeds.bloomberg.com/markets/news.rss")
    its = feed_items(b) if st == 200 else []
    print("  Bloomberg RSS HTTP", st, "篇數", len(its or []), "；RSS 內含摘要長度", [len(i["desc"]) for i in (its or [])[:5]])
    for i in (its or [])[:5]:
        q = urllib.parse.quote(" ".join(re.findall(r"[A-Za-z0-9$]+", i["title"])[:8]))
        st2, b2, _ = get(f"https://news.google.com/rss/search?q={q}+when:2d&hl=en-US&gl=US&ceid=US:en")
        o = feed_items(b2) if st2 == 200 else []
        pubs = Counter((x["src"] or "?") for x in (o or [])[:15] if "bloomberg" not in (x["src"] or "").lower())
        print("  -", i["title"][:70], "→ 其他媒體報導:", dict(pubs.most_common(5)))
    st, b, _ = get("https://api.cnyes.com/media/api/v1/newslist/category/us_stock?limit=50")
    try:
        d = json.loads(b)["items"]["data"]
        bb = [x for x in d if "彭博" in (x.get("title") or "") + (x.get("summary") or "") or "bloomberg" in (x.get("source") or "").lower()]
        print("  鉅亨網美股最近 50 則中提到彭博/Bloomberg:", len(bb), [x["title"][:40] for x in bb[:4]])
    except Exception as e:
        print("  鉅亨網檢查失敗", e)

    # API 可行性（沒有金鑰：只測端點通不通、錯誤訊息、公開限制；Guardian 用官方公開的 test 金鑰）
    print("\n■ API 可行性（無金鑰測試）")
    for n, u, ua in [("Marketaux", "https://api.marketaux.com/v1/news/all?symbols=NVDA&language=en", UA),
                     ("Finnhub", "https://finnhub.io/api/v1/news?category=general", UA),
                     ("Finnhub 公司新聞", "https://finnhub.io/api/v1/company-news?symbol=NVDA&from=2026-12-01&to=2026-12-03", UA),
                     ("Alpaca News", "https://data.alpaca.markets/v1beta1/news?symbols=NVDA&limit=3", UA)]:
        st, b, hd = get(u, ua=ua, accept="application/json")
        print(f"  [{n}] HTTP {st} {b[:120].decode('utf-8', 'ignore')!r} 限流標頭={ {k: v for k, v in hd.items() if 'limit' in k.lower()} }")
    st, b, hd = get("https://content.guardianapis.com/search?q=nvidia&api-key=test&show-fields=trailText,bodyText,wordcount&page-size=5&order-by=newest")
    print("  [Guardian test 金鑰] HTTP", st, {k: v for k, v in hd.items() if "limit" in k.lower()})
    try:
        r = json.loads(b)["response"]
        print("   總數", r.get("total"), "；", [(x["webPublicationDate"][:16], x["webTitle"][:40], len(x.get("fields", {}).get("bodyText", "")), x.get("fields", {}).get("wordcount")) for x in r["results"][:5]])
    except Exception as e:
        print("   解析失敗", e, b[:100])

    # 總表
    print("\n==== 總表 ====")
    for r in RESULTS:
        print(f"{r['kind']:11s} | {r['group']} | {r['name']} | HTTP {r.get('http')} | {r.get('kinds', '-')}")


main()
