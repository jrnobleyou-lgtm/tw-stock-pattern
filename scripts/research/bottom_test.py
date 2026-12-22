"""打底出量／剛起漲 型態試算（12/22 使用者要的觀察名單，只讀資料、不改網站）。
用法：python3 scripts/research/bottom_test.py  [inst 暫存資料夾]"""
import os,glob,json,time,datetime,sys
import pandas as pd,numpy as np
ROOT=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
R=ROOT+'/data/'
d=pd.concat([pd.read_csv(f,dtype={'code':str}) for f in sorted(glob.glob(R+'hist/*.csv'))])
d=d[d.code.str.fullmatch(r'[1-9]\d{3}')].drop_duplicates(['code','date'],keep='last').sort_values(['code','date'])
adj=pd.read_csv(R+'adjust.csv',dtype={'code':str})
G={c:g for c,g in d.groupby('code')}
for r in adj.itertuples():
    g=G.get(r.code)
    if g is None: continue
    m=g.date<r.exdate
    for col in ('open','high','low','close'): g.loc[m,col]*=r.k
rows=[]
for c,g in G.items():
    if len(g)<200: continue
    g=g.reset_index(drop=True); C,H,L,V=g.close,g.high,g.low,g.volume
    ma={n:C.rolling(n).mean() for n in (5,10,20)}
    hi120=H.rolling(120).max(); lo60=L.rolling(60).min()
    dsl=L.rolling(60).apply(lambda x:len(x)-1-np.argmin(x),raw=True)
    low_before=L.rolling(120).min()
    rng=H.rolling(20).max().shift(3)/L.rolling(20).min().shift(3)-1
    vr=V.rolling(5).mean()/V.rolling(20).mean().shift(5)
    mm=pd.concat([ma[5],ma[10],ma[20]],axis=1)
    X=pd.DataFrame(dict(code=c,date=g.date,i=range(len(g)),close=C,
      fell=(1-lo60/hi120)>=0.20, base=dsl>=15, flat=rng<=0.18,
      knot=(mm.max(axis=1)/mm.min(axis=1)-1)<=0.05,
      vol=vr>=1.3, up=(C>ma[20])&(ma[20]>=ma[20].shift(3)), early=(C/lo60-1)<=0.25,
      liq=V.rolling(20).mean()>=500000,
      brk=(C>H.rolling(20).max().shift(1)), bigv=V>=1.8*V.rolling(20).mean().shift(1), red=C/C.shift(1)-1>=0.03,
      near=(C/lo60-1)<=0.30, fell2=(1-lo60/hi120)>=0.20, basing=dsl>=12))
    for n in (20,40):
        fh=H[::-1].rolling(n,min_periods=n).max()[::-1].shift(-1)
        fl=L[::-1].rolling(n,min_periods=n).min()[::-1].shift(-1)
        X[f'up{n}']=(fh/C-1); X[f'dn{n}']=(fl/C-1)
    hit=np.full(len(g),np.nan); h=H.values; cl=C.values
    for i in range(len(g)-1):
        w=np.nonzero(h[i+1:i+61]>=cl[i]*1.15)[0]
        if len(w): hit[i]=w[0]+1
    X['hit']=hit
    rows.append(X.iloc[120:])
A=pd.concat(rows,ignore_index=True)
def first(S):
    out=[];last={}
    for r in S.itertuples():
        if r.code not in last or r.i-last[r.code]>20: out.append(r.Index)
        last[r.code]=r.i
    return S.loc[out]
def show(name,S):
    s=S.dropna(subset=['up40'])
    f=lambda x:f'{x*100:.0f}%'
    yrs=s.date.str[:4].nunique()
    print(name,'次數',len(s),'20日內漲15%',f((s.up20>=.15).mean()),'40日內漲15%',f((s.up40>=.15).mean()),'40日內跌8%',f((s.dn40<=-.08).mean()),'達標天數中位',s[s.up40>=.15].hit.median())
cond=A.liq&A.fell&A.base&A.flat&A.knot&A.vol&A.up&A.early
print('期間',A.date.min(),A.date.max())
show('對照(全部)',A[A.liq])
show('對照(跌過20%的)',first(A[A.liq&A.fell]))
S=first(A[cond]); show('打底出量',S)
for y in ('2022','2023','2024','2025','2026'):
    show(' '+y,S[S.date.str[:4]==y]); show('  同年全部',A[A.liq&(A.date.str[:4]==y)])
