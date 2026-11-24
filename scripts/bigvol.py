"""大量 K 棒（11/23 使用者＋Opus 顧問）：近 N 根內「近 60 根成交量排前 5、且 ≥ 前 20 根均量 1.5 倍」的 K 棒，取量最大那根（同量取較近）。
大量高＝該 K 棒最高價、大量低＝最低價、大量中值＝兩者平均。收盤 ≥ 中值＝站上（bv=1）、< 中值＝跌破（bv=-1）。
門檻：近 20 根均量 ≥ 500 張（500,000 股）；資料不滿 80 根不算；量為 0 的 K 棒不算。
只回傳「哪一根」與狀態；高低價由前端用畫面上的 K 棒（還原或不還原）自己取，才會跟圖對得上。"""

def bigvol(v, h, l, c, look=20, top=5, mult=1.5, liq=500_000, min_bars=80, dollar=None):
    """v/h/l/c 為同長度的串列（由舊到新，最後一根＝最新已收完的 K 棒）。回傳 (最大量那根的索引, 1 或 -1)，沒有則 None。"""
    n = len(v)
    if n < min_bars:
        return None
    if dollar is not None:                           # 美股（11/24）：改用近 20 日平均成交值（美元）當門檻
        if sum(v[i] * c[i] for i in range(n - 20, n)) / 20 < dollar:
            return None
    elif sum(v[n - 20:n]) / 20 < liq:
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


def bigvol_w(dates, v, h, l, c, look=10, win=26, avg_n=4, top=5, mult=1.5, liq=500_000, min_weeks=30, dollar=None):
    """週K大量（11/24 使用者）：近 10 週內、近 26 週「日均量」排前 5、且 ≥ 前 4 週日均量 1.5 倍的週K，取量最大那週（同量取較近）。
    短週（休市只開幾天）用日均量比較；沒收完的最新一週不算（最後一天不是週五就當沒收完）。
    門檻：近 20 日均量 ≥ 500 張；不滿 30 週不算。dates 為 'YYYY-MM-DD'（由舊到新），其餘同 bigvol。
    回傳 (大量那週第一個交易日, 1 或 -1)，沒有則 None；站上／跌破用「最新一天收盤」跟該週最高最低的中值比。"""
    import datetime
    n = len(v)
    if n < 20:
        return None
    if dollar is not None:
        if sum(v[i] * c[i] for i in range(n - 20, n)) / 20 < dollar:
            return None
    elif sum(v[n - 20:n]) / 20 < liq:
        return None
    wk = []                                          # 每週：[第一天日期, 最高, 最低, 總量, 天數, 最後一天]
    key = None
    for i in range(n):
        y = datetime.date.fromisoformat(dates[i]).isocalendar()
        k = (y[0], y[1])
        if k != key:
            wk.append([dates[i], h[i], l[i], 0, 0, dates[i]]); key = k
        w = wk[-1]
        w[1] = max(w[1], h[i]); w[2] = min(w[2], l[i]); w[3] += v[i]; w[4] += 1; w[5] = dates[i]
    if datetime.date.fromisoformat(wk[-1][5]).weekday() < 4:
        wk.pop()                                     # 最新一週還沒收完
    m = len(wk)
    if m < min_weeks:
        return None
    dv = [w[3] / w[4] for w in wk]
    best = None
    for i in range(m - look, m):
        if i < win - 1 or i < avg_n or dv[i] <= 0:
            continue
        avg = sum(dv[i - avg_n:i]) / avg_n
        if avg <= 0 or dv[i] < mult * avg:
            continue
        if sum(1 for x in dv[i - win + 1:i + 1] if x > dv[i]) >= top:
            continue
        if best is None or dv[i] >= dv[best]:
            best = i
    if best is None:
        return None
    mid = (wk[best][1] + wk[best][2]) / 2
    return wk[best][0], (1 if c[n - 1] >= mid else -1)
