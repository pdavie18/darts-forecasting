from pathlib import Path
import numpy as np,pandas as pd,sys
ROOT=Path(__file__).resolve().parent;J=ROOT.parent/'Stage3B'
sys.path.insert(0,str(J))
import representative as ref
from representative import t,M,P,expit,norm,snapshot,sample_index,replace_side
def build(family,year,target,alternative=False):
 if not target or not isinstance(target,str):raise ValueError('canonical target required')
 meta=pd.read_csv(ROOT/'donors.csv')
 sub=meta[(meta.family==family)&(meta.yr<year)&(meta.M1end<str(year)+'-01-01')&(meta.person!=target)]
 if len(sub)<2:raise ValueError('insufficient earlier linked donors')
 with np.load(ROOT/'evidence.npz') as z:B=z['B'][sub.row].astype(float);C=z['C'][sub.row]
 # Reference only exact-start mechanics, never prior maximum or scoring level
 field=pd.read_csv(J/'donors.csv')
 field=field[(field.yr<year)&~field.person.isin([target,*sub.person])]
 if field.empty:raise ValueError('no earlier finishing field')
 with np.load(J/'evidence.npz') as z:pop=z['C'][field.row].sum(0)
 n=len(sub);X=B.sum(1);u=X[:,180]/X.sum(1)
 loo=lambda a:(a.sum(0)-a)/(len(a)-1)
 p=(X[:,180]+150*loo(u))/(X.sum(1)+150)
 X[:,180]=0;B[:,:,180]=0
 prior=norm(loo(norm(X))+1e-8*t.legal);prior[:,180]=0;prior=norm(prior)
 w=150*(1-loo(u));alpha=w/(w+X.sum(1))
 if alternative:
  parts=[(sub[k+'core'].values,sub[k+'core180'].values) for k in ['selection','M1']]
  alpha=sum(w/(l+150) for l,h in parts)/sum((l-h+w)/(l+150) for l,h in parts)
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
 return dict(ids=np.r_[-1,sub.id.values],people=np.array(['fixed',*sub.person],dtype=str),year=np.array(year),last=np.array(max(sub.M1end.max(),field.end.max())),D=p,high=high,base=base,checkout=cp,bandMix=mix,startMix=norm(pop.sum(1)*legal),non=non,score=full,nonPrior=alpha,fieldIDs=field.person.to_numpy(dtype=str))
def check(b):
 # Same frozen one-step kernel tests as Stage3B
 for k in ['score','high','non','base','checkout']:
  a=b[k];assert np.isfinite(a).all() and a.min()>=0 and a.max()<=1
  if k!='checkout':assert abs((a[:,2:] if k=='base' else a).sum(-1)-1).max()<1e-10
 assert not b['score'][:,~t.legal].any() and not b['high'][:,:,180].any()
 assert np.array_equal(b['score'][:,180],b['D'])
 assert abs(b['score'][0]-b['score'][1:].mean(0)).max()<1e-11
 assert not b['base'][:,~t.mask[:211]].any()
 assert not b['checkout'][:,~t.finish[:211]].any()
 assert abs((b['score']@t.Y)-(1-b['D'])*(b['non']@t.Y)-180*b['D']).max()<1e-10
 assert np.allclose(((1-b['checkout'])[:,:,None]*b['base'])[1:].mean(0),(1-b['checkout'][0])[:,None]*b['base'][0])
 params=dict(np.load(P/'Stage5/models/final.npz'))
 n=len(b['D'])
 for j in range(0,n,2):
  ids=[j,min(j+1,n-1)];sn,p=snapshot(b,ids)
  a=np.diff(M.kernel(params,[sn,None],p,p,11,old=False,val=False)[0],axis=-1,prepend=0)
  assert abs(a[:,:,2:].sum(-1)-1).max()<1e-12 and a[:,:,2:].min()>=-1e-13
  assert abs(a[:,:,2:][:,:,~M.ok[2:].astype(bool)]).max()<1e-12
  rr=np.flatnonzero(t.finish);assert abs(a[:,:,rr,rr]-b['checkout'][ids][:,rr]).max()<1e-12
  f=params['opfrac'];assert abs(((1-f)*a[0,:,211:,180]+f*a[1,:,211:,180])@params['mix'][211:]-p).max()<1e-10
if __name__=='__main__':
 meta=pd.read_csv('donors.csv');out=[];vals=[]
 X=np.load('evidence.npz')['B'].sum(1)
 Path('profiles').mkdir(exist_ok=True)
 for family in [*meta.family.unique(),'J1']:
  for variant in (['frozen'] if family=='J1' else ['pooled','two_posteriors']):
   if family=='J1':b=dict(np.load(J/'profiles.npz'))
   else:
    b=build(family,2027,'__library__',variant!='pooled')
    if variant=='pooled':
     np.savez_compressed('profiles/'+family+'.npz',**b)
     if len(b['D'])>3:
      control=build(family,2027,str(b['people'][1]));assert b['people'][1] not in control['people'] and b['people'][1] not in control['fieldIDs']
   check(b)
   y=pd.DataFrame(dict(person=b['people'],profile=np.arange(len(b['D'])),mean=b['score']@t.Y,nonMean=b['non']@t.Y,maximum=b['D'],checkout=b['checkout']@b['startMix'],family=family,variant=variant))
   vals.append(y)
   def summarize(x,label):
    for k in ['mean','nonMean','maximum','checkout']:
     a=x[k];out.append([family,label,k,len(a),a.mean(),a.std(ddof=0),*a.quantile([.1,.5,.9]),a.min(),a.max()])
   summarize(y.iloc[1:],variant)
   if variant=='pooled':
    v=meta[meta.family==family];z=X[v.row].astype(float);p=norm(z)[:,180];q=norm(z[:,:180])@t.Y[:180]
    C=np.load('evidence.npz')['C'][v.row];rr=np.flatnonzero(t.finish)
    summarize(pd.DataFrame(dict(mean=norm(z)@t.Y,nonMean=q,maximum=p,checkout=C[:,rr,rr].sum(1)/C[:,rr].sum((1,2)))),'raw')
   print(family,variant,len(y),y.iloc[0][['mean','maximum','checkout']].tolist())
 pd.concat(vals).to_csv('profile_values.csv',index=False)
 pd.DataFrame(out,columns='family variant metric n mean sd p10 median p90 min max'.split()).to_csv('profile_summary.csv',index=False)
