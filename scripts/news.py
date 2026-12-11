"""個股新聞：抓 8 家財經媒體（含股市新聞，11/16 使用者要求加回）的免費文章 → 讀全文 → AI 判斷對個股是上修（利多）／持平／下修（利空）。

用法：news.py <資料夾>
  資料夾＝news-data 分支的工作目錄，裡面放：
    seen.json          看過的文章（網址雜湊 → 時間），每篇只判斷一次
    tries.json         暫時抓不到的文章重試次數（最多 3 次）
    items.json         近 30 天有判斷結果的文章
    s/<0-63>.json      依股票代號分包（Worker 的 /api/news 讀這個）
    meta.json          本輪時間、各家篇數、額度用完到幾點
規則（使用者定）：不花錢；付費、要登入會員的文章不抓（抓不到全文就整篇跳過）；行情來源 不用；AI 要讀全文。
AI：Gemini 免費 API（GEMINI_API_KEY），每輪向 Google 取型號清單，自動挑最新正式版 flash-lite、再 flash（新型號第一次用前先跑 8 篇自我檢查；抓不到清單退回寫死預設；全部被停用就寄信）；先 flash-lite、再 flash（11/16 實測：flash 偏樂觀；GitHub Models 已被 GitHub 停掉，Groq／Cloudflare 免費模型品質也不夠，都不用）。兩個都用完就當輪不判，等額度回來再補。
2026-11-16 依 Fable 審查修正：編碼錯誤、AI 回傳格式防呆、股票比對（名稱／代號須出現在文中、撞名清單）、
篇號用 A1…、限流等待、全文上限 6000 字、文章時間、先濾掉沒提到上市櫃的文章、每批存檔、同標題去重。"""
import urllib.parse, urllib.error, concurrent.futures as cf, csv, email.utils, hashlib, html, json, os, re, subprocess, sys, time
import sys as _s, os as _o; _s.path.insert(0, _o.path.dirname(_o.path.abspath(__file__))); from srcs import base as _src
from datetime import datetime, timedelta, timezone
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"
KEEP_DAYS, NSHARD = 30, 64
BACKFILL = os.environ.get("NEWS_BACKFILL") == "yes"
BATCH_N, BATCH_CHARS, TEXT_MAX, RUN_MAX = 10, 30000, 6000, (200 if BACKFILL else 80)      # 每批最多 10 篇或 3 萬字；每篇最多 6000 字；每輪最多判 80 篇
GAP, WAIT_429 = 7, 50                                               # 批與批之間等 7 秒；被限流先等 50 秒再試
GEMINI = "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"
TW = timezone(timedelta(hours=8))
AMBIG = {"三星", "世界", "統一", "大同", "國產", "聯合", "中華", "精華", "台灣", "全球", "亞洲", "大成", "中興", "國泰", "富邦", "新光",
         "遠東", "長榮", "華南", "第一", "台新", "永豐", "元大", "開發", "宏達", "光寶", "東元", "聲寶", "中鋼", "台塑", "南亞"}
SRC_N = {}


def get(u, t=20):
    r = subprocess.run(["curl", "-sS", "-m", str(t), "-L", "-A", UA, u], capture_output=True)
    return r.stdout.decode("utf-8", "replace")


def strip(s):
    return html.unescape(re.sub(r"<!\[CDATA\[|\]\]>", "", s or "")).strip()


def parse_time(s):
    """RSS 的 pubDate 或 ISO 時間；沒時區的當台灣時間。"""
    s = (s or "").strip()
    if not s:
        return 0
    try:
        return int(email.utils.parsedate_to_datetime(s).timestamp())
    except (TypeError, ValueError, IndexError):
        pass
    try:
        d = datetime.fromisoformat(s.replace("Z", "+00:00"))
        return int((d if d.tzinfo else d.replace(tzinfo=TW)).timestamp())
    except ValueError:
        return 0


def rss(u):
    out = []
    for it in re.findall(r"<item>(.*?)</item>", get(u), re.S):
        f = lambda t: (lambda m: strip(m.group(1)) if m else "")(re.search(rf"<{t}[^>]*>(.*?)</{t}>", it, re.S))
        out.append({"title": f("title"), "link": f("link") or f("guid"), "t": parse_time(f("pubDate"))})
    return out


# ───────── 各家媒體的文章列表 ─────────
def src_udn():
    out = []
    for c in (5590, 5591, 5588):                      # 股市、產業、要聞
        out += [dict(a, src="經濟日報") for a in rss(f"https://money.udn.com/rssfeed/news/1001/{c}?ch=money") if "/vipstory/" not in a["link"]]
    return out


def src_ctee():
    """11/19 使用者：原本只讀「股市」；公司新聞也在「科技」（日月光、偉詮電…）和「產業」分類，各補上（同一篇去重）。"""
    out, seen = [], set()
    for c in ("stock", "tech", "industry"):
        try:
            for a in rss(f"https://www.ctee.com.tw/rss_web/livenews/{c}"):
                if a["link"] not in seen:
                    seen.add(a["link"])
                    out.append(dict(a, src="工商時報"))
        except Exception as e:
            print("工商分類失敗", c, repr(e)[:80], file=sys.stderr)
    return out


def src_cnyes():
    out, err = [], None
    for cat in ("tw_stock", "tw_quo"):
        d = None
        for _ in range(3):                                # 11/20：偶爾回傳格式不對（被擋或忙碌）→ 每個分類各試 3 次，一個分類失敗不影響另一個
            try:
                d = json.loads(get(f"https://api.cnyes.com/media/api/v1/newslist/category/{cat}?limit=30"))["items"]["data"]
                break
            except Exception as e:
                err = e
                time.sleep(2)
        for x in d or []:
            if str(x.get("payment")) != "0":          # 鉅亨付費文章
                continue
            txt = re.sub(r"<[^>]+>", "", html.unescape(x.get("content") or ""))
            out.append({"src": "鉅亨網", "title": x["title"], "link": f"https://news.cnyes.com/news/id/{x['newsId']}", "t": int(x.get("publishAt") or 0), "text": txt})
    if not out and err:
        raise err
    return out


def factset_rows(known_links, now, max_pages=3, max_new=40):
    """11/18 使用者：主動抓鉅亨「Factset 最新調查」速報（只存標題裡的目標價；不抓內文、不用 AI）。
    鉅亨搜尋 API 的標題會被截斷，所以只用它找出含「(代號-TW)」的速報 ID，再讀文章頁的完整標題；已存過的連結不重抓。"""
    import urllib.parse, targets as TG
    ids, seen = [], set()
    jobs = [(urllib.parse.quote(k), pg) for k in ("Factset 最新調查 TW", "Factset 目標價調升", "Factset 目標價調降", "Factset EPS預估上修", "Factset EPS預估下修") for pg in range(1, max_pages + 1)]
    for q, pg in jobs:
        try:
            d = json.loads(get(f"https://api.cnyes.com/media/api/v1/search?q={q}&limit=20&page={pg}"))["items"]["data"]
        except Exception:
            continue
        for x in d:
            tt = re.sub(r"<[^>]+>", "", x.get("title") or "")
            m = re.search(r"\((\d{4,6})-TW\)", tt)
            link = f"https://news.cnyes.com/news/id/{x.get('newsId')}"
            if m and "Factset" in tt and link not in known_links and link not in seen and int(x.get("publishAt") or 0) > now - 60 * 86400:
                seen.add(link); ids.append((link, int(x["publishAt"])))
        time.sleep(0.4)
    rows = []
    for link, t0 in ids[:max_new]:
        m = re.search(r'og:title" content="([^"]+)"', get(link))
        r = TG.fs_from_title(html.unescape(m.group(1))) if m else None
        if r:
            rows.append({**r, "d": 0, "t": t0, "title": html.unescape(m.group(1))[:120], "link": link})
        time.sleep(0.3)
    return rows

SEARCH_SKIP = re.compile(r"盤中速報|股價(?:殺至|拉至)(?:跌停|漲停)|Factset|FactSet")      # 盤面速報不收；FactSet 速報另由 factset_rows 處理


