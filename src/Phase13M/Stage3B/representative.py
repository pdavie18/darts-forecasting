"""Read-only M1 adapter. Build once per information set, draw once per match."""
import sys,os
from pathlib import Path
import numpy as np,pandas as pd
from scipy.special import logit,expit
ROOT=Path(__file__).resolve().parent
P=ROOT.parents[1]/'Phase12'
def backend():
 old=os.getcwd();paths=sys.path[:]
 try:
  sys.path.insert(0,str(P/'Stage6'))
  import engine
  assert Path(engine.__file__).resolve()==P/'Stage6/engine.py'
  return engine
 finally:
  os.chdir(old);sys.path[:]=paths
M=backend();t=M.t
def norm(x):return x/np.maximum(x.sum(-1,keepdims=True),1e-100)
def build(year,target):
 """Uses only completed cohorts strictly before year. target is a canonical person ID."""
 if not isinstance(target,str) or not target.strip():raise ValueError('Provide target ID')
 meta=pd.read_csv(ROOT/'donors.csv')
 subset=meta[(meta.yr<year)&(meta.person!=target)]
 if subset.empty:raise ValueError('No eligible earlier cohort')
 assert subset.end.max()<str(year)+'-01-01'
 with np.load(ROOT/'evidence.npz') as src:
  B=src['B'][subset.row].astype(float);C=src['C'][subset.row]
 n=len(C)
 # Equal-person field, leave self out of individual smoothing
 X=B.sum(1);L=X.sum(1);H=X[:,180];u=H/L
 field=lambda a:(a.sum(0)-a)/(n-1) if n>1 else a
 p=(H+150*field(u))/(L+150)
 X[:,180]=0;B[:,:,180]=0
 smooth=norm(field(norm(X))+1e-8*t.legal);smooth[:,180]=0;smooth=norm(smooth)
 alpha=.5*(150/(150+subset_counts(subset,'QAll'))+150/(150+subset_counts(subset,'P15')))
 # Non-maximum population fraction under the legacy two-source mixture
 w=[] 
 for label in ('QAll','P15'):
  nn,hh=subset_counts(subset,label,True)
  w.append((nn-hh+150*(1-field(u)))/(nn+150))
 a=alpha*(1-field(u))/(.5*(w[0]+w[1]))
 non=(1-a[:,None])*norm(X)+a[:,None]*smooth
 # Match aggregate shape exactly while preserving four score-state bands
 mix=norm(B.sum((0,2)))
 base=norm(B.sum(0)+.05*t.legal);base[:,180]=0
 high=norm(B+150*norm(base))
 for j in range(150):
  agg=np.einsum('b,nby->ny',mix,high)
  if np.max(abs(agg-non))<1e-12:break
  high=norm(high*(non/np.maximum(agg,1e-100))[:,None,:])
 assert np.max(abs(agg-non))<1e-10
 # Unchanged M1 checkout intercept, personal offset and conditional failure/setup law
 hist=t.History(n);hist.C[:-1]=C;hist.C[-1]=C.sum(0)
 sn=hist.snapshot(np.arange(n),1)
 legal=t.finish[:211]
 cp=expit(sn['delta'])*legal
 shape=t.base(sn,np.repeat(np.arange(n),209),np.tile(np.arange(2,211),n)).reshape(n,209,181)
 shape[:,:,180]=0
 shape=np.pad(norm(shape),((0,0),(2,0),(0,0)))
 cmix=norm(C.sum((0,2))*legal)
 # Row zero is the fixed barycentre, all remaining rows are intact donors
 def fixed(x,weights):
  return np.concatenate([norm((x*weights[...,None]).sum(0))[None],x])
 high=fixed(high,(1-p)[:,None]);shape=fixed(shape,1-cp)
 cp=np.vstack([cp.mean(0),cp]);p=np.r_[p.mean(),p]
 non=np.einsum('b,nby->ny',mix,high)
 full=(1-p[:,None])*non;full[:,180]=p
 return dict(ids=np.r_[-1,subset.id.values],people=np.array(['J0',*subset.person],dtype=str),year=np.array(year),last=np.array(subset.end.max()),D=p,high=high,base=shape,checkout=cp,bandMix=mix,startMix=cmix,non=non,score=full,nonPrior=a)
def subset_counts(subset,label,both=False):
 d=pd.read_csv(ROOT.parent/'Stage3/windows.csv')
 x=d[d.window==label].set_index('id').loc[subset.id]
 return (x.core.values,x.core180.values) if both else x.core.values
def sample_index(bundle,rng,model='J1'):
 if model not in ('J0','J1'):raise ValueError(model)
 return 0 if model=='J0' else int(rng.integers(1,len(bundle['D'])))
def snapshot(bundle,indices):
 """Prepared conditional densities only. Never call History.update on this."""
 ids=np.asarray(indices,int)
 if (ids<0).any() or (ids>=len(bundle['D'])).any():raise IndexError
 delta=np.zeros((len(ids),211));ok=t.finish[:211]
 delta[:,ok]=logit(bundle['checkout'][ids][:,ok])
 return dict(high=bundle['high'][ids],ids=np.arange(len(ids)),delta=delta,C=bundle['base'][ids],exact=np.zeros((211,181))),bundle['D'][ids]
def replace_side(sn,D,side,bundle,index):
 """Copy an existing two-player snapshot. Keep the unchanged opponent law."""
 if side not in (0,1):raise IndexError
 snap,p=snapshot(bundle,[index]);opp=1-side
 out=dict(ids=np.arange(2),delta=sn['delta'].copy(),high=sn['high'].copy(),C=np.zeros((2,211,181)),exact=np.zeros((211,181)))
 out['C'][opp,2:]=t.base(sn,np.full(209,opp),np.arange(2,211))
 for name in ['delta','high','C']:out[name][side]=snap[name][0]
 values=np.array(D,dtype=float,copy=True);values[side]=p[0]
 return out,values
if __name__=='__main__':
 b=build(2027,'__historical_summary__')
 np.savez_compressed(ROOT/'profiles.npz',**b)
 print(b['score'][0]@np.arange(181.),b['D'][0],b['checkout'][0]@b['startMix'])
