"""電金強弱「即將翻色／已翻色」提醒——試跑版（12/15 使用者要求；先只算、不推播，跑兩週再決定開不開即時通知）。

輸入：data/txh_raw.json（fetch_txh.py 累積的小時 K）。輸出：site/txh_signals.json（公開資料，只有台股期貨）。
規則（Opus 顧問建議，數字寫死、不給使用者調）：
  強弱值 v＝(ln(電子期÷金融期) − 最近 50 根均值)×10，和網頁圖同一套；只用「電子期、金融期該小時都有成交」的柱子判斷。
  S＝最近 50 根（參與判斷的）|v| 的中位數；中間區＝±0.25 S，進中間區不算任何一邊。
  12/16 改版（使用者決定、Opus 看過）：七種訊號，細節見 detect() 說明；每種每個交易日最多 2 則、全部最多 6 則，同種同方向 3 小時內不重發。
用法：python3 scripts/txh_signal.py          寫 site/txh_signals.json
      python3 scripts/txh_signal.py --report  印試跑成績（翻色後 4／8／16 小時台指報酬、方向命中率）
"""
import datetime
import json
import os
import statistics
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "txh_raw.json")
OUT = os.path.join(ROOT, "site", "txh_signals.json")
START = "2026-12-15"          # 試跑起日
TRIAL_DAYS = 14               # 跑滿天數：到 2026-12-29 由小助手提醒使用者回 Claude 對話看成果
N = 50
MID = 0.25


def series(raw):
    """回傳 keys、v（強弱值，和網頁圖同算法）、traded（電子期與金融期該小時都有成交）、tx 收盤。"""
    ks = sorted(raw["TX"])
    te, tf = raw.get("TE", {}), raw.get("TF", {})

    def fill(pool):
        prior = [pool[k][3] for k in sorted(pool) if k < ks[0]]
        last = prior[-1] if prior else None
        out = []
        for k in ks:
            if k in pool:
                last = pool[k][3]
            out.append(last)
        return out
    e, f = fill(te), fill(tf)
    import math
    lr = [math.log(a / b) if a and b else None for a, b in zip(e, f)]
    ma = []
    for i in range(len(ks)):
        w = [x for x in lr[max(0, i - N + 1):i + 1] if x is not None]
        ma.append(sum(w) / len(w) if len(w) >= 10 else None)
    v = [None if x is None or m is None else (x - m) * 10 for x, m in zip(lr, ma)]
    traded = [(k in te and k in tf) for k in ks]
    return ks, v, traded, [raw["TX"][k][3] for k in ks]


def trade_day(key):
    """交易日標籤：15:00 以後算隔天（夜盤歸隔天），以日曆日當標籤。"""
    d = datetime.date(int(key[:4]), int(key[4:6]), int(key[6:8]))
    if int(key[9:]) >= 15:
        d += datetime.timedelta(days=1)
    return d.isoformat()


TYPES = ("flip", "extreme", "hold", "high", "weak", "flat", "diverge")        # 同一根柱子多種同時成立時的優先順序（取第一個當主標題，其他附在後面）
TYPE_CAP, DAY_CAP2, COOL = 2, 6, 3                                   # 每種每個交易日最多 2 則、全部最多 6 則、同種同方向 3 小時內不重發


def hrs(a, b):
    f = lambda k: datetime.datetime(int(k[:4]), int(k[4:6]), int(k[6:8]), int(k[9:]))
    return (f(b) - f(a)).total_seconds() / 3600


def push_mode(typ, key):
    """夜盤規則（Opus 12/16）：15:00～23:59 的柱子不推「背離」「高位持續」；00:00～08:44（柱子開始時間 0～4 點）不即時推，併入 08:45 夜盤摘要。"""
    h = int(key[9:])
    if h <= 4:
        return "quiet"
    if h >= 15 and typ in ("diverge", "high"):
        return "no"
    return "now"


def is_night(key):
    h = int(key[9:])
    return h >= 15 or h <= 4


WEAK_DAY_CAP = 5                                                      # 12/16 使用者：「即將翻色」每個交易日最多 5 則，夜盤（15:00～04:59 的柱子）不計入、不受 3 小時冷卻


def _weak_mark(run, x):
    """記下這一次「即將翻色」通知時的強度，供下一次比較與訊息顯示：peak＝該段最高點、ratio＝目前／最高點、prev＝上次通知的 ratio、n＝第幾次。"""
    ratio = round(abs(x) / run["peak"], 2) if run["peak"] else 0
    info = {"peak": round(run["peak"], 3), "ratio": ratio, "prev": run.get("wr"), "n": run.get("wn", 0) + 1}
    run["wl"], run["wr"], run["wn"] = abs(x), ratio, info["n"]
    return info


