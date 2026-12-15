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


def build(now, fetch=None):
    """回傳要上傳的 rows。fetch(mt, cid)->(sid, cdate, ticks)，測試時可替換。"""
    rows = {}
    for mt in (0, 1):
        for cid, fld in (("TXF", None), ("EXF", "e"), ("FXF", "f")):
            sid, cd, tk = fetch(mt, cid) if fetch else (lambda s: (s[0], s[1], ticks(mt, s[0]) if s[0] else []))(near_month(mt, cid))
            bars = assign_dates(tk, now)
            if not bars:
                continue
            # 新鮮度檢查（Opus 審查必改）：最後一根距離現在超過 60 分鐘＝這個時段不在交易（休市、假日、盤前還留著舊資料），一律不收；
            # 舊資料至少隔 3 小時 45 分，所以不會誤收；收盤後 13:50／13:55／05:00／05:10 幾輪仍在 60 分鐘內，不會漏收尾。
            last_end = bars[-1][0] + timedelta(seconds=60)
            if not (timedelta(minutes=-5) <= now - last_end <= timedelta(minutes=60)):
                continue
            if cd and re.match(r"^\d{8}$", cd):                           # 日期交叉檢查（第二道關）：第一根與報價日期差超過 1 天就略過
                d0 = datetime.strptime(cd, "%Y%m%d").date()
                if abs((bars[0][0].date() - d0).days) > 1:
                    continue
            for k, b in hourly(bars).items():
                r = rows.setdefault(k, {"k": k})
                if fld is None:
                    r.update(o=b[0], h=b[1], l=b[2], c=b[3])
                else:
                    r[fld] = b[3]
    return sorted(rows.values(), key=lambda r: r["k"])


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
    r = post(site + "/api/txh-ingest", {"rows": rows}, headers={"content-type": "application/json", "user-agent": "Mozilla/5.0", **ah})
    print("上傳 %d 根：%s" % (len(rows), "成功" if r and r.get("ok") else "失敗"))


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print("失敗：", type(e).__name__)
