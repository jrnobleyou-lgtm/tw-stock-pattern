"""新聞判斷「月統計」存檔（11/29 使用者要求）：每月 1 號凌晨第一輪新聞（約台灣 01:00）把上個月每一天的統計存成 month/<YYYY-MM>.json，永久保留
（daily.json 只留 60 天）。檔案內容：days＝每天的數字（精簡欄位），hi＝截至該月底各項「歷史最高」（設定頁拿來標 ⭐）。month/index.json＝所有月份清單。
已存在的月份檔不覆寫（上個月一整個月都結束了才存）。"""
import json, os, re

KEYS = ("runs", "articles", "withStock", "up", "flat", "down", "pri", "non", "busy", "quota", "usd")
HI = ("articles", "withStock", "up", "down")


def slim(d):
    return {k: (d.get(k) or 0) for k in KEYS}


def archive(out, daily, today):
    """today＝台灣今天 YYYY-MM-DD；只存「早於今天所在月份」的月份。回傳新存的月份清單。"""
    md = os.path.join(out, "month")
    os.makedirs(md, exist_ok=True)
    have = sorted(f[:-5] for f in os.listdir(md) if re.fullmatch(r"\d{4}-\d{2}\.json", f))
    new = []
    for ym in sorted({k[:7] for k in daily if k[:7] < today[:7]}):
        if ym in have:
            continue
        days = {k: slim(v) for k, v in sorted(daily.items()) if k[:7] == ym}
        prev = [h for h in have if h < ym]
        hi0 = json.load(open(os.path.join(md, prev[-1] + ".json"), encoding="utf-8")).get("hi", {}) if prev else {}
        hi = {m: max([hi0.get(m, 0)] + [d[m] for d in days.values()]) for m in HI}
        json.dump({"days": days, "hi": hi}, open(os.path.join(md, ym + ".json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
        have.append(ym); have.sort(); new.append(ym)
    json.dump(have, open(os.path.join(md, "index.json"), "w"), separators=(",", ":"))
    return new