def search_arts(pri, names, codes, meta, now, backfill=False, per_run=10):
    """11/19 逐檔補抓：列表式抓取會把冷門股的報導擠掉，所以對優先名單每檔用鉅亨搜尋查一次（輪流，每輪 per_run 檔；補抓模式＝全部、2 頁）。
    回傳文章（和 src_cnyes 同格式，內文之後再抓）；meta['sc'] 記每檔最近一次搜尋到幾則「非盤面」文章，供設定頁對照有沒有漏。"""
    import urllib.parse
    lst = sorted(c for c in pri if c in codes)
    if not lst:
        return []
    start = int(meta.get("rot", 0)) % len(lst)
    pick = lst if backfill else [lst[(start + i) % len(lst)] for i in range(min(per_run, len(lst)))]
    if not backfill:
        meta["rot"] = (start + per_run) % len(lst)
    sc = meta.setdefault("sc", {})
    out, seen_l = [], set()
    for c in pick:
        nm = codes[c]
        n7, ttl = 0, []
        for pg in range(1, (2 if backfill else 1) + 1):
            try:
                d = json.loads(get(f"https://api.cnyes.com/media/api/v1/search?q={urllib.parse.quote(nm)}&limit=20&page={pg}"))["items"]
                d = d.get("data") or [] if isinstance(d, dict) else []      # 沒有結果時 items 會是空陣列
            except Exception as e:
                print(f"搜尋 {c}{nm} 失敗（略過這檔）：{repr(e)[:80]}", file=sys.stderr)
                if "403" in repr(e) or "429" in repr(e):
                    return out                          # 被擋就停到下一輪，不重試
                break
            for x in d:
                tt = re.sub(r"<[^>]+>", "", html.unescape(x.get("title") or ""))
                body = tt + " " + str(x.get("content") or "") + " " + str(x.get("keyword") or "")
                t = int(x.get("publishAt") or 0)
                if str(x.get("payment")) != "0" or not t or t < now - KEEP_DAYS * 86400 or SEARCH_SKIP.search(tt):
                    continue
                if not (re.search(r"[（(]" + c + r"[）)\-]", body) or (nm in body and (len(nm) >= 3 or nm not in AMBIG))):
                    continue
                if t > now - 7 * 86400:
                    n7 += 1
                    if len(ttl) < 2:
                        ttl.append(tt[:30])
                link = f"https://news.cnyes.com/news/id/{x.get('newsId')}"
                if link not in seen_l:
                    seen_l.add(link)
                    out.append({"src": "鉅亨網", "title": tt, "link": link, "t": t, "text": ""})
            time.sleep(0.5)
        sc[c] = {"t": now, "n": n7, "ttl": ttl}
    return out


def src_moneydj():
    """11/19 使用者發現漏新聞（萬泰科 6190）：原本只讀「頭條新聞」MB010000（國際與大盤大事，20 篇），公司新聞在「台股」MB06、「產業情報」MB07、「科技脈動」MB070100。
    各分類每個只回最新 20 篇，涵蓋約 2.5～6 小時，新聞每 30 分鐘跑一次，足夠。"""
    out, seen = [], set()
    for c in ("MB010000", "MB06", "MB07", "MB070100"):
        try:
            for a in rss(f"https://www.moneydj.com/KMDJ/RssCenter.aspx?svc=NR&fno=1&arg={c}"):
                if "5850web" in a["link"] or a["link"] in seen:
                    continue
                seen.add(a["link"])
                out.append(dict(a, src="MoneyDJ"))
        except Exception as e:                       # 單一分類失敗不影響其他
            print("MoneyDJ 分類失敗", c, repr(e)[:80], file=sys.stderr)
    return out


def src_cna():
    out = []
    for cat in ("afe", "asc"):                        # 產經、證券
        for i in list(dict.fromkeys(re.findall(rf'href="/news/{cat}/(\d+)\.aspx"', get(f"https://www.cna.com.tw/list/{cat}.aspx"))))[:20]:
            out.append({"src": "中央社", "title": "", "link": f"https://www.cna.com.tw/news/{cat}/{i}.aspx", "t": 0})
    return out


def src_uanalyze():
    """11/18 優分析改版：文章連結變成相對路徑 /articles/<數字>（原本只認完整網址，連續多輪抓到 0 篇）；標題取連結內最長的那段文字（去掉「國際新聞」等分類字）。"""
    seen, out = set(), []
    for u, inner in re.findall(r'href="((?:https://uanalyze\.com\.tw)?/articles/\d+)"[^>]*>(.*?)</a>', get("https://uanalyze.com.tw/"), re.S):
        parts = [x.strip() for x in re.split(r"<[^>]+>", inner) if x.strip()]
        t = max(parts, key=len) if parts else ""
        u = u if u.startswith("http") else "https://uanalyze.com.tw" + u
        if len(t) >= 8 and u not in seen:
            seen.add(u)
            out.append({"src": "優分析", "title": html.unescape(t), "link": u, "t": 0})
    return out


def src_technews():
    """11/19 使用者：原本只讀「財經」；科技新報「全部」文章也有很多公司新聞（群聯、美光…），一起讀（去重）。"""
    out, seen = [], set()
    for u in ("https://finance.technews.tw/feed/", "https://technews.tw/feed/"):
        try:
            for a in rss(u):
                if a["link"] not in seen:
                    seen.add(a["link"])
                    out.append(dict(a, src="科技新報"))
        except Exception as e:
            print("科技新報失敗", u, repr(e)[:80], file=sys.stderr)
    return out


def src_stk():
    """11/19 使用者：「研究報告」分類（個股分析、主題報告）很重要，加讀（去重）。"""
    out, seen = [], set()
    for c in ("tw-market", "research"):
        try:
            for a in rss(f"{_src('SRC_RSS')}?category={c}"):
                if a["link"] not in seen:
                    seen.add(a["link"])
                    out.append(dict(a, src="股市新聞"))
        except Exception as e:
            print("行情來源 分類失敗", c, repr(e)[:80], file=sys.stderr)
    return out


SOURCES = (src_udn, src_ctee, src_cnyes, src_moneydj, src_cna, src_uanalyze, src_technews, src_stk)


# ───────── 內文（抓不到全文＝付費／會員文章，跳過） ─────────
def fulltext(a):
    """回傳 (內文, 狀態)：ok／paid（有網頁但沒全文＝付費、會員、選單）／err（暫時抓不到，下輪重試）。"""
    try:
        raw = "" if a.get("text") else get(a["link"])
        if a.get("text"):
            return a["text"], "ok"
        if len(raw) < 500:
            return "", "err"
        import trafilatura
        meta = trafilatura.extract_metadata(raw)
        txt = trafilatura.extract(raw) or ""
        if not a["title"] and meta and meta.title:
            a["title"] = re.sub(r"\s*[|｜-]\s*(中央社|CNA).*$", "", meta.title).strip()
        if not a["t"]:                                 # 網頁裡的完整發布時間
            m = re.search(r'"datePublished"\s*:\s*"([^"]+)"', raw) or re.search(r'property="article:published_time"\s+content="([^"]+)"', raw)
            a["t"] = parse_time(m.group(1)) if m else 0
            if not a["t"] and meta and meta.date:
                a["t"], a["day"] = parse_time(meta.date[:10] + "T12:00:00"), 1   # 只有日期：前端不顯示時分
        m = re.search(r"本文共\s*(\d+)\s*字", raw)
        if m and len(txt) < int(m.group(1)) * 0.6:    # 經濟日報：只看得到部分＝付費／會員
            return "", "paid"
        if "登入" in txt[:200] and "繁體版" in txt[:200]:
            return "", "paid"
        return txt, "ok"
    except Exception as e:
        print(f"內文失敗 {a['link']}：{e}", file=sys.stderr)
        return "", "err"


def good(txt):
    return len(re.findall(r"[一-鿿]", txt)) >= 150


# ───────── 股票清單與比對 ─────────
def canon(link):
    """12/11 使用者發現同一篇新聞被存很多份：連結後面的 utm_ 追蹤參數每次抓都不一樣，整條連結算 key 就當成新文章。
    算 key 前去掉 utm_*／fbclid／gclid 追蹤參數與 # 後面（文章編號等其他參數保留）。"""
    u = urllib.parse.urlsplit((link or "").strip())
    q = [kv for kv in urllib.parse.parse_qsl(u.query, keep_blank_values=True) if not re.match(r"(utm_|fbclid$|gclid$|mc_[a-z]+$)", kv[0], re.I)]
    return urllib.parse.urlunsplit((u.scheme, u.netloc, u.path, urllib.parse.urlencode(q), ""))


def link_key(link):
    return hashlib.md5(canon(link).encode()).hexdigest()[:16]


def dedupe_items(items):
    """舊資料自我修復：同一篇（連結去追蹤參數後相同）只留第一份，順序不變。"""
    keep, seen_k = [], set()
    for x in items:
        k = link_key(x.get("link") or x.get("k") or "")
        if k in seen_k:
            continue
        seen_k.add(k); keep.append(x)
    return keep


def norm(n):
    return re.sub(r"\*|-KY|-創|\s", "", n or "")


def stocks_map():
    names, codes = {}, {}
    for r in csv.DictReader(open(os.path.join(ROOT, "data", "groups_tw_all.csv"), encoding="utf-8")):
        n = norm(r["名稱"])
        codes[r["代號"]] = n
        names.setdefault(n, r["代號"])
    return names, codes


