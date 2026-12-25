import sys;sys.path.insert(0,'/home/user/Edublog/paper-trading')
import pandas as pd,numpy as np,pathlib,json,sameday as sd
from signals import charges
P=pd.read_parquet('work/sameday.parquet',filters=[('t','==',12)]) if 0 else pd.read_parquet('work/sameday.parquet')
q,_=sd.predict(P,[2024,2025,2026]);m=(P.day>='2024-01-01')&(P.t==12)&~P.near;P=P[m].assign(q=q[m]);g=P.groupby('day').q;P['side']=np.where(g.rank(ascending=False,method='first')<=3,1,np.where(g.rank(method='first')<=3,-1,0));T=P[P.side!=0].copy();T['name']=T.name.astype(str);T.to_parquet('work/t1_trades.parquet')
R=[]
for n,x in T.groupby('name'):
    b=pd.read_parquet(f'nbars/{n}.parquet');b=b[b.day>='2023-10-01'];p=b.pivot_table(index='day',columns='bar',values='close').reindex(columns=range(75));r=np.log(p).diff(axis=1).iloc[:,6:72];r=r.sub(r.mean(axis=1),axis=0);c=(r.to_numpy()[:,1:]*r.to_numpy()[:,:-1]);c=pd.Series(np.nanmean(c,axis=1),p.index).rolling(40,min_periods=10).mean()
    tv=(b.close*b.volume).groupby(b.day).sum().rolling(20).median().shift(1);v5=(b[b.bar==12].set_index('day').eval('close*volume'));R.append(pd.DataFrame({'name':n,'half':(np.sqrt((-c).clip(lower=0))).reindex(x.day).to_numpy(),'cr':tv.reindex(x.day).to_numpy()/1e7,'v5':v5.reindex(x.day).to_numpy()/1e5,'net':(x.side*x.y).to_numpy(),'side':x.side.to_numpy(),'day':x.day.to_numpy()}))
D=pd.concat(R);D['b']=pd.qcut(D.cr,4)
print('trades',len(D),'companies',D.name.nunique());print('half-spread estimate % median/mean',round(D.half.median()*100,3),round(D.half.mean()*100,3));print(D.groupby('b',observed=True).agg(n=('net','size'),before_pct=('net',lambda x:round(x.mean()*100,3)),half=('half',lambda x:round(x.mean()*100,3)),lakh_in_5min=('v5','median')))
base=charges(1e5,0);d=D.assign(after=D.net-base-2*D.half.fillna(D.half.mean())).groupby('day').after.mean();print('after own spread',sd.nw(d,5).round(2),round(d.mean()*1e4,1),d.groupby(d.index.year).sum().mul(100).round(1).to_dict())
g=D.groupby('day').net.mean()
for s in (.0002,.0005,.0007,.0009,.001):
    z=g-charges(1e5,s);print('slippage',s,'all',round(z.mean()*24800,1),'2025-26 only',round(z['2025':].mean()*24800,1))
