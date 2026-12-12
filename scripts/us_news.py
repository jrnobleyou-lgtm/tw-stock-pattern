"""美股新聞系統（第一階段，只在工作分支開發；不部署、不寫正式 KV）。

用法：us_news.py <輸出資料夾>
流程：依 data/us_news_sources.json 逐來源抓取（單一來源失敗不影響其他）→ 公司比對（data/us_alias.json，分主要／相關公司）
      → 摘要／標題翻成繁體中文 → 跨來源、跨語言事件去重 → 只有「全文」的文章用台股 news.py 同一套判讀規則判讀（其餘標「未判讀」）
      → 寫 us_news.json 與預覽頁。
授權原則：只存「標題、中文判讀理由、短摘要翻譯、原文連結」，不轉載全文；不繞過付費牆、robots.txt、反爬蟲（遇 401／403／429 就記錄並放棄）。"""
import hashlib, html, json, os, re, subprocess, sys, time, urllib.error, urllib.parse, urllib.request, urllib.robotparser
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import news as N                                   # 台股新聞程式：沿用 AI 金鑰輪替／型號／重試、判讀、MoneyDJ 全文

UA = "Mozilla/5.0 (compatible; StockPatternResearch/1.0; +https://github.com/jrnobleyou-lgtm/tw-stock-pattern)"
UA_TOKEN = "StockPatternResearch"
TW = timezone(timedelta(hours=8))
LEVEL_PTS = {"full": 30, "summary": 15, "title": 0}
DIRS = ("上修", "持平", "下修")
CUE = re.compile(r"\b(stock|shares|earnings|Nasdaq|NYSE|CEO|iPhone|Instagram|revenue|analyst|quarter|fiscal)\b|股價|財報|財測|營收|執行長")
EXCH = r"(?:NASDAQ|NYSE|NYSE American|AMEX|Nasdaq|OTC|NYSEARCA)"
PHASE = {"checked": 0}

# 判讀規則：完整沿用台股 v5.3，只換「台股公司」相關的幾句（選公司、代號格式、標題），其餘（上修／下修／持平判斷）一字不改
US_SWAPS = [
    ("# 台股個股新聞判讀 v5.6", "# 美股個股新聞判讀（沿用台股 v5.6 規則）"),
    ("全文為市場綜述或外國公司消息且無主要台股公司，回空陣列。", "全文為市場綜述或與該篇「可能涉及公司」提示無關的消息，回空陣列。"),
    ("每篇最多列五家主要討論的台灣上市櫃公司。排除外國公司、僅作為發言者的券商及只被列名的概念股。只要是主角明確的單一台股上市櫃公司新聞",
     "每篇最多列五家主要討論的美國上市公司（含在美國掛牌的 ADR）。只可列出各篇「可能涉及公司」提示內的公司；排除僅作為發言者的券商及只被列名的概念股。只要是主角明確的單一美股上市公司新聞"),
    ("code 填 4～6 碼台股代號，不確定填空字串", "code 填美股代號（英文字母，如 NVDA），不確定填空字串"),
]


ORIG_PROMPT = N.PROMPT                              # 台股原版判讀指令（N.PROMPT 之後會被換成美股版，所以先存起來）


def us_prompt():
    p = ORIG_PROMPT
    for a, b in US_SWAPS:
        assert a in p, "台股判讀指令改版了，美股替換句要跟著改：" + a[:20]
        p = p.replace(a, b)
    return p + "\n補充：內文可能是英文；why 一律用繁體中文。公司自己發布的新聞稿，其宣傳用語不能當作營運改善的證據。在手訂單、積壓訂單（backlog）、剩餘履約義務（RPO）、訂單簿、合約總額等「累積金額」，單獨出現時一律判持平，和台股「在手合約總額」同規則；必須另有單季營收／獲利加速等證據才可上修。\n"


# ───────── 設定與網路 ─────────
def load_cfg(path=None):
    cfg = json.load(open(path or os.path.join(ROOT, "data", "us_news_sources.json"), encoding="utf-8"))
    ids = set()
    for s in cfg["sources"]:
        assert s["id"] not in ids, "來源 id 重複：" + s["id"]
        ids.add(s["id"])
        assert s["caps"] in ("full", "summary", "title") and s["role"] in ("core", "industry", "radar", "official"), s["id"]
    return cfg


LAST = {}


def polite(host):
    w = 2 - (time.time() - LAST.get(host, 0))
    if w > 0:
        time.sleep(w)
    LAST[host] = time.time()


