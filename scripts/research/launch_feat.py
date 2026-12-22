import sys; sys.path.insert(0,'scripts/research')
from bottom_10y import *
import pickle
ex=['4968','5388','3704','7750','3596','5269','8050','6414']
hi120=H.rolling(120).max()
dsl=L.rolling(60).apply(lambda x:len(x)-1-np.argmin(x),raw=True)
Fe={'跌幅':1-lo60/hi120,'現離高':1-C/hi120,'離低天數':dsl,'離低漲幅':C/lo60-1,'20日幅':H.rolling(20).max()/L.rolling(20).min()-1,'均線差':hi/lo-1,'20線10日斜率':m[20]/m[20].shift(10)-1,'60線20日斜率':C.rolling(60).mean()/C.rolling(60).mean().shift(20)-1,'5日量/前20':V.rolling(5).mean()/v20.shift(5),'20日量/60日':v20/V.rolling(60).mean(),'日均張':v20/1000,'20日報酬':C/C.shift(20)-1}
pickle.dump((Fe,dict(O=O,H=H,L=L,C=C,V=V,liq0=clean&(v20>=2e5),clean=clean,m20=m[20],m60=C.rolling(60).mean())),open('fe.pkl','wb'))
for day in ('2026-12-14','2026-12-01'):
    print(day); print(pd.DataFrame({k:v.loc[day,ex] for k,v in Fe.items()}).T.round(2).to_string())
i=list(idx).index('2026-12-14')
print('12/14→12/21 漲幅',(C.loc['2026-12-21',ex]/C.loc['2026-12-14',ex]-1).round(3).to_dict())
