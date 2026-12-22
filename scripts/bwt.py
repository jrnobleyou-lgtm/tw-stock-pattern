"""打底吃貨準放量（12/22 使用者定案）：跌深、股性活潑的科技電子股，轉強前先列出來觀察。試算過程見 docs/topics/bottom-watch.md。
analyze.py all 呼叫 build() → data.js 的 bwt（網頁用）與 site/bwt.json（Worker 每天盤後籌碼之後發 Telegram 用）。
個股條件（用還原價）：①60 日低比 120 日高低 30% 以上 ②收盤離 60 日低不到 20%、近 5 日沒破 60 日低 ③近 20 日報酬標準差 ≥ VOLA ④主族群是科技電子
⑤20 日均量 ≥200 張、近 120 日沒有 >11.5% 的缺口（沒還原到的除權）。
近 5 個交易日內符合過就在名單：最新一天仍符合、或收盤沒高於最後符合日＝觀察中；高於＝已起漲。
已起漲的不移除（使用者 12/22）：最後符合日在 KEEP 個交易日內、收盤仍高於那天就一直留著；跌破當時的 60 日低就拿掉。"""
import re, statistics

TECH = {"PCB", "載板", "被動元件", "CCL/材料", "功率半導體", "光通訊/CPO", "封裝及測試", "散熱", "記憶體", "AI伺服器", "半導體耗材", "半導體設備", "機器人/自動化", "IC設計", "網通",
        "低軌衛星", "工業電腦", "探針卡", "電源供應", "電子零組件", "矽晶圓", "面板/光學", "玻璃基板/FOPLP", "ASIC"}
NEW = {"機器人/自動化", "網通", "低軌衛星", "工業電腦", "光通訊/CPO", "ASIC", "IC設計"}      # 使用者 12/22 定的新族群（任一標籤在內就算）；玻璃基板、探針卡、散熱、電源供應是舊的
KEEP = 40                                         # 已起漲留在名單的天數（＝試算的最長持有天數）
VOLA = 0.0276                                     # 2025 年底部區樣本的 70 分位
CODE = re.compile(r"[1-9]\d{3}$")


def adj(b, k):
    return b[k] * b.get("f", 1.0)


def in_base(bars, i):
    """第 i 根是不是在底部；是就回傳當時的 60 日低（還原價），不是回傳 None"""
    if i < 120:
        return None
    if sum(b["v"] for b in bars[i - 19:i + 1]) / 20 < 200000:
        return None
    lows = [adj(b, "l") for b in bars[i - 59:i + 1]]
    low, c = min(lows), adj(bars[i], "c")
    if low <= 0 or min(lows[-5:]) <= low or c / low - 1 > 0.20:
        return None
    if 1 - low / max(adj(b, "h") for b in bars[i - 119:i + 1]) < 0.30:
        return None
    cs = [adj(b, "c") for b in bars[i - 120:i + 1]]
    rs = [cs[j] / cs[j - 1] - 1 for j in range(1, len(cs))]
    if max(abs(r) for r in rs) > 0.115 or statistics.stdev(rs[-20:]) < VOLA:
        return None
    return low


def inst10(bars, inst):
    """（外資＋投信）近 10 個交易日淨買張數 ÷ 同期成交張數（％）、投信買超天數；只算到這檔自己的最後交易日（上市股價比法人晚一天進來）"""
    if not inst or not bars:
        return None
    vm = {b["d"]: b["v"] for b in bars[-20:]}
    r = [(d, x) for d, x in zip(inst["d"], inst["r"]) if d in vm][-10:]
    vol = sum(vm[d] for d, _ in r) / 1000
    if len(r) < 5 or vol <= 0:
        return None
    return round(sum(x[0] + x[1] for _, x in r) / vol * 100, 1), sum(1 for _, x in r if x[1] > 0)


def pick(bars, dates, groups, inst=None):
    """一檔股票：回傳 {k 分區, n 法人占比, t 投信買超天數, up 離低點%}，不在名單回傳 None。dates＝近期交易日（舊→新）"""
    if not groups or groups[0] not in TECH or not bars or bars[-1]["d"] < dates[-2]:
        return None
    hit = [(i, lo) for i, lo in ((i, in_base(bars, i)) for i in range(max(0, len(bars) - KEEP), len(bars))) if lo]
    if not hit:
        return None
    i, low = hit[-1]
    if min(adj(b, "l") for b in bars[i:]) < low:
        return None
    now = adj(bars[-1], "c")
    up = i < len(bars) - 1 and now > adj(bars[i], "c")
    if not up and bars[i]["d"] < dates[-5:][0]:
        return None                               # 沒漲起來、又超過 5 天不符合條件：不再觀察
    n, t = inst10(bars, inst) or (None, None)
    return {"k": "已起漲" if up else "新族群" if set(groups) & NEW else "老族群", "n": n, "t": t, "up": round((now / low - 1) * 100)}