def fetch(u, t=25):
    """回傳 (狀態碼, 文字)；0＝連線失敗。同站每 2 秒最多 1 個請求。"""
    polite(urllib.parse.urlsplit(u).netloc)
    r = subprocess.run(["curl", "-sS", "-m", str(t), "-L", "-A", UA, "-H", "Accept-Language: en-US,en;q=0.9", "-w", "\n@@%{http_code}", u], capture_output=True)
    out, _, code = r.stdout.decode("utf-8", "replace").rpartition("\n@@")
    return (int(code) if code.isdigit() else 0), out


ROB = {}


def robots_ok(u):
    p = urllib.parse.urlsplit(u)
    base = f"{p.scheme}://{p.netloc}"
    if base not in ROB:
        st, txt = fetch(base + "/robots.txt")
        rp = None
        if st == 200:
            rp = urllib.robotparser.RobotFileParser()
            rp.parse(txt.splitlines())
        ROB[base] = rp                              # 沒有 robots.txt 視為沒有限制
    rp = ROB[base]
    return True if rp is None else rp.can_fetch(UA_TOKEN, u)


def strip(s):
    s = re.sub(r"<!\[CDATA\[(.*?)\]\]>", r"\1", s or "", flags=re.S)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s))).strip()


def parse_feed(txt):
    try:
        root = ET.fromstring(txt.encode("utf-8") if isinstance(txt, str) else txt)
    except Exception:
        return None
    out = []
    for it in root.iter():
        if it.tag.split("}")[-1] not in ("item", "entry"):
            continue
        d = {"title": "", "link": "", "time": "", "desc": "", "pub": ""}
        for c in it:
            ct, v = c.tag.split("}")[-1], c.text or ""
            if ct == "title":
                d["title"] = strip(v)
            elif ct == "link":
                d["link"] = (v or c.get("href") or "").strip()
            elif ct in ("pubDate", "updated", "published", "date"):
                d["time"] = d["time"] or v.strip()
            elif ct in ("description", "summary", "encoded", "content"):
                s = strip(v)
                if len(s) > len(d["desc"]):
                    d["desc"] = s
            elif ct == "source":
                d["pub"] = strip(v)
        out.append(d)
    return out


# ───────── 各種抓取方式 ─────────
def get_cnyes(src):
    out = []
    for u in src["urls"]:
        for _ in range(3):
            st, txt = fetch(u)
            try:
                data = json.loads(txt)["items"]["data"]
                break
            except Exception:
                data = None
                time.sleep(2)
        if data is None:
            raise RuntimeError("鉅亨網回傳格式不對")
        for x in data:
            if str(x.get("payment")) != "0":
                continue                                # 付費文章不抓
            txt = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", html.unescape(x.get("content") or ""))).strip()
            syms = [m.get("code") for m in (x.get("market") or []) if str(m.get("symbol", "")).startswith("USS:")]
            out.append({"title": x["title"], "link": f"https://news.cnyes.com/news/id/{x['newsId']}", "t": int(x.get("publishAt") or 0),
                        "text": txt, "desc": strip(x.get("summary") or ""), "syms": syms})
    return out


def get_rss(src):
    last = None
    for u in src["urls"]:
        st, txt = fetch(u)
        last = st
        if st == 200:
            its = parse_feed(txt)
            if its:
                return [{"title": i["title"], "link": i["link"], "t": N.parse_time(i["time"]), "desc": i["desc"], "pub": i["pub"]} for i in its]
    raise RuntimeError(f"RSS 讀不到（HTTP {last}）")


def get_moneydj(src):
    out = []
    for u in src["urls"]:
        for a in N.rss(u):
            if a["link"]:
                out.append({"title": a["title"], "link": a["link"], "t": a["t"], "desc": ""})
    if not out:
        raise RuntimeError("MoneyDJ 沒有文章")
    return out


FETCHERS = {"cnyes_json": get_cnyes, "rss": get_rss, "moneydj": get_moneydj}


def body_text(it, src):
    """抓文章頁全文（trafilatura）；回傳 (內文, 狀態)。遵守 robots.txt；不繞過任何限制。"""
    if src["method"] == "moneydj":
        a = {"title": it["title"], "link": it["link"], "t": it["t"], "src": "MoneyDJ"}
        return N.fulltext(a)
    if not robots_ok(it["link"]):
        return "", "robots"
    st, raw = fetch(it["link"])
    if st in (401, 403, 429):
        return "", f"blocked{st}"
    if st != 200 or len(raw) < 500:
        return "", "err"
    try:
        import trafilatura
        txt = trafilatura.extract(raw) or ""
    except ImportError:
        txt = ""
    if re.search(r'"isAccessibleForFree"\s*:\s*"?false', raw, re.I):
        return "", "paid"
    return txt, "ok"


