"""幾何形態、K 線短線反轉、止跌反彈偵測（日 K，截至最後一根）。

每個幾何形態回傳 dict：
  kind   形態名稱         dir  bull / bear / neutral
  status confirmed（頸線剛被突破/跌破，break_day 為第幾日）/ near（接近頸線）/ forming / old（已突破超過 3 日）
  pts    關鍵點 [[idx, price], ...]（畫圖用）       neck  頸線價（水平）或 None
全部是規則近似，標示為「系統判斷」。
"""
from __future__ import annotations
import math

BREAK_WINDOW = 3     # 頸線突破後幾日內算「剛成立」
ISL_TAG, ISL_DRAW = 10, 30   # 島型反轉：標籤天數、K 線圖上畫的天數（11/15 使用者）


# ───────────────────────── 基礎工具 ─────────────────────────
def zigzag(B, a, e, pct):
    """以反轉幅度 pct 取波段高低點。回傳 [(idx, price, 'H'|'L')]，最後一個為暫定（尚未確認）。"""
    piv = []
    hi_i = lo_i = a
    direction = 0
    cur = a
    for i in range(a + 1, e + 1):
        h, l = B[i]["h"], B[i]["l"]
        if direction == 0:
            if h > B[hi_i]["h"]:
                hi_i = i
            if l < B[lo_i]["l"]:
                lo_i = i
            if B[hi_i]["h"] >= B[lo_i]["l"] * (1 + pct) and hi_i != lo_i:
                if lo_i < hi_i:
                    piv.append((lo_i, B[lo_i]["l"], "L"))
                    direction, cur = 1, hi_i
                else:
                    piv.append((hi_i, B[hi_i]["h"], "H"))
                    direction, cur = -1, lo_i
        elif direction == 1:
            if h > B[cur]["h"]:
                cur = i
            elif l <= B[cur]["h"] * (1 - pct):
                piv.append((cur, B[cur]["h"], "H"))
                direction, cur = -1, i
        else:
            if l < B[cur]["l"]:
                cur = i
            elif h >= B[cur]["l"] * (1 + pct):
                piv.append((cur, B[cur]["l"], "L"))
                direction, cur = 1, i
    if direction == 1:
        piv.append((cur, B[cur]["h"], "H"))
    elif direction == -1:
        piv.append((cur, B[cur]["l"], "L"))
    return piv


def _first_break(B, start, T, level, up):
    """start 之後第一根收盤突破（up=True 站上 / False 跌破）level 的索引，沒有則 None。"""
    for j in range(start + 1, T + 1):
        if (B[j]["c"] > level) if up else (B[j]["c"] < level):
            return j
    return None


def _status(B, T, start, neck, up, near=0.03):
    """依頸線判斷狀態。回傳 (status, break_day)。"""
    j = _first_break(B, start, T, neck, up)
    c = B[T]["c"]
    if j is not None:
        day = T - j + 1
        # 突破後又回到頸線另一側 → 視為失敗
        if (up and c < neck * 0.98) or ((not up) and c > neck * 1.02):
            return "failed", day
        return ("confirmed" if day <= BREAK_WINDOW else "old"), day
    if (up and c >= neck * (1 - near)) or ((not up) and c <= neck * (1 + near)):
        return "near", None
    return "forming", None


def _quad_fit(y):
    """二次曲線擬合 y = a x² + b x + c，回傳 (a, b, c, r2)。"""
    n = len(y)
    xs = range(n)
    Sx = sum(xs); Sx2 = sum(x * x for x in xs); Sx3 = sum(x ** 3 for x in xs); Sx4 = sum(x ** 4 for x in xs)
    Sy = sum(y); Sxy = sum(x * v for x, v in zip(xs, y)); Sx2y = sum(x * x * v for x, v in zip(xs, y))
    M = [[Sx4, Sx3, Sx2, Sx2y], [Sx3, Sx2, Sx, Sxy], [Sx2, Sx, n, Sy]]
    for i in range(3):                                   # 高斯消去
        p = max(range(i, 3), key=lambda r: abs(M[r][i]))
        M[i], M[p] = M[p], M[i]
        if abs(M[i][i]) < 1e-12:
            return None
        for r in range(i + 1, 3):
            f = M[r][i] / M[i][i]
            M[r] = [M[r][k] - f * M[i][k] for k in range(4)]
    c = M[2][3] / M[2][2]
    b = (M[1][3] - M[1][2] * c) / M[1][1]
    a = (M[0][3] - M[0][2] * c - M[0][1] * b) / M[0][0]
    mean = Sy / n
    ss_tot = sum((v - mean) ** 2 for v in y)
    ss_res = sum((v - (a * x * x + b * x + c)) ** 2 for x, v in zip(xs, y))
    return a, b, c, (1 - ss_res / ss_tot) if ss_tot > 0 else 0.0


# ───────────────────────── 雙底 / 雙頂 ─────────────────────────
PRE_NEAR = True      # 11/29 使用者（長榮航太 2645）：W／M 的起點用第一個底（頂）前最近的明顯高（低）點，不要拉到三個月前的波段點


def _pre_pt(B, P, k, i1, want_high):
    """W／M 畫在最前面的起點。舊做法＝前一個波段點；新做法＝第一個底（頂）前 10 根內最高（最低）的點，且要比底（頂）高（低）至少 3%。"""
    if not PRE_NEAR:
        return [[P[k - 1][0], P[k - 1][1]]] if k > 0 and P[k - 1][2] == ("H" if want_high else "L") else []
    a = max(0, i1 - 10)
    if i1 - a < 3:
        return []
    if want_high:
        j = max(range(a, i1), key=lambda x: B[x]["h"])
        return [[j, B[j]["h"]]] if B[j]["h"] >= B[i1]["l"] * 1.03 else []
    j = min(range(a, i1), key=lambda x: B[x]["l"])
    return [[j, B[j]["l"]]] if B[j]["l"] <= B[i1]["h"] * 0.97 else []

