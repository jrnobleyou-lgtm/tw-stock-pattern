src=open('scripts/research/launch_rule.py').read().split("R={")[0]; exec(src)
import glob,os
I={}
for f in glob.glob('data/inst/*/[0-9]*.json'): I[os.path.basename(os.path.dirname(f))+'-'+os.path.basename(f)[:2]+'-'+os.path.basename(f)[2:4]]=json.load(open(f))
for f in glob.glob('inst/*.twse'):
    if os.path.exists(f[:-4]+'tpex'): a=json.load(open(f)); a.update(json.load(open(f[:-4]+'tpex'))); I[os.path.basename(f)[:10]]=a
ds=[x for x in idx if x>=min(I)]; ds=[x for x in ds if x in I]
f=pd.DataFrame({x:{c:v[0] for c,v in I[x].items()} for x in ds}).T.reindex(columns=W['C'].columns).fillna(0); t=pd.DataFrame({x:{c:v[1] for c,v in I[x].items()} for x in ds}).T.reindex(columns=W['C'].columns).fillna(0)
v=W['V'].reindex(ds).rolling(10).sum()/1000; N=(f+t).rolling(10).sum()/v; TT=t.rolling(10).sum()/v
fw={h:W['C'].shift(-h)/W['O'].shift(-1)-1 for h in (5,20)}; mxx=W['H'][::-1].rolling(20).max()[::-1].shift(-1)/W['O'].shift(-1)-1
z=D[deep&act&tech&D.date.isin(ds[9:])].copy(); ex=['4968','5388','3704','7750','3596','5269','8050','6414']
for n,M in (('N',N),('T',TT)): z[n]=[M.at[d,c] for d,c in zip(z.date,z.code)]
z['f5']=[fw[5].at[d,c] for d,c in zip(z.date,z.code)]; z['m20']=[mxx.at[d,c] for d,c in zip(z.date,z.code)]; z['f20']=[fw[20].at[d,c] for d,c in zip(z.date,z.code)]
def first(S):
    o=[];l={}
    for ix,c,i in S.sort_values(['code','i'])[['code','i']].itertuples():
        if c not in l or i-l[c]>20:o.append(ix);l[c]=i
    return S.loc[o]
print('有法人的訊號日',ds[9],'~',ds[-1])
for n,m in (('全部',z.N>-9),('法人買≥5%',z.N>=.05),('法人買≥10%',z.N>=.1),('投信買≥2%',z['T']>=.02),('法人賣≥5%',z.N<=-.05)):
    a=z[m]; b=a[a.date=='2026-12-14']; s=first(a.dropna(subset=['f20']))
    print(f'{n:<10} 12/14 {len(b)} 檔，8檔中 {b.code.isin(ex).sum()}，5日後漲≥15% {(b.f5>=.15).mean():.0%} | 9~11月 {len(s)} 次 20日內曾漲20% {(s.m20>=.2).mean():.0%} 抱20日平均 {s.f20.mean():+.1%}')
l=z[(z.date>='2026-12-21')]; l=l[l.N>=.05].sort_values('N',ascending=False).drop_duplicates('code'); print('12/21後符合',len(l)); print([(c,nm[c],main[c],round(float(x)*100)) for c,x in zip(l.code,l.N)][:40])