# ───────── 公司比對 ─────────
class Matcher:
    def __init__(self, alias_path=None, universe=None):
        d = json.load(open(alias_path or os.path.join(ROOT, "data", "us_alias.json"), encoding="utf-8"))["companies"]
        self.co = {}
        for c in d:
            if universe is not None and c["t"] not in universe:
                continue
            en = [x for x in [c["n"]] + c.get("en", []) if x]
            zh = c.get("zh", [])
            self.co[c["t"]] = {"t": c["t"], "n": c["n"], "zh": zh[0] if zh else c["n"], "amb": bool(c.get("amb")),
                               "en": [re.compile(r"(?<![A-Za-z0-9])" + re.escape(x) + r"(?![A-Za-z0-9])") for x in en],
                               "zhs": zh, "p": [re.compile(r"(?<![A-Za-z0-9])" + re.escape(x) + r"(?![A-Za-z0-9])") for x in c.get("p", [])]}

    def _tk(self, t, text):
        if re.search(rf"\({EXCH}[:\s]+{re.escape(t)}\)|USS:{re.escape(t)}:STOCK|\b{EXCH}:\s*{re.escape(t)}\b", text):
            return True
        return len(t) >= 3 and re.search(r"\$" + re.escape(t) + r"\b", text) is not None

    def count(self, c, text, title_ok=False):
        n = sum(len(p.findall(text)) for p in c["en"]) + sum(text.count(z) for z in c["zhs"])
        if n and c["amb"] and title_ok and re.search(r"\b(pie|juice|cider|orchard|harvest|recipe|tree|fruit|farm)\b", text, re.I):
            n = 0                                        # 標題有「Apple」但明顯在講水果、食譜
        elif n and c["amb"] and not CUE.search(text) and not title_ok:
            n = 0                                        # 容易混淆的名稱（Apple、Meta…）：標題直接寫了就算，內文要有股票類線索才算
        return n

    def match(self, title, text, syms=()):
        """回傳 (主要公司代號 list, 相關公司代號 list)。主要＝標題有名稱／代號、或內文反覆談到；相關＝內文只提到。"""
        main, rel, score = [], [], {}
        body = (title or "") + "\n" + (text or "")
        for t, c in self.co.items():
            nt, nb = self.count(c, title or "", True), self.count(c, text or "")
            prod_t = any(p.search(title or "") for p in c["p"])
            prod_b = any(p.search(text or "") for p in c["p"])
            tk_text = self._tk(t, body)                              # 文中明寫「(NASDAQ: XXX)」「$XXX」：代號本身就是明確指名
            tk = tk_text or t in syms                                # 鉅亨網的標籤只能當輔助（常常只是被提到）
            tot = nt + nb
            if nt or tk_text or (tk and tot >= 2) or prod_t:    # 鉅亨標籤要內文至少提到 2 次才算主要（否則只是被順便提到）
                main.append(t); score[t] = 10 * nt + tot + (5 if tk else 0)
            elif tot >= 3 or (tot >= 2 and self.count(c, (text or "")[:400]) >= 1):
                main.append(t); score[t] = tot
            elif tot >= 1 or prod_b or tk:
                rel.append(t); score[t] = tot
        main.sort(key=lambda x: -score[x])
        keep = main[:3]
        rel = [x for x in main[3:] + sorted(rel, key=lambda x: -score[x])][:8]
        return keep, rel


# ───────── 篩選、等級 ─────────
def skipped(it, src):
    for rx in src.get("skip_title", []):
        if re.search(rx, it["title"], re.I):
            return "評測/開箱/促銷"
    for frag in src.get("skip_url", []):
        if frag in it["link"]:
            return "非新聞頁面"
    return ""


def level_of(it, src):
    cap = src["caps"]
    n = len(it.get("text") or "")
    full_min = 250 if src.get("lang") == "zh" else 600
    if cap == "full" and n >= full_min:
        return "full"
    d = it.get("desc") or ""
    if cap in ("full", "summary") and len(d) >= 80:
        return "summary"
    return "title"


def canon(link):
    """12/11 使用者發現同一篇新聞被存了好幾份：MoneyDJ 連結後面的 utm_ 追蹤參數每次抓都不一樣，整條連結拿去算 id 就變成「新文章」。
    算 id 前先去掉 utm_*／fbclid／gclid 這類追蹤參數與 # 後面的部分（其他參數，例如文章編號 a=…，一律保留）。"""
    u = urllib.parse.urlsplit(link.strip())
    q = [kv for kv in urllib.parse.parse_qsl(u.query, keep_blank_values=True) if not re.match(r"(utm_|fbclid$|gclid$|mc_[a-z]+$)", kv[0], re.I)]
    return urllib.parse.urlunsplit((u.scheme, u.netloc, u.path, urllib.parse.urlencode(q), ""))


