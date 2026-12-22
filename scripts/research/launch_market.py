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
print(f"{'大盤條件':<34}年   次數 天數 段數 漲20% 停損 平均 | 各月平均為正")
for k,m in [('不看大盤',pd.Series(True,index=idx))]+list(M.items()):
    q=run(base[base.date.map(m).fillna(False).astype(bool)])
    for y in ('2025','2026'):
        s=q[q.date.str[:4]==y]
        if len(s)<20: print(f'{k:<34}{y} {len(s)} 太少'); continue
        u=sorted(s.i.unique()); ep=1+sum(b-a>10 for a,b in zip(u,u[1:])); mo=s.groupby(s.date.str[:7]).r.agg(['mean','size']); mo=mo[mo['size']>=10]
        print(f"{k:<34}{y} {len(s):>5} {len(u):>3} {ep:>3} {(s.mx>=.2).mean():>5.0%} {(s.r<=-.1).mean():>4.0%} {s.r.mean():>+6.1%} | {(mo['mean']>0).sum()}/{len(mo)}")
print('12/14 狀態',{k:bool(v.get('2026-12-14')) for k,v in M.items()}); print('最新',idx[-1],{k:bool(v.iloc[-1]) for k,v in M.items()})
print('目前寬度',br.tail(6).round(2).to_dict())
