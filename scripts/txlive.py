"""電金強弱小時線「即時補棒」：抓期交所一分鐘走勢，合成整點 K 棒，傳給網站（Durable Object）。
只有台指期／電子期／金融期（公開資料，與美股無關）。txlive.yml 由 Worker 排程每 10 分鐘叫一次。
一分鐘走勢一次給整個時段，所以晚跑或漏跑都不會掉資料。電子期、金融期口徑與正式檔一致：該小時最後成交價，沒成交就不寫（前端沿用上一筆）。
輸出只印筆數與成敗；任何失敗都 exit 0（不要每 10 分鐘寄失敗信），網站的 /api/txh-live 有 at＝最後一次成功時間可查。"""
import json, os, re, sys, time, urllib.request
from datetime import datetime, timedelta, timezone

MIS = "https://mis.taifex.com.tw/futures/api/"
HDR = {"content-type": "application/json;charset=UTF-8", "origin": "https://mis.taifex.com.tw",
       "referer": "https://mis.taifex.com.tw/futures/", "user-agent": "Mozilla/5.0"}
TW = timezone(timedelta(hours=8))


FAILS = 0          # 抓期交所失敗的次數（有失敗就不送心跳，網站會在 30 分鐘後提醒）


def post(url, body, headers=None, tries=3):
    global FAILS
    for k in range(tries):
        try:
            rq = urllib.request.Request(url, data=json.dumps(body).encode(), headers=headers or HDR)
            return json.loads(urllib.request.urlopen(rq, timeout=25).read().decode())
        except Exception:
            time.sleep(2 * (k + 1))
    FAILS += 1
    return None


def near_month(mt, cid):
    j = post(MIS + "getQuoteList", {"MarketType": str(mt), "SymbolType": "F", "KindID": "1", "CID": cid, "ExpireMonth": "",
                                    "RowSize": "全部", "PageNo": "", "SortColumn": "", "AscDesc": "A"})
    try:
        for q in j["RtData"]["QuoteList"]:
            if re.match(r"^%s[A-L]\d-[FM]$" % cid, q["SymbolID"]):
                return q["SymbolID"], str(q.get("CDate") or "")        # 清單依到期月排序，第一個就是近月
    except Exception:
        pass
    return None, ""


def ticks(mt, sid):
    j = post(MIS + "getChartData1M", {"SymbolID": sid, "MarketType": str(mt)})
    try:
        return j["RtData"]["Ticks"] or []
    except Exception:
        return []


def assign_dates(tk, now):
    """一分鐘 K 的時間只有 HHMMSS（標籤是該分鐘「結束」）。從最後一根往前推日期：時間比現在晚＝昨天，遇到時間倒退（跨午夜）再退一天。
    回傳 [(datetime 台灣時間, [o,h,l,c])]，時間已減 1 分鐘（變成該分鐘開始，整點歸屬才對：16:00:00 這根屬於 15 點）。"""
    out, d = [], now.date()
    secs = lambda t: int(t[:2]) * 3600 + int(t[2:4]) * 60 + int(t[4:6])
    if not tk:
        return out
    if secs(tk[-1][0]) > now.hour * 3600 + now.minute * 60 + now.second + 300:
        d -= timedelta(days=1)
    nxt = None
    for r in reversed(tk):
        s = secs(r[0])
        if nxt is not None and s > nxt:
            d -= timedelta(days=1)
        nxt = s
        dt = datetime(d.year, d.month, d.day, tzinfo=TW) + timedelta(seconds=s - 60)
        out.append((dt, [float(r[1]), float(r[2]), float(r[3]), float(r[4])]))
    out.reverse()
    return out


def hourly(bars):
    """分鐘棒 → 整點棒 {key: [o,h,l,c]}，key＝"YYYYMMDD HH"（台灣日曆日與小時）。"""
    h = {}
    for dt, (o, hi, lo, c) in bars:
        k = dt.strftime("%Y%m%d %H")
        if k not in h:
            h[k] = [o, hi, lo, c]
        else:
            b = h[k]; b[1] = max(b[1], hi); b[2] = min(b[2], lo); b[3] = c
    return h


def place(label, d0, night):
    """把稀疏商品（電子期、金融期）的一分鐘標籤放到正確的日曆日：日期以大台該時段第一根的日期 d0 為準（夜盤 15:00 起算 d0，跨過午夜算 d0+1）。"""
    s = int(label[:2]) * 3600 + int(label[2:4]) * 60 + int(label[4:6]) - 60          # 標籤是分鐘「結束」，減 60 秒＝分鐘開始
    off = 0
    if night:
        if s < 0:
            s += 86400                                                         # 00:00:00 的標籤＝d0 的 23:59
        elif s < 15 * 3600:
            off = 1
    return datetime(d0.year, d0.month, d0.day, tzinfo=TW) + timedelta(days=off, seconds=s)


