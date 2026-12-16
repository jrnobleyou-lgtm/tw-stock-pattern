"""美股日K防呆（12/16）：美東收盤（16:10）以前，「今天」那根還沒收完，不能存進歷史資料。
曾經有人在盤中手動跑過一次，半根 K 棒被存成當天收盤，之後盤後那次執行又因為「已有最新一天」而略過，錯的價格就一直留著。"""
import datetime as dt
try:
    from zoneinfo import ZoneInfo
    ET = ZoneInfo("America/New_York")
except Exception:
    ET = None

def unfinished_date(now=None):
    """回傳「還沒收完的那天」（美東日期字串）；平日美東 16:10 以前＝今天，否則 None。"""
    n = now or dt.datetime.now(ET)
    if n.weekday() >= 5 or n.hour * 60 + n.minute >= 16 * 60 + 10:
        return None
    return n.date().isoformat()
