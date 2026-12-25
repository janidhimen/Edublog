import pandas as pd, pyarrow.parquet as pq, json
d=pd.read_parquet('train-00000.parquet',filters=[('timestamp','>=',pd.Timestamp('2021-12-31 18:30',tz='UTC')),('timestamp','<',pd.Timestamp('2022-03-31 18:30',tz='UTC'))]) if True else None
s=pd.read_csv('symbols.csv').set_index('symbol'); print(s.type.value_counts().to_dict(), s.listed.value_counts().to_dict())
d['v']=d.close.astype(float)*d.volume; t=d.groupby('symbol').v.mean().sort_values(ascending=False)/1e7
A=set(pd.read_parquet('../work/p15A.parquet',columns=['name']).name.astype(str)); B=set(pd.read_parquet('../work/p15B.parquet',columns=['name']).name.astype(str))
al={'MM':'M&M'}; miss=[x for x in A|B if al.get(x,x) not in s.index]; print('missing from new set',miss)
ab={al.get(x,x) for x in A|B}
bad=s.name.fillna('').str.contains('ETF|BEES|MUTUAL|LIQUID|GOLD ?BEES|NIFTY|FUND',case=False)
c=[x for x in t.index if x not in ab and x in s.index and (s.type[x] in ('EQ','BE','BZ') or s.listed[x]!='yes') and not bad[x] and t[x]>=20]
print(len(c),'candidates over Rs 20 crore/day; delisted since:',int((s.listed.reindex(c)!='yes').sum())); C=c[:300]; print(t[C[-1]],C[:12],C[-5:]); json.dump(dict(A=sorted(A),B=sorted(B),C=C,delisted=[x for x in C if s.listed[x]!='yes']),open('groups.json','w'))
