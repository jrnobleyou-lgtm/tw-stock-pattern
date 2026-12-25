"""盤中資料沿用（12/17）：報價偶爾整批抓不到，沒抓到的股票以前會被當成「停牌」。
現在每輪把抓到的存起來，下一輪沒抓到的就沿用上一輪的價；而且上一輪沒抓到的排在最前面先抓。"""
import json, os, tempfile, datetime as dt

PREV = os.path.join(tempfile.gettempdir(), "intraday_prev.json")

def tw_today():
    return (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=8)).date().isoformat()

def load_prev(today, path=PREV):
    """讀上一輪存的（只收今天的）；回傳 ({代號: 列}, 那一輪的資料時間)"""
    try:
        j = json.load(open(path, encoding="utf-8"))
        if j.get("date") == today:
            return {r[1]: r for r in j.get("rows", []) if r[0] == today}, j.get("hms") or ""
    except Exception:
        pass
    return {}, ""

def save_prev(rows, today, hms="", path=PREV):
    try:
        json.dump({"date": today, "hms": hms, "rows": [r for r in rows if r[0] == today]}, open(path, "w", encoding="utf-8"))
    except Exception:
        pass

def order_codes(chs, prev):
    """上一輪沒抓到的排前面（chs 元素像 tse_2330.tw）"""
    return sorted(chs, key=lambda x: x.split("_")[1].split(".")[0] in prev)          # False（沒抓到）在前，穩定排序

def merge_carry(rows, prev):
    """這輪沒抓到、上一輪有的，沿用上一輪的列。回傳 (合併後列, 沿用檔數)"""
    have = {r[1] for r in rows}
    add = [r for c, r in prev.items() if c not in have]
    return rows + add, len(add)
