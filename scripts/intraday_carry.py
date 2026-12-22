"""盤中資料沿用（12/17）：報價來源偶爾整批抓不到（12/16、12/17 各發生過，約 1100 檔），
沒抓到的股票以前會被當成「停牌」。現在每輪把抓到的存起來，下一輪沒抓到的就沿用上一輪的價；
而且上一輪沒抓到的股票，下一輪排在最前面先抓，覆蓋才會越來越完整。"""
import json, os, tempfile, datetime as dt

PREV = os.path.join(tempfile.gettempdir(), "intraday_prev.json")

def tw_today():
    return (dt.datetime.utcnow() + dt.timedelta(hours=8)).date().isoformat()

def load_prev(today, path=PREV):
    """讀上一輪存的列（只收今天的）；回傳 {代號: 列}"""
    try:
        j = json.load(open(path, encoding="utf-8"))
        return {r[1]: r for r in j.get("rows", []) if r[0] == today} if j.get("date") == today else {}
    except Exception:
        return {}

def save_prev(rows, today, path=PREV, ts=None):
    """ts＝{代號: 這筆價是什麼時候抓到的（epoch 秒）}，12/21 備援補價用來比新舊"""
    try:
        json.dump({"date": today, "rows": [r for r in rows if r[0] == today], "ts": ts or {}}, open(path, "w", encoding="utf-8"))
    except Exception:
        pass

def load_prev_ts(today, path=PREV):
    try:
        j = json.load(open(path, encoding="utf-8"))
        return {k: float(v) for k, v in (j.get("ts") or {}).items()} if j.get("date") == today else {}
    except Exception:
        return {}

def use_backup(code, bt, prev, prev_ts):
    """主來源這輪沒抓到的股票，要不要改用備援價：上一輪沒有這檔，或上一輪那筆比備援資料舊才用（備援約延遲 20 分，不能蓋掉更新的價）"""
    return code not in prev or prev_ts.get(code, 0) < bt

DOWN = os.path.join(tempfile.gettempdir(), "intraday_down.json")

def load_down(today, path=DOWN):
    """12/22：上一輪主來源是不是連續失敗被放棄（只認今天的紀錄）"""
    try:
        j = json.load(open(path, encoding="utf-8"))
        return j.get("date") == today and bool(j.get("down"))
    except Exception:
        return False

def save_down(down, today, path=DOWN):
    try:
        json.dump({"date": today, "down": bool(down)}, open(path, "w", encoding="utf-8"))
    except Exception:
        pass

def stale_first(chs, prev_ts):
    """12/22：備援先補最舊的（從沒抓到的當最舊），每輪輪流補到不同的股票"""
    return sorted(chs, key=lambda x: prev_ts.get(x.split("_")[1].split(".")[0], 0))

def order_codes(chs, prev):
    """上一輪沒抓到的排前面（chs 元素像 tse_2330.tw）"""
    key = lambda x: x.split("_")[1].split(".")[0] in prev
    return sorted(chs, key=key)          # False（沒抓到）在前，穩定排序

def merge_carry(rows, prev):
    """這輪沒抓到、上一輪有的，沿用上一輪的列。回傳 (合併後列, 沿用檔數)"""
    have = {r[1] for r in rows}
    add = [r for c, r in prev.items() if c not in have]
    return rows + add, len(add)

def _num(x):
    try:
        v = float(str(x).replace(",", ""))
        return v if v > 0 else None
    except ValueError:
        return None

def lock_price(m):
    """12/18 漲停／跌停鎖死、還沒撮合的股票：成交價與開盤價都是空的，以前整檔被丟掉（顯示尚無成交）。
    沒有成交價時：最佳買價＝漲停價 → 回傳漲停價；沒有買單、最佳賣價＝跌停價 → 回傳跌停價；其他回 None（不亂補價）。"""
    if _num(m.get("z")):
        return None
    bid = next((_num(t) for t in str(m.get("b", "")).split("_") if _num(t)), None)
    ask = next((_num(t) for t in str(m.get("a", "")).split("_") if _num(t)), None)
    u, w = _num(m.get("u")), _num(m.get("w"))
    if bid and u and abs(bid - u) < 1e-6:
        return u
    if not bid and ask and w and abs(ask - w) < 1e-6:
        return w
    return None