last=A.date.max(); recent=sorted(A.date.unique())[-5:]
print('今天符合',int((cond&(A.date==last)).sum()),'近5日任一天',A[cond&A.date.isin(recent)].code.nunique(), last)
for c in ('4968','5388','3704','7750','3596'):
    z=A[(A.code==c)&(A.date>='2026-11-01')]
    print(c,'符合日',list(z[cond[z.index]].date.str[5:])[:8],end=' ')
    z2=z[z.date<='2026-12-14'].tail(1)
    print(' 12/14缺:',[k for k in ('liq','fell','base','flat','knot','vol','up','early') if len(z2) and not z2.iloc[0][k]])


# 加營收年增（每月 10 日後才看得到上月）
rev={os.path.basename(f)[:7]:json.load(open(f)) for f in glob.glob(R+'rev/*.json')}
def shift(y,m,k):
    t=y*12+m-1-k; return f'{t//12}-{t%12+1:02d}'
def yoy(c,date,k=0):
    y,m,dd=map(int,date.split('-')); lag=(1 if dd>10 else 2)+k
    a=rev.get(shift(y,m,lag),{}).get(c); b=rev.get(shift(y,m,lag+12),{}).get(c)
    return a/b-1 if a and b else None
T=S.copy(); T['y0']=[yoy(c,d) for c,d in zip(T.code,T.date)]; T['y1']=[yoy(c,d,1) for c,d in zip(T.code,T.date)]
show('＋營收年增>0',T[T.y0>0]); show('＋年增且比上月高',T[(T.y0>0)&(T.y0>T.y1)])
# 剛起漲版
base=A.liq&A.fell2&A.basing&A.near
show('起漲（創20日高＋1.8倍量）',first(A[base&A.brk&A.bigv])); show('起漲＋當天漲3%',first(A[base&A.brk&A.bigv&A.red]))
# 法人版：python3 bottom_test.py inst 資料夾 → 先抓歷史（約 1～2 小時），再比較有沒有法人買超
if len(sys.argv)>1 and sys.argv[1]=='inst':
    sys.path.insert(0,ROOT+'/scripts'); import inst
    D=sys.argv[2]; os.makedirs(D,exist_ok=True); fail=0
    for s in sorted({x for x in d.date.unique() if x>='2025-04-20'},reverse=True):
        p=f'{D}/{s}.json'; q=ROOT+f'/data/inst/{s[:4]}/{s[5:7]}{s[8:]}.json'
        if os.path.exists(p) or os.path.exists(q): continue
        day=datetime.date.fromisoformat(s); a=inst.fetch_twse(day); time.sleep(2.5); b=inst.fetch_tpex(day); time.sleep(2.5)
        if a and b: a.update(b); json.dump(a,open(p,'w')); fail=0
        else:
            fail+=1; print('缺',s,flush=True)
            if fail>=8: break
    I={os.path.basename(f)[:10]:json.load(open(f)) for f in glob.glob(D+'/*.json')}
    for f in glob.glob(ROOT+'/data/inst/*/[0-9]*.json'):
        y=os.path.basename(os.path.dirname(f)); b=os.path.basename(f); I[f'{y}-{b[:2]}-{b[2:4]}']=json.load(open(f))
    ds=sorted(d.date.unique()); at={x:i for i,x in enumerate(ds)}
    vol={(c,x):v for c,x,v in zip(d.code,d.date,d.volume)}
    def feat(c,date,n):
        w=ds[max(0,at[date]-n+1):at[date]+1]
        if len(w)<n or any(x not in I for x in w): return None
        rs=[I[x].get(c,[0,0,0]) for x in w]; tv=sum(vol.get((c,x),0) for x in w)/1000 or 1
        return dict(net=sum(r[0]+r[1] for r in rs)/tv, tdays=sum(r[1]>0 for r in rs), fdays=sum(r[0]>0 for r in rs))
    for n in (5,10):
        F=[feat(c,x,n) for c,x in zip(S.code,S.date)]
        K=S[[f is not None for f in F]].copy()
        for k in ('net','tdays','fdays'): K[k]=[f[k] for f in F if f is not None]
        print(f'--- 法人 近{n}日（有資料的打底訊號 {len(K)} 次）'); show('全部',K)
        show('外資＋投信買超>0',K[K.net>0]); show('買超>成交量5%',K[K.net>0.05]); show('買超>成交量10%',K[K.net>0.10])
        show(f'投信買≥{n//2+1}天',K[K.tdays>=n//2+1]); show('外資＋投信賣超',K[K.net<0])