def double_bottom_top(B, T, P):
    out = []
    for k in range(len(P) - 2):
        (i1, p1, t1), (i2, p2, t2), (i3, p3, t3) = P[k], P[k + 1], P[k + 2]
        last = k + 2
        if t1 == "L" and t3 == "L" and min(B[j]["l"] for j in range(i3, T + 1)) < min(p1, p3) * 0.97:
            # 原本的 W 會因為之後又破更低而失敗時：若中間小反彈沒碰到頸線就又破底，第二個底改用這段最低點（例：3374 的 11/04→11/06）
            j = k + 2
            while j + 2 < len(P) and P[j + 1][1] < p2 * 0.97 and P[j + 2][2] == "L":
                j += 2
                if P[j][1] < p3:
                    i3, p3, last = P[j][0], P[j][1], j
        if i3 < T - 45 or i3 - i1 < 10:
            continue
        if last == len(P) - 1:
            continue                                 # 第二個頂／底還在走（價格還沒從那裡反轉），不能算成形
        if t1 == "L" and t3 == "L":              # 雙重底
            gap = abs(p1 - p3) / min(p1, p3)
            if gap > 0.12 or (p2 - max(p1, p3)) / max(p1, p3) < 0.08:
                continue                                 # 兩底差 8% 內＝標準雙重底（11/14 使用者由 4% 放寬到 8%）；8–12%＝不對稱（醜一點的 W）
            if min(B[j]["l"] for j in range(i3, T + 1)) < min(p1, p3) * 0.97:
                continue
            st, d = _status(B, T, i3, p2, True)
            if last != k + 2 and st not in ("confirmed", "near"):
                continue                                 # 用延伸後的第二個底：只在接近或突破頸線時才標（避免雜訊）
            if gap > 0.08:
                if st not in ("confirmed", "near"):
                    continue                             # 不對稱的只在接近或突破頸線時才標，避免太多雜訊
                pre = _pre_pt(B, P, k, i1, True)
                out.append({"kind": "雙重底（不對稱）", "dir": "bull", "status": st, "day": d, "neck": p2, "key_i": i3,
                            "pts": pre + [[i1, p1], [i2, p2], [i3, p3]] + ([[T, B[T]["c"]]] if T > i3 else [])})
                continue
            pre = _pre_pt(B, P, k, i1, True)   # 畫成完整的 W：前一個高點 → 底 → 頸 → 底 → 現在
            out.append({"kind": "雙重底", "dir": "bull", "status": st, "day": d, "neck": p2, "key_i": i3,
                        "pts": pre + [[i1, p1], [i2, p2], [i3, p3]] + ([[T, B[T]["c"]]] if T > i3 else [])})
        elif t1 == "H" and t3 == "H":            # 雙重頂
            if abs(p1 - p3) / max(p1, p3) > 0.08 or (min(p1, p3) - p2) / min(p1, p3) < 0.08:
                continue
            if max(B[j]["h"] for j in range(i3, T + 1)) > max(p1, p3) * 1.03:
                continue
            st, d = _status(B, T, i3, p2, False)
            pre = _pre_pt(B, P, k, i1, False)   # 畫成完整的 M
            out.append({"kind": "雙重頂", "dir": "bear", "status": st, "day": d, "neck": p2, "key_i": i3,
                        "pts": pre + [[i1, p1], [i2, p2], [i3, p3]] + ([[T, B[T]["c"]]] if T > i3 else [])})
    return out


# ───────────────────────── 頭肩底 / 頭肩頂 ─────────────────────────
def head_shoulders(B, T, P):
    out = []
    for k in range(len(P) - 4):
        seg = P[k:k + 5]
        (i1, p1, t1), (i2, p2, _), (i3, p3, _), (i4, p4, _), (i5, p5, _) = seg
        if i5 < T - 50 or i5 - i1 < 20:
            continue
        if k + 4 == len(P) - 1:
            continue                                 # 右肩還在走（今天這根不能當右肩）
        if not 0.5 <= (i3 - i1) / max(1, i5 - i3) <= 2:
            continue                                 # 左肩到頭、頭到右肩的時間相差超過 2 倍：不對稱
        # 頸線：兩個反向波段點連線，外推到 T
        slope = (p4 - p2) / (i4 - i2)
        neck_T = p4 + slope * (T - i4)
        if t1 == "L":                            # 頭肩底：L H L(頭) H L
            if not (p3 < min(p1, p5) * 0.97 and abs(p1 - p5) / ((p1 + p5) / 2) <= 0.08
                    and abs(p2 - p4) / ((p2 + p4) / 2) <= 0.06):
                continue
            up = True
            j = None
            for x in range(i5 + 1, T + 1):
                if B[x]["c"] > p4 + slope * (x - i4):
                    j = x
                    break
            kind, d = "頭肩底", "bull"
        else:                                    # 頭肩頂：H L H(頭) L H
            if not (p3 > max(p1, p5) * 1.03 and abs(p1 - p5) / ((p1 + p5) / 2) <= 0.08
                    and abs(p2 - p4) / ((p2 + p4) / 2) <= 0.06):
                continue
            up = False
            j = None
            for x in range(i5 + 1, T + 1):
                if B[x]["c"] < p4 + slope * (x - i4):
                    j = x
                    break
            kind, d = "頭肩頂", "bear"
        c = B[T]["c"]
        # 成形後頭被破（頭肩底：收盤跌破頭的低點；頭肩頂：收盤突破頭的高點）→ 形態作廢
        if any((B[x]["c"] < p3) if up else (B[x]["c"] > p3) for x in range(i5 + 1, T + 1)):
            out.append({"kind": kind, "dir": d, "status": "failed", "day": None, "neck": round(neck_T, 2),
                        "pts": [[i, p] for i, p, _ in seg]})
            continue
        if j is not None:
            day = T - j + 1
            failed = (up and c < neck_T * 0.98) or ((not up) and c > neck_T * 1.02)
            st = "failed" if failed else ("confirmed" if day <= BREAK_WINDOW else "old")
        else:
            day = None
            near = (up and c >= neck_T * 0.97) or ((not up) and c <= neck_T * 1.03)
            st = "near" if near else "forming"
        out.append({"kind": kind, "dir": d, "status": st, "day": day, "neck": round(neck_T, 2),
                    "pts": [[i, p] for i, p, _ in seg]})
    return out


# ───────────────────────── V 形底 / V 形頂 ─────────────────────────
def v_shape(B, T):
    out = []
    a = max(0, T - 14)
    lo_i = min(range(a, T + 1), key=lambda i: B[i]["l"])
    hi_i = max(range(a, T + 1), key=lambda i: B[i]["h"])
    # V 形底
    if lo_i < T:
        s = max(0, lo_i - 15)
        top_i = max(range(s, lo_i + 1), key=lambda i: B[i]["h"])
        rb = lambda t: (B[T]["c"] - B[lo_i]["l"]) / (B[t]["h"] - B[lo_i]["l"]) if B[t]["h"] > B[lo_i]["l"] else 0
        if not (lo_i - top_i <= 12 and rb(top_i) >= 0.5):
            # 原本的高點太遠或反彈不到一半：往回找「之後到低點都沒有更高」的高點，從最遠的試起，
            # 第一個跌幅 ≥15%、反彈過半、左腳 ≥3 根的就當 V 的起點（例：2454、2313 的 10 月下旬急跌）
            run, cand = -1, []
            for i in range(lo_i - 1, max(0, lo_i - 12) - 1, -1):
                if B[i]["h"] > run:
                    run = B[i]["h"]; cand.append(i)
            for i in reversed(cand):
                if lo_i - i >= 3 and (B[i]["h"] - B[lo_i]["l"]) / B[i]["h"] >= 0.15 and rb(i) >= 0.5:
                    top_i = i
                    break
        drop = (B[top_i]["h"] - B[lo_i]["l"]) / B[top_i]["h"]
        reb = rb(top_i)
        if drop >= 0.15 and lo_i - top_i <= 12 and reb >= 0.5 and T - lo_i <= 15:
            out.append({"kind": "V形底", "dir": "bull", "status": "confirmed" if reb >= 0.5 and T - lo_i <= 10 else "old",
                        "day": T - lo_i + 1, "neck": None,
                        "pts": [[top_i, B[top_i]["h"]], [lo_i, B[lo_i]["l"]], [T, B[T]["c"]]]})
    # V 形頂
    if hi_i < T:
        s = max(0, hi_i - 15)
        bot_i = min(range(s, hi_i + 1), key=lambda i: B[i]["l"])
        rise = (B[hi_i]["h"] - B[bot_i]["l"]) / B[bot_i]["l"]
        fall = (B[hi_i]["h"] - B[T]["c"]) / (B[hi_i]["h"] - B[bot_i]["l"]) if B[hi_i]["h"] > B[bot_i]["l"] else 0
        if rise >= 0.15 and hi_i - bot_i <= 12 and fall >= 0.5 and T - hi_i <= 15:
            out.append({"kind": "V形頂", "dir": "bear", "status": "confirmed" if T - hi_i <= 5 else "old",
                        "day": T - hi_i + 1, "neck": None,
                        "pts": [[bot_i, B[bot_i]["l"]], [hi_i, B[hi_i]["h"]], [T, B[T]["c"]]]})
    return out