def build(now, fetch=None):
    """回傳要上傳的 rows。fetch(mt, cid)->(sid, cdate, ticks)，測試時可替換。
    時段是否在交易只看大台：大台最後一根距現在超過 60 分鐘＝休市、假日、盤前還留著舊資料，整個時段不收（Opus 審查必改）。
    電子期、金融期成交稀少（夜盤常常幾小時才一筆），不能用同一個新鮮度規則，改沿用大台的日期。"""
    rows = {}
    get = fetch if fetch else (lambda mt, cid: (lambda s: (s[0], s[1], ticks(mt, s[0]) if s[0] else []))(near_month(mt, cid)))
    for mt in (0, 1):
        sid, cd, tk = get(mt, "TXF")
        bars = assign_dates(tk, now)
        if not bars:
            continue
        last_end = bars[-1][0] + timedelta(seconds=60)
        if not (timedelta(minutes=-5) <= now - last_end <= timedelta(minutes=60)):
            continue
        if cd and re.match(r"^\d{8}$", cd):                                    # 日期交叉檢查（第二道關）：第一根與報價日期差超過 1 天就略過
            if abs((bars[0][0].date() - datetime.strptime(cd, "%Y%m%d").date()).days) > 1:
                continue
        for k, b in hourly(bars).items():
            rows.setdefault(k, {"k": k}).update(o=b[0], h=b[1], l=b[2], c=b[3])
        d0, night = bars[0][0].date(), mt == 1
        for cid, fld in (("EXF", "e"), ("FXF", "f")):
            _, _, tk2 = get(mt, cid)
            mins = [(place(r[0], d0, night), [float(r[1]), float(r[2]), float(r[3]), float(r[4])]) for r in tk2]
            for k, b in hourly(mins).items():
                if k in rows:                                                  # 只補有大台棒的小時
                    rows[k][fld] = b[3]
    return sorted(rows.values(), key=lambda r: r["k"])


EMO = {"綠": "🟢", "紅": "🔴"}
LAB = {"weak": lambda t: f"即將翻{t}", "flip": lambda t: f"已翻{t}", "hold": lambda t: f"翻{t}持續（2 小時確認）",
       "high": lambda t: "紅柱高位持續（電子偏強）" if t == "紅" else "綠柱低位持續（金融偏強）",
       "extreme": lambda t: "極端值（電子很強）" if t == "紅" else "極端值（金融很強）", "flat": lambda t: f"{t}柱走平盤整", "diverge": lambda t: "背離（觀察）"}
ALSO = {"weak": "即將翻色", "flip": "已翻色", "hold": "翻色持續", "high": "高位持續", "extreme": "極端值", "flat": "走平盤整", "diverge": "背離"}


def bar_end(k):
    """小時棒收滿時間：一般是開始＋1 小時；日盤最後一根（13 點）13:45 收；日盤第一根（08 點）09:00 收。"""
    t = datetime(int(k[:4]), int(k[4:6]), int(k[6:8]), int(k[9:]), tzinfo=TW)
    return t.replace(minute=45) if int(k[9:]) == 13 else t + timedelta(hours=1)


def text_of(e):
    et = bar_end(e["bar"]).strftime("%H:%M")
    if e["type"] in ("weak", "flip"):
        mark = EMO["紅" if e["to"] == "綠" else "綠"] + "→" + EMO[e["to"]]
    else:
        mark = EMO[e["to"]]
    also = "、".join(ALSO[a] for a in e.get("also", []))
    lab = LAB[e["type"]](e["to"])
    st = ""
    if e["type"] == "weak" and e.get("ratio") is not None:                       # 12/16 使用者：即將翻色附上強度（目前／該段最高點），再轉弱時附上次數值
        sign = "紅" if e["to"] == "綠" else "綠"
        if (e.get("n") or 1) > 1:
            lab += "（再轉弱）"
        st = f"｜{sign}柱離最高點 −{100 - e['ratio'] * 100:.0f}%（最高 {(e['peak'] if e['v'] >= 0 else -e['peak']):+.2f}）" + (f"，上次 −{100 - e['prev'] * 100:.0f}%" if e.get("prev") is not None else "")
    if e["type"] == "flat" and e.get("ratio") is not None:                        # 12/17 走平盤整：回落幅度＋橫盤小時數
        st = f"｜{e['to']}柱離最高點 −{100 - e['ratio'] * 100:.0f}%（最高 {(e['peak'] if e['v'] >= 0 else -e['peak']):+.2f}），已橫盤 {e['n']} 小時"
    return (f"{mark} 電金 {et} {lab}{st}｜強弱 {e['v']:+.2f}（S {e['S']:.2f}）台指 {e['px']:,.0f}"
            + (f"｜同時：{also}" if also else "") + "｜⚠️準確度未驗證")