def light(by, dates, index):
    """大盤轉強燈：站上 20 日線的股票比例，10 日內曾 <30%、現在 >40% 就亮。只算兩個市場都有資料的日子。index＝加權指數日 K [[日期,開,高,低,收…]…]"""
    want = dates[-14:]
    cnt = {d: [0, 0] for d in want}
    for c, s in by.items():
        if not CODE.match(c):
            continue
        ds = sorted(s)[-40:]
        cl = [adj(s[d], "c") for d in ds]
        for j in range(19, len(ds)):
            if ds[j] in cnt and sum(s[d]["v"] for d in ds[j - 19:j + 1]) >= 4e6:
                cnt[ds[j]][1] += 1
                cnt[ds[j]][0] += cl[j] > sum(cl[j - 19:j + 1]) / 20
    top = max((n for _, n in cnt.values()), default=0)
    br = [(d, a / n * 100) for d, (a, n) in sorted(cnt.items()) if n and n >= top * 0.8][-10:]
    if not br:
        return None
    low = min(x for _, x in br)
    out = {"on": 1 if low < 30 and br[-1][1] > 40 else 0, "p": round(br[-1][1]), "lo": round(low), "d": br[-1][0]}
    cs = [b[4] for b in index or []]
    if len(cs) >= 25:
        ab = [cs[i] > sum(cs[i - 19:i + 1]) / 20 for i in range(len(cs) - 5, len(cs))]
        out["ix"] = ("剛站回" if not all(ab) else "站在") + " 20 日線" + ("" if not all(ab) else "之上") if ab[-1] else ("又跌破" if any(ab) else "還在") + " 20 日線" + ("" if any(ab) else "之下")
        out["ixd"] = index[-1][0]
    return out


def md(d):
    return f"{int(d[5:7])}/{int(d[8:10])}"


def text(res, info, asof_m):
    """Telegram 文字（⟦b|…⟧＝粗體，格式見 worker.js tgHtml）。info＝{代號:(名稱, 主族群)}"""
    def rows(k):
        return sorted(((c, o) for c, o in res["s"].items() if o["k"] == k), key=lambda z: -(z[1]["n"] if z[1]["n"] is not None else -999))

    def line(c, o):
        n = o["n"]
        return f"{'🔥' if n is not None and n >= 5 else '▫️'}{c} {info[c][0]} {'無法人資料' if n is None else f'{n:+.1f}%'}｜{info[c][1]}"
    a, b, up, lt = rows("新族群"), rows("老族群"), rows("已起漲"), res.get("light")
    tw, otc = asof_m.get("TWSE"), asof_m.get("TPEX")
    L = ["🎯 ⟦b|打底吃貨準放量⟧"]
    if tw and otc:
        L.append(f"{md(tw)} 收盤" if tw == otc else f"股價與法人占比：上市到 {md(tw)}、上櫃到 {md(otc)}")
    if lt:
        L.append(f"{'💡 大盤轉強：亮燈' if lt['on'] else '🌙 大盤轉強：還沒亮燈'}（站上 20 日線 {lt['p']}%）")
        if lt.get("ix"):
            L.append(f"加權指數 {md(lt['ixd'])} {lt['ix']}")
    L += ["", f"👀 今日觀察中 {len(a) + len(b)} 檔（依法人近 10 日買超占比）"]
    for name, xs in (("新族群", a), ("老族群／其他", b)):
        L += ["", f"⟦b|【{name} {len(xs)} 檔】⟧"] + ([line(*x) for x in xs] or ["目前沒有"])
    L += ["", f"已起漲 {len(up)} 檔請看網站「綜合篩選」", "🔥＝占成交量 5% 以上。僅供參考"]
    return "\n".join(L)


def build(by, dates, groups, insts, index, codes):
    """by＝load_prices 的 {代號:{日期:日K}}；groups＝{代號:[主族群,副族群…]}；codes＝網站上有的股票"""
    s = {}
    for c in codes:
        if CODE.match(c) and c in by:
            r = pick([by[c][d] for d in sorted(by[c])[-200:]], dates, groups.get(c), insts.get(c))
            if r:
                s[c] = r
    ds = next(iter(insts.values()))["d"] if insts else []
    return {"s": s, "light": light(by, dates, index), "inst": ds[-1] if ds else None}
