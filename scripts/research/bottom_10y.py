"""打底吃貨準放量：十年價量試算（只讀）。題材分類用今天的族群表（有事後分類的偏差，所以題材組另跟同題材所有股票比）。
用法：python3 scripts/research/bottom_10y.py"""
import glob,os,numpy as np,pandas as pd,csv,re
R=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))+'/data/'
fs=sorted(glob.glob(R+'hist_old/*.csv.gz'))+sorted(glob.glob(R+'hist/*.csv'))
d=pd.concat([pd.read_csv(f,dtype={'code':str}) for f in fs]); d=d[d.code.str.fullmatch(r'[1-9]\d{3}')&(d.close>0)].drop_duplicates(['code','date'],keep='last')
W={k:d.pivot(index='date',columns='code',values=k).astype('float64') for k in ('open','high','low','close','volume')}
idx=W['close'].index
for f in ('adjust_old.csv','adjust.csv'):
    for r in pd.read_csv(R+f,dtype={'code':str}).drop_duplicates(['code','exdate']).itertuples():
        if r.code in W['close'].columns:
            n=idx.searchsorted(r.exdate); j=W['close'].columns.get_loc(r.code)
            for k in ('open','high','low','close'): W[k].iloc[:n,j]*=r.k
O,H,L,C,V=(W[k] for k in ('open','high','low','close','volume'))
bad=(C.ffill().pct_change(fill_method=None).abs()>.115)      # 漲跌停 10% 以外＝沒還原到的除權／新股，整段不用
clean=(bad.rolling(120,min_periods=1).sum()==0)&(bad[::-1].rolling(41,min_periods=1).sum()[::-1]==0)
m={n:C.rolling(n).mean() for n in (5,10,20)}; hi=np.maximum(np.maximum(m[5],m[10]),m[20]); lo=np.minimum(np.minimum(m[5],m[10]),m[20])
lo60=L.rolling(60).min(); v20=V.rolling(20).mean(); liq=(v20>=5e5)&clean
base=liq&((1-lo60/H.rolling(120).max())>=.2)&(L.rolling(15).min()>lo60)&((H.rolling(20).max().shift(3)/L.rolling(20).min().shift(3)-1)<=.18)&((hi/lo-1)<=.05)&((C/lo60-1)<=.25)
E0=O.shift(-1).where(O.shift(-1)>0); ret={n:C.shift(-n)/E0-1 for n in (20,40)}; mx=H[::-1].rolling(40).max()[::-1].shift(-1)/E0-1; dn=L[::-1].rolling(40).min()[::-1].shift(-1)/E0-1
med={n:ret[n].where(liq).median(axis=1) for n in (20,40)}
X={n:ret[n].sub(med[n],axis=0) for n in (20,40)}
g=list(csv.DictReader(open(R+'groups_tw_all.csv'))); mg={r['代號']:r['主族群'] for r in g}; al={r['代號']:r['主族群']+'+'+(r['副族群'] or '') for r in g}
TH={c for c in C.columns if re.search('機器人|網通|低軌',al.get(c,''))}
hot20=C/C.shift(20)-1; gs=pd.Series({c:mg.get(c,'') for c in C.columns}); gr=hot20.where(liq).T.groupby(gs).median().T
rk=gr.rank(axis=1,pct=True); heat=pd.DataFrame({c:rk[gs[c]] for c in C.columns})
own=hot20
def ev(M):
    M=M.fillna(False).values; out=[]
    for j in range(M.shape[1]):
        last=-99
        for i in np.nonzero(M[:,j])[0]:
            if i-last>20: out.append((i,j)); last=i
    return out
hd=[]
def show(n,M):
    e=ev(M)
    if not e: print(n,0); return
    i,j=map(np.array,zip(*e)); r=pd.DataFrame({'d':idx[i],'x20':X[20].values[i,j],'x40':X[40].values[i,j],'mx':mx.values[i,j],'dn':dn.values[i,j]}).dropna()
    y=r.groupby(r.d.str[:4]).x20.median(); 
    if len(r)<30: print(f'{n} 次數 {len(r)}（太少）'); return
    print(f'{n:<22}{len(r):>6} 20日{r.x20.median():+.1%} 勝{(r.x20>0).mean():.0%} 平均{r.x20.mean():+.1%} | 40日{r.x40.median():+.1%} 平均{r.x40.mean():+.1%} | 40日曾漲15% {(r.mx>=.15).mean():.0%} 曾跌8% {(r.dn<=-.08).mean():.0%} | 贏的年數 {(y>0).sum()}/{len(y)}')
th=pd.DataFrame({c:np.full(len(idx),c in TH) for c in C.columns},index=idx)
mo=idx.str[5:]; ye=pd.Series((mo>='11-15')|(mo<='01-10'),index=idx); YE=pd.DataFrame({c:ye for c in C.columns})
up=C.where(liq).pct_change(60,fill_method=None).median(axis=1)>0; UP=pd.DataFrame({c:up for c in C.columns})
vol=(V.rolling(5).mean()/v20.shift(5))>=1.3; hl=(L.rolling(20).min()/L.rolling(20).min().shift(20)-1)>=.03
if __name__=='__main__':
    print(idx[0],idx[-1],C.shape,'題材股',len(TH))
    show('打底中',base); show('＋剛出量',base&vol&(C>m[20])); show('＋底部墊高3%',base&hl)
    show('＋題材股',base&th); show('題材股全部',liq&th); show('＋非題材',base&~th)
    show('＋年底(11/15~1/10)',base&YE); show('＋題材＋年底',base&th&YE); show('題材全部＋年底',liq&th&YE); show('＋其他月份',base&~YE)
    show('＋族群熱(前30%)',base&(heat>=.7)); show('＋族群冷(後30%)',base&(heat<=.3)); show('＋題材＋族群熱',base&th&(heat>=.7))
    show('＋題材＋出量',base&th&vol&(C>m[20])); show('＋盤勢多頭',base&UP); show('＋盤勢空頭',base&~UP)