def live_events(rows, old_rows, now):
    """用「正式檔＋之前傳過的即時棒＋這一輪的即時棒」算七種訊號，只回傳「剛收滿、還新鮮」的要推播事件。
    規則全在 txh_signal.detect()（只寫一份）；只用已收滿的柱子；舊事件（柱子收滿超過 40 分鐘）不補發；晚間 00:00–08:44 的事件併成 08:45 的夜盤摘要。"""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import txh_signal as T
    p = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "txh_raw.json")
    raw = json.load(open(p))
    TX, TE, TF = raw["TX"], raw.setdefault("TE", {}), raw.setdefault("TF", {})
    live = {}
    for r in list(old_rows) + list(rows):
        live[r["k"]] = r
    for k, r in live.items():
        if k in raw["TX"]:
            continue
        if now < bar_end(k) + timedelta(minutes=3):
            continue                                                           # 還沒收滿：不判斷
        if r.get("c"):
            TX[k] = [r["o"], r["h"], r["l"], r["c"], 0, ""]
            if r.get("e"): TE[k] = [0, 0, 0, r["e"], 0, ""]
            if r.get("f"): TF[k] = [0, 0, 0, r["f"], 0, ""]
    ks, v, traded, px = T.series(raw)
    ev = T.detect(ks, v, traded, px)
    out = []
    for e in ev:
        if not e["would_send"]:
            continue
        end = bar_end(e["bar"])
        if e["push"] == "now" and timedelta(minutes=3) <= now - end <= timedelta(minutes=40):
            out.append({"key": f"{e['type']}|{e['to']}|{e['seg']}" + (f"|{e['bar']}" if e["type"] == "weak" else ""), "text": text_of(e), "day": e["day"]})
    hm = now.hour * 60 + now.minute
    if 8 * 60 + 45 <= hm <= 10 * 60:                                           # 08:45 後補發昨夜（00:00–08:44）的事件摘要
        today = now.strftime("%Y%m%d")
        q = [e for e in ev if e["would_send"] and e["push"] == "quiet" and e["bar"].startswith(today)]
        if q:
            out.append({"key": "night|" + today, "text": "🌙 電金夜盤摘要（凌晨期間的訊號）\n" + "\n".join(text_of(e) for e in q), "day": q[0]["day"]})
    LAST["blk"] = {}
    for e in ev:
        if not e["would_send"] and ("上限" in e["note"] or "不重發" in e["note"]):
            LAST["blk"][e["day"]] = LAST["blk"].get(e["day"], 0) + 1          # 被每日上限或冷卻擋下的則數（日報用）
    return out[:6]


LAST = {"blk": {}}


def pull_live(site, ah):
    try:
        j = json.loads(urllib.request.urlopen(urllib.request.Request(site + "/api/txh-live", headers={"user-agent": "Mozilla/5.0", **ah}), timeout=25).read().decode())
        return None if j.get("pub") else j.get("rows") or []            # pub＝沒認出身分，給的是空的：當作讀不到，不可拿來判斷訊號
    except Exception:
        return None


def main():
    now = datetime.now(TW)
    rows = build(now)
    if FAILS and not rows:
        print("抓期交所有 %d 次失敗且沒有資料，不送心跳" % FAILS); return
    if not rows:
        print("沒有資料（休市或尚未開盤）；仍送心跳")
    if not os.environ.get("ACTIONS_ID_TOKEN_REQUEST_URL"):
        print("本機試跑：%d 根小時棒（不上傳）" % len(rows)); return
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from oidc import auth_headers
    site = os.environ.get("SITE_URL", "https://news-findstockpattern-swing-breakout.news-stockpatten.workers.dev")
    ah = auth_headers("tw-stock-txh")
    if not ah:
        print("取不到身分憑證，略過"); return
    events = []
    try:
        old = pull_live(site, ah)
        if old is not None:                                                    # 讀不到之前的即時棒就不判斷（避免資料接錯位置）
            events = live_events(rows, old, now)
    except Exception as e:
        print("訊號計算失敗：", type(e).__name__)
    r = post(site + "/api/txh-ingest", {"rows": rows, "events": events, "blocked": LAST["blk"]}, headers={"content-type": "application/json", "user-agent": "Mozilla/5.0", **ah})
    print("上傳 %d 根、訊號 %d 則：%s" % (len(rows), len(events), "成功" if r and r.get("ok") else "失敗"))


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print("失敗：", type(e).__name__)