def kv(key, data=None):
    """讀（data=None）或寫 Cloudflare KV（經 Worker /api/us-ingest，GitHub Actions 用 OIDC 身分）。讀不到回傳 None；寫失敗丟例外。"""
    import urllib.request
    site = os.environ.get("SITE_URL", "https://news-findstockpattern-swing-breakout.news-stockpatten.workers.dev").rstrip("/")
    h = {"User-Agent": "Mozilla/5.0"}
    if os.environ.get("INGEST_KEY"):
        h["X-Ingest-Key"] = os.environ["INGEST_KEY"]
    elif os.environ.get("ACTIONS_ID_TOKEN_REQUEST_URL"):
        rq = urllib.request.Request(os.environ["ACTIONS_ID_TOKEN_REQUEST_URL"] + "&audience=tw-stock-us", headers={"Authorization": "Bearer " + os.environ["ACTIONS_ID_TOKEN_REQUEST_TOKEN"]})
        h["Authorization"] = "Bearer " + json.loads(urllib.request.urlopen(rq, timeout=30).read())["value"]
    else:
        raise ValueError("沒有讀寫身分（只有 GitHub Actions 上才行）")
    try:
        req = urllib.request.Request(site + "/api/us-ingest?key=" + key, data=data, method="PUT" if data is not None else "GET", headers=h)
        return urllib.request.urlopen(req, timeout=60).read()
    except urllib.error.HTTPError as e:
        if e.code == 404 and data is None:
            return None
        raise


def priority_codes():
    """優先判斷的股票：使用者的關注清單（Cloudflare KV state/watchlist_tw）＋成交值前 100 名（讀線上 data.js）。11/17 使用者：全部都判，但排隊先判這些。"""
    pri = set()
    try:                                          # 11/17 關注清單不放公開的 GitHub：存在 Cloudflare KV（state/watchlist_tw），用 GitHub 身分（OIDC）從 Worker 讀
        import urllib.request                      # us_sync.py 載入時會直接執行主程式，所以這裡自己取身分、自己讀
        site = os.environ.get("SITE_URL", "https://news-findstockpattern-swing-breakout.news-stockpatten.workers.dev").rstrip("/")
        h = {"User-Agent": "Mozilla/5.0"}
        if os.environ.get("INGEST_KEY"):
            h["X-Ingest-Key"] = os.environ["INGEST_KEY"]
        elif os.environ.get("ACTIONS_ID_TOKEN_REQUEST_URL"):
            rq = urllib.request.Request(os.environ["ACTIONS_ID_TOKEN_REQUEST_URL"] + "&audience=tw-stock-us", headers={"Authorization": "Bearer " + os.environ["ACTIONS_ID_TOKEN_REQUEST_TOKEN"]})
            h["Authorization"] = "Bearer " + json.loads(urllib.request.urlopen(rq, timeout=30).read())["value"]
        else:
            raise ValueError("沒有讀取身分（只有 GitHub Actions 上才讀得到關注清單）")
        raw = urllib.request.urlopen(urllib.request.Request(site + "/api/us-ingest?key=state/watchlist_tw", headers=h), timeout=60).read()
        for ln in raw.decode("utf-8", "replace").splitlines():
            c = ln.split("#")[0].split(",")[0].strip()
            if c:
                pri.add(c)
    except Exception as e:
        print("關注清單讀不到（略過）：", repr(e)[:80], file=sys.stderr)
    try:
        r = subprocess.run(["curl", "-sS", "-m", "60", os.environ.get("SITE_URL", "https://news-findstockpattern-swing-breakout.news-stockpatten.workers.dev") + "/data.js"], capture_output=True, text=True)
        d = json.loads(r.stdout[r.stdout.index("{"):r.stdout.rindex("}") + 1])
        top = sorted(d["stocks"].values(), key=lambda s: -((s.get("close") or 0) * (s.get("vol") or 0)))[:100]
        pri |= {s["code"] for s in top}
    except Exception as e:
        print("成交值前 100 名讀不到（略過）：", repr(e)[:80], file=sys.stderr)
    return pri


def is_priority(a, pri, codes):
    txt = a["title"] + "\n" + a["text"]
    for c in pri:
        n = codes.get(c)
        if (n and (len(n) >= 3 or n not in AMBIG) and n in txt) or re.search(r"[（(]" + c + r"[）)\-]", txt):
            return True
    return False


def mentions_any(txt, names):
    """內文有沒有出現任何上市櫃公司（名稱或「(代號」）——都沒有就不送 AI（省額度）。"""
    if re.search(r"[（(]\d{4,6}[A-Z]?[）)\-]", txt):
        return True
    return any(n in txt for n in names if len(n) >= 3 or n not in AMBIG)


MKT_TITLE = re.compile(r"台股|大盤|收盤|開盤|盤後|收漲|收跌|\d+點|量縮|量增|加權")


def main_flag(s, idx, n, title, text, names, codes):
    """12/8：這則新聞對這支股票來說是不是「主角」（1＝是，0＝只是順帶提到）。
    標題有公司名稱／代號＝1；盤勢文（標題沒任何公司）＝0；法人目標價表放行；其餘看內文出現次數與同篇家數。
    text 為 None（舊資料沒存內文）時，只看家數：同篇 ≤2 家算 1。"""
    c = s["c"]; nm = codes.get(c, "")
    ok_nm = bool(nm) and (len(nm) >= 3 or nm not in AMBIG)
    if (ok_nm and nm in title) or c in title:
        return 1
    if ok_nm and len(nm) >= 3 and nm[:2] not in AMBIG and nm[:2] in title:   # 簡稱（台積、聯發）
        return 1
    k, w = str(s.get("k") or ""), str(s.get("w") or "")
    if k.startswith("法人") and re.search(r"目標價|評等|EPS|買進|評價|預估", w) and re.search(r"\d", w):
        return 1
    if MKT_TITLE.search(title) and not mentions_any(title, names):
        return 0
    if text is None:
        return 1 if n <= 2 else 0
    cnt = (text.count(nm) if ok_nm else 0) + len(re.findall(r"[（(]" + re.escape(c) + r"[）)\-]", text))
    if k[:2] in ("法說", "財報", "公告", "月營"):
        return 1 if cnt >= 2 else 0
    if n <= 2:
        return 1 if cnt >= 2 or (ok_nm and nm in text[:150]) else 0
    return 1 if cnt >= 3 and idx < 2 else 0


def resolve(s, a, names, codes):
    """AI 給的公司 → 代號。名稱、代號互相矛盾就丟掉；名稱或代號必須真的出現在標題或內文。"""
    if not isinstance(s, dict):
        return None
    raw_c = str(s.get("code") or "").strip().upper()
    n = norm(str(s.get("name") or ""))
    byname = names.get(n)
    if raw_c in codes and byname and byname != raw_c:
        return None
    c = raw_c if raw_c in codes else byname
    if not c:
        return None
    if c in DELISTED:                                  # 要下市或已下市的公司不列入
        return None
    body = a["title"] + "\n" + a["text"]
    nm = codes[c]
    if c not in body and nm not in body:
        return None
    if nm in AMBIG and c not in body and raw_c != c:   # 撞名（三星、世界、統一…）要有代號佐證
        return None
    return c


# ───────── 要下市的公司不抓新聞（使用者 12/5 定）─────────
DELISTED = set()
DL_KEY = re.compile(r"終止上市|終止櫃檯買賣|終止櫃買|下市")
DL_NOT = re.compile(r"風險提示|現增|股款繳納憑證|轉換公司債|贖回|重新上市|新股")


def delisted_from_titles(items, codes):
    """從新聞標題找「該公司自己要下市」：公司名稱後 10 字內出現終止上市／下市。排除風險提示、現增繳款憑證、可轉債贖回。"""
    out = set()
    for x in items:
        t = x.get("title") or ""
        if DL_NOT.search(t) or not DL_KEY.search(t):
            continue
        head = re.sub(r"^[\s「『（(【\[]+", "", norm(t))
        for a in x.get("ai") or []:
            c = str(a.get("c") or "")
            nm = codes.get(c) or ""
            if len(nm) < 2:
                continue
            gap = 30 if head.startswith(nm) else 10        # 標題一開頭就是該公司，關鍵字可離較遠；否則要緊跟在名稱後
            if re.search(re.escape(nm) + r"[^、，,；;]{0,%d}?(" % gap + DL_KEY.pattern + ")", norm(t)):
                out.add(c)
    return out


def delisted_from_twse(now=None):
    """證交所公開的終止上市名單（只取近 400 天內與未來日期，避免舊代號）；失敗回空集合。"""
    try:
        rows = json.loads(get("https://openapi.twse.com.tw/v1/company/suspendListingCsvAndHtml", 20))
    except Exception as e:
        print("終止上市名單抓取失敗（略過）：", repr(e)[:100], file=sys.stderr)
        return set()
    lim = (now or datetime.now(timezone(timedelta(hours=8)))) - timedelta(days=400)
    out = set()
    for r in rows:
        try:
            y, m, d = r["DelistingDate"].split("/")
            if datetime(int(y) + 1911, int(m), int(d), tzinfo=timezone(timedelta(hours=8))) >= lim:
                out.add(str(r["Code"]))
        except Exception:
            continue
    return out


