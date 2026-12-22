import json,numpy as np,pandas as pd
R='/home/user/tw-stock-pattern/data/'
t={d:json.load(open(R+f'tdcc/{d}.json')) for d in ('2026-11-27','2026-12-11','2026-12-18')}
def big(m,c):   # 12級以上＝400張以上
    a=m.get(c); s=[a[i*2+1] for i in range(15)] if a else [0]; return sum(s[11:])/sum(s)*100 if sum(s) else np.nan
ex=['4968','5388','3704','7750','3596','5269','8050','6414']
al=[c for c in t['2026-12-11'] if len(c)==4 and c[0]!='0']
ch=pd.Series({c:big(t['2026-12-11'],c)-big(t['2026-11-27'],c) for c in al}).dropna()
print('大戶400張 11/27→12/11 他的8檔',ch.reindex(ex).round(2).to_dict(),'| 全市場增加比例',f'{(ch>0).mean():.0%}','增加>0.5點',f'{(ch>.5).mean():.0%}')
src=open('/home/user/tw-stock-pattern/scripts/research/bottom_test.py').read().split('rows=[]')[0].replace("os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))","'/home/user/tw-stock-pattern'")
ns={};exec(src,ns);G=ns['G'];A=pd.read_pickle('base.pkl');out=[]
for c,g in G.items():
    if len(g)<200: continue
    g=g.reset_index(drop=True);C,O,H,L,V=g.close,g.open,g.high,g.low,g.volume;up=C>C.shift(1);dn=C<C.shift(1)
    uv=(V*up).rolling(20).sum();dv=(V*dn).rolling(20).sum()
    lo20=L.rolling(20).min()
    out.append(pd.DataFrame(dict(code=c,date=g.date,udr=uv/dv.replace(0,np.nan),dry=V.rolling(10).mean()/V.rolling(60).mean(),hl=lo20/lo20.shift(20)-1,
      clv=(((C-L)-(H-C))/(H-L).replace(0,np.nan)).rolling(20).mean(),
      bowl=(C.rolling(10).mean()>C.rolling(10).mean().shift(20))&(C.rolling(10).mean().shift(20)<C.rolling(10).mean().shift(50)),
      r20=C.shift(-20)/O.shift(-1)-1,mx=H[::-1].rolling(20,min_periods=20).max()[::-1].shift(-1)/O.shift(-1)-1)))
A=A.merge(pd.concat(out),on=['code','date'],how='left')
q=A[A.liq].groupby('date'); A['x']=A.r20-A.date.map(q.r20.median())
P=A[A.liq&A.fell&A.base&A.flat&A.knot&A.early]
def first(S):
    l={};o=[]
    for ix,c,i in zip(S.index,S.code,S.i):
        if c not in l or i-l[c]>20:o.append(ix);l[c]=i
    return S.loc[o]
def sh(n,S):
    S=first(S).dropna(subset=['x']);h=S.date<'2026-02-15'
    f=lambda s:f'{s.x.median():+.1%} 勝{(s.x>0).mean():.0%}'
    print(f'{n:<16}{len(S):>5} 中位 {f(S)} | 前半 {f(S[h])} | 後半 {f(S[~h])} | 20日內曾漲15% {(S.mx>=.15).mean():.0%}')
sh('打底中(全部)',P)
for n,m in (('漲日量≥跌日量1.5倍',P.udr>=1.5),('漲日量≥2倍',P.udr>=2),('漲日量<跌日量',P.udr<1),('量縮≤0.7',P.dry<=.7),('量增≥1.3',P.dry>=1.3),('底部墊高≥3%',P.hl>=.03),('底部墊高+漲日量1.5',(P.hl>=.03)&(P.udr>=1.5)),('收盤多在高處',P.clv>=.1),('碗型(先降後升)',P.bowl),('碗型+漲日量1.5',P.bowl&(P.udr>=1.5))): sh(n,P[m])
