"""上市股除權息還原（11/19 Opus 審查：上市官方日資料沒有「次日參考價」，除權息日到週日之間漲跌幅、型態、指標都用沒還原的價格算）。
做法：除權息預告表有列的，用 exref.py 的公式算參考價（12/25 改：官方日資料在除權息當天的漲跌價差一律是 0，以前會誤把當天收盤當參考價，到週日核對才修正）；
沒列的，昨日參考價＝收盤－漲跌價差，和我們存的昨收差 >0.04% 就是減資、分割一類。
係數 k＝參考價／昨收，直接寫進 adjust.csv（和上櫃、盤中算法同一個定義）。漲跌價差剛好 0、預告表也沒列＝資料異常，不採用。"""
from exref import EPS, ref_price


def twse_adjust(rows, prev_close, d, table=None, have=()):
    """rows＝證交所 STOCK_DAY_ALL 列（dict：Code、ClosingPrice、Change）；prev_close＝{代號: (日期, 收盤)}；
    d＝這批資料的日期（YYYY-MM-DD）；table＝exref.twse_table() 的預告表；have＝已有 (代號, 日期)。回傳 [[代號, d, k], ...]"""
    out = []
    for r in rows:
        c = r.get("Code", "")
        if len(c) != 4 or not c.isdigit() or c not in prev_close or (c, d) in have:
            continue
        pd, pc = prev_close[c]
        if pd >= d or pc <= 0:
            continue
        try:
            cl = float(str(r["ClosingPrice"]).replace(",", "")); ch = float(str(r["Change"]).replace(",", ""))
        except (ValueError, KeyError):
            continue
        if cl <= 0:
            continue
        ex = (table or {}).get((c, d))
        if ex:
            ref = ref_price(pc, ex)
            if ref is None:
                print("  除權息資料不完整，等週日核對：", c); continue
        elif ch == 0:
            continue
        else:
            ref = cl - ch
        if ref <= 0 or abs(ref / pc - 1) <= EPS:
            continue
        out.append([c, d, round(ref / pc, 6)])
    return out