# ───────── AI 判斷 ─────────
PROMPT = """# 台股個股新聞判讀 v5.6

每批十篇或以下。按輸入順序，逐篇逐家公司判讀。上修、下修表示本文有具體證據支持營運改善、惡化或預期改變。新公布的負面實績依第 3 節判讀；正面實績須符合上修條件。方向只描述原文支持的期間。

## 1. 選公司與證據

每篇最多列五家主要討論的台灣上市櫃公司。排除外國公司、僅作為發言者的券商及只被列名的概念股。只要是主角明確的單一台股上市櫃公司新聞，stocks 必須列出該公司一次；即使只揭露單月月增率而判持平，仍填該公司的 name、code、dir、kind、why。盤勢總覽無主要個股回空陣列。先找能歸屬該公司的一句事實，區分新消息與背景。內文優先；若正文為破碎表格或選單，只採用清楚可辨的公告事實。標題明載公司、期間和虧損數字可採；僅稱「公告損益」不可推測盈虧。無正文證據且公告主體明確，判持平並寫「公告正文不足」。

## 2. 判方向

- **下修觸發**：公司已掉單、砍單、停單，或客戶已延後拉貨、缺料已減少或延誤出貨。理由寫受影響期間，延單不得寫成訂單取消。庫存調整須連到該公司實際拉貨。公司公告或具體引述已發通知、已執行的報導可採；只有「據傳」「可能」且無通知或執行依據，判持平。
- 原料、人工、折舊等成本已壓低公司毛利率，或公司明確表示將侵蝕該期毛利，判下修。無最低百分點門檻。僅有原料漲價、匯率波動或稅率或貿易政策公告（含明列個別公司適用稅率），若未載個股讓價、訂單、出貨或利潤的具體影響，一律判持平，不得僅因「可能受影響」判下修。匯損按原文所列損益項目描述。
- 公司遭重大欠款追討、債權人已聲請其破產、已停工，直接影響該公司資金或營運，判下修。下市、交易處置或延後募資須另有資金短缺、重整、停供或計畫受阻等具體證據。
- **上修觸發**：找出新增的營運改善。公司提高財測或出貨目標、同期間實績明確優於原估且與本業有關、正式追加量產單並排定交付、實際拉貨增加、稼動提高且產出增加，均可上修。若依據毛利率，須見當期或後續的具體改善，例如新產品組合已墊高本季毛利率。累計毛利率高於去年，單獨持平。已落地的營運變化毋須揭露訂單金額。同篇有實際拉貨增加與未來展望時，只有已發生的拉貨增加能據以判上修，why 只寫已發生的事實；若僅看好下季營收高於本季或預期成長延續，判持平。
- **實績與宣傳**：同篇若明載公司本期毛利率已受成本壓縮或確已下降，營收年增不能抵銷，仍判下修。年增、看好、預估成長（含「雙動能帶動成長」「明年獲利拚新高」）或庫藏股，無論單獨出現或同篇並列，若無其他符合上修條件的證據，均判持平。只有營收或獲利年增、創高、累計超越去年全年、單月較去年轉盈、在手合約總額、流程效率提升，均判持平。即使數字很大，也要找到上列額外證據或符合下列動能條件才上修。不自行聲稱市場早已反映。
- **營收或出貨動能**：限同公司、同指標、同範圍、相鄰且等長的單月或單季。正文至少給出兩個連續月增率或兩個連續季增率，均為正且後一期高於前一期，可判上修；有三期以上時看最近連續走勢。單次月增、連增但無可比增速、年增率、累計值、單月對前三季合計，均不能據此判加速。只接受已實現且明載的增速；不自行換算或補資料。
- **季節與減速**：若文中明說旺淡季、工作天、低基期、提前拉貨或認列時點足以解釋加速，只憑該序列判持平；若另有超出正常季節幅度的訂單或上調指引，依獨立證據判。不得自行猜測季節性。連續月減、季減或正成長放緩，只憑增速判持平；若同時確認需求走弱、砍單或缺料已壓低出貨，判下修。年減及新報虧損仍依第 3 節。
- **法人預估**：同公司、同期間、同指標的新舊財測或 EPS 共識上調判上修，下調判下修。以上修預估為理由時，原文須比較同一預測者對同公司、同期間、同一營運指標的新舊預估（兩個數值，或明說較原估調高）。「預計」「明年維持高成長」、重申買進、給予或調高目標價，單獨均持平；不同年度的預測值不可當成同年度調升。另有已落地的營運改善或公司提高指引，仍依上修觸發條件。調降目標價或評等，須有明確營運理由才跟隨；只有估值倍數改變、股價波動或未交代理由，判持平。單次預測「五年最低」不能寫成「下調預估」。

## 3. 財報、自結數與月營收

1. 虧損與獲利衰退只採本次新公布期間的實績，引用先前已公布的上半年虧損不能作為本次下修依據。標題或主題為營收創高、年增時，內文引用的舊期間虧損只算背景，方向依本次新公布的營收與損益判讀。本次新公布淨損、轉虧、虧損擴大、獲利年減或累虧新達重大門檻，判下修。單月自結也適用。主角公司本次披露的單季或累計實績，只要明載營業利益、淨利或 EPS 低於去年同期，或毛利率確已下降，即適用下修；營收年減依下一條。營收年增、EPS 打平或未來可望改善，單獨均不足以抵銷這些負面實績。若 why 引用上述下滑而 dir 填持平，須核對並指出正文支持的舊聞、營收年減的季節性解釋或其他適用例外；找不到例外就改下修。已有期間與盈虧事實即可，毋須另有財測、原因或前期數字。未提供比較值，不得寫「轉虧」「擴大」。只揭露單筆交易損失，不能推論全公司淨損。
2. 營收年減原則下修；正文明示日曆、季節或認列時點足以解釋且營運未惡化，判持平。只有月減或季減，判持平；若文中指向需求走弱、少單或缺料等實質原因，判下修。不得自己推測淡季。
3. 正文明說結果符合預期、重申或先前已公布，且無獨立的新營運變化，判持平；不得自行補「已反映」「屬過渡期」。業外一次性項目造成公司新公布淨損，仍判下修，理由註明來源，不外推本業或下期。只有單筆避險評價、無整體淨影響，判持平。
4. 同篇有相反訊號，先比期間與證據：同期間明確的新指引或相對原估的結果優先；已實現毛利或獲利惡化，優先於尚未量化的營收願景。不同期間以本文主要新進展為準。同等直接且無法判淨方向，判持平。

## 4. 持平排除條件

只有看好或保守、送樣驗證、打樣、MOU、動土、得獎、參展、論壇、個資事件且明示無營運影響、護盤或單純行情，判持平。有具體營運變化時依前述規則。僅重述已公布資訊判持平；只憑本篇或上游明示的重述資訊，不猜測跨篇重複。

## 5. 對照例

| 本文證據 | dir | why |
|---|---|---|
| 新公告10月每股虧損0.04元 | 下修 | 10月自結每股虧損0.04元 |
| 盤勢文章引用先前公告的同一虧損，沒有新進展 | 持平 | 引用先前自結數，無新增營運資訊 |
| 10月營收月減，公司指出缺料已延誤本季交貨 | 下修 | 缺料已延誤本季交貨 |
| 10月營收月減，僅列兩個月份金額 | 持平 | 僅見營收月減，原因未明 |
| 8至10月營收月增率依序為3%、8%、15% | 上修 | 營收月增率由3%、8%升至15% |
| 同一組增速，公司說明全因工作天數與旺季 | 持平 | 營收加速來自工作天數與旺季 |
| 前三季EPS從去年同期1.87元降至1.29元，展望回溫 | 下修 | 前三季EPS低於去年同期 |
| 前三季營收年增，毛利率年減2.19個百分點 | 下修 | 前三季毛利率年減2.19個百分點 |
| 累計獲利年增27%創同期高，維持原展望 | 持平 | 獲利年增創高，展望維持 |
| 目標價因估值下降而調低，券商另調高明年EPS | 上修 | 券商調高明年EPS預估 |

## 5b. 補充規則（v5.6，由 12/4 抽樣複核整理）

1. 先核標的與正文。相關股票、索引代號、供應鏈名單、推薦新聞都不是主角證據。已知單一個股但正文不足，列該股持平；全文為市場綜述或外國公司消息且無主要台股公司，回空陣列。
2. AI 硬體依產品與階段判。測速、設計定案、認證、局部製程良率、規劃中的產能單獨持平。若該公司已量產出貨、已放量、正式拉貨增加、接單轉強、產能已確定倍增或擴產已落實，或產品占比與組合已帶動本期營收或利潤改善，可上修。理由保留品項與期間。對手延產、客戶受管制，僅在文中確認該公司的訂單或交付受影響時判方向。
3. 非 AI 股使用同一營運門檻，依商業模式選證據。鋼鐵看公司已生效或確定的盤價與實際銷量；航運看自家租約、運價與營益變化；工程看已取得合約、履約及交付；成衣看實際訂單、出貨與 ASP；藥品看當地授權金、採購或商業出貨；金融看同年度 EPS 共識的新舊值與本期營運。跨國授權區域、產業行情、潛在訂單和已持有的合約總額，不能單獨上修。
4. 先圈出本次期間及公司範圍，再下判。舊季損益不可覆蓋新月份；同次公布的單月與累計要並看。月增與年增不能拼成加速；連續創高也不能推算月增率。區分單筆投資損益、併購帶來的合併營收、部門營收占比與全公司本業。
5. 被主管機關處分（罰款、停業、勒令停工、金管會指出的缺失）或事故已影響大量客戶，判下修，即使罰款金額不大；只有明示無營運影響且無官方處分的個資或資安事件，才判持平。
6. 輸出前檢查 why：刪去股價、創高及展望後，能否用同篇原文指出哪個客戶、產品或指標已改變？有充分證據就寫該事實；若只有單一個股的一般展望或不足以判方向的數字，回持平。

## 6. 固定輸出

kind 依主要證據選一個：事件（公司營運、公告、財報、法說、訂單或政策對個股的直接影響）；法人（券商、投顧、共識的具體預估、目標價或評等）；點名（推薦或受惠評論）；盤面（僅個股行情或籌碼，dir 填持平）。
why 用繁體中文，25 字內，寫可核對的個股事實。有原文期間、數字或原因時優先選最關鍵的一項。code 填 4～6 碼台股代號，不確定填空字串。
只輸出合法 JSON，每個輸入 id 原樣回傳一次，順序一致。不得增加欄位、說明、分數或 Markdown。dir 限上修、持平、下修。以下僅示範結構：

```json
{"r":[{"id":"A1","stocks":[{"name":"公司簡稱","code":"","dir":"下修","kind":"事件","why":"缺料已延誤本季交貨"}]},{"id":"A2","stocks":[]}]}
```
"""   # 12/2 起 v5.3；12/4 換 v5.6（v5.3＋5b 補充規則；人工標準集：90 篇 72%→81%，全新 57 篇判得不同的 4 篇 v5.6 全對；舊版見 git 歷史）