def make_id(link):
    return hashlib.md5(canon(link).encode()).hexdigest()[:12]


def dedupe_old(items):
    """舊資料自我修復：同一篇（連結去掉追蹤參數後相同，或同來源＋同標題＋同發布時間）只留一份，優先留有 AI 判讀理由的；順序不變。"""
    keep, byk, byt = [], {}, {}
    for d in items:
        k1 = make_id(d.get("link") or d.get("id") or "")
        k2 = (d.get("src"), d.get("title"), d.get("t"))
        i = byk.get(k1, byt.get(k2))
        if i is None:
            byk[k1] = byt[k2] = len(keep); keep.append(d); continue
        cur = keep[i]
        has = lambda x: any(j.get("why") for j in x.get("judge", []))
        if has(d) and not has(cur):
            keep[i] = d
    return keep


# ───────── AI 呼叫（沿用台股的金鑰輪替與型號挑選）─────────
class AI:
    def __init__(self):
        self.prov = []
        self.err = ""
        try:
            self.prov = N.providers()
        except Exception as e:
            self.err = str(e)[:100]
        self.calls = 0

    @property
    def ok(self):
        return bool(self.prov)

    def json(self, prompt):
        """回傳 list；全部失敗回傳 None（呼叫端降級，不編造）"""
        for cur in list(self.prov):
            name, url, key, model = cur
            for tryno in range(3):
                try:
                    self.calls += 1
                    return N.call(url, key, model, prompt)
                except N.Quota as e:
                    self.err = "額度用完"
                    if tryno == 0 and not getattr(e, "daily", False):
                        time.sleep(N.WAIT_429)
                        continue
                    break
                except N.Busy:
                    self.err = "忙碌"
                    time.sleep(10 * (tryno + 1))
                except N.Gone:
                    break
                except Exception as e:
                    self.err = str(e)[:80]
                    time.sleep(3)
        return None


TR_PROMPT = """你是財經新聞翻譯。把下列英文新聞的標題 t 與摘要 s 翻成繁體中文（台灣用語）。
規則：忠實翻譯，不得增加原文沒有的事實、數字、評論或判斷；公司與產品名稱保留英文原名並可加常見中文譯名；摘要譯文不超過 120 字；沒有摘要的 s 回空字串。
只輸出 JSON：{"r":[{"id":"原樣","t":"標題譯文","s":"摘要譯文或空字串"}]}。
"""


def translate(items, ai):
    todo = [x for x in items if x["lang"] == "en" and x["level"] in ("full", "summary")]
    n_ok = 0
    for i in range(0, len(todo), 12):
        b = todo[i:i + 12]
        body = TR_PROMPT + "".join(f"\n=== {x['id']}\n標題：{x['title']}\n摘要：{x['desc'][:500] if x['level'] == 'summary' else ''}\n" for x in b)
        res = ai.json(body) if ai.ok else None
        if not res:
            continue
        by = {r.get("id"): r for r in res if isinstance(r, dict)}
        for x in b:
            r = by.get(x["id"])
            if r and r.get("t"):
                x["title_zh"] = str(r["t"]).strip()[:200]
                if x["level"] == "summary" and r.get("s"):
                    x["sum_zh"] = str(r["s"]).strip()[:260]
                n_ok += 1
        time.sleep(N.GAP)
    return n_ok, len(todo)


# ───────── 事件去重 ─────────
STOP = set("a an the of to in on for and or as at by with from is are be its it new says say after over amid into up down vs".split())


def toks(t):
    return {w for w in re.findall(r"[a-z0-9$.%]+", t.lower()) if w not in STOP and len(w) > 1}


def sim(a, b):
    """同語言標題相似度：中文用 2-gram（同台股 same_event）、英文用單詞 Jaccard；兩篇數字（金額、百分比）重疊會加分"""
    if a["lang"] == "zh" and b["lang"] == "zh":
        return N.same_event(a["title"], b["title"])
    if a["lang"] != b["lang"]:
        return False
    A, B = toks(a["title"]), toks(b["title"])
    if not A or not B:
        return False
    j = len(A & B) / len(A | B)
    nums = {w for w in A & B if re.search(r"\d", w)}
    return j >= 0.55 or (j >= 0.35 and bool(nums))


