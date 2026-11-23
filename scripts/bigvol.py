"""大量 K 棒（11/23 使用者＋Opus 顧問）：近 N 根內「近 60 根成交量排前 5、且 ≥ 前 20 根均量 1.5 倍」的 K 棒，取量最大那根（同量取較近）。
大量高＝該 K 棒最高價、大量低＝最低價、大量中值＝兩者平均。收盤 ≥ 中值＝站上（bv=1）、< 中值＝跌破（bv=-1）。
門檻：近 20 根均量 ≥ 500 張（500,000 股）；資料不滿 80 根不算；量為 0 的 K 棒不算。
只回傳「哪一根」與狀態；高低價由前端用畫面上的 K 棒（還原或不還原）自己取，才會跟圖對得上。"""

def bigvol(v, h, l, c, look=20, top=5, mult=1.5, liq=500_000, min_bars=80):
    """v/h/l/c 為同長度的串列（由舊到新，最後一根＝最新已收完的 K 棒）。回傳 (最大量那根的索引, 1 或 -1)，沒有則 None。"""
    n = len(v)
    if n < min_bars:
        return None
    if sum(v[n - 20:n]) / 20 < liq:
        return None
    best = None
    for i in range(n - look, n):
        if i < 60 or v[i] <= 0:
            continue
        avg = sum(v[i - 20:i]) / 20
        if avg <= 0 or v[i] < mult * avg:
            continue
        if sum(1 for x in v[i - 59:i + 1] if x > v[i]) >= top:
            continue
        if best is None or v[i] >= v[best]:
            best = i
    if best is None:
        return None
    mid = (h[best] + l[best]) / 2
    return best, (1 if c[n - 1] >= mid else -1)