def detect(ks, v, traded, px):
    """七種訊號（12/16 使用者決定、Opus 看過）：即將翻色（同色≥2 根、長度<該段最高點 70%，或掉進中間區）、已翻色、翻色持續（翻色後共 2 根都在新顏色）、
    高位／低位持續（|v|≥1.5S 連 3 根）、極端值（段內第一次 |v|≥2S）、背離（偏色連 3 根、強度沒變弱、台指反向連 3 根且累計≥0.4%）。
    只用收滿的柱子；每種訊號同一段只發一次；同一根柱子只出 1 則（多種同時成立併成一行）。"""
    bars = [i for i in range(len(ks)) if traded[i] and v[i] is not None]
    rs = []
    for n_ in range(len(bars)):
        hist = [abs(v[j]) for j in bars[max(0, n_ - N + 1):n_ + 1]]
        rs.append(statistics.median(hist) if hist else 0)
    srt = sorted(rs)
    floor = srt[len(srt) // 4] if len(srt) >= 10 else 0                  # 地板值：歷來 S 的第 25 百分位，安靜盤勢 S 趨近 0 時不會每根都算「極端」
    events, run, last_run, flips = [], None, None, []
    for n_, i in enumerate(bars):
        S = max(rs[n_], floor)
        x = v[i]
        col = 1 if x > MID * S else -1 if x < -MID * S else 0
        found = []                                                     # 這根柱子成立的訊號 [(type, color文字)]
        weak_info = flat_info = None
        seg = run["seg"] if run else None
        if run and col == run["c"] and col != 0:
            run["len"] += 1
            if abs(x) > run["peak"]:
                run["peak"], run["tail"] = abs(x), []                    # 12/17「走平盤整」：創新高就重算最高點之後的柱子
            else:
                run["tail"].append(abs(x))
        else:
            if run and run["len"] >= 2 and col == 0 and abs(x) < run.get("wl", 9e9):
                found.append(("weak", "綠" if run["c"] > 0 else "紅")); weak_info = _weak_mark(run, x)       # 直接掉進中間區
            if run and run["len"] >= 3:
                last_run = {"c": run["c"], "len": run["len"]}
            if col == 0:
                run = None
            else:
                flipped = False
                if last_run and last_run["c"] == -col:
                    found.append(("flip", "紅" if col > 0 else "綠"))
                    flipped = True
                    last_run = None
                run = {"c": col, "len": 1, "peak": abs(x), "tail": [], "seg": ks[i], "fl": set(), "hi": 0, "flip": flipped, "flipn": n_ if flipped else None}
                seg = ks[i]
        if run:
            c = "紅" if run["c"] > 0 else "綠"
            if run["len"] >= 2 and abs(x) < 0.7 * run["peak"] and abs(x) < run.get("wl", 9e9):          # 12/16：同一段第一次照發，之後只有比上一次通知更弱才再發
                found.append(("weak", "綠" if run["c"] > 0 else "紅")); weak_info = _weak_mark(run, x)
            run["hi"] = run["hi"] + 1 if abs(x) >= 1.5 * S else 0
            span_ok = run["len"] >= 3 and hrs(ks[bars[n_ - 2]], ks[i]) <= 5
            span2 = run["len"] >= 2 and n_ >= 1 and hrs(ks[bars[n_ - 1]], ks[i]) <= 5
            tl = run["tail"]            # 12/17 走平盤整（使用者決定）：最高點≥1S、最高點後連 3 根都沒再創高且各落在最高點 40%～80%，每段只發一次
            if run["peak"] >= S and len(tl) >= 3 and "flat" not in run["fl"] and all(0.4 * run["peak"] <= t <= 0.8 * run["peak"] for t in tl[-3:]):
                found.append(("flat", c)); run["fl"].add("flat")
                flat_info = {"peak": round(run["peak"], 3), "ratio": round(abs(x) / run["peak"], 2), "n": len(tl)}
            if abs(x) >= 2 * S and "extreme" not in run["fl"]:
                found.append(("extreme", c)); run["fl"].add("extreme")
            if run["flip"] and run["len"] == 2 and span2 and "hold" not in run["fl"]:
                found.append(("hold", c)); run["fl"].add("hold")
            if run["hi"] >= 3 and span_ok and "high" not in run["fl"]:
                found.append(("high", c)); run["fl"].add("high")
            if run["len"] >= 3 and span_ok and "div" not in run["fl"] and abs(x) >= abs(v[bars[n_ - 2]]):
                p = [px[bars[n_ - k]] for k in (3, 2, 1, 0)] if n_ >= 3 else None
                if p and all(q for q in p):
                    chg = (p[3] / p[0] - 1) * 100
                    dn = sum(1 for a_, b_ in zip(p, p[1:]) if b_ < a_); up = sum(1 for a_, b_ in zip(p, p[1:]) if b_ > a_)
                    if run["c"] > 0 and dn >= 2 and chg <= -0.25 or run["c"] < 0 and up >= 2 and chg >= 0.25:        # 12/16 放寬：不用連 3 根，3 根裡有 2 根反向、累計≥0.25% 即可
                        found.append(("diverge", c)); run["fl"].add("div")
        if found:
            found.sort(key=lambda t: TYPES.index(t[0]))
            typ, to = found[0]
            d = trade_day(ks[i])
            ev = {"t": f"{ks[i][:4]}-{ks[i][4:6]}-{ks[i][6:8]} {ks[i][9:]}:00", "day": d, "type": typ, "to": to, "v": round(x, 3), "S": round(S, 3),
                  "px": px[i], "would_send": True, "note": "", "bar": ks[i], "seg": seg or ks[i], "also": [t for t, _ in found[1:]],
                  "push": push_mode(typ, ks[i]), "_i": i}
            if weak_info:
                ev.update(weak_info)
            if flat_info and typ == "flat":
                ev.update(flat_info)
            if typ == "flip":
                if flips and n_ - flips[-1] <= 3:
                    ev["would_send"] = False
                    ev["note"] = "翻色後 3 根內又翻回，前一次翻色失敗"
                flips.append(n_)
            events.append(ev)
    per_day, per_type, lastc = {}, {}, {}
    for ev in events:
        if not ev["would_send"]:
            continue
        d, k, ck = ev["day"], (ev["day"], ev["type"]), (ev["type"], ev["to"])
        if ev["type"] == "flat" and is_night(ev["bar"]):                  # 走平盤整：夜盤不計入每日上限（凌晨的併進 08:45 夜盤摘要）
            continue
        if ev["type"] == "flat":
            if per_type.get(k, 0) >= 1:
                ev["would_send"], ev["note"] = False, "超過每日上限"
            else:
                per_type[k] = per_type.get(k, 0) + 1
            continue
        if ev["type"] == "weak":                                          # 即將翻色：夜盤不計入；日盤每天最多 5 則；已有「更弱才再發」，不用 3 小時冷卻
            if not is_night(ev["bar"]):
                if per_type.get(k, 0) >= WEAK_DAY_CAP:
                    ev["would_send"], ev["note"] = False, "超過每日上限"
                else:
                    per_type[k] = per_type.get(k, 0) + 1
            continue
        if lastc.get(ck) and hrs(lastc[ck], ev["bar"]) < COOL:
            ev["would_send"], ev["note"] = False, "同種同方向 3 小時內不重發"
        elif per_type.get(k, 0) >= TYPE_CAP or per_day.get(d, 0) >= DAY_CAP2:
            ev["would_send"], ev["note"] = False, "超過每日上限"
        else:
            per_type[k] = per_type.get(k, 0) + 1; per_day[d] = per_day.get(d, 0) + 1; lastc[ck] = ev["bar"]
    for ev in events:
        i = ev.pop("_i")
        for h in (4, 8, 16):
            ev[f"r{h}"] = round((px[i + h] / px[i] - 1) * 100, 3) if i + h < len(px) else None
    return events


def run():
    raw = json.load(open(RAW))
    ks, v, traded, px = series(raw)
    ev = detect(ks, v, traded, px)
    old = {}
    if os.path.exists(OUT):
        try:
            old = json.load(open(OUT))
        except Exception:
            old = {}
    last_day = trade_day(ks[-1])
    start = datetime.date.fromisoformat(START)
    out = {"start": START, "trial_days": TRIAL_DAYS, "remind": (start + datetime.timedelta(days=TRIAL_DAYS)).isoformat(),
           "done": bool(old.get("done")), "gen": datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).strftime("%Y-%m-%d %H:%M"),
           "last_bar": f"{ks[-1][4:6]}/{ks[-1][6:8]} {ks[-1][9:]}:00", "last_day": last_day, "events": ev}
    json.dump(out, open(OUT, "w"), ensure_ascii=False, separators=(",", ":"))
    return out