def score(x):
    return LEVEL_PTS[x["level"]] + (10 - x["priority"]) + min(len(x.get("_text") or ""), 6000) / 1000


def merge(rep, other):
    rep.setdefault("also", []).append({"src": other["src"], "title": other["title"][:120], "link": other["link"], "level": other["level"], "role": other["role"]})
    for k in other.get("also", []):
        rep["also"].append(k)


def dedup(items, ai):
    items = sorted(items, key=lambda x: -score(x))
    kept, dropped = [], 0
    for x in items:                                              # 第 1 輪：同語言規則比對（分數高的先進來，當代表）
        host = next((k for k in kept if set(k["main"]) & set(x["main"]) and abs(k["t"] - x["t"]) <= 48 * 3600 and sim(k, x)), None)
        if host:
            merge(host, x); dropped += 1
        else:
            kept.append(x)
    ai_merged = 0
    if ai.ok:                                                    # 第 2 輪：同一檔、不同來源（含跨語言）的標題交給 AI 判斷是不是同一件事
        by = {}
        for x in kept:
            for t in x["main"][:1]:
                by.setdefault(t, []).append(x)
        for t, g in by.items():
            if len(g) < 2:
                continue
            g = g[:14]
            body = ('以下是同一檔股票（%s）在不同來源的新聞標題與摘要。請把「報導同一個具體事件」的歸成一組（同一件事的中英文報導算同一組；只是同一家公司的不同事件不能合併）。\n只輸出 JSON：{"r":[{"ids":["id1","id2"]}]}，只列有 2 篇以上的組。\n' % t) + \
                   "".join(f"\n=== {x['id']}（{x['src']}）\n{x['title']}\n{(x.get('desc') or '')[:200]}\n" for x in g)
            res = ai.json(body)
            time.sleep(N.GAP)
            for grp in res or []:
                ids = grp.get("ids") if isinstance(grp, dict) else None
                mem = [x for x in g if ids and x["id"] in ids and x in kept]
                if len(mem) >= 2:
                    mem.sort(key=lambda x: -score(x))
                    for o in mem[1:]:
                        merge(mem[0], o); kept.remove(o); ai_merged += 1
    return kept, dropped, ai_merged


# ───────── 判讀 ─────────
DIRBY = {}                                                          # 本輪各型號判出的上修／持平／下修篇數（只有數字，給設定頁日報）


def judge_items(items, ai, prov_fn=None):
    """只判讀「全文」的文章；資訊不足一律「未判讀」，不當作持平。回傳 (判了幾篇, 失敗原因)"""
    cand = [x for x in items if x["level"] == "full" and x["main"] and not x.get("market_wide")]
    if not cand or not ai.ok:
        return 0, ("AI 不可用：" + ai.err) if cand else ""
    N.PROMPT = us_prompt()
    done, why = 0, ""
    for i in range(0, len(cand), N.BATCH_N):
        b = cand[i:i + N.BATCH_N]
        batch = []
        for j, x in enumerate(b):
            names = "、".join(f"{t}（{(MATCH.co[t]['n'] if t in MATCH.co else t)}）" for t in x["main"] + x["rel"][:3])
            batch.append({"id": f"A{j + 1}", "src": x["src"], "title": f"{x['title']}\n可能涉及公司：{names}", "text": x["_text"], "_x": x})
        try:
            res, used = (prov_fn or N.judge)(batch, ai.prov)
        except Exception as e:
            why = str(e)[:80]
            break
        by = {r.get("id"): r for r in res if isinstance(r, dict)}
        DIRBY.setdefault(str(used), {"up": 0, "flat": 0, "down": 0})
        for a in batch:
            x, r = a["_x"], by.get(a["id"])
            ok_codes = set(x["main"])                              # 只收主要公司的判讀；順便提到的相關公司不判讀（避免「公告正文不足」這類雜訊）
            for s in (r or {}).get("stocks") or []:
                code = str(s.get("code", "")).upper().strip()
                if code in ok_codes and s.get("dir") in DIRS:
                    x.setdefault("judge", []).append({"code": code, "dir": s["dir"], "kind": s.get("kind", ""), "why": str(s.get("why", ""))[:40]})
                    DIRBY[str(used)][{"上修": "up", "持平": "flat", "下修": "down"}[s["dir"]]] += 1
            done += 1
        time.sleep(N.GAP)
    return done, why


