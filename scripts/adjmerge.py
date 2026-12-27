"""週日除權息核對的合併規則（weekly_adjust.py 用）。
12/27：另一個來源不收「現金增資除權」，權息同一天時也常只算到現金股利；以前逐檔整批換掉，每週都把每日程式算對的事件刪掉或改錯。
改成：我們已有的一律不刪不改，來源只補缺的；兩邊對不上的列在紀錄裡，由人對官方資料。"""
import datetime

NEAR = 6            # 日期差幾天以內算同一件事（遇休市順延）
DIFF = 0.003        # 係數差超過這個才列出來（來源的還原價有四捨五入誤差）


def _day(s):
    return datetime.date.fromisoformat(s).toordinal()


def merge(old, new, start):
    """old／new＝{代號: [(除權息日, k 字串), ...]}；start＝{代號: 來源看得到的第一天}。回傳 (合併結果, 要人看的差異)"""
    out, notes = {c: list(e) for c, e in old.items()}, []
    for c, ev in new.items():
        mine = old.get(c, [])
        add = [x for x in ev if not any(abs(_day(x[0]) - _day(m[0])) <= NEAR for m in mine)]
        if add:
            out[c] = sorted(mine + add)
        for d, k in mine:
            if d <= start[c]:
                continue
            near = [x for x in ev if abs(_day(x[0]) - _day(d)) <= NEAR]
            if not near:
                notes.append(f"{c} {d}：來源沒有，保留 {k}")
            elif min(abs(float(x[1]) / float(k) - 1) for x in near) > DIFF:
                notes.append(f"{c} {d}：來源 {near[0][1]}，保留 {k}")
    return out, notes