# ───────────────────────── 圓弧底 / 圓弧頂 ─────────────────────────
def rounded(B, T):
    out = []
    best = {}
    for W in (40, 60, 80, 100, 120):
        if T - W + 1 < 0:
            continue
        a0 = T - W + 1
        y = [B[i]["c"] for i in range(a0, T + 1)]
        fit = _quad_fit(y)
        if not fit:
            continue
        a, b, c, r2 = fit
        if abs(a) < 1e-9:
            continue
        xv = -b / (2 * a)
        if not (0.3 * W <= xv <= 0.7 * W) or r2 < 0.65 or (W - 1 - xv) < max(8, 0.2 * W):
            continue
        q = max(3, W // 10)
        left = sum(y[:q]) / q
        right = sum(y[-q:]) / q
        ext = min(y) if a > 0 else max(y)
        ext_i = a0 + (y.index(ext))
        if a > 0:                                                  # 圓弧底
            depth = (min(left, right) - ext) / min(left, right)
            broad = sum(1 for v in y if v < ext + 0.5 * (left - ext)) / W
            if depth < 0.08 or broad < 0.25 or right < ext * 1.05:
                continue
            key = "底"
        else:                                                      # 圓弧頂
            depth = (ext - max(left, right)) / ext
            broad = sum(1 for v in y if v > ext - 0.5 * (ext - left)) / W
            if depth < 0.08 or broad < 0.25 or right > ext * 0.95:
                continue
            key = "頂"
        if key not in best or r2 > best[key][0]:
            best[key] = (r2, W, a0, ext_i, left, right, depth, (a, b, c))
    for key, (r2, W, a0, ext_i, left, right, depth, abc) in best.items():
        c = B[T]["c"]
        qa, qb, qc = abc
        curve = [[a0 + k, qa * k * k + qb * k + qc] for k in sorted(set(list(range(0, W, max(1, W // 10))) + [W - 1]))]
        if key == "底":
            rim = left
            st = "confirmed" if c >= rim * 0.97 and T - ext_i >= W * 0.3 else "forming"
            if c >= rim * 0.97:
                # 站上左緣算完成，剛站上 3 日內才標 confirmed
                j = next((x for x in range(ext_i + 1, T + 1) if B[x]["c"] >= rim * 0.97), None)
                d = T - j + 1 if j is not None else None
                st = "confirmed" if d is not None and d <= BREAK_WINDOW else "old"
            else:
                d = None
                st = "near" if c >= rim * 0.9 else "forming"
            out.append({"kind": "圓弧底", "dir": "bull", "status": st, "day": d, "neck": round(rim, 2),
                        "pts": curve, "pivots": [ext_i], "r2": round(r2, 2), "depth": round(depth, 3)})
        else:
            rim = left
            if c <= rim * 1.03:
                j = next((x for x in range(ext_i + 1, T + 1) if B[x]["c"] <= rim * 1.03), None)
                d = T - j + 1 if j is not None else None
                st = "confirmed" if d is not None and d <= BREAK_WINDOW else "old"
            else:
                d = None
                st = "forming"
            out.append({"kind": "圓弧頂", "dir": "bear", "status": st, "day": d, "neck": round(rim, 2),
                        "pts": curve, "pivots": [ext_i], "r2": round(r2, 2), "depth": round(depth, 3)})
    return out


# ───────────────────────── 杯柄 ─────────────────────────
CUP_R2, CUP_HANDLE_FRAC = 0.65, 0.5     # 杯子吻合度下限、柄深上限＝杯深的幾倍（11/29 使用者：華航 2610 肉眼是杯柄但差一點，先做全市場實驗再決定放寬與否）


def cup_handle(B, T):
    if T < 45:
        return []
    lo = max(0, T - 24)
    hi = T - 3
    if hi <= lo:
        return []
    r = max(range(lo, hi + 1), key=lambda i: B[i]["h"])      # 右緣高點（柄頂）
    rim = B[r]["h"]
    best = None
    for W in (30, 45, 60, 80, 100, 120):
        a0 = r - W
        if a0 < 0:
            continue
        y = [B[i]["c"] for i in range(a0, r + 1)]
        fit = _quad_fit(y)
        if not fit:
            continue
        a, b, c, r2 = fit
        if a <= 0 or r2 < CUP_R2:
            continue
        xv = -b / (2 * a)
        if not (0.3 * W <= xv <= 0.7 * W):
            continue
        left_hi_i = max(range(a0, a0 + max(4, W // 5)), key=lambda i: B[i]["h"])
        left_rim = B[left_hi_i]["h"]
        bottom = min(B[i]["l"] for i in range(a0, r + 1))
        depth = (rim - bottom) / rim
        if not (0.12 <= depth <= 0.35) or not (0.92 <= rim / left_rim <= 1.08):
            continue
        if best is None or r2 > best[0]:
            best = (r2, W, a0, left_hi_i, bottom, depth, (a, b, c))
    if not best:
        return []
    r2, W, a0, left_hi_i, bottom, depth, (qa, qb, qc) = best
    handle_low = min(B[i]["l"] for i in range(r + 1, T + 1))
    hdepth = (rim - handle_low) / rim
    if not (0.01 <= hdepth <= min(CUP_HANDLE_FRAC * depth, 0.15)):
        return []
    c = B[T]["c"]
    brk = next((x for x in range(r + 1, T + 1) if B[x]["c"] > rim), None)
    if brk is not None:
        d = T - brk + 1
        st = "confirmed" if d <= BREAK_WINDOW else "old"
        if c < rim * 0.98:
            st = "failed"
    else:
        d = None
        st = "near" if c >= rim * 0.97 else "forming"
    hl = min(range(r + 1, T + 1), key=lambda i: B[i]["l"])
    curve = [[a0 + k, qa * k * k + qb * k + qc] for k in sorted(set(list(range(0, W, max(1, W // 10))) + [W]))]
    return [{"kind": "杯柄", "dir": "bull", "status": st, "day": d, "neck": round(rim, 2),
             "pts": curve + [[r, rim], [hl, B[hl]["l"]]],
             "pivots": [left_hi_i, r, hl],
             "r2": round(r2, 2), "depth": round(depth, 3), "hdepth": round(hdepth, 3)}]


# ───────────────────────── 平底杯（11/29 實驗版，預設不啟用） ─────────────────────────
FLAT_CUP = True           # 11/29 使用者說上線：顯示名仍是「杯柄」（前端、篩選、標籤全沿用），g["flat"]=1 標記是平底杯
FLAT_CUP_HMAX = 0.12      # 柄深絕對上限（2939、4807 柄深 18～19% 排除；2610 為 11.6%）
FLAT_CUP_BASE = 0.4       # 杯底橫向（收盤落在杯底區的頭尾跨度）占杯寬下限


def flat_cup(B, T):
    """平底杯：左右杯緣差 ≤8%、杯深 12～35%、杯底橫向占杯寬 ≥40%、之後小回檔 1%～杯深×0.75（華航 2610 這類杯底平像箱子、圓弧吻合度低的杯柄）。"""
    if T < 45:
        return []
    lo, hi = max(0, T - 24), T - 3
    if hi <= lo:
        return []
    r = max(range(lo, hi + 1), key=lambda i: B[i]["h"])
    rim = B[r]["h"]
    best = None
    for W in (45, 60, 80, 100, 120):
        a0 = r - W
        if a0 < 0:
            continue
        left_i = max(range(a0, a0 + max(4, W // 4)), key=lambda i: B[i]["h"])
        left = B[left_i]["h"]
        if abs(rim / left - 1) > 0.08:
            continue
        bottom = min(B[i]["l"] for i in range(left_i, r + 1))
        depth = (rim - bottom) / rim
        if not (0.12 <= depth <= 0.35):
            continue
        zone = bottom + 0.3 * (min(rim, left) - bottom)
        idx = [i for i in range(left_i, r + 1) if B[i]["c"] <= zone]
        if not idx or (idx[-1] - idx[0] + 1) < FLAT_CUP_BASE * (r - left_i):
            continue
        if len(idx) < 0.5 * (idx[-1] - idx[0] + 1):             # 杯底區內要有一半以上的 K 棒真的在底部
            continue
        sc = (idx[-1] - idx[0] + 1) / (r - left_i)
        if best is None or sc > best[0]:
            best = (sc, left_i, bottom, depth, idx)
    if not best:
        return []
    _, left_i, bottom, depth, idx = best
    handle_low = min(B[i]["l"] for i in range(r + 1, T + 1))
    hdepth = (rim - handle_low) / rim
    if not (0.01 <= hdepth <= min(0.75 * depth, FLAT_CUP_HMAX)):
        return []
    c = B[T]["c"]
    brk = next((x for x in range(r + 1, T + 1) if B[x]["c"] > rim), None)
    if brk is not None:
        d = T - brk + 1
        st = "confirmed" if d <= BREAK_WINDOW else "old"
        if c < rim * 0.98:
            st = "failed"
    else:
        d = None
        st = "near" if c >= rim * 0.97 else "forming"
    hl = min(range(r + 1, T + 1), key=lambda i: B[i]["l"])
    bi = min(range(left_i, r + 1), key=lambda i: B[i]["l"])
    # 圓滑曲線（11/29 使用者嫌折線醜）：兩端是杯緣、中間是平的杯底；y＝杯底＋(杯緣−杯底)×|u|^6，u 由 −1 到 1
    bot = min(B[i]["c"] for i in idx)
    N = 24
    curve = []
    for k in range(N + 1):
        u = 2 * k / N - 1
        top = B[left_i]["h"] + (rim - B[left_i]["h"]) * k / N
        xi = left_i + round((r - left_i) * k / N)
        if not curve or curve[-1][0] != xi:
            curve.append([xi, bot + (top - bot) * abs(u) ** 6])
    pts = curve + [[r, rim], [hl, B[hl]["l"]]]
    return [{"kind": "杯柄", "flat": 1, "dir": "bull", "status": st, "day": d, "neck": round(rim, 2),
             "pts": pts, "pivots": [left_i, r, hl], "depth": round(depth, 3), "hdepth": round(hdepth, 3),
             "base": round((idx[-1] - idx[0] + 1) / (r - left_i), 2)}]


# ───────────────────────── 三角形 / 楔形 ─────────────────────────
def _line(pts):
    """最小平方直線 (slope, intercept)，x 為索引。"""
    n = len(pts)
    sx = sum(x for x, _ in pts); sy = sum(y for _, y in pts)
    sxx = sum(x * x for x, _ in pts); sxy = sum(x * y for x, y in pts)
    den = n * sxx - sx * sx
    if den == 0:
        return 0.0, sy / n
    m = (n * sxy - sx * sy) / den
    return m, (sy - m * sx) / n


def _edge_line(B, piv, T, side, want=0, tol=1):
    """人手畫法：上線連兩個高點、下線連兩個低點（用 K 棒影線尖端），其餘同側轉折點都在線的外側（最多超出 1%），
    影線最多 2 根超出 ≤2%、收盤最多超出 1.5%；優先選「碰到的轉折點多、延伸到最新轉折點（貼著右邊價格）、跨距長」的那一條。
    回傳 (a, b, brk, slope, base)：brk 為第一次收盤明顯站出線外的位置；找不到回傳 None。"""
    sgn = 1 if side == "H" else -1
    px = "h" if side == "H" else "l"
    best = None
    for ai in range(len(piv)):
        for bi in range(ai + 1, len(piv)):
            (i1, _), (i2, _) = piv[ai], piv[bi]
            p1, p2 = B[i1][px], B[i2][px]
            if i2 - i1 < 5:
                continue
            m = (p2 - p1) / (i2 - i1)
            if want and m * want < 0:
                continue                                     # 斜率方向要和原本判斷的形態一致（避免畫成反方向）
            f = lambda x: p1 + m * (x - i1)
            if any(sgn * (B[ii][px] - f(ii)) > 0.01 * tol * f(ii) for ii, _ in piv if ii >= i1):
                continue
            over = [x for x in range(i1, T + 1) if sgn * (B[x][px] - f(x)) > 0.0005 * f(x)]
            if len(over) > 2 * tol or any(sgn * (B[x][px] - f(x)) > 0.02 * tol * f(x) for x in over):
                continue
            brk = next((x for x in range(i2 + 1, T + 1) if sgn * (B[x]["c"] - f(x)) > 0.015 * f(x)), None)
            if any(sgn * (B[x]["c"] - f(x)) > 0.015 * tol * f(x) for x in range(i1, (brk if brk is not None else T + 1)) ):
                continue
            touches = sum(1 for ii, _ in piv if ii >= i1 and abs(B[ii][px] - f(ii)) <= 0.015 * f(ii))
            score = (touches, i2, i2 - i1)
            if best is None or score > best[0]:
                best = (score, (i1, p1), (i2, p2), brk, m, p1 - m * i1)
    if best is None:
        return None
    return best[1], best[2], best[3], best[4], best[5]


def _hugs_recent(B, T, up_T, lo_T):
    """上線在最新一根的價位不能比近 10 根最高價高出 10% 以上；下線不能比近 10 根最低價低 10% 以上（線要貼著價格）。"""
    hi10 = max(B[i]["h"] for i in range(max(0, T - 9), T + 1))
    lo10 = min(B[i]["l"] for i in range(max(0, T - 9), T + 1))
    return up_T <= hi10 * 1.10 and lo_T >= lo10 * 0.90


def _triangles_core(B, T):
    """形態的有無、種類沿用舊判斷（最小平方擬合，使用者確認過的案例不變）；
    畫出來的上下兩條線改成「貼著影線尖端」的人手畫法，並用這兩條線重新判斷接近／突破狀態；
    找不到合格的貼邊線時，保留舊線。"""
    r = triangles_old(B, T)
    if not r:
        return r
    g = r[0]
    a = max(0, T - 70)
    P = zigzag(B, a, T, 0.04)
    H = [(i, p) for i, p, t in P if t == "H" and i >= T - 60][-4:]
    L = [(i, p) for i, p, t in P if t == "L" and i >= T - 60][-4:]
    ol = g["lines"]
    sg = lambda ln: 0 if abs(ln[3] - ln[1]) < 1e-9 else (1 if ln[3] > ln[1] else -1)
    up = lo = None
    for tol in (1, 2, 3):                                    # 先用嚴格條件；找不到再逐步放寬（價格走勢不規則時）
        up = _edge_line(B, H, T, "H", sg(ol[0]), tol)
        lo = _edge_line(B, L, T, "L", sg(ol[1]), tol)
        if up and lo:
            break
    if not up or not lo:
        g["fit"] = "ls"
        if not _hugs_recent(B, T, g["lines"][0][3], g["lines"][1][3]):
            return []
        return r
    (ua, ub, ubrk, mh, bh), (la, lb, lbrk, ml, bl) = up, lo
    i0 = max(ua[0], la[0])
    gap0 = (mh * i0 + bh) - (ml * i0 + bl)
    gapT = (mh * T + bh) - (ml * T + bl)
    if gap0 <= 0 or gapT <= 0:                              # 兩線交叉：不合理，保留舊線
        g["fit"] = "ls"
        return r
    up_T, lo_T = mh * T + bh, ml * T + bl
    c = B[T]["c"]
    if not _hugs_recent(B, T, up_T, lo_T):                   # 11/14 使用者（1201）：兩線在最新一根離近 10 根價格太遠，不像楔形／三角形，不標
        return []
    up_brk = next((x for x in range(T - 2, T + 1) if B[x]["c"] > mh * x + bh), None)
    dn_brk = next((x for x in range(T - 2, T + 1) if B[x]["c"] < ml * x + bl), None)
    base_dir = {"上升三角形": "bull", "下降三角形": "bear", "上升楔形": "bear", "下降楔形": "bull"}.get(g["kind"], "neutral")
    st, day, d = "forming", None, base_dir
    stale = (ubrk is not None and ubrk < T - 2) or (lbrk is not None and lbrk < T - 2)
    if stale and up_brk is None and dn_brk is None:
        st = "old"
    elif up_brk is not None:
        st, day, d = "confirmed", T - up_brk + 1, "bull"
    elif dn_brk is not None:
        st, day, d = "confirmed", T - dn_brk + 1, "bear"
    elif c >= up_T * 0.97 or c <= lo_T * 1.03:
        st = "near"
    # 11/14 使用者同意：接近／突破狀態改用畫出來的這兩條線判斷（圖和字要一致）
    g.update(fit="edge", status=st, day=day, dir=d,
             lines=[[ua[0], mh * ua[0] + bh, T, up_T], [la[0], ml * la[0] + bl, T, lo_T]])
    return r


def triangles(B, T):
    r = _triangles_core(B, T)
    if r and r[0]["kind"] == "上升楔形":
        g = r[0]
        start_mid = (g["lines"][0][1] + g["lines"][1][1]) / 2     # 兩線起點的中間價
        if B[T]["c"] <= start_mid:                                  # 11/14 使用者（1201）：整體往右上才算上升楔形
            return []
    return r


def triangles_old(B, T):
    a = max(0, T - 70)
    P = zigzag(B, a, T, 0.04)
    H = [(i, p) for i, p, t in P if t == "H" and i >= T - 60]
    L = [(i, p) for i, p, t in P if t == "L" and i >= T - 60]
    if len(H) < 2 or len(L) < 2 or len(H) + len(L) < 5:
        return []
    H, L = H[-4:], L[-4:]
    if max(H[-1][0], L[-1][0]) < T - 12 or min(H[0][0], L[0][0]) > T - 20:
        return []
    mh, bh = _line(H)
    ml, bl = _line(L)
    mean = sum(p for _, p in H + L) / len(H + L)
    su, sl = mh / mean * 100, ml / mean * 100            # %/根
    i0 = min(H[0][0], L[0][0])
    gap0 = (mh * i0 + bh) - (ml * i0 + bl)
    gapT = (mh * T + bh) - (ml * T + bl)
    if gap0 <= 0 or gapT <= 0 or gapT > gap0 * 0.8:       # 必須收斂
        return []
    up_T, lo_T = mh * T + bh, ml * T + bl
    kind = None
    if su <= -0.05 and sl >= 0.05:
        kind, d = "對稱三角形", "neutral"
    elif abs(su) < 0.05 and sl >= 0.05:
        kind, d = "上升三角形", "bull"
    elif su <= -0.05 and abs(sl) < 0.05:
        kind, d = "下降三角形", "bear"
    elif su > 0.03 and sl > 0.03 and sl > su:
        kind, d = "上升楔形", "bear"
    elif su < -0.03 and sl < -0.03 and su < sl:
        kind, d = "下降楔形", "bull"
    if not kind:
        return []
    c = B[T]["c"]
    up_brk = next((x for x in range(T - 2, T + 1) if B[x]["c"] > mh * x + bh), None)
    dn_brk = next((x for x in range(T - 2, T + 1) if B[x]["c"] < ml * x + bl), None)
    st, day = "forming", None
    if up_brk is not None:
        st, day = "confirmed", T - up_brk + 1
        d2 = "bull"
    elif dn_brk is not None:
        st, day = "confirmed", T - dn_brk + 1
        d2 = "bear"
    else:
        d2 = d
        if c >= up_T * 0.97 or c <= lo_T * 1.03:
            st = "near"
    return [{"kind": kind, "dir": d2, "status": st, "day": day, "neck": None,
             "pts": [[i, p] for i, p in sorted(H + L)],
             "lines": [[i0, mh * i0 + bh, T, up_T], [i0, ml * i0 + bl, T, lo_T]]}]


# ───────────────────────── 島型反轉 ─────────────────────────
def island(B, T):
    """島型反轉（參考 Titan FX 說明）：
    - 先向一個方向跳空，橫向整理形成「島嶼」，再向相反方向跳空；兩個缺口之間沒有價格重疊（島嶼被孤立）。
    - 頂部：向上跳空 → 島嶼 → 向下跳空（先前為上升趨勢），為賣出訊號；底部相反，為買入訊號。
    - 確認：第二個缺口之後價格要穩定在島嶼之外；回到島嶼內即視為失敗。
    - 成交量放大（缺口當天量 ≥ 前 20 日均量 1.5 倍）可靠度較高。
    - 停損參考：頂部放島嶼高點之上，底部放島嶼低點之下。回傳最近一個。"""
    out = []
    GAP = 0.005
    for a in range(max(21, T - 40), T):
        pre = B[a - 1]
        base = B[max(a - 9, 0)]["c"]
        v20 = sum(B[i]["v"] for i in range(a - 20, a)) / 20 or 1
        # ── 頂部：向上跳空
        if B[a]["l"] > pre["h"] * (1 + GAP) and pre["c"] > base * 1.05:
            for b in range(a + 1, min(T, a + 15) + 1):
                isl_low = min(B[i]["l"] for i in range(a, b))
                if isl_low <= pre["h"]:
                    break
                if B[b]["h"] < isl_low * (1 - GAP) and B[b]["h"] < B[b - 1]["l"]:
                    hi = max(B[i]["h"] for i in range(a, b))
                    held = all(B[i]["c"] < isl_low for i in range(b, T + 1))      # 之後仍在島嶼之下
                    out.append({"kind": "島型反轉頂", "dir": "bear", "a": a, "b": b, "hi": hi, "lo": isl_low, "stop": hi,
                                "held": held, "volup": max(B[a]["v"], B[b]["v"]) >= 1.5 * v20})
                    break
        # ── 底部：向下跳空
        if B[a]["h"] < pre["l"] * (1 - GAP) and pre["c"] < base * 0.95:
            for b in range(a + 1, min(T, a + 15) + 1):
                isl_hi = max(B[i]["h"] for i in range(a, b))
                if isl_hi >= pre["l"]:
                    break
                if B[b]["l"] > isl_hi * (1 + GAP) and B[b]["l"] > B[b - 1]["h"]:
                    lo = min(B[i]["l"] for i in range(a, b))
                    held = all(B[i]["c"] > isl_hi for i in range(b, T + 1))       # 之後仍在島嶼之上
                    out.append({"kind": "島型反轉底", "dir": "bull", "a": a, "b": b, "hi": isl_hi, "lo": lo, "stop": lo,
                                "held": held, "volup": max(B[a]["v"], B[b]["v"]) >= 1.5 * v20})
                    break
    res = []
    for kind in ("島型反轉頂", "島型反轉底"):
        c = [x for x in out if x["kind"] == kind]
        if not c:
            continue
        x = max(c, key=lambda z: z["b"])
        day = T - x["b"] + 1
        n_isl = x["b"] - x["a"]
        # 11/15 使用者：守在島外就標 10 天（ISL_TAG）；之後到第 30 天只畫在 K 線圖上（hist，不加標籤、不改型態）；跌回島內＝失敗
        status = "failed" if not x["held"] else "confirmed" if day <= ISL_TAG else "hist" if day <= ISL_DRAW else "old"
        # 單日島嶼若沒有量能確認，只標示、不改變四種型態
        kind_out = kind if (n_isl >= 2 or x["volup"]) else "單日" + kind
        res.append({"kind": kind_out, "dir": x["dir"], "status": status, "day": day, "neck": None,
                    "pts": [[x["a"], x["hi"]], [x["b"] - 1, x["hi"]]],
                    "rect": [x["a"], x["b"] - 1, x["hi"], x["lo"]], "stop": x["stop"], "volup": x["volup"]})
    return res


# ───────────────────────── 總入口 ─────────────────────────
def detect_geometry(B, T):
    res = []
    if T < 30:
        return res
    a = max(0, T - 150)
    for pct in (0.06, 0.10):
        P = zigzag(B, a, T, pct)
        res += double_bottom_top(B, T, P)
        res += head_shoulders(B, T, P)
    res += v_shape(B, T)
    res += rounded(B, T)
    res += cup_handle(B, T)
    if FLAT_CUP:
        res += flat_cup(B, T)
    res += triangles(B, T)
    res += island(B, T)
    # 去重（同形態保留最近、狀態較新的一個）
    uniq = {}
    for r in res:
        k = r["kind"]
        key = lambda x: x.get("key_i", x["pts"][-1][0])
        if k not in uniq or (RANK.get(r["status"], 5), -key(r)) < (RANK.get(uniq[k]["status"], 5), -key(uniq[k])):
            uniq[k] = r
    # 雙重底、雙重頂若用到同一段波段點（W 和 M 疊在一起），只留比較新的那個
    if uniq.get("雙重底") and uniq.get("雙重底（不對稱）"):
        uniq.pop("雙重底（不對稱）")                     # 有標準的就不要再畫不對稱的
    db, dt = uniq.get("雙重底") or uniq.get("雙重底（不對稱）"), uniq.get("雙重頂")
    if db and dt and set(map(tuple, db["pts"])) & set(map(tuple, dt["pts"])):
        uniq.pop("雙重頂" if db["key_i"] >= dt["key_i"] else db["kind"])
    return resolve_conflicts(list(uniq.values()), T)


RANK = {"confirmed": 0, "near": 1, "forming": 2, "hist": 2.8, "old": 3, "failed": 4}


def resolve_conflicts(gs, T):
    """不同形態打架時只留一個（11/14 使用者定）：
    兩個形態最多共用 1 個轉折點（前一個的結尾＝後一個的開頭）就都留；共用 2 個以上、或時間重疊超過較短者的一半 → 只留較重要的。
    重要性：已突破 > 接近突破 > 成形中 > 舊的／失敗；同級留比較完整的、再來比較新的。回傳依重要性排序。"""
    def piv(g):                                   # 圓弧、杯柄的曲線取樣點不算轉折點，只算極值／左右緣／柄
        return set(g["pivots"]) - {T} if g.get("pivots") else {i for i, _ in g["pts"] if i != T}
    def span(g):
        idx = [i for i, _ in g["pts"]] + (list(g["rect"][:2]) if g.get("rect") else [])
        return min(idx), max(idx)
    def run(gs):
        # 同級：比較完整的（轉折點多，例：W 包含後半段的 V）優先，再來比較新的
        def rk(g):
            # V 形底放寬到 10 天顯示後，超過 5 天的 V 只算「成形中」之下的等級，不蓋過其他形態（TSM 固定檢查）
            if g["kind"] == "V形底" and g["status"] == "confirmed" and g.get("day", 0) > 6:
                return 2.5
            if "島型" in g["kind"] and g["status"] == "confirmed" and g.get("day", 0) > 3:     # 11/17 Fable 審查：島型第 4～10 天只加標籤，打架時也不蓋過其他形態
                return 2.5
            return RANK.get(g["status"], 5)
        has_hs = any("頭肩" in h["kind"] for h in gs)          # 11/29 平底杯同級優先，但不去擠掉頭肩
        order = sorted(gs, key=lambda g: (rk(g), 0 if g.get("flat") and not has_hs else 1, -len(piv(g)), -g.get("key_i", max(i for i, _ in g["pts"]))))
        keep = []
        for g in order:
            a0, a1 = span(g)
            ok = True
            for h in keep:
                b0, b1 = span(h)
                ov = max(0, min(a1, b1) - max(a0, b0))
                if len(piv(g) & piv(h)) > 1 or ov > 0.5 * max(1, min(a1 - a0, b1 - b0)):
                    ok = False
                    break
            if ok:
                keep.append(g)
        return keep

    # 11/29 使用者（長榮航太 2645）：V 形底的轉折點完全包含在成立中（已突破／接近／成形中）的 W 雙重底裡＝V 只是 W 的後半段，W 才是完整結構，只留 W（不論 V 的狀態較高）。
    # 但只在 W 打架後真的留得下來時才拿掉 V（否則 W 被別的形態擠掉，V 又被誤拿掉，兩個都沒了）
    sub = [g for g in gs if g["kind"] == "V形底" and any(h is not g and h["kind"] in ("雙重底", "雙重底（不對稱）") and h["status"] in ("confirmed", "near", "forming") and piv(g) <= piv(h) for h in gs)]
    if sub:
        k2 = run([g for g in gs if g not in sub])
        gone = [g for g in sub if any(h["kind"] in ("雙重底", "雙重底（不對稱）") and piv(g) <= piv(h) for h in k2)]
        if gone:
            return run([g for g in gs if g not in gone])
    return run(gs)


# ───────────────────────── K 線短線反轉 ─────────────────────────
def _parts(b):
    body = abs(b["c"] - b["o"])
    rng = b["h"] - b["l"]
    up = b["h"] - max(b["o"], b["c"])
    lo = min(b["o"], b["c"]) - b["l"]
    return body, rng, up, lo


def candle_patterns(B, T):
    """回傳 [(名稱, 'bull'|'bear')]，皆為「最後一根」完成的形態。台股紅 K = 收>開。"""
    out = []
    if T < 6:
        return out
    b0, b1 = B[T], B[T - 1]
    body, rng, up, lo = _parts(b0)
    if rng <= 0:
        return out
    down_trend = B[T - 1]["c"] < B[T - 6]["c"] * 0.97
    up_trend = B[T - 1]["c"] > B[T - 6]["c"] * 1.03
    small = rng / b0["c"] >= 0.012
    # 傘形線（錘子）
    if small and body <= 0.35 * rng and lo >= 2 * max(body, 1e-9) and up <= 0.25 * rng:
        if down_trend:
            out.append(("傘形線", "bull"))
    # 倒錘子 / 流星線
    if small and body <= 0.35 * rng and up >= 2 * max(body, 1e-9) and lo <= 0.25 * rng:
        if down_trend:
            out.append(("倒錘子線", "bull"))
        elif up_trend:
            out.append(("流星線", "bear"))
    pb, prng, _, _ = _parts(b1)
    p_red, p_black = b1["c"] > b1["o"], b1["c"] < b1["o"]
    red, black = b0["c"] > b0["o"], b0["c"] < b0["o"]
    big_p = pb / b1["c"] >= 0.01
    # 吞沒
    if big_p and red and p_black and b0["o"] <= b1["c"] and b0["c"] >= b1["o"] and down_trend:
        out.append(("多頭吞沒", "bull"))
    if big_p and black and p_red and b0["o"] >= b1["c"] and b0["c"] <= b1["o"] and up_trend:
        out.append(("空頭吞沒", "bear"))
    # 刺透 / 烏雲蓋頂
    mid = (b1["o"] + b1["c"]) / 2
    if big_p and p_black and red and b0["o"] < b1["c"] and mid < b0["c"] < b1["o"] and down_trend:
        out.append(("刺透形態", "bull"))
    if big_p and p_red and black and b0["o"] > b1["c"] and b1["o"] < b0["c"] < mid and up_trend:
        out.append(("烏雲蓋頂", "bear"))
    # 啟明星 / 黃昏星（三根）
    b2 = B[T - 2]
    b2body = abs(b2["c"] - b2["o"])
    if T >= 7 and b2body / b2["c"] >= 0.01:
        mid2 = (b2["o"] + b2["c"]) / 2
        small1 = pb <= 0.4 * b2body
        if b2["c"] < b2["o"] and small1 and max(b1["o"], b1["c"]) <= b2["c"] * 1.005 and red and b0["c"] > mid2 \
                and B[T - 2]["c"] < B[T - 7]["c"] * 0.97:
            out.append(("啟明星", "bull"))
        if b2["c"] > b2["o"] and small1 and min(b1["o"], b1["c"]) >= b2["c"] * 0.995 and black and b0["c"] < mid2 \
                and B[T - 2]["c"] > B[T - 7]["c"] * 1.03:
            out.append(("黃昏星", "bear"))
        # 三隻烏鴉
        b3 = B[T - 2]
        if all(B[i]["c"] < B[i]["o"] and abs(B[i]["c"] - B[i]["o"]) / B[i]["c"] >= 0.01 for i in (T - 2, T - 1, T)) \
                and B[T]["c"] < B[T - 1]["c"] < B[T - 2]["c"] and up_trend:
            out.append(("三隻烏鴉", "bear"))
    return out


# ───────────────────────── 止跌反彈 ─────────────────────────
def rebound(B, T):
    """近期下跌後，在谷底止跌反彈。回傳 dict 或 None。"""
    if T < 25:
        return None
    a = T - 19
    low20 = min(B[i]["l"] for i in range(a, T + 1))
    lo_i = max(i for i in range(a, T + 1) if B[i]["l"] == low20)
    if lo_i < T - 2:                                   # 谷底必須是最近 3 天內形成
        return None
    peak = max(B[i]["h"] for i in range(a, lo_i + 1))
    drop = (peak - low20) / peak
    if drop < 0.10:
        return None
    c, o, h, l = B[T]["c"], B[T]["o"], B[T]["h"], B[T]["l"]
    prev_c = B[T - 1]["c"]
    bounce = (c - low20) / low20
    pos = (c - l) / (h - l) if h > l else 0.5
    # 今天要「收在近期谷底之上明顯的位置」且比昨天強
    if not (c > prev_c and bounce >= 0.02 and (c > o or pos >= 0.6)):
        return None
    vol5 = sum(B[i]["v"] for i in range(T - 5, T)) / 5
    cp = [n for n, d in candle_patterns(B, T) if d == "bull"]
    score = 0
    score += 1 if c > o else 0
    score += 1 if cp else 0
    score += 1 if vol5 and B[T]["v"] >= 1.2 * vol5 else 0
    score += 1 if c > B[T - 1]["h"] else 0               # 收復昨日高點
    return {"low": low20, "low_idx": lo_i, "drop": round(drop * 100, 1), "bounce": round(bounce * 100, 1),
            "pattern": cp, "vol_ratio": round(B[T]["v"] / vol5, 2) if vol5 else None, "score": score}


# ───────────────────────── 趨勢通道（上升／下降，日K；獨立欄位，不進 resolve_conflicts）─────────────────────────
# 規格：docs/topics/patterns.md 最後一條（11/21 Opus 審查＋使用者同意）
def _pct(a, q):
    b = sorted(a)
    k = (len(b) - 1) * q
    f = int(k)
    return b[f] + (b[min(f + 1, len(b) - 1)] - b[f]) * (k - f)


def _touches(vals, ref, tol, gap=3):
    """連續碰觸算一次（相隔 ≥gap 根才算新的一次）；回傳碰觸的索引。"""
    out = []
    for i, (v, r) in enumerate(zip(vals, ref)):
        if abs(v - r) <= tol[i]:
            if not out or i - out[-1] >= gap:
                out.append(i)
    return out


def _chan_fit(B, e, L, T):
    """以 e 為終點、長度 L 的視窗找通道；不成立回傳 None。回傳 dict（索引為整段 B 的索引）。"""
    s = e - L + 1
    if s < 0:
        return None
    h = [B[i]["h"] for i in range(s, e + 1)]
    l = [B[i]["l"] for i in range(s, e + 1)]
    c = [B[i]["c"] for i in range(s, e + 1)]
    mid = [(a + b) / 2 for a, b in zip(h, l)]
    avg = sum(c) / L
    if avg <= 0:
        return None
    # 先用便宜的條件擋掉大部分視窗：中線漲跌幅太小的不看（通道全程＝中線漲跌＋通道寬度，要 ≥25%，寬度最多 45%）
    m, b0 = _line(list(enumerate(mid)))
    move = abs(m) * (L - 1) / avg
    if move < 0.08:
        return None
    my = sum(mid) / L
    sst = sum((v - my) ** 2 for v in mid)
    if sst <= 0:
        return None
    sse = sum((v - (m * i + b0)) ** 2 for i, v in enumerate(mid))
    r2 = 1 - sse / sst
    if r2 < 0.6:
        return None
    sign = 1 if m > 0 else -1
    # 轉折高點：左右 2 根內最高，只用 T-2 以前
    ph = [i for i in range(2, L - 2) if h[i] == max(h[i - 2:i + 3]) and s + i <= T - 2]
    if len(ph) < 2:
        return None
    best = None
    for a_ in range(len(ph)):
        for b_ in range(a_ + 1, len(ph)):
            i, j = ph[a_], ph[b_]
            if j - i < L / 4:
                continue
            sl = (h[j] - h[i]) / (j - i)
            if sl * sign <= 0:
                continue
            up0 = h[i] - sl * i                                   # 上線截距：y = sl*x + up0
            over = sum(1 for k in range(L) if h[k] > (sl * k + up0) * 1.02)
            if over > 0.075 * L:
                continue
            lo0 = _pct([l[k] - sl * k for k in range(L)], 0.15)   # 下線平行：去趨勢後低點的第 15 百分位
            wid = (up0 - lo0) / avg
            if not (0.04 <= wid <= 0.45):
                continue
            strict = move >= 2.0 * wid and move + wid >= 0.15
            if not strict:
                # 11/21 使用者畫的 2886：斜率小、通道寬（中線漲跌只有寬度的 0.8～2 倍）。這種「寬通道」要走更嚴的路線，
                # 避免把斜斜的箱型盤整誤判：上線完全不能被超出、下線包住全部低點、漲跌夠大、碰觸要多且早晚都有
                if over > 0:
                    continue
                lo0 = min(l[k] - sl * k for k in range(L))
                wid = (up0 - lo0) / avg
                if not (0.04 <= wid <= 0.45) or move < 0.8 * wid or move + wid < 0.20:
                    continue
            upv = [sl * k + up0 for k in range(L)]
            lov = [sl * k + lo0 for k in range(L)]
            tol = [min(0.02 * upv[k], 0.2 * (upv[k] - lov[k])) for k in range(L)]
            tu = _touches(h, upv, tol)
            tl = _touches(l, lov, tol)
            if len(tu) < 3 or len(tl) < 3:
                continue
            allt = tu + tl
            if max(allt) - min(allt) < 0.6 * L:
                continue
            if not strict:
                under = sum(1 for k in range(L) if l[k] < lov[k] * 0.98)
                if under > 0 or len(tu) + len(tl) < 12 or min(len(tu), len(tl)) < 5 or r2 < 0.65:
                    continue
                if max(tu) - min(tu) < 0.5 * L or max(tl) - min(tl) < 0.5 * L:
                    continue
            key = (len(tu) + len(tl), r2, L)
            if best is None or key > best["key"]:
                best = {"key": key, "sl": sl, "up0": up0, "lo0": lo0, "s": s, "e": e, "L": L, "wid": wid, "move": move,
                        "r2": r2, "tu": [s + t for t in tu], "tl": [s + t for t in tl], "dir": sign, "relax": not strict}
    return best


def _chan_cands(B, T):
    cands = []
    for k in range(0, 4):                                   # 視窗終點可以比最新一根早 0～3 根（那幾根是出界）
        e = T - k
        for L in range(10, 101):
            f = _chan_fit(B, e, L, T)
            if not f:
                continue
            sl, up0, lo0, s = f["sl"], f["up0"], f["lo0"], f["s"]
            at = lambda i: (sl * (i - s) + up0, sl * (i - s) + lo0)
            if k == 0:
                up, lo = at(T)
                if not (lo * 0.99 <= B[T]["c"] <= up * 1.01):
                    continue
                status, side = "inchan", 0
            else:
                sides = set()
                for i in range(e + 1, T + 1):
                    up, lo = at(i)
                    sides.add(1 if B[i]["c"] > up * 1.01 else -1 if B[i]["c"] < lo * 0.99 else 0)
                if len(sides) != 1 or 0 in sides:
                    continue
                status, side = "break", sides.pop()
            f["status"], f["side"], f["k"] = status, side, k
            cands.append(f)
    return cands


def _chan_out(B, T, f, label):
    s, sl, up0, lo0 = f["s"], f["sl"], f["up0"], f["lo0"]
    uT, lT = sl * (T - s) + up0, sl * (T - s) + lo0
    pos = (B[T]["c"] - lT) / (uT - lT) if uT > lT else 0.5
    up_dir = f["dir"] > 0
    return {"kind": "上升趨勢通道" if up_dir else "下降趨勢通道", "dir": "bull" if up_dir else "bear",
            "status": f["status"], "day": f["k"], "neck": None, "stop": None, "volup": False,
            "pts": [(i, B[i]["h"]) for i in f["tu"][-2:]],
            "lines": [(s, up0, T, uT), (s, lo0, T, lT)],
            "L": f["L"], "width": round(f["wid"] * 100, 1), "move": round(f["move"] * 100, 1), "r2": round(f["r2"], 2),
            "pos": round(pos, 2), "acc": 1 if f["side"] == f["dir"] else 0,
            "last_touch": max(f["tu"] + f["tl"]), "side": f["side"], "which": label}


def detect_channels(B, T):
    """回傳 0～2 個通道：「長」＝碰觸次數最多的；「短」＝貼合度（R²）和最好的差 0.03 以內裡最短的（11/21 使用者：2412 人手畫的是最近一小段）。
    兩個差不多（長度差 <10 根）就只回一個。
    11/21 使用者畫的 2886（斜率小的寬通道）：正常通道沒有「長」時，改用「寬通道」（`relax`，且收盤在通道內）當長；
    同一組線取最短視窗（線從趨勢起點畫起）；「長」是寬通道而「短」已出界時不顯示「短」。"""
    if T < 30:
        return []
    cands = _chan_cands(B, T)
    if not cands:
        return []
    norm = [c for c in cands if not c.get("relax")]
    strict = [c for c in norm if c["move"] >= 2.5 * c["wid"] and c["move"] + c["wid"] >= 0.25]     # 「長」維持原規格；「短」才用放寬的條件
    rel = [c for c in cands if c.get("relax") and c["status"] == "inchan"]
    if strict:
        lg = max(strict, key=lambda c: (c["key"], -c["k"]))
    elif rel:
        lg = max(rel, key=lambda c: (c["L"], c["key"]))            # 寬通道：取最長（從趨勢起點包住整段）
        same = lambda c: (round(c["sl"], 6), round(c["sl"] * (T - c["s"]) + c["up0"], 4), round(c["sl"] * (T - c["s"]) + c["lo0"], 4))
        lg = min((c for c in rel if same(c) == same(lg)), key=lambda c: c["L"])
    else:
        lg = None
    if not norm:
        return [_chan_out(B, T, lg, "長")] if lg else []
    top = max(c["r2"] for c in norm)
    sh = min((c for c in norm if c["r2"] >= top - 0.03), key=lambda c: (c["L"], -c["key"][0], c["k"]))
    if lg is None:
        return [_chan_out(B, T, sh, "短")]
    out = [_chan_out(B, T, lg, "長")]
    if lg["L"] - sh["L"] >= 10 and sh["dir"] == lg["dir"] and not (lg.get("relax") and sh["status"] != "inchan"):
        out.append(_chan_out(B, T, sh, "短"))
    return out


def detect_channel(B, T):
    r = detect_channels(B, T)
    return r[0] if r else None


def _old_detect_channel(B, T):
    """（舊版，只留參考）"""
    if T < 30:
        return None
    best = None
    for k in range(0, 4):                                   # 視窗終點可以比最新一根早 0～3 根（那幾根是出界）
        e = T - k
        for L in range(10, 101):
            f = _chan_fit(B, e, L, T)
            if not f:
                continue
            sl, up0, lo0, s = f["sl"], f["up0"], f["lo0"], f["s"]
            at = lambda i: (sl * (i - s) + up0, sl * (i - s) + lo0)
            if k == 0:
                up, lo = at(T)
                if not (lo * 0.99 <= B[T]["c"] <= up * 1.01):
                    continue
                status, side = "inchan", 0
            else:
                sides = set()
                for i in range(e + 1, T + 1):
                    up, lo = at(i)
                    sides.add(1 if B[i]["c"] > up * 1.01 else -1 if B[i]["c"] < lo * 0.99 else 0)
                if len(sides) != 1 or 0 in sides:
                    continue
                status, side = "break", sides.pop()
            f["status"], f["side"], f["k"] = status, side, k
            if best is None or (f["key"], -k) > (best["key"], -best["k"]):
                best = f
    if not best:
        return None
    f = best
    s, sl, up0, lo0 = f["s"], f["sl"], f["up0"], f["lo0"]
    uT, lT = sl * (T - s) + up0, sl * (T - s) + lo0
    pos = (B[T]["c"] - lT) / (uT - lT) if uT > lT else 0.5
    up_dir = f["dir"] > 0
    return {"kind": "上升趨勢通道" if up_dir else "下降趨勢通道", "dir": "bull" if up_dir else "bear",
            "status": f["status"], "day": f["k"], "neck": None, "stop": None, "volup": False,
            "pts": [(i, B[i]["h"]) for i in f["tu"][-2:]],
            "lines": [(s, up0, T, uT), (s, lo0, T, lT)],
            "L": f["L"], "width": round(f["wid"] * 100, 1), "move": round(f["move"] * 100, 1), "r2": round(f["r2"], 2),
            "pos": round(pos, 2), "acc": 1 if f["side"] == f["dir"] else 0,
            "last_touch": max(f["tu"] + f["tl"]), "side": f["side"]}
