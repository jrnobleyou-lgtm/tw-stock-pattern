import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from bottom_10y import *
main={r['代號']:r['主族群'] for r in g}; tag={r['代號']:set(filter(None,(r['主族群']+'+'+(r['副族群'] or '')).split('+'))) for r in g}
def G(*n): return pd.DataFrame({c:np.full(len(idx),bool(tag.get(c,set())&set(n))) for c in C.columns},index=idx)
SETS={'PCB':['PCB'],'ABF載板':['載板'],'被動元件':['被動元件'],'CCL':['CCL/材料'],'老族群四個合計':['PCB','載板','被動元件','CCL/材料'],'新題材(機器人網通低軌)':['機器人/自動化','網通','低軌衛星']}
ys=idx.str[:4]
def per(n,M,f=ev):
    e=ev(M); i,j=map(np.array,zip(*e)); r=pd.DataFrame({'d':idx[i],'x':X[20].values[i,j],'mx':mx.values[i,j]}).dropna(); r['y']=r.d.str[:4]
    out=[]
    for lab,s in (('2016-19',r[r.y<='2019']),('2020-23',r[(r.y>='2020')&(r.y<='2023')]),('2024-26',r[r.y>='2024'])): out.append(f'{lab} {s.x.median():+.1%}({len(s)})' if len(s)>=20 else f'{lab} 太少')
    print('     分期',' | '.join(out))
for n,k in SETS.items():
    t=G(*k); print('==',n,int(t.iloc[0].sum()),'檔'); show('整個族群',liq&t); show('打底中',base&t); per(n,base&t); show('打底中＋族群熱',base&t&(heat>=.7)); show('打底中＋族群冷',base&t&(heat<=.3)); show('打底＋出量',base&t&vol&(C>m[20]))
h120=H.rolling(120).max(); near=C/h120>=.9; trend=(m[5]>m[10])&(m[10]>m[20])&(C>m[5]); deep=(1-C/h120)>=.2
brk=liq&(C>H.rolling(20).max().shift(1))&(base.shift(1).rolling(10).max()>0)
print('--- 打底 vs 轉強')
for n in ('老族群四個合計','新題材(機器人網通低軌)'):
    t=G(*SETS[n]); print('==',n)
    for lab,M in (('整個族群',liq),('打底中',base),('打底後突破20日高',brk),('離半年高10%內＋均線多頭',liq&near&trend),('  同上＋族群熱',liq&near&trend&(heat>=.7)),('跌深20%以上(不管打底)',liq&deep)):
        show(lab,M&t); per(lab,M&t)
