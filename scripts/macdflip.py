"""日 MACD 剛翻紅（12/3 使用者要求）。算法與前端 K 線圖 calcMACD 相同：EMA12／EMA26、DIF、DEA＝DIF 的 EMA9、柱＝DIF−DEA（不乘 2），EMA 起始值＝第一根收盤。
剛翻紅＝柱最近 3 個交易日內由 ≤0 轉 >0，翻紅前 5 天柱都 ≤0（避免零軸附近來回抖動天天上榜），且翻紅後到今天柱一直 >0。
資料不足 60 根回傳 None。"""


def _ema(a, n):
    k = 2.0 / (n + 1)
    out, p = [], None
    for v in a:
        p = v if p is None else v * k + p * (1 - k)
        out.append(p)
    return out


def macd_hist(closes):
    e12, e26 = _ema(closes, 12), _ema(closes, 26)
    dif = [a - b for a, b in zip(e12, e26)]
    dea = _ema(dif, 9)
    return dif, [d - e for d, e in zip(dif, dea)]


def macd_flip(closes, vols=None, a20=None):
    """回傳 [翻紅第幾天(1~3), DIF 在零軸上(1)/下(0), 今日量÷前20日均量(1位小數，沒資料 None), 站上20日線(1/0/None)]；不符合回 None"""
    n = len(closes)
    if n < 60:
        return None
    dif, h = macd_hist(closes)
    T = n - 1
    if h[T] <= 0:
        return None
    k = T
    while k > 0 and h[k - 1] > 0:
        k -= 1
    if T - k + 1 > 3 or k < 6:
        return None                        # 已翻紅超過 3 天，或前面不夠 5 天可檢查
    if any(h[i] > 0 for i in range(k - 5, k)):
        return None                        # 翻紅前 5 天柱要都 ≤0
    vr = None
    if vols and len(vols) >= 21:
        base = sum(vols[T - 20:T]) / 20.0
        vr = round(vols[T] / base, 1) if base > 0 else None
    return [T - k + 1, 1 if dif[T] > 0 else 0, vr, a20]
