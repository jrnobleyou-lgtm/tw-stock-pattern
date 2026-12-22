src=open('scripts/research/launch_rule.py').read().split("R={")[0]; exec(src)
def load(f):
    j=json.load(open(f'data/index_{f}.json')); r=j if isinstance(j,list) else (j.get('rows') or j.get('data') or [[k]+(v if isinstance(v,list) else [v]) for k,v in j.items()])
    if isinstance(r[0],dict): return pd.Series({x.get('date') or x.get('d'):float(x.get('close') or x.get('c')) for x in r})
    return pd.Series({x[0]:float(x[4] if len(x)>4 else x[-1]) for x in r})
CC=W['C']; m20=W['m20']; liq=W['liq0']
br=((CC>m20)&liq).sum(axis=1)/liq.sum(axis=1)      # 站上20日線的股票比例
def st(s):
    s=s.reindex(idx).ffill(); a5=s.rolling(5).mean(); a20=s.rolling(20).mean(); dd=s/s.rolling(60).max()-1
    return s,a5,a20,dd
M={}
for n,f in (('加權','TWII'),('櫃買','OTC')):
    try: s,a5,a20,dd=st(load(f))
    except Exception as e: print(f,repr(e)); continue
    M[f'{n}站上20日線']=s>a20; M[f'{n}在20日線下']=s<=a20
    M[f'{n}止跌轉強(近20日曾跌5%以上,站回5日線且5日線上彎)']=(dd.rolling(20).min()<=-.05)&(s>a5)&(a5>a5.shift(1))
    x=(s>a20)&(dd.rolling(20).min()<=-.05); M[f'{n}剛站回20日線(5天內)']=x&((s<=a20).rolling(6).max().shift(1)>0)
M['市場寬度由低轉升(10日內<30%,現>40%)']=(br.rolling(10).min()<.3)&(br>.4)
M['極度超賣(站上20日線<20%)']=br<.2
n=len(idx)
base=D[deep&act&tech].copy()
def first(S):
    o=[];l={}
    for ix,c,i in S.sort_values(['code','i'])[['code','i']].itertuples():
        if c not in l or i-l[c]>20:o.append(ix);l[c]=i
    return S.loc[o]
ca={}
def run(S):
    S=first(S.dropna(subset=['mx'])); r=[]
    for i,j in zip(S.i,S.j):
        if (i,j) not in ca: ca[i,j]=sim(i,j)
        r.append(ca[i,j])
    return S.assign(r=r).dropna(subset=['r'])
A1=M['市場寬度由低轉升(10日內<30%,現>40%)']; A2=M['加權剛站回20日線(5天內)']
G={'底部區全部':D,'跌深+活潑+科技(新條件)':D[deep&act&tech],'底部但不合新條件':D[~(deep&act&tech)]}
for a,m in (('寬度轉升',A1),('加權剛站回',A2),('兩者都符合',A1&A2),('兩者都不符合',~A1&~A2)):
    for g_,X in G.items():
        q=run(X[X.date.map(m).fillna(False).astype(bool)])
        for y in ('2025','2026'):
            s=q[q.date.str[:4]==y]
            if len(s)>=20: print(f'{a} {g_:<16}{y} {len(s):>5} 漲20% {(s.mx>=.2).mean():.0%} 停損 {(s.r<=-.1).mean():.0%} 平均 {s.r.mean():+.1%}')
for n_,m in (('寬度轉升',A1),('加權剛站回',A2)):
    d=[x for x in idx[-20:] if m.get(x)]; print(n_,'12月亮燈日',d)
q=run(D[deep&act&tech&D.date.map(A1).fillna(False).astype(bool)]); u=sorted(q.i.unique()); e=[];
for i in u:
    if not e or i-e[-1][-1]>10: e.append([i])
    else: e[-1].append(i)
print('每一段', [(idx[x[0]],idx[x[-1]],int(q.i.isin(x).sum()),f'{q[q.i.isin(x)].r.mean():+.1%}') for x in e])
