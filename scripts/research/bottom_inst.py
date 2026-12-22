# 打底觀察名單 法人版分析（只讀）。訊號日收盤後才看得到法人，所以用「隔天開盤」當進場價。
import sys,os,glob,json,re
import pandas as pd,numpy as np
ROOT='/home/user/tw-stock-pattern'; HERE=os.path.dirname(os.path.abspath(__file__)); CA=HERE+'/base.pkl'
if not os.path.exists(CA):
    src=open(ROOT+'/scripts/research/bottom_test.py').read()
    src=src.split("def first(S):")[0].replace("os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))",repr(ROOT))
    # 補隔日開盤進場、先漲15%還是先跌8%
    src=src.replace("    X['hit']=hit\n","""    X['hit']=hit; X['v20']=V.rolling(20).sum(); X['v10']=V.rolling(10).sum(); X['v5']=V.rolling(5).sum()
    o=g.open.values; lo=L.values; w1=np.full(len(g),np.nan)
    for i in range(len(g)-41):
        e=o[i+1]
        if not e>0: continue
        a=np.nonzero(h[i+1:i+41]>=e*1.15)[0]; b=np.nonzero(lo[i+1:i+41]<=e*0.92)[0]
        a=a[0] if len(a) else 99; b=b[0] if len(b) else 99
        w1[i]=1 if a<b else (-1 if b<99 else 0)
    X['first']=w1; X['ret40']=C.shift(-40)/g.open.shift(-1)-1
""")
    ns={}; exec(src,ns); A=ns['A']; A.to_pickle(CA); ns['d'][['date']].drop_duplicates().to_pickle(HERE+'/dates.pkl')
A=pd.read_pickle(CA); ds=sorted(pd.read_pickle(HERE+'/dates.pkl').date); at={x:i for i,x in enumerate(ds)}
I={}
for f in glob.glob(HERE+'/inst/*.twse'):
    q=f[:-4]+'tpex'
    if os.path.exists(q): a=json.load(open(f)); a.update(json.load(open(q))); I[os.path.basename(f)[:10]]=a
for f in glob.glob(ROOT+'/data/inst/*/[0-9]*.json'):
    y=os.path.basename(os.path.dirname(f)); b=os.path.basename(f); I[f'{y}-{b[:2]}-{b[2:4]}']=json.load(open(f))
print('有法人資料天數',len(I),min(I),max(I))
rows=[(c,x,r[0],r[1]) for x,m in I.items() for c,r in m.items() if re.fullmatch(r'[1-9]\d{3}',c)]
R=pd.DataFrame(rows,columns=['code','date','f','t'])
days=[x for x in ds if x>=min(I)]
F=R.pivot(index='date',columns='code',values='f').reindex(days); T=R.pivot(index='date',columns='code',values='t').reindex(days)
okday=F.notna().any(axis=1); F=F.fillna(0); T=T.fillna(0)
for n in (5,10,20):
    good=okday.rolling(n).sum()==n
    for k,M in (('f',F),('t',T)):
        s=M.rolling(n).sum(); s[~good]=np.nan; A[f'{k}{n}']=A.set_index(['date','code']).index.map(s.stack(future_stack=True))
        s=(M>0).rolling(n).sum(); s[~good]=np.nan; A[f'{k}d{n}']=A.set_index(['date','code']).index.map(s.stack(future_stack=True))
    A[f'net{n}']=(A[f'f{n}']+A[f't{n}'])*1000/A[f'v{n}']; A[f'tn{n}']=A[f't{n}']*1000/A[f'v{n}']; A[f'fn{n}']=A[f'f{n}']*1000/A[f'v{n}']
def first(S):
    out=[];last={}
    for ix,c,i in zip(S.index,S.code,S.i):
        if c not in last or i-last[c]>20: out.append(ix); last[c]=i
    return S.loc[out]
#
def show(n,S,base=None):
    s=S.dropna(subset=['first','net20'])
    if len(s)<30: print(f'{n:<26}次數 {len(s)}（太少）'); return
    h=s.date<'2026-04-01'
    g=lambda z:f'{(z["first"]==1).mean()*100:.0f}/{(z["first"]==-1).mean()*100:.0f}' if len(z)>=20 else '-'
    print(f'{n:<26}次數 {len(s):>6} 先漲15% {(s["first"]==1).mean()*100:.0f}% 先跌8% {(s["first"]==-1).mean()*100:.0f}% 40日報酬中位 {s.ret40.median()*100:+.1f}% 平均 {s.ret40.mean()*100:+.1f}% | 前半 {g(s[h])} 後半 {g(s[~h])}')
base=A.liq&A.fell&A.base&A.flat&A.knot&A.early
pools={'打底出量':base&A.vol&A.up,'打底中(不要求出量)':base,'全部股票':A.liq}
for name,m in pools.items():
    print('==',name); P=A[m]; f=(lambda x:x) if name=='全部股票' else first
    show('全部',f(P))
    for n in (5,10,20):
        show(f'法人{n}日淨買>5%量',f(P[P[f'net{n}']>.05])); show(f'法人{n}日淨買>10%量',f(P[P[f'net{n}']>.10]))
        show(f'投信{n}日淨買>2%量',f(P[P[f'tn{n}']>.02])); show(f'投信{n}日買≥{int(n*.6)}天',f(P[P[f'td{n}']>=n*.6])); show(f'外資{n}日買≥{int(n*.8)}天',f(P[P[f'fd{n}']>=n*.8]))
        show(f'法人{n}日淨賣>5%量',f(P[P[f'net{n}']<-.05]))
print('檢查 net20 有值',A.net20.notna().sum(),'net5',A.net5.notna().sum(),'最近日',A[A.net5.notna()].date.max(),' first 分布',A['first'].value_counts().to_dict())
print(A[(A.code=='2330')&(A.date>='2026-12-17')][['date','f5','t5','v5','net5']].to_string())
