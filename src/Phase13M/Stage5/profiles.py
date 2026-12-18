from common import *
from functools import lru_cache
raw=dict(np.load('raw.npz'));idx=pd.Index(raw['ids'])
c=pd.DataFrame(raw['c'],columns=['side','r','y']).set_index('side')
d=pd.read_csv('donors.csv').fillna({'other':''})
def counts(ids):
 B=np.zeros((4,181));C=np.zeros((211,181),int)
 if len(ids):
  j=idx.get_indexer(ids);assert min(j)>=0
  B=raw['B'][j].sum(0).astype(float)
  z=c.loc[c.index.intersection(ids)];assert len(z)==(a.loc[ids].visits-a.loc[ids].core).sum();np.add.at(C,(z.r,z.y),1)
 return B,C
def fit(B,C,sub,year):
 B=B.copy();pop=C.sum(0);n=len(B)
 X=B.sum(1);u=X[:,180]/X.sum(1)
 loo=lambda a:(a.sum(0)-a)/(len(a)-1)
 p=(X[:,180]+150*loo(u))/(X.sum(1)+150)
 X[:,180]=0;B[:,:,180]=0
 prior=norm(loo(norm(X))+1e-8*t.legal);prior[:,180]=0;prior=norm(prior)
 w=150*(1-loo(u));alpha=w/(w+X.sum(1))
 non=(1-alpha[:,None])*norm(X)+alpha[:,None]*prior
 high=norm(B+150*norm(B.sum(0)+.05*t.legal));high[:,:,180]=0;high=norm(high)
 mix=norm(B.sum((0,2)))
 for _ in range(150):
  agg=np.einsum('b,nby->ny',mix,high)
  if abs(agg-non).max()<1e-12:break
  high=norm(high*(non/np.maximum(agg,1e-100))[:,None,:])
 assert abs(agg-non).max()<1e-10
 h=t.History(n);h.C[:-1]=C;h.C[-1]=pop
 sn=h.snapshot(np.arange(n),1)
 legal=t.finish[:211];cp=expit(sn['delta'])*legal
 base=t.base(sn,np.repeat(np.arange(n),209),np.tile(np.arange(2,211),n)).reshape(n,209,181)
 base[:,:,180]=0;base=np.pad(norm(base),((0,0),(2,0),(0,0)))
 def fixed(x,w):return np.concatenate([norm((x*w[...,None]).sum(0))[None],x])
 high=fixed(high,(1-p)[:,None]);base=fixed(base,1-cp)
 cp=np.vstack([cp.mean(0),cp]);p=np.r_[p.mean(),p]
 non=np.einsum('b,nby->ny',mix,high)
 full=(1-p[:,None])*non;full[:,180]=p
 return dict(ids=np.r_[-1,sub.index.values],people=np.array(['fixed',*sub.person],dtype=str),year=np.array(year),last=np.array(sub["last"].max()),D=p,high=high,base=base,checkout=cp,bandMix=mix,startMix=norm(pop.sum(1)*legal),non=non,score=full,nonPrior=alpha,fieldIDs=sub.person.to_numpy(dtype=str))
def extract(year,n,extra=True):
 sub=d[(d.year<year)&(d.window==n)].copy()
 assert sub.person.is_unique and sub['last'].max()<str(year)+'-01-01'
 def ids(u):return list(map(int,(u.sides+' '+(u.other if extra else '')).split()))
 B,C=map(np.stack,zip(*(counts(ids(u)) for u in sub.itertuples())))
 return B,C,sub
@lru_cache(3)
def bundle(year,drop):
 B,C,sub=extract(year,10);j=sub.person.ne(drop).values
 b=fit(B[j],C[j],sub[j],year);check(b)
 assert drop not in b['people']
 return b
def blend(b,person,date,strength):
 own=a[(a.person==person)&(a.date<date)]
 B,C=counts(own.side.to_list());X=B.sum(0);N=X.sum()
 assert N==own.core.sum()
 p=(X[180]+strength*b['D'][0])/(N+strength)
 high=B+strength*b['bandMix'][:,None]*(1-b['D'][0])*b['high'][0];high[:,180]=0
 high=norm(high)
 mix=norm(B.sum(1)-B[:,180]+strength*(1-b['D'][0])*b['bandMix'])
 cp=b['checkout'][0].copy();legal=t.finish[:211];r=np.flatnonzero(legal)
 n=C[r].sum(1);y=C[r,r];delta=0
 for _ in range(7):
  q=expit(t.logit(cp[r])+delta)
  delta+=((y-n*q).sum()-20*delta)/((n*q*(1-q)).sum()+20)
 cp[r]=expit(t.logit(cp[r])+delta)
 L=C*t.mask[:211];L[:,180]=0
 base=norm(L+np.where(legal,120,80)[:,None]*b['base'][0])
 non=mix@high;score=(1-p)*non;score[180]=p
 v=dict(high=high[None],base=base[None],D=np.array([p]),checkout=cp[None],non=non[None],score=score[None],bandMix=mix,startMix=b['startMix'])
 assert np.allclose(score.sum(),1) and np.allclose(base[2:].sum(1),1) and not base[~t.mask[:211]].any()
 return v
if __name__=='__main__':
 out=[];Path('profiles').mkdir(exist_ok=True)
 for n in (1,5,10,15):
  for extra in (False,True):
   B,C,s=extract(2025,n,extra)
   b=fit(B,C,s,2025);check(b)
   tag=str(n)+('plus' if extra else 'main')
   np.savez_compressed('profiles/'+tag,**b)
   for j,u in enumerate(s.itertuples(),1):
    q=b['score'][j];x=norm(B[j-1].sum(0));N=B[j-1].sum()
    out.append(dict(window=tag,person=u.person,region=u.region,matches=u.matches,visits=N,prior=150/(N+150),raw=x@t.Y,raw180=x[180],mean=q@t.Y,non=b['non'][j]@t.Y,maximum=q[180],p100=q[100:].sum(),p140=q[140:].sum(),p162=q[162:].sum(),checkout=b['checkout'][j]@b['startMix'],sampleSE=np.sqrt((x@(t.Y-x@t.Y)**2)/N)))
 save(pd.DataFrame(out),'profile_detail')
 print('validated',len(out))
