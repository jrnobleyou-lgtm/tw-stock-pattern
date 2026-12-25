"""除權息當天的參考價係數 k（＝參考價÷前一日收盤，和 data/adjust.csv 同一個定義），給盤中暫時日 K 與 ETF 盤中漲跌用。
上市：官方開放資料「除權除息預告表」，參考價＝（前收－現金股利＋認購率×認購價）÷（1＋配股率＋認購率）。
上櫃：每日更新已把官方「次日參考價」換成 k 存在 data/pending_ex.csv，直接用。
停牌好幾天後恢復交易、開盤跳空超過 10.5%（一般股票一天最多 10%，多半是減資或分割）：用開盤價當參考。"""
import csv, json, os, tempfile, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = "https://openapi.twse.com.tw/v1/exchangeReport/TWT48U_ALL"
CACHE = os.path.join(tempfile.gettempdir(), "exref_twse.json")
EPS = 4e-4                                         # 小於 0.04% 當作沒有除權息


def _f(x):
    """空白＝0；「尚未公告」之類的文字＝None（算不出來）"""
    s = str(x or "").replace(",", "").strip()
    if not s:
        return 0.0
    try:
        return float(s)
    except ValueError:
        return None


def roc(s):                                        # 1151223 → 2026-12-23
    s = str(s).strip()
    return f"{int(s[:-4]) + 1911}-{s[-4:-2]}-{s[-2:]}" if s.isdigit() and len(s) >= 6 else ""


def ref_price(prev, rows):
    """前一日收盤＋這檔當天的預告列 → 參考價；缺關鍵數字（尚未公告）回 None"""
    cash = stock = sub = subv = 0.0
    for r in rows:
        c, s, q, p = (_f(r.get(k)) for k in ("CashDividend", "StockDividendRatio", "SubscriptionRatio", "SubscriptionPricePerShare"))
        if None in (c, s, q) or (q and p is None):
            return None
        cash += c; stock += s
        if q and 0 < p < prev:                     # 認購價不低於市價：沒有價值，不影響參考價
            sub += q; subv += q * p
    if not (cash or stock or sub):
        return None
    ref = (prev - cash + subv) / (1 + stock + sub)
    return ref if ref > 0 else None


def twse_table(get=None, path=CACHE):
    """預告表 {(代號, 日期): [列, ...]}；抓不到就用今天稍早抓過的"""
    try:
        rows = get() if get else json.loads(urllib.request.urlopen(urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0"}), timeout=30).read().decode("utf-8"))
        if not isinstance(rows, list) or not rows:
            raise ValueError("空的")
        json.dump(rows, open(path, "w", encoding="utf-8"), ensure_ascii=False)
    except Exception as e:
        print("除權息預告表這次沒抓到", repr(e)[:60])
        try:
            rows = json.load(open(path, encoding="utf-8"))
        except Exception:
            rows = []
    out = {}
    for r in rows:
        out.setdefault((str(r.get("Code", "")).strip(), roc(r.get("Date", ""))), []).append(r)
    return out


def tpex_pending(path=None):
    """{代號: (登記日, k)}：登記日的下一個交易日就是除權息日"""
    try:
        return {r["code"]: (r["after_date"], float(r["k"])) for r in csv.DictReader(open(path or os.path.join(ROOT, "data", "pending_ex.csv"), encoding="utf-8"))}
    except Exception:
        return {}


class Ref:
    def __init__(self, table, pending, mkt_last):
        self.table, self.pending, self.mkt_last = table, pending, mkt_last      # mkt_last＝{市場: 歷史資料最後一天}

    def k(self, code, market, date, last_date, prev, open_=None):
        """這檔在 date 這天的 k；沒有除權息回 1.0"""
        k = 1.0
        if market == "TWSE":
            rows = self.table.get((code, date))
            ref = ref_price(prev, rows) if rows else None
            if rows and ref is None:
                print("  除權息資料不完整，當作沒有：", code)
            k = ref / prev if ref else 1.0
        else:
            after, pk = self.pending.get(code, ("", 1.0))
            if after and after >= last_date and after < date:
                k = pk
        if abs(k - 1) <= EPS and open_ and last_date < self.mkt_last.get(market, "") and abs(open_ / prev - 1) > 0.105:
            k = open_ / prev
        return 1.0 if abs(k - 1) <= EPS else round(k, 6)


def load(mkt_last):
    return Ref(twse_table(), tpex_pending(), mkt_last)
