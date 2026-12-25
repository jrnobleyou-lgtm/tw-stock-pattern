"""台股休市日表（12/25 使用者：休市日不要再發早盤提醒、電金強弱提醒）。daily_update.py 每次叫：抓證交所公布的整年休市日，併進 site/holidays.json {日期: 名稱}。
官方年底會換成下一年的表，所以只新增／更新，不刪舊的。抓不到或內容不像就保留原檔。颱風假不在表上，由 Worker 另外看停班公告。"""
import json, os, re, urllib.request
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "site", "holidays.json")
URL = "https://openapi.twse.com.tw/v1/holidaySchedule/holidaySchedule"
SHORT = [("開國紀念日", "元旦"), ("春節", "春節"), ("僅辦理結算交割", "春節前封關"), ("和平紀念日", "和平紀念日"), ("民族掃墓", "兒童節／清明節"), ("教師節", "教師節"), ("光復", "光復節")]


def parse(rows):
    out = {}
    for r in rows:
        n, d = str(r.get("Name") or "").strip(), str(r.get("Date") or "")
        if not re.match(r"^\d{7}$", d) or not n or re.search("開始交易|最後交易", n):        # 這兩種是「有開盤」的日子
            continue
        out[f"{int(d[:3]) + 1911}-{d[3:5]}-{d[5:]}"] = next((s for k, s in SHORT if k in n), n.rstrip("。"))
    return out


def run(get=None):
    try:
        rows = get() if get else json.loads(urllib.request.urlopen(urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0"}), timeout=30).read().decode("utf-8"))
        new = parse(rows)
        if len(new) < 10:
            print("休市日表不完整，沿用舊的"); return False
    except Exception as e:
        print("休市日表抓不到，沿用舊的：", type(e).__name__); return False
    try:
        with open(OUT, encoding="utf-8") as f: old = json.load(f)
    except Exception:
        old = {}
    m = dict(sorted({**old, **new}.items()))
    if m != old:
        with open(OUT, "w", encoding="utf-8") as f: json.dump(m, f, ensure_ascii=False, indent=0)
        print("休市日表更新：", len(m), "天")
    return True


if __name__ == "__main__":
    run()