def merge_daily(prev, day, run, keep=14):
    """設定頁「美股新聞判斷日報」用：把這一輪的數字累加進當天（只有數字，沒有任何標題或代號）。prev＝KV 上的 daily。"""
    daily = {k: v for k, v in (prev or {}).items() if k >= (datetime.strptime(day, "%Y-%m-%d") - timedelta(days=keep)).strftime("%Y-%m-%d")}
    d = daily.setdefault(day, {"runs": 0, "articles": 0, "withStock": 0, "up": 0, "flat": 0, "down": 0, "busy": 0, "quota": 0, "api": {}, "dirby": {}})
    d["runs"] += 1
    for k in ("articles", "withStock", "up", "flat", "down", "busy", "quota"):
        d[k] += int(run.get(k, 0))
    for m, v in (run.get("api") or {}).items():
        a = d["api"].setdefault(m, {"calls": 0, "ok": 0, "busy": 0, "quota": 0, "bad": 0, "gone": 0, "secs": 0.0})
        for k in a:
            a[k] += v.get(k, 0)
    for m, v in (run.get("dirby") or {}).items():
        a = d["dirby"].setdefault(m, {"up": 0, "flat": 0, "down": 0})
        for k in a:
            a[k] += v.get(k, 0)
    return daily


MATCH = None


# ───────── 主流程 ─────────
def collect(cfg, matcher, now, only=None, known=()):
    items, stats, this_run = [], {}, set()
    max_age = cfg.get("default_age_hours", 48) * 3600
    for src in cfg["sources"]:
        if not src.get("enabled") or (only and src["id"] not in only):
            continue
        st = {"name": src["name"], "role": src["role"], "caps": src["caps"], "raw": 0, "kept": 0, "skipped": 0, "stale": 0, "nomatch": 0,
              "levels": {"full": 0, "summary": 0, "title": 0}, "body": {}, "error": ""}
        stats[src["id"]] = st
        try:
            raw = FETCHERS[src["method"]](src)
        except Exception as e:                                           # 單一來源失敗：記錄、降級，不影響其他來源
            st["error"] = f"{type(e).__name__}: {str(e)[:100]}"
            continue
        st["raw"] = len(raw)
        for it in raw[:src.get("max_items", 20)]:
            it["title"] = (it["title"] or "").strip()
            if not it["title"] or not it["link"]:
                continue
            if it["t"] and now - it["t"] > max_age:
                st["stale"] += 1; continue
            if make_id(it["link"]) in known or make_id(it["link"]) in this_run:                                 # 正式版：上一輪已處理過的文章不重抓內文、不重判
                st["known"] = st.get("known", 0) + 1; continue
            why = skipped(it, src)
            if why:
                st["skipped"] += 1; continue
            if src["role"] in ("industry", "official") and not src.get("market_wide") and not src.get("default_tickers"):
                pre_main, pre_rel = matcher.match(it["title"], it.get("desc", ""), it.get("syms", []))
                if not pre_main and not pre_rel:                         # 先用標題＋摘要濾掉和任何公司無關的，省得白抓文章頁
                    st["nomatch"] += 1; continue
            if src["fetch_body"] and not it.get("text"):
                txt, bst = body_text(it, src)
                st["body"][bst] = st["body"].get(bst, 0) + 1
                it["text"] = txt
            if src.get("summary_max_chars") and it.get("desc"):
                it["desc"] = it["desc"][:src["summary_max_chars"]]       # 只取開頭當摘要，不存全文
            lv = level_of(it, src)
            text = it.get("text") or ""
            if src.get("market_wide"):
                main, rel = [], []
            else:
                main, rel = matcher.match(it["title"], text or it.get("desc", ""), it.get("syms", []))
                if src.get("default_tickers") and not main:
                    main = list(src["default_tickers"])
            if not main and not rel and not src.get("market_wide"):
                st["nomatch"] += 1; continue
            x = {"id": make_id(it["link"]), "src": src["name"], "sid": src["id"], "role": src["role"], "priority": src["priority"], "lang": src.get("lang", "en"),
                 "title": it["title"], "link": it["link"], "t": it["t"] or now, "level": lv, "main": main, "rel": rel, "desc": (it.get("desc") or "")[:600],
                 "official": src["role"] == "official", "market_wide": bool(src.get("market_wide")), "_text": text}
            items.append(x); this_run.add(x["id"])
            st["kept"] += 1; st["levels"][lv] += 1
    return items, stats


def save(out, items, stats, extra):
    os.makedirs(out, exist_ok=True)
    pub = [pub_of(x) for x in sorted(items, key=lambda y: -y["t"])]
    return write_out(out, pub, stats, extra)


