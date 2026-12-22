import pickle,json,csv,numpy as np,pandas as pd
_,W=pickle.load(open('fe.pkl','rb')); O,H,L,C=(W[k].values for k in 'OHLC'); idx=W['C'].index
D=pd.read_pickle('D.pkl'); g=list(csv.DictReader(open('data/groups_tw_all.csv'))); main={r['代號']:r['主族群'] for r in g}; nm={r['代號']:r['名稱'] for r in g}
D['g']=D.code.map(main); n=len(idx)
def sim(i,j,stop=.10,hold=40):   # 隔天開盤買；跌破-10%停損（跳空用開盤）；漲過15%後改收盤跌破近10日低出場；最多40日
    e=O[i+1,j]
    if not e>0 or i+1+hold>=n: return np.nan
    pk=e; 
    for t in range(i+1,i+1+hold):
        if L[t,j]<=e*(1-stop): return min(O[t,j],e*(1-stop))/e-1-.005 if t>i+1 else -stop-.005
        pk=max(pk,H[t,j])
        if pk>=e*1.15 and t>i+3 and C[t,j]<np.nanmin(L[t-10:t,j]): return C[t,j]/e-1-.005
    return C[i+hold,j]/e-1-.005
Tech={'PCB','載板','被動元件','CCL/材料','功率半導體','光通訊/CPO','封裝及測試','散熱','記憶體','AI伺服器','半導體耗材','半導體設備','機器人/自動化','IC設計','網通','低軌衛星','工業電腦','探針卡','電源供應','電子零組件','矽晶圓','面板/光學','玻璃基板/FOPLP','ASIC'}
q=D[(D.date<'2026')][['跌幅','波動(20日)']]; v_hi=q['波動(20日)'].quantile(.7); print('2025年訂的門檻 波動≥',round(v_hi,3))
deep=D['跌幅']>=.30; act=D['波動(20日)']>=v_hi; lim=D['漲停次數(60日內)']>=1; quiet=D['5日量/前20']<=1.0; tech=D.g.isin(Tech); turn=D['離20日線']>=0
R={'x':deep,'跌深+活潑+科技電子':deep&act&tech,'＋量還沒放大':deep&act&tech&quiet,'＋離低≤15%':deep&act&tech&quiet&(D['離低漲幅']<=.15)}
def first(S):
    o=[];l={}
    for ix,c,i in S.sort_values(['code','i'])[['code','i']].itertuples():
        if c not in l or i-l[c]>20: o.append(ix); l[c]=i
    return S.loc[o]
cache={}
def simc(i,j):
    if (i,j) not in cache: cache[i,j]=sim(i,j)
    return cache[i,j]
print(f"{'條件':<22}年   次數  漲20% 漲40% 停損比例 平均每筆 中位")
for k,m in R.items():
    S=first(D[m].dropna(subset=['mx']))
    for y in ('2025','2026'):
        s=S[S.date.str[:4]==y]; r=pd.Series([simc(i,j) for i,j in zip(s.i,s.j)]).dropna()
        print(f'{k:<22}{y} {len(s):>5} {(s.mx>=.2).mean():>5.0%} {(s.mx>=.4).mean():>5.0%} {(r<=-.10).mean():>5.0%}  {r.mean():>+6.1%} {r.median():>+6.1%}')
ex=['4968','5388','3704','7750','3596','5269','8050','6414']
for k in list(R)[1:]:
    z=D[R[k]&D.code.isin(ex)&(D.date>='2026-12-01')&(D.date<='2026-12-15')]; print('起漲前有抓到',k,z.code.nunique(),'/8',sorted(z.code.unique()))
json.dump(1,open('ok','w'))

for k in list(R)[1:]:
    z=D[R[k]&(D.date=='2026-12-14')]; d14=(W['C'].loc['2026-12-21']/W['C'].loc['2026-12-14']-1)
    r=d14[z.code]; u=d14[D[D.date=='2026-12-14'].code]
    print(k,'12/14 選出',len(z),'檔；到12/21 漲≥15%',int((r>=.15).sum()),'中位',f'{r.median():+.1%}','| 底部區全部',len(u),int((u>=.15).sum()),f'{u.median():+.1%}','| 他的8檔在內',z.code.isin(ex).sum(),'| 12/21選出',int((R[k]&(D.date=="2026-12-21")).sum()))
S=first(D[R['跌深+活潑+科技電子']].dropna(subset=['mx'])); print('每月次數',S.date.str[:7].value_counts().sort_index().to_dict())