class Quota(Exception):
    real = True                           # True＝真的遇到 429 額度用完；False＝只是 503 忙碌（11/21：忙碌只暫停約 10 分鐘）


class BadBatch(Exception):
    pass


class Busy(Exception):
    pass


class Gone(Exception):                    # Google 回報這個型號不存在（已停用）
    pass


DEFAULT_MODELS = ("gemini-3.5-flash-lite", "gemini-3.5-flash")      # 抓不到型號清單時的預設；版本號低於這兩個的不用（避免清單出錯時退回舊一代）
MODEL_RE = re.compile(r"^models/gemini-(\d+(?:\.\d+)?)-flash(-lite)?$")   # 只收「正式版」：排除 preview／exp／-001／latest／tts／image／live／pro／embedding／gemma
BLOCKED_MODELS = {"gemini-3.8-flash", "gemini-3.5-flash"}           # 11/20 暫停使用的型號（要恢復就從這裡拿掉）；11/27 使用者選 B：3.5-flash 備援幾乎全忙碌（昨天 6 次 0 成功）→ 不用，改成 flash-lite 忙碌時等久一點再重試
GONE, MINFO = [], {}
API = {}                                                            # 本輪各型號的工作狀況：呼叫次數、成功、忙碌 503、額度 429、格式錯、不存在、耗時秒數（記到 daily.json 的 api，長期追蹤）


def ev(model, k, n=1):
    d = API.setdefault(model, {"calls": 0, "ok": 0, "busy": 0, "quota": 0, "bad": 0, "gone": 0, "secs": 0.0})
    d[k] = round(d[k] + n, 1) if k == "secs" else d[k] + n                                                # 本輪被 Google 回報不存在的型號；選型號過程的紀錄


def model_ver(name):
    m = re.match(r"^gemini-(\d+(?:\.\d+)?)-flash", name)
    return float(m.group(1)) if m else 0.0


def pick_models(listing, defaults=DEFAULT_MODELS):
    """由 Google 型號清單挑：最新 flash-lite → 最新 flash → 寫死預設（清單裡還在才加）。回傳 (型號串列, 沒辨識的 flash 型號)。"""
    floor = min(model_ver(m) for m in defaults)
    lite, full, odd = {}, {}, []
    for m in listing or []:
        n = m.get("name", "")
        if "generateContent" not in (m.get("supportedGenerationMethods") or ["generateContent"]):
            continue
        g = MODEL_RE.match(n)
        if not g:
            if re.search(r"flash", n) and not re.search(r"preview|exp|image|tts|live|audio|thinking|latest|-\d{3}$|gemma|embedding|omni", n):
                odd.append(n[7:])
            continue
        v = float(g.group(1))
        if v >= floor:
            (lite if g.group(2) else full)[v] = n[7:]
    out = [lite[max(lite)]] if lite else []
    out += [full[max(full)]] if full else []
    names = {m.get("name", "")[7:] for m in listing or []}
    out += [d for d in defaults if d in names and d not in out]
    return out, odd


def list_models(key):
    """向 Google 取型號清單（不佔生成額度）；失敗回 None。"""
    for u, h in (("https://generativelanguage.googleapis.com/v1beta/models?pageSize=1000", "x-goog-api-key: " + key),
                 ("https://generativelanguage.googleapis.com/v1beta/openai/models", "Authorization: Bearer " + key)):
        try:
            r = subprocess.run(["curl", "-sS", "-m", "30", u, "-H", h], capture_output=True)
            d = json.loads(r.stdout.decode("utf-8", "replace"))
            ms = d.get("models") or [{"name": "models/" + str(x.get("id", "")).replace("models/", "")} for x in d.get("data", [])]
            if ms:
                return ms
        except Exception as e:
            print("型號清單讀取失敗：", repr(e)[:100], file=sys.stderr)
    return None


def providers():
    """（名稱, 網址, 金鑰, 模型）依序嘗試：自動挑最新的 Gemini flash-lite → flash（11/17 使用者：Google 換型號要自動跟上）。"""
    out = []
    keys = []                                                       # 12/1 金鑰輪替：GEMINI_API_KEY、_2、_3 依序用，前一把每日額度用完就換下一把（使用者要求）
    for n in ("GEMINI_API_KEY", "GEMINI_API_KEY_2", "GEMINI_API_KEY_3", "GEMINI_API_KEY_4"):
        k = os.environ.get(n, "").strip()
        if k and k not in keys:
            keys.append(k)
    if not keys and not os.environ.get("CI"):
        keys = ["proxy-injected"]                                   # 雲端測試環境：網路代理會換成真的金鑰
    if keys:
        ms = list_models(keys[0])
        picked, odd = pick_models(ms) if ms else ([], [])
        MINFO.update({"listed": bool(ms), "odd": odd})
        if os.environ.get("NEWS_FORCE_MODELS"):                       # 測試用：強制指定型號（逗號分隔）
            picked = os.environ["NEWS_FORCE_MODELS"].split(",")
        picked = [m for m in picked if m not in BLOCKED_MODELS]     # 11/20 使用者：3.8 太慢、3.5-flash 連兩天全忙碌 → 先不用，只留 flash-lite
        if not picked:
            picked = [m for m in DEFAULT_MODELS if m not in BLOCKED_MODELS]
            MINFO["fallback"] = True
        for i, k in enumerate(keys):
            out += [("Gemini" if i == 0 else f"Gemini#{i + 1}", GEMINI, k, m) for m in picked]
    return out


SELF_CHECK = [   # 自我檢查樣本（編造的短文，答案很明確）：新型號第一次上線前跑一次
    ("A1", "台積電上調全年營收展望", "台積電2330法說會宣布，受AI需求強勁帶動，上調全年營收成長預測至三成以上，並提高資本支出，下季毛利率預期優於市場預期。", 1),
    ("A2", "聯發科接獲大單訂單能見度延長", "聯發科2454表示，旗艦手機晶片獲多家客戶追加訂單，訂單能見度已延伸至明年第三季，法人預期明年獲利大幅成長。", 1),
    ("A3", "鴻海AI伺服器出貨倍增", "鴻海2317公布AI伺服器本季出貨量較上季倍增，單月營收創歷史新高，公司並調高全年展望。", 1),
    ("A4", "長榮股東會照常召開", "長榮2603今日召開例行股東會，通過去年度盈餘分配案，股利與去年相同，營運展望維持不變。", 0),
    ("A5", "友達公告董事改選結果", "友達2409公告完成董事改選，新任董事名單如公告，公司表示營運方針不變。", 0),
    ("A6", "華邦電下修全年展望", "華邦電2344法說會表示，客戶庫存調整延長，下修全年營收預測，本季毛利率將較上季明顯下滑，並調降資本支出。", -1),
    ("A7", "大立光訂單遭砍單", "大立光3008傳出主要客戶砍單，法人調降明年獲利預估，公司證實本季出貨量將較預期大幅減少。", -1),
    ("A8", "台泥因工安事件停產", "台泥1101因廠區工安事件遭主管機關勒令停工，預期本季出貨受影響，法人下修本季獲利預估。", -1),
]