def pub_of(x):
    d = {k: v for k, v in x.items() if not k.startswith("_") and k != "desc"}
    if x["level"] == "summary":
        d["sum_zh"] = x.get("sum_zh", "")
        if not x.get("sum_zh"):
            d["sum_en"] = x["desc"][:300]                           # 翻譯失敗：只放原文開頭當摘要
    d["dirs"] = {t: next((j["dir"] for j in x.get("judge", []) if j["code"] == t), "未判讀") for t in x["main"]}
    return d


DIRN = {"上修": 1, "持平": 0, "下修": -1}


def mark_us(pub):
    """12/3 使用者：美股消息介面要和台股一模一樣。同一檔、72 小時內相似新聞，第一次報導算上修，之後的上修改持平並標 NG（同台股 news.mark_dup）。
    每次整批重算（不存舊標記），結果放 d['mk'][代號]＝{d,dup,g,dr}；d＝1 上修／0 持平／-1 下修／None 未判讀。"""
    for d in pub:
        d["mk"] = {}
    by = {}
    for d in pub:
        for t in d["main"]:
            r = {"t": d["t"], "src": d["src"], "title": d.get("title_zh") or d["title"], "d": DIRN.get(d["dirs"].get(t)), "_it": d, "_tk": t}
            by.setdefault(t, []).append(r)
    for t, rows in by.items():
        N.mark_dup(rows)
        for r in rows:
            m = {"d": r["d"]}
            for k in ("dup", "g", "dr"):
                if k in r:
                    m[k] = r[k]
            r["_it"]["mk"][t] = m
    return pub


