"""v5.11 離線候選（12/5，未上線）：v5.10 ＋使用者定「爆衝」門檻：單月月增 ≥30% 或年增 ≥150% 判上修，未達只算一筆實績判持平。由 relabel.py --prompt v511 使用"""
from prompt_v510 import PROMPT_V510


def _rep(s, old, new):
    assert s.count(old) == 1, old[:30]
    return s.replace(old, new, 1)


P = PROMPT_V510.replace("v5.10（離線候選）", "v5.11（離線候選）", 1)
P = _rep(P, "若 why 只引用這些數字，判持平。", "若 why 只引用這些數字，判持平；但單月月增 ≥30% 或年增 ≥150% 屬爆衝，可判上修。")
P = _rep(P, "只有營收或獲利年增、創高、", "除單月月增 ≥30% 或年增 ≥150% 的爆衝外，只有營收或獲利年增、創高、")
PROMPT_V511 = P