def report(out):
    ev = out["events"]
    trial = [e for e in ev if e["day"] >= out["start"]]
    hist = [e for e in ev if e["day"] < out["start"]]
    print(f"試跑起日 {out['start']}，最新資料 {out['last_bar']}；試跑期事件 {len(trial)} 則（會通知 {sum(e['would_send'] for e in trial)}）、歷史回算 {len(hist)} 則")
    LAB = {"weak": "即將翻", "flat": "走平盤整", "flip": "已翻", "hold": "翻色持續", "high": "高位／低位持續", "extreme": "極端值", "diverge": "背離"}
    for nm, L in (("試跑期", trial), ("歷史回算（含試跑前）", ev)):
        print(f"\n【{nm}】")
        for typ in TYPES:
            for to in ("綠", "紅"):
                S = [e for e in L if e["type"] == typ and e["to"] == to and e["would_send"]]
                if not S:
                    continue
                line = f"{LAB[typ]}{to}：{len(S)} 則"
                for h in (4, 8, 16):
                    R = [e[f"r{h}"] for e in S if e[f"r{h}"] is not None]
                    if R:
                        exp = -1 if to == "綠" else 1
                        hit = sum(1 for r in R if r * exp > 0) * 100 // len(R)
                        line += f"｜後{h}h 均 {sum(R)/len(R):+.2f}% 命中 {hit}%（{len(R)}）"
                print("　" + line)


if __name__ == "__main__":
    o = run()
    if "--report" in sys.argv:
        report(o)
    else:
        print(f"事件 {len(o['events'])} 則，最新 {o['last_bar']}")
