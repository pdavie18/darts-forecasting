import ctypes as ct,sys,os,hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'Stage5'))
import transition as t
import pandas as pd,numpy as np
os.chdir(ROOT)
cfg=t.read('config.json')
lib=ct.CDLL(str(ROOT/'sim.dylib'))
ptr=ct.c_void_p
lib.run.argtypes=[ct.c_int,ct.c_uint64]+[ct.c_int]*4+[ptr]*5
lib.tally.argtypes=[ptr]+[ct.c_int]*6
ok=t.mask.copy()
ok[t.finish,t.R[t.finish]]=True
ok=ok.astype('uint8')
cols='first winner y0 y1 n0 n1 visits0 visits1 core180_0 core180_1 checkout0 checkout1 legs0 legs1 sets0 sets1 legs sets'.split()
def source(val):
 os.chdir(ROOT.parent/'Stage5')
 try:
  for k,v in t.read('models/frozen.json')['hashes'].items():assert t.sha(k)==v
  h,v=t.load(val)
  return h,v,dict(np.load('models/'+('final' if val else 'early')+'.npz'))
 finally:os.chdir(ROOT)
def seed(key):return int(hashlib.sha256((str(cfg['seed'])+'|'+key).encode()).hexdigest()[:16],16)
def sample(h,val):
 a=h[(h.id%2==0)&h.supported&(h.split==('validation' if val else 'screen'))&~h.competition.isin(['World Matchplay','World Championship'])].copy()
 a['hash']=a.fixture.map(seed);a=a.sort_values('hash')
 a['scope']=np.select([a.scheduled_sets>0,~a.main],['Masters','regional'],default='main' if val else 'development')
 return pd.concat([b.head(cfg.get(k,len(b))) for k,b in a.groupby('scope') if val or k=='development'])
def snapshots(h,v,s):
 hist=[t.History(h.pid.max()+1) for _ in range(2)]
 ptr=np.r_[0,np.bincount(v.id).cumsum()]
 pid=h.pid.values;pc=h.pc.values
 ix=set(s.id)
 for day,j in h.groupby('date',sort=True).indices.items():
  d=day.toordinal()
  for i in sorted(ix.intersection(j)):
   assert h.date.iat[i+1]==day and h.fixture.iat[i]==h.fixture.iat[i+1]
   yield i,[k.snapshot(pid[i:i+2],d) for k in hist]
  sl=slice(ptr[j[0]],ptr[j[-1]+1])
  a,r,y=[v[c].values[sl] for c in ['id','r','y']]
  for k,m in zip(hist,[slice(None),pc[a]]):k.update(pid[a[m]],r[m],y[m],d)
def kernel(params,snaps,p,pc,fmt,old=False,val=True):
 z=t.centres(params,p,pc,val)
 prob=np.zeros((2,160,10,4))
 q=np.zeros((2,2,502,181))
 if old:
  assert val
  l,u,b=np.ogrid[1:161,1:11,0:4]
  prob[:]=t.expit(z[:,0,None,None,None]+t.legacy_effect(np.array([211,251,311,401])[b],l,u,u%2==1,fmt))
 for opening in range(1 if old else 2):
  i=np.repeat([0,1],500);r=np.tile(np.arange(2,502),2);a=np.ones_like(r)
  law=next(t.laws(params,*snaps,i,r,a*501,a*(2-opening),a,a==1,a*fmt,z[i],p[i],val,{'k':[not old,False,not old]}))[1]
  if old:
   law[r>210,180]=0;law=t.norm(law)
  assert np.all(law[~ok[r].astype(bool)]==0)
  q[opening,i,r]=law
 cdf=q.cumsum(-1)
 cdf[cdf>1]=1
 cdf=np.where(np.flip(np.cumsum(np.flip(q,-1),-1),-1)==0,1.,cdf)
 cdf[:,:,:,-1]=1
 return np.ascontiguousarray(cdf),prob
def simulate(kernel,n,key,bo,sets=0,cap=0,old=False):
 if bo%2!=1 or bo<1 or (sets and sets%2!=1) or n<1:raise ValueError('Invalid schedule or repetitions')
 out=np.zeros((n,18),np.int32);d=np.zeros((15,502),np.uint64)
 arrays=[*kernel,ok,out,d]
 err=lib.run(n,seed(key),bo//2+1,(sets+1)//2,cap,old,*[x.ctypes.data for x in arrays])
 if err:raise RuntimeError((key,err))
 assert out[:,2:4].sum()==d[1].sum() and out[:,6:8].sum()==d[0].sum() and out[:,16].sum()==d[3].sum()
 assert np.all(out[:,12]+out[:,13]==out[:,16]) and np.all(out[:,14]+out[:,15]==out[:,17])
 w=out[:,14:16] if sets else out[:,12:14]
 assert np.all(w.max(1)==(sets or bo)//2+1) and np.array_equal(w.argmax(1),out[:,1])
 return out,d
def observed(x):
 d=np.zeros((15,502),np.uint64)
 for _,g in x.groupby(['id','leg']):
  fut=int(g.core.sum()-1);prev=0
  for a in g.itertuples():
   lib.tally(d.ctypes.data,a.r,a.y,a.leg==1,a.turn<=2,prev,fut)
   prev=a.r<=170
 return d
def pilot(a):
 result=[]
 for n in [1024,2048,4096,8192,16384,32768]:
  v=np.array(a)
  e=[v.mean(2),v.var(2), (v>=2).mean(2)]
  def rms(x):return np.sqrt(x.var(1,ddof=1).mean()*v.shape[2]/n)
  tv=sum(rms((v==k).mean(2)) for k in range(v.max()+1))/2
  row=[n,*map(rms,e),tv];result.append(row)
  if all(x<=y for x,y in zip(row[1:],[.035,.1,.014,.025])):break
 else:raise ArithmeticError()
 pd.DataFrame(result,columns=['n','mean','variance','p2','tv_bound']).to_csv('tables/pilot.csv',index=False)
 print(result,flush=True)
 return n