def write_out(out, pub, stats, extra):
    os.makedirs(out, exist_ok=True)
    by = {}
    for d in pub:
        for t in d["main"]:
            by.setdefault(t, []).append(d["id"])
    data = {"generated": datetime.now(TW).strftime("%Y-%m-%d %H:%M"), "items": pub, "by_ticker": by, "stats": stats, **extra}
    json.dump(data, open(os.path.join(out, "us_news.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return data


def main(out, only=None):
    global MATCH
    cfg = load_cfg()
    uni = None
    if os.environ.get("US_NEWS_UNIVERSE") and os.path.exists(os.environ["US_NEWS_UNIVERSE"]):
        uni = {l.strip().upper() for l in open(os.environ["US_NEWS_UNIVERSE"]) if l.strip()}
    MATCH = Matcher(universe=uni)
    now = int(time.time())
    items, stats = collect(cfg, MATCH, now, only)
    print(f"抓到並配對 {len(items)} 篇（{sum(1 for s in stats.values() if s['error'])} 個來源失敗）")
    ai = AI()
    n_tr, n_tr_all = translate(items, ai)
    items, d1, d2 = dedup(items, ai)
    judged, jwhy = judge_items(items, ai)
    extra = {"ai": {"ok": ai.ok, "calls": ai.calls, "err": ai.err}, "translate": [n_tr, n_tr_all], "dedup": {"rule": d1, "ai": d2}, "judged": judged, "judge_err": jwhy}
    data = save(out, items, stats, extra)
    print(json.dumps({k: data[k] for k in ("ai", "translate", "dedup", "judged", "judge_err")}, ensure_ascii=False))
    for sid, s in stats.items():
        print(f"  {sid:14s} 原 {s['raw']:3d} 留 {s['kept']:3d} {s['levels']} 無關 {s['nomatch']} 排除 {s['skipped']} 過舊 {s['stale']} 內文 {s['body']} {('失敗：' + s['error']) if s['error'] else ''}")


# ───────── 正式版：只處理新文章，結果單檔存 Cloudflare KV（美股一切不可印進公開紀錄，這裡完全不印內容）─────────
KV_KEY = "state/us_news.json"
KEEP_HOURS = 72


def kv_headers():
    h = {"User-Agent": "Mozilla/5.0"}
    if os.environ.get("INGEST_KEY"):
        h["X-Ingest-Key"] = os.environ["INGEST_KEY"]
    else:
        r = urllib.request.Request(os.environ["ACTIONS_ID_TOKEN_REQUEST_URL"] + "&audience=tw-stock-us",
                                  headers={"Authorization": "Bearer " + os.environ["ACTIONS_ID_TOKEN_REQUEST_TOKEN"]})
        h["Authorization"] = "Bearer " + json.loads(urllib.request.urlopen(r, timeout=30).read())["value"]
    return h


def kv_url():
    return os.environ.get("SITE_URL", "https://news-findstockpattern-swing-breakout.news-stockpatten.workers.dev").rstrip("/") + "/api/us-ingest?key=" + KV_KEY


TRANSIENT = (429, 500, 502, 503, 504, 520, 522, 524)


def kv_retry(fn, tries=3, wait=5):
    """KV 讀寫遇到暫時性錯誤（逾時、連線中斷、Worker／Cloudflare 5xx、429）就重試；其他錯誤（401、404 等）直接丟出。12/12 單次失敗後加。"""
    for i in range(tries):
        try:
            return fn()
        except urllib.error.HTTPError as e:
            if e.code not in TRANSIENT or i == tries - 1:
                raise
        except (urllib.error.URLError, TimeoutError, ConnectionError, OSError):
            if i == tries - 1:
                raise
        time.sleep(wait * (i + 1))


def kv_get():
    def go():
        return json.loads(urllib.request.urlopen(urllib.request.Request(kv_url(), headers=kv_headers()), timeout=60).read())
    try:
        return kv_retry(go)
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise


def kv_put(data):
    b = json.dumps(data, ensure_ascii=False).encode()
    kv_retry(lambda: urllib.request.urlopen(urllib.request.Request(kv_url(), data=b, method="PUT", headers={**kv_headers(), "Content-Type": "application/octet-stream"}), timeout=120).read())


def run_prod(prev, now=None, cfg=None, redo=False):
    """prev＝KV 上一輪的資料（或 None）。回傳新資料（尚未寫入）。上一輪處理過的文章原樣保留，只抓／翻譯／判讀新文章。"""
    global MATCH
    now = now or int(time.time())
    cfg = cfg or load_cfg()
    MATCH = Matcher()
    old = [d for d in ((prev or {}).get("items") or []) if now - d.get("t", 0) <= KEEP_HOURS * 3600]
    old = dedupe_old(old)                                               # 12/11 舊資料裡已存在的重複先清掉
    known = {d["id"] for d in old} | {a for d in old for a in d.get("seen", [])} | {make_id(d["link"]) for d in old if d.get("link")}
    if redo:                                                           # 補抓模式（比對表新增公司後用）：舊文章全部重新比對，只有「多對到公司」的才換掉舊的並重判，其餘原樣保留
        known = set()
    items, stats = collect(cfg, MATCH, now, None, known)
    if redo:
        before = {d["id"]: set(d.get("main", [])) | set(d.get("rel", [])) for d in old}
        items = [x for x in items if x["id"] in before and (set(x["main"]) | set(x["rel"])) - before[x["id"]]]
        gone = {x["id"] for x in items}
        old = [d for d in old if d["id"] not in gone]
    ai = AI()
    n_tr, n_tr_all = translate(items, ai)
    d1 = d2 = 0                                                        # 使用者 12/3：不合併，每個來源各留一則，用台股的「首／NG」標記重複
    judged, jwhy = judge_items(items, ai)
    pub = mark_us(sorted(old + [pub_of(x) for x in items], key=lambda d: -d["t"]))
    extra = {"ai": {"ok": ai.ok, "calls": ai.calls, "err": ai.err}, "translate": [n_tr, n_tr_all], "dedup": {"rule": d1, "ai": d2}, "judged": judged, "judge_err": jwhy, "new": len(items)}
    dirs = [j["dir"] for x in items for j in x.get("judge", [])]
    run = {"articles": judged, "withStock": sum(1 for x in items if x.get("judge")), "up": dirs.count("上修"), "flat": dirs.count("持平"), "down": dirs.count("下修"),
           "busy": N.EV.get("busy", 0), "quota": N.EV.get("quota", 0), "api": N.API, "dirby": DIRBY}
    extra["daily"] = merge_daily((prev or {}).get("daily"), datetime.now(TW).strftime("%Y-%m-%d"), run)
    by = {}
    for d in pub:
        for t in d["main"]:
            by.setdefault(t, []).append(d["id"])
    return {"generated": datetime.now(TW).strftime("%Y-%m-%d %H:%M"), "items": pub, "by_ticker": by, "stats": stats, **extra}


def main_prod():
    stage = "kv_get"
    try:
        prev = kv_get()
        stage = "run"
        data = run_prod(prev, redo=os.environ.get("US_NEWS_REDO") == "1")
        stage = "kv_put"
        kv_put(data)
        print("OK")                                                    # 只印成功或失敗，不印任何美股內容
    except Exception as e:
        # 只印「哪一步、錯誤類型、HTTP 代碼」，絕不印例外訊息（可能含來源網址或標題）
        print("FAIL stage=%s type=%s http=%s" % (stage, type(e).__name__, getattr(e, "code", "-")))
        sys.exit(1)


if __name__ == "__main__" and sys.argv[1:] == ["prod"]:
    main_prod()
elif __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "us-news-out"), set(sys.argv[2].split(",")) if len(sys.argv) > 2 else None)