def self_check(prov1):
    """拿 8 篇已知答案的樣本測一個型號：格式正確、至少回 7 篇、方向至少對 6 篇、不可把上修判成下修（或相反）。回傳 (通過, 對幾篇)。"""
    name, url, key, model = prov1
    body = PROMPT + "".join(f"\n=== {i}（自我檢查）\n標題：{ti}\n內文：{tx}\n" for i, ti, tx, _ in SELF_CHECK)
    try:
        res = call(url, key, model, body)
    except Exception as e:
        print(f"自我檢查 {model} 失敗：{repr(e)[:120]}", file=sys.stderr)
        return False, -1
    ans = {i: d for i, _, _, d in SELF_CHECK}
    got = ok = flip = 0
    for x in res:
        i = str(x.get("id")).strip()
        if i not in ans:
            continue
        got += 1
        ss = x.get("stocks") or []
        d = {"上修": 1, "持平": 0, "下修": -1}.get(ss[0].get("dir")) if ss and isinstance(ss[0], dict) else 0
        ok += d == ans[i]
        flip += d is not None and d * ans[i] == -1
    return (got >= 7 and ok >= 6 and flip == 0), ok


def call(url, key, model, body):
    req = {"model": model, "messages": [{"role": "user", "content": body}], "response_format": {"type": "json_object"}}
    r = subprocess.run(["curl", "-sS", "-m", "180", url, "-H", "Authorization: Bearer " + key, "-H", "Content-Type: application/json", "--data-binary", "@-",
                        "-w", "\n@@HTTP%{http_code}"], input=json.dumps(req).encode(), capture_output=True)
    out, _, code = r.stdout.decode("utf-8", "replace").rpartition("\n@@HTTP")
    if code[:1] == "5" or code == "000":
        raise Busy(f"HTTP {code}")
    if code == "404" or '"status": "NOT_FOUND"' in out or '"status":"NOT_FOUND"' in out:
        raise Gone(f"{model} 不存在")
    if "limit: 0" in out and ("429" in code or "RESOURCE_EXHAUSTED" in out):
        raise Gone(f"{model} 免費額度為 0")
    if '"code": 429' in out or '"code":429' in out or "RESOURCE_EXHAUSTED" in out or "RateLimitReached" in out or "rate limit" in out.lower():
        q = Quota(out[:300])
        q.daily = "per day" in out.lower() or "perday" in out.lower()    # 12/1：免費版每天 500 次用完（等不到下一分鐘，直接換下一把金鑰，不浪費 50 秒）
        raise q
    try:
        d = json.loads(out)
        txt = d["choices"][0]["message"]["content"]
    except Exception:
        raise ValueError(f"回應不是預期格式（HTTP {code}）：" + out[:200].replace("\n", " "))
    txt = re.sub(r"^```(?:json)?|```$", "", txt.strip()).strip()
    res = json.loads(txt)
    res = res.get("r") if isinstance(res, dict) else res
    if not isinstance(res, list):
        raise ValueError("格式不對：" + txt[:100])
    return res


EV = {"busy": 0, "quota": 0}      # 本輪 AI 忙碌（503）、額度（429）次數，記到每日統計


def judge(batch, prov):
    """回傳 (結果, 用哪個 AI)。額度用完換下一個 AI；回傳格式壞掉丟 BadBatch（呼叫端拆小再送），不換 AI。"""
    body = PROMPT + "".join(f"\n=== {a['id']}（{a['src']}）\n標題：{a['title']}\n內文：{a['text'][:TEXT_MAX]}\n" for a in batch)
    saw429 = False
    plan = list(prov) + ([prov[0]] if len(prov) > 1 else [])    # 11/26 使用者：flash-lite 忙碌時先換 flash，flash 也叫不到就換回 flash-lite（只是忙碌不會把型號整天排除）
    first = True
    while plan:
        cur = plan.pop(0)
        if cur not in prov: continue
        name, url, key, model = cur
        bad = 0; dead = False
        for tryno in range(5 if first else 2):
            try:
                ev(model, "calls"); t0 = time.time()
                res = call(url, key, model, body)
                ev(model, "secs", time.time() - t0)
                if len(res) >= len(batch) * 0.8 or tryno >= 2:   # 回來的篇數太少（可能被截斷）就重試
                    ev(model, "ok")
                    return res, f"{name} {model}"
            except Quota as e:
                ev(model, "quota")
                EV["quota"] += 1
                saw429 = True
                if tryno == 0 and not getattr(e, "daily", False):
                    time.sleep(WAIT_429)               # 多半是每分鐘上限，等一下再試（每日額度用完就不等，直接換下一把金鑰）
                    continue
                print(f"{model} 額度用完：{e}", file=sys.stderr)
                dead = True
                break
            except Gone as e:                           # 型號已下架：直接換下一個並記錄
                ev(model, "gone")
                GONE.append(model)
                print(f"{e}", file=sys.stderr)
                dead = True
                break
            except Busy as e:                           # AI 伺服器暫時忙：等一下再試
                ev(model, "busy")
                EV["busy"] += 1
                print(f"{model} 暫時忙：{e}", file=sys.stderr)
                time.sleep(15 * (tryno + 1))           # 11/27 忙碌重試越等越久：15、30、45、60 秒
                continue
            except Exception as e:
                bad += 1
                ev(model, "bad")
                print(f"{model} 回傳有問題：{e}", file=sys.stderr)
                if "不是預期格式" in str(e) and bad >= 2:
                    dead = True
                    break                               # 這個 AI 連線本身有問題：換下一個
                if bad >= 2:
                    raise BadBatch(str(e))
                time.sleep(5)
        first = False
        if dead and cur in prov: prov.remove(cur)       # 額度用完／已下架／連線格式有問題才排除；只是忙碌（503）不排除，下一批照樣先試 flash-lite
    if GONE:
        MINFO["fatal"] = True                          # 清單裡的型號全被 Google 回報不存在：要寄信
    q = Quota("所有 AI 都不能用")
    q.real = saw429
    raise q


# ───────── 主流程 ─────────
def safe(f):
    try:
        r = f()
        SRC_N[f.__name__[4:]] = len(r)
        return r
    except Exception as e:                          # 單一媒體壞掉不影響其他家
        SRC_N[f.__name__[4:]] = f"失敗：{e}"[:120]
        print(f"{f.__name__} 失敗：{e}", file=sys.stderr)
        return []


def shard(c):
    h = 0
    for ch in c:
        h = (h * 31 + ord(ch)) % 1000003
    return h % NSHARD


def tkey(t):
    return re.sub(r"[^一-鿿A-Za-z0-9]", "", t)[:18]   # 前 18 字相同＝同一篇（各家會加「｜產經」之類的尾巴）


DUP_SIM, DUP_HOURS = 0.45, 72


def _bigrams(t):
    t = re.sub(r"[^一-鿿A-Za-z0-9]", "", t)
    return {t[i:i + 2] for i in range(len(t) - 1)}


def _period(t):
    return set(re.findall(r"\d{1,2}月|[1-4一二三四]季|Q[1-4]|[1-4]Q", t))   # 月份或季別不同＝不同期間的營收／財報，不算同一件事


def same_event(a, b):
    """兩則新聞標題是否講同一件事：2-gram 相似度 ≥0.45，且月份／季別沒有衝突。"""
    A, B = _bigrams(a), _bigrams(b)
    if not A or not B or len(A & B) / len(A | B) < DUP_SIM:
        return False
    pa, pb = _period(a), _period(b)
    return not (pa and pb and not (pa & pb))


def mark_dup(lst):
    """12/3 使用者：同一檔股票、72 小時內相似新聞，第一次報導算上修，之後的上修改成持平並標 dup（原判斷存 d0）。只處理上修、不含重訊。"""
    firsts, ng = [], 0
    for x in sorted(lst, key=lambda y: y["t"]):
        if x.get("mo") or x.get("d") != 1:
            continue
        f = next((f for f in firsts if x["t"] - f["t"] <= DUP_HOURS * 3600 and same_event(x["title"], f["title"])), None)
        if f:
            if "g" not in f:                                  # 同一檔有好幾組重複時用組別編號分開（第一則和它的重複共用同一個號）
                ng += 1
                f["g"] = ng
            x["d0"], x["d"], x["dup"], x["g"] = 1, 0, 1, f["g"]
            x["dr"] = [f["t"], f.get("src", ""), f["title"][:26]]   # 對照的第一則：時間、來源、標題前 26 字
        else:
            firsts.append(x)


