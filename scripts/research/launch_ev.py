import pickle,json,csv,numpy as np,pandas as pd
Fe,W=pickle.load(open('fe.pkl','rb')); O,H,L,C,V=(W[k] for k in 'OHLCV'); idx=C.index
s0=idx.searchsorted('2024-12-20')
g=list(csv.DictReader(open('data/groups_tw_all.csv'))); main={r['代號']:r['主族群'] for r in g}; nm={r['代號']:r['名稱'] for r in g}
E1=O.shift(-1); mx=H[::-1].rolling(40).max()[::-1].shift(-1)/E1-1
low=L.rolling(60).min(); hi120=H.rolling(120).max()
# 底部區：近120日跌過15%以上、離60日低點漲不到20%、低點至少5天前、日均量200張
bot=W['liq0']&((1-low/hi120)>=.15)&((C/low-1)<=.20)&(L.rolling(5).min()>low)
F=dict(Fe)
up=C>C.shift(1); 
F['量縮(10日/60日)']=V.rolling(10).mean()/V.rolling(60).mean()
F['漲日量/跌日量20日']=(V*up).rolling(20).sum()/(V*(C<C.shift(1))).rolling(20).sum().replace(0,np.nan)
F['低點墊高']=L.rolling(20).min()/L.rolling(20).min().shift(20)-1
F['離60日線']=C/W['m60']-1; F['離20日線']=C/W['m20']-1
F['波動(20日)']=C.pct_change(fill_method=None).rolling(20).std()
F['波動收縮']=F['波動(20日)']/C.pct_change(fill_method=None).rolling(60).std()
F['距20日高']=C/H.rolling(20).max()-1
F['爆量日數(20日內)']=((V>=2*V.rolling(20).mean().shift(1))&up).rolling(20).sum()
F['漲停次數(60日內)']=(C.pct_change(fill_method=None)>=.095).rolling(60).sum()
F['股價']=C
gs=pd.Series({c:main.get(c,'') for c in C.columns}); h20=(C/C.shift(20)-1); gm=h20.where(W['liq0']).T.groupby(gs).median().T; gr=gm.rank(axis=1,pct=True)
F['族群20日排名']=pd.DataFrame({c:gr[gs[c]] for c in C.columns})
rs=h20.where(W['liq0']).rank(axis=1,pct=True); F['個股20日強度排名']=rs
rows=[]
b=bot.values.copy(); b[:s0]=False
ii,jj=np.nonzero(b); D=pd.DataFrame({'i':ii,'j':jj,'date':idx[ii],'code':C.columns[jj],'mx':mx.values[ii,jj]})
for k,v in F.items(): D[k]=v.values[ii,jj]
D.to_pickle('D.pkl')
# 起漲事件：40日內最高漲≥40%；每檔取第一天符合後 40 日內不重複
D=D.dropna(subset=['mx']); D['big']=D.mx>=.40
print('底部區樣本',len(D),'期間',D.date.min(),D.date.max(),'後40日噴40%以上比例',f'{D.big.mean():.1%}')
ev=[]; last={}
for ix,c,i in D[D.big].sort_values(['code','i'])[['code','i']].itertuples():
    # 起漲點＝這段符合期間的最後一個底部日
    if c in last and i-last[c][1]<=10: last[c]=(ix,i)
    else:
        if c in last: ev.append(last[c][0])
        last[c]=(ix,i)
ev+= [v[0] for v in last.values()]; Ev=D.loc[ev]
print('起漲事件',len(Ev),'檔',Ev.code.nunique(),Ev.date.str[:4].value_counts().to_dict())
print('族群分布(事件/該族群檔數)'); gc=pd.Series(main).value_counts(); eg=Ev.drop_duplicates('code').code.map(main).value_counts(); print(((eg/gc).where(gc>=8).dropna().sort_values(ascending=False).head(14)*100).round(0).to_dict())
Ct=D[~D.big&D.date.isin(Ev.date)]
def auc(x,y):
    x=x.dropna();y=y.dropna(); r=pd.concat([x,y]).rank(); return (r[:len(x)].sum()-len(x)*(len(x)+1)/2)/(len(x)*len(y))
print(f"{'特徵':<18}{'噴的中位':>10}{'沒噴中位':>10}  分辨力(0.5=沒用) 2025 / 2026")
for k in F:
    a=[auc(Ev[Ev.date.str[:4]==y][k],Ct[Ct.date.str[:4]==y][k]) for y in ('2025','2026')]
    print(f'{k:<18}{Ev[k].median():>10.2f}{Ct[k].median():>10.2f}   {a[0]:.2f} / {a[1]:.2f}')
Ev[['date','code','mx']].assign(name=Ev.code.map(nm),g=Ev.code.map(main)).to_pickle('Ev.pkl')
