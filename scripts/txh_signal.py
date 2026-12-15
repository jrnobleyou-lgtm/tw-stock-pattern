"""電金強弱「即將翻色／已翻色」提醒——試跑版（12/15 使用者要求；先只算、不推播，跑兩週再決定開不開即時通知）。

輸入：data/txh_raw.json（fetch_txh.py 累積的小時 K）。輸出：site/txh_signals.json（公開資料，只有台股期貨）。
規則（Opus 顧問建議，數字寫死、不給使用者調）：
  強弱值 v＝(ln(電子期÷金融期) − 最近 50 根均值)×10，和網頁圖同一套；只用「電子期、金融期該小時都有成交」的柱子判斷。
  S＝最近 50 根（參與判斷的）|v| 的中位數；中間區＝±0.25 S，進中間區不算任何一邊。
  即將翻色：同色連續 ≥3 根，且目前長度 <這一段最高點的一半、<1 S（或直接掉進中間區）。回到最高點 60% 以上就解除，不通知。
  已翻色：前一段同色 ≥3 根，新一根收在另一邊的中間區外。翻色後 3 根內又翻回＝前一次失敗，不計入通知。
  每個交易日（15:00 起算到隔天 13:45）最多 4 則會通知的訊號。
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
DAY_CAP = 4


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


def detect(ks, v, traded, px):
    bars = [i for i in range(len(ks)) if traded[i] and v[i] is not None]
    events, run, last_run, weak = [], None, None, False
    per_day = {}

    def add(i, typ, to, val, S):
        d = trade_day(ks[i])
        ev = {"t": f"{ks[i][:4]}-{ks[i][4:6]}-{ks[i][6:8]} {ks[i][9:]}:00", "day": d, "type": typ, "to": to,
              "v": round(val, 3), "S": round(S, 3), "px": px[i], "would_send": True, "note": "", "_i": i}
        events.append(ev)
        return ev

    flips = []
    for n_, i in enumerate(bars):
        hist = [abs(v[j]) for j in bars[max(0, n_ - N + 1):n_ + 1]]
        S = statistics.median(hist) if hist else 0
        x = v[i]
        col = 1 if x > MID * S else -1 if x < -MID * S else 0
        if run and col == run["c"] and col != 0:
            run["len"] += 1
            run["peak"] = max(run["peak"], abs(x))
        else:
            if run and run["len"] >= 3:
                last_run = {"c": run["c"], "len": run["len"]}
                if col == 0 and not weak:
                    add(i, "weak", "綠" if run["c"] > 0 else "紅", x, S)
                    weak = True
            if col == 0:
                run = None
            else:
                if last_run and last_run["c"] == -col:
                    ev = add(i, "flip", "紅" if col > 0 else "綠", x, S)
                    if flips and n_ - flips[-1] <= 3:
                        ev["would_send"] = False
                        ev["note"] = "翻色後 3 根內又翻回，前一次翻色失敗"
                        pv = [e for e in events if e["type"] == "flip"][-2]
                        pv["note"] = (pv["note"] + "；" if pv["note"] else "") + "之後 3 根內翻回"
                    flips.append(n_)
                    last_run = None
                run = {"c": col, "len": 1, "peak": abs(x)}
                weak = False
        if run and run["len"] >= 3 and not weak and abs(x) < 0.5 * run["peak"] and abs(x) < S:
            add(i, "weak", "綠" if run["c"] > 0 else "紅", x, S)
            weak = True
        elif run and weak and abs(x) >= 0.6 * run["peak"]:
            weak = False                       # 回到高點 60% 以上：解除，不通知
    for ev in events:
        d = ev["day"]
        if ev["would_send"]:
            per_day[d] = per_day.get(d, 0) + 1
            if per_day[d] > DAY_CAP:
                ev["would_send"] = False
                ev["note"] = (ev["note"] + "；" if ev["note"] else "") + f"超過每日 {DAY_CAP} 則上限"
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
    for nm, L in (("試跑期", trial), ("歷史回算（含試跑前）", ev)):
        print(f"\n【{nm}】")
        for typ, lab in (("weak", "即將翻色"), ("flip", "已翻色")):
            for to, tn in (("綠", "→綠（電子轉弱）"), ("紅", "→紅（金融轉弱）")):
                S = [e for e in L if e["type"] == typ and e["to"] == to and e["would_send"]]
                line = f"{lab}{tn}：{len(S)} 則"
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
