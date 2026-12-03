"""暫時測試：美股新聞來源在 GitHub Actions 上抓不抓得到（只印結果，不寫任何檔案）"""
import re, sys, time, urllib.request, xml.etree.ElementTree as ET
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"
SRC = {
 "Bloomberg markets": "https://feeds.bloomberg.com/markets/news.rss",
 "Bloomberg tech": "https://feeds.bloomberg.com/technology/news.rss",
 "Bloomberg 中文(彭博)": "https://www.bloomberg.com/lineup-next/api/stories?types=ARTICLE&limit=5",
 "CNBC top": "https://search.cnbc.com/rs/search/combinedcms/view.xml?partnerId=wrss01&id=100003114",
 "CNBC tech": "https://search.cnbc.com/rs/search/combinedcms/view.xml?partnerId=wrss01&id=19854910",
 "MarketWatch top": "https://feeds.content.dowjones.io/public/rss/mw_topstories",
 "WSJ markets": "https://feeds.a.dj.com/rss/RSSMarketsMain.xml",
 "Yahoo Finance": "https://finance.yahoo.com/news/rssindex",
 "Yahoo NVDA": "https://feeds.finance.yahoo.com/rss/2.0/headline?s=NVDA&region=US&lang=en-US",
 "Google News NVDA": "https://news.google.com/rss/search?q=NVDA+stock&hl=en-US&gl=US&ceid=US:en",
 "Seeking Alpha": "https://seekingalpha.com/market_currents.xml",
 "Nasdaq markets": "https://www.nasdaq.com/feed/rssoutbound?category=Markets",
 "Investing.com": "https://www.investing.com/rss/news_25.rss",
 "Benzinga": "https://www.benzinga.com/feed",
 "Motley Fool": "https://www.fool.com/feeds/index.aspx",
 "Reuters(google)": "https://news.google.com/rss/search?q=site:reuters.com+stocks&hl=en-US&gl=US&ceid=US:en",
 "SEC 8-K": "https://www.sec.gov/cgi-bin/browse-edgar?action=getcurrent&type=8-K&count=10&output=atom",
 "鉅亨 us_stock": "https://api.cnyes.com/media/api/v1/newslist/category/us_stock?limit=5",
 "Yahoo奇摩 國際": "https://tw.stock.yahoo.com/rss?category=intl-markets",
}
def get(u, ua=UA, t=25):
    r = urllib.request.Request(u, headers={"User-Agent": ua, "Accept": "*/*", "Accept-Language": "en-US,en;q=0.9"})
    with urllib.request.urlopen(r, timeout=t) as f:
        return f.status, f.read()
def items(b):
    try:
        root = ET.fromstring(b)
    except Exception:
        return []
    out = []
    for it in root.iter():
        tag = it.tag.split("}")[-1]
        if tag in ("item", "entry"):
            ti = lk = dt = ""
            for c in it:
                ct = c.tag.split("}")[-1]
                if ct == "title": ti = (c.text or "").strip()
                elif ct == "link": lk = (c.text or c.get("href") or "").strip()
                elif ct in ("pubDate", "updated", "published"): dt = (c.text or "").strip()
            out.append((ti, lk, dt))
    return out
for name, u in SRC.items():
    try:
        st, b = get(u)
    except Exception as e:
        print(f"[{name}] 失敗 {type(e).__name__}: {str(e)[:80]}"); continue
    its = items(b)
    print(f"[{name}] HTTP {st} {len(b)}B 篇數={len(its)} 最新={its[0][2] if its else '-'}")
    if its:
        print("   標題:", its[0][0][:90])
        lk = its[0][1]
        if lk.startswith("http") and "google.com" not in lk:
            try:
                st2, b2 = get(lk)
                txt = re.sub(r"<(script|style)[\s\S]*?</\1>", "", b2.decode("utf-8", "ignore"))
                txt = re.sub(r"<[^>]+>", " ", txt); txt = re.sub(r"\s+", " ", txt)
                paywall = bool(re.search(r"subscribe to continue|subscribers only|sign in to read|paywall", txt, re.I))
                print(f"   內文頁 HTTP {st2} 文字約 {len(txt)} 字 疑似付費牆={paywall}")
            except Exception as e:
                print(f"   內文頁失敗 {type(e).__name__}: {str(e)[:60]}")
    time.sleep(1)