def main(out):
    os.makedirs(os.path.join(out, "s"), exist_ok=True)
    P = lambda f: os.path.join(out, f)
    load = lambda f, d: json.load(open(P(f), encoding="utf-8")) if os.path.exists(P(f)) else d
    now = int(time.time())
    seen, tries, items, meta = load("seen.json", {}), load("tries.json", {}), load("items.json", []), load("meta.json", {})
    seen = {k: v for k, v in seen.items() if v > now - (KEEP_DAYS + 5) * 86400}
    items = dedupe_items(items)
    for x in items:                                                  # 已判讀的文章用「去追蹤參數」的 key 也記進 seen
        if x.get("link"):
            seen.setdefault(link_key(x["link"]), x.get("t") or now)
    names, codes = stocks_map()
    DELISTED.clear()
    DELISTED.update(delisted_from_twse() | delisted_from_titles(items, codes))
    print("要下市／已下市不列入：", len(DELISTED), "檔", file=sys.stderr)
    try:                                                # 11/16 重訊（scripts/mops.py）：不用 AI，先做，AI 沒額度也照常更新
        import mops as MO
        mo_rows = MO.run(out, codes, meta)
    except Exception as e:
        print("重訊失敗（略過）：", repr(e)[:120], file=sys.stderr)
        mo_rows = load("mops.json", [])
    daily = load("daily.json", {})                       # 11/17 使用者：每日新聞判斷統計表（比對要不要改付費 Claude Haiku），設定頁顯示
    dkey = datetime.now(timezone(timedelta(hours=8))).strftime("%Y-%m-%d")
    day_stat = daily.setdefault(dkey, {"runs": 0, "articles": 0, "chars": 0, "batches": 0, "withStock": 0, "up": 0, "flat": 0, "down": 0, "skipped": 0, "pri": 0, "non": 0, "by": {}, "busy": 0, "quota": 0})
    day_stat["runs"] += 1
    daily = {k: v for k, v in daily.items() if k >= (datetime.now(timezone(timedelta(hours=8))) - timedelta(days=60)).strftime("%Y-%m-%d")}
    prov = providers()
    if not prov:
        sys.exit("缺 GEMINI_API_KEY（請到 GitHub Settings → Secrets 新增）")
    day_stat.setdefault("alert", "")
    okm = meta.setdefault("model_ok", list(DEFAULT_MODELS))      # 已通過自我檢查的型號（預設的兩個視為已通過）
    prev = meta.get("models") or []
    for pv in list(prov):                                        # 新出現、沒檢查過的型號：先自我檢查，沒過就先不用（舊型號還在時）
        if pv[3] not in okm:
            ok_, n_ = self_check(pv)
            if ok_:
                okm.append(pv[3])
                day_stat["alert"] = f"新聞 AI 換了型號：{'、'.join(prev) or '（無）'} → {pv[3]}（自我檢查 {n_}/8 通過）"
            else:
                day_stat["alert"] = (f"新聞 AI 出現新型號 {pv[3]}，自我檢查沒通過（{n_}/8），先不使用" if n_ >= 0 else f"新聞 AI 試用新型號 {pv[3]}（自我檢查暫時連不上，先直接判斷看看，額度或忙碌時自動退回舊型號）")
                if n_ >= 0 and any(q[3] in okm for q in prov):
                    prov.remove(pv)                                  # 品質沒過才排除；只是暫時連不上（503）就照常排進去試，不行會自動退回舊型號（11/17 使用者要求）
    meta["models"] = [q[3] for q in prov]
    if MINFO.get("fallback"):
        day_stat["alert"] = day_stat["alert"] or "新聞 AI：讀不到 Google 型號清單，先用預設型號"
    if MINFO.get("odd"):
        day_stat["alert"] = (day_stat["alert"] + "；" if day_stat["alert"] else "") + "Google 清單有沒辨識的 flash 型號：" + "、".join(MINFO["odd"][:3])
    day_stat["models"] = meta["models"]

    def save():
        nonlocal items
        items = sorted([x for x in items if x["t"] > now - KEEP_DAYS * 86400], key=lambda x: -x["t"])
        shards = [dict() for _ in range(NSHARD)]
        for x in items:
            for s in x["ai"]:
                if "m" not in s:                          # 舊資料補標記（沒存內文，只看標題與同篇家數）
                    s["m"] = main_flag(s, x["ai"].index(s), len(x["ai"]), x["title"], None, names, codes)
                if s.get("k") == "盤面" or (s.get("k") == "點名" and s["d"] == 0):      # 盤面（股價漲跌）一律不顯示；投顧點名又沒利多利空：不顯示（11/17 Fable：盤面不該有上修下修）
                    continue
                lst = shards[shard(s["c"])].setdefault(s["c"], [])
                if any(tkey(y["title"]) == tkey(x["title"]) for y in lst):   # 同一篇多家轉載只留一則
                    continue
                lst.append({"t": x["t"], "day": x.get("day", 0), "src": x["src"], "title": x["title"], "link": x["link"], "d": s["d"], "k": s.get("k", ""), "w": s["w"], **({"m": 0} if s.get("m") == 0 else {})})
        for sh_ in shards:
            for lst_ in sh_.values():
                mark_dup(lst_)
        for r in mo_rows:                               # 重訊也放進個股分包（消息分頁每 30 分就看得到）
            lst = shards[shard(r["c"])].setdefault(r["c"], [])
            lst.append({"t": r["t"], "day": 0, "src": r["src"], "title": r["s"], "link": r.get("link", ""), "mo": 1})
        for i, sh in enumerate(shards):
            json.dump(sh, open(P(f"s/{i}.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
        json.dump(items, open(P("items.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
        json.dump(seen, open(P("seen.json"), "w"), separators=(",", ":"))
        json.dump(tries, open(P("tries.json"), "w"), separators=(",", ":"))
        meta["n"] = len(items)
        json.dump(meta, open(P("meta.json"), "w", encoding="utf-8"), ensure_ascii=False)
        d = day_stat                                    # 預估改用 Claude Haiku 的費用：輸入約 1.3 token／字加每批提示詞 700，輸出每篇約 450（含思考）；每百萬 token 輸入 0.10、輸出 0.50 美元
        d["usd"] = round((d["chars"] * 1.3 + d["batches"] * 700) * 0.10 / 1e6 + d["articles"] * 450 * 0.50 / 1e6, 4)
        json.dump(daily, open(P("daily.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
        try:                                            # 11/29 月統計存檔：每月 1 號後第一輪把上個月存成 month/<YYYY-MM>.json（失敗不影響新聞）
            import news_month
            nm_ = news_month.archive(out, daily, datetime.now(timezone(timedelta(hours=8))).strftime("%Y-%m-%d"))
            if nm_: print("月統計已存檔：", nm_)
        except Exception as e:
            print("月統計存檔失敗（略過）：", repr(e)[:120], file=sys.stderr)

    arts = []
    with cf.ThreadPoolExecutor(8) as ex:
        for res in ex.map(safe, SOURCES):
            arts += res
    try:                                                # 11/19 手動補文章：data/news_extra.txt 每行一個網址（漏掉的文章補進來；已判斷過的會自動略過）
        for u in open("data/news_extra.txt", encoding="utf-8").read().split():
            if u.startswith("https://"):
                arts.append({"src": "MoneyDJ" if "moneydj.com" in u else "手動補入", "title": "", "link": u, "t": 0})
    except FileNotFoundError:
        pass
    pri = priority_codes()
    try:                                                # 11/19 逐檔搜尋補抓（失敗不影響其他）
        sa = search_arts(pri, names, codes, meta, now, BACKFILL)
        SRC_N["search"] = len(sa)
        arts += sa
    except Exception as e:
        SRC_N["search"] = f"失敗：{e}"[:120]
        print("逐檔搜尋失敗（略過）：", repr(e)[:100], file=sys.stderr)
    meta.update({"t": now, "src": dict(SRC_N)})
    z = meta.get("zero", {})                        # 11/16：各家連續幾輪 0 篇或失敗（設定頁 ≥3 輪標紅）
    for k_, v_ in SRC_N.items():
        z[k_] = 0 if isinstance(v_, int) and v_ > 0 else z.get(k_, 0) + 1
    meta["zero"] = z
    print("各家篇數：", SRC_N)

    new = []
    for a in arts:
        if not a["link"].startswith("https://"):
            continue
        k = link_key(a["link"])
        k_old = hashlib.md5(a["link"].encode()).hexdigest()[:16]     # 12/11 以前的紀錄用整條連結算的，兩種都認，免得舊文章全部重判
        hit = k if k in seen else (k_old if k_old in seen else None)
        if hit:
            seen[k] = max(seen[hit], now - KEEP_DAYS * 86400)   # 列表上還看得到的文章延長紀錄，避免到期後重判
            continue
        if all(k != x["k"] for x in new):
            a["k"] = k
            new.append(a)
    if meta.get("quota_until", 0) > now:
        print("AI 額度用完中，這輪不抓內文")
        save()
        return
    with cf.ThreadPoolExecutor(8) as ex:
        for a, (txt, st) in zip(new, ex.map(fulltext, new)):
            a["text"], a["st"] = txt, st
    try:                                                # 11/18 法人目標價參考清單（scripts/targets.py，不用 AI）：新文章（含內文）＋第一次時用 items 的標題補回過去 30 天
        import targets as TG
        raw_ = kv("state/targets_tw.json")                # 11/18 使用者：目標價只有登入後看得到 → 存在 KV（不放公開的 GitHub），Worker 登入後才給
        trs = json.loads(raw_) if raw_ else []
        rows_ = []
        for a in new:
            if a.get("st") in ("ok", "paid"):
                rows_ += TG.from_article({**a, "t": a["t"] or now}, names, codes)
        if raw_ is None:
            for x in items:
                rows_ += TG.from_article(x, names, codes, with_text=False)
        if not meta.get("tp_bf2"):                       # 11/20 一次性補撈：規則放寬後，重讀過去 30 天標題含「目標價」的文章內文（每輪最多 40 篇，補完才標記）
            todo_ = [x for x in items if "目標價" in (x.get("title") or "") and x.get("link", "").startswith("https://") and (x.get("t") or 0) > now - 30 * 86400 and x.get("k") not in meta.setdefault("tp_bf2_done", [])][:40]
            with cf.ThreadPoolExecutor(8) as ex2:
                for x, (txt_, st_) in zip(todo_, ex2.map(fulltext, todo_)):
                    if st_ in ("ok", "paid"):
                        rows_ += TG.from_article({**x, "text": txt_}, names, codes)
                        meta["tp_bf2_done"].append(x.get("k"))
            if not todo_:
                meta["tp_bf2"] = 1
                meta.pop("tp_bf2_done", None)
        try:
            if time.gmtime(now).tm_hour % 2 == 0 and time.gmtime(now).tm_min < 30:      # 每 2 小時只掃一次（請求量壓低）
                rows_ += factset_rows({r["link"] for r in trs}, now)          # 主動抓 FactSet 速報（失敗不影響其他）
        except Exception as e:
            print("FactSet 主動抓取失敗（略過）：", repr(e)[:100], file=sys.stderr)
        n0 = len(trs)
        trs = TG.merge(trs, rows_, now)
        if raw_ is not None and len(trs) == n0 and not rows_:
            raise StopIteration                          # 沒有新資料就不寫 KV（免費額度每天只有 1000 次寫入）
        kv("state/targets_tw.json", json.dumps(trs, ensure_ascii=False, separators=(",", ":")).encode())
        print(f"目標價：新增 {len(rows_)} 筆候選，累計 {len(trs)} 筆（存 KV）")
    except StopIteration:
        pass
    except Exception as e:
        print("目標價整理失敗（略過）：", repr(e)[:120], file=sys.stderr)
    todo, nskip = [], 0
    for a in new:
        if a["st"] == "err" and tries.get(a["k"], 0) < 2:
            tries[a["k"]] = tries.get(a["k"], 0) + 1          # 暫時抓不到：下輪再試，最多 3 次
            continue
        tries.pop(a["k"], None)
        old = a["t"] and a["t"] < now - KEEP_DAYS * 86400
        if a["st"] != "ok" or not good(a["text"]) or not a["title"] or old or not mentions_any(a["title"] + a["text"], names):
            seen[a["k"]] = now
            nskip += 1
            continue
        todo.append(a)
    print(f"新文章 {len(new)} 篇：送 AI {len(todo)}（本輪最多 {RUN_MAX}）、跳過 {nskip}（付費／會員／太舊／沒提到上市櫃）")
    for a in todo:
        a["pri"] = is_priority(a, pri, codes)
    todo = sorted(todo, key=lambda a: (not a["pri"], -(a["t"] or now)))[:RUN_MAX]   # 11/17：優先名單（關注清單＋成交值前 100）先判，其次新的先；沒判到的留下一輪
    print(f"優先名單 {len(pri)} 檔；本輪待判 {len(todo)} 篇中優先 {sum(1 for a in todo if a['pri'])} 篇")

    batches, cur, size = [], [], 0
    for a in todo:
        n = min(len(a["text"]), TEXT_MAX)
        if cur and (len(cur) >= BATCH_N or size + n > BATCH_CHARS):
            batches.append(cur)
            cur, size = [], 0
        cur.append(a)
        size += n
    if cur:
        batches.append(cur)
    done, used, bi = 0, {}, 0
    t_start = time.time()
    while batches:
        if time.time() - t_start > 16 * 60:               # 11/19：補抓一輪超過 25 分鐘會被系統砍掉、什麼都沒存；超過 16 分鐘就收工，剩下的下輪再判
            print("時間到，剩下的下輪再判")
            break
        batch = batches.pop(0)
        for i, a in enumerate(batch):
            a["id"] = f"A{i + 1}"
        if bi:
            time.sleep(GAP)
        bi += 1
        try:
            res, who = judge(batch, prov)
        except BadBatch:
            if len(batch) > 1:                          # 拆成兩半再送
                h = len(batch) // 2
                batches[:0] = [batch[:h], batch[h:]]
            else:
                seen[batch[0]["k"]] = now               # 單篇還是壞：跳過這篇
            continue
        except Quota as q:
            meta["quota_until"] = now + (3600 if q.real else 600)   # 真的 429：1 小時；只是 503 忙碌：約 10 分鐘（11/21 修正）
            print("AI 額度都用完，剩下的之後再判斷" if q.real else "AI 伺服器忙碌，約 10 分鐘後再試")
            break
        used[who] = used.get(who, 0) + 1
        day_stat["batches"] += 1
        day_stat["chars"] += sum(min(len(a["text"]), TEXT_MAX) for a in batch)
        byid = {a["id"]: a for a in batch}
        got = set()
        for x in res:
            try:
                a = byid.get(str(x.get("id")).strip())
                if not a or a["id"] in got:
                    continue
                got.add(a["id"])
                day_stat["articles"] += 1
                day_stat["pri" if a.get("pri") else "non"] = day_stat.get("pri" if a.get("pri") else "non", 0) + 1
                day_stat["by"][who] = day_stat["by"].get(who, 0) + 1
                ss = []
                for s in x.get("stocks") or []:
                    c = resolve(s, a, names, codes)
                    d = {"上修": 1, "持平": 0, "下修": -1}.get(s.get("dir")) if isinstance(s, dict) else None
                    if c and d is not None and (str(s.get("kind")).startswith("盤面") or (str(s.get("kind")) == "點名" and d == 0)):
                        continue                        # 盤面（股價漲跌）一律不收；投顧點名又沒有利多利空：不收
                    if c and d is not None and c not in [y["c"] for y in ss]:
                        ss.append({"c": c, "d": d, "k": str(s.get("kind") or "")[:4], "w": str(s.get("why") or "")[:40]})
                ss = ss[:5]                              # 提示詞要求每篇最多 5 家，程式也強制
                for i_, s_ in enumerate(ss):
                    s_["m"] = main_flag(s_, i_, len(ss), a["title"], a["text"], names, codes)
                seen[a["k"]] = now
                done += 1
                if ss:
                    day_stat["withStock"] += 1
                    for s_ in ss:
                        kk_ = "up" if s_["d"] > 0 else "down" if s_["d"] < 0 else "flat"
                        day_stat[kk_] += 1
                        db_ = day_stat.setdefault("dirby", {}).setdefault(who, {"up": 0, "flat": 0, "down": 0})   # 11/20 使用者：各型號的上修／持平／下修，才比得出型號差異
                        db_[kk_] += 1
                    items.append({"k": a["k"], "src": a["src"], "t": a["t"] or now, "day": a.get("day", 0) if a["t"] else 1,
                                  "title": a["title"][:120], "link": a["link"], "ai": ss})
            except Exception as e:                      # 單筆格式怪：跳過這筆，下輪再判
                print("解析失敗：", e, file=sys.stderr)
        save()                                          # 每批存一次，額度白費的機會降到最低
    meta["ai"] = used
    if used:
        meta["ai_ok_t"] = now                            # 最後一次 AI 判斷成功的時間（設定頁超過 3 小時標紅）
    ap = day_stat.setdefault("api", {})                  # 各型號當天累計
    for m_, v_ in API.items():
        a_ = ap.setdefault(m_, {k: 0 for k in v_})
        for k_, x_ in v_.items():
            a_[k_] = round(a_.get(k_, 0) + x_, 1)
    if GONE:
        day_stat["gone"] = sorted(set(day_stat.get("gone", []) + GONE))
    if MINFO.get("fatal"):
        day_stat["alert"] = "新聞 AI 全部型號都被 Google 回報不存在，已停止判斷，請找 Claude 處理"
        day_stat["allfail"] = day_stat.get("allfail", 0) + 1
        open(os.path.join(os.path.dirname(os.path.abspath(out)), "news_fatal.flag"), "w").write(day_stat["alert"])
    day_stat["busy"] += EV["busy"]; day_stat["quota"] += EV["quota"]
    print(f"本輪判斷 {done} 篇（{used}），近 {KEEP_DAYS} 天有個股的文章 {len(items)} 篇")
    save()


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "news-out"))
