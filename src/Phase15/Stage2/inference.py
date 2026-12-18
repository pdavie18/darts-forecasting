import numpy as np,pandas as pd
from scipy.stats import t
def infer(loss):
 rows=[]
 for (group,endpoint),d in loss.reset_index().groupby(['population','endpoint']):
  for model in ['C1','M1']:
   y=d[model+' gain'].values;gain=y.mean()
   def jack(a):
    labels,ids=np.unique(a,return_inverse=True);k=a.shape[1]
    count=np.bincount(ids.ravel());s=np.bincount(ids.ravel(),weights=np.repeat(y,k))
    if count.max()>=len(y):return len(labels),np.nan
    z=(y.sum()-s)/(len(y)-count)
    return len(labels),np.sqrt(len(z)-1)*z.std()
   people,p=jack(d[['p1','p2']].values);eds,e=jack(d[['edition']].values)
   se=np.maximum(p,e);df=min(people,eds)-1
   stat=gain/se if se>0 else np.nan
   rows.append(dict(group=group,endpoint=endpoint,baseline=model,fixtures=len(d),people=people,editions=eds,gain=gain,se=se,lower=gain-t.ppf(.975,df)*se,upper=gain+t.ppf(.975,df)*se,oneSidedLower=gain-t.ppf(.95,df)*se,p=2*t.sf(abs(stat),df)))
 out=pd.DataFrame(rows)
 z=out[out.group=='international'].sort_values('p')
 if len(z)==4 and z.p.notna().all():out.loc[z.index,'holm']=np.minimum(1,np.maximum.accumulate(z.p.values*np.arange(4,0,-1)))
 return out
