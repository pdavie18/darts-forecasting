"""Frozen model adapters. All history is exclusive of the requested cutoff date."""
import os,json,sys,importlib.util,hashlib,datetime as dt,functools,unicodedata,re
from pathlib import Path
import numpy as np,pandas as pd
from scipy.stats import poisson
from refresh import ROOT,R,P,sha
if not __debug__:raise RuntimeError('Enable Python assertions')
Q=R/'Phase13/Stage1B/params'
def read(f):return json.loads(f.read_text())
def mod(n):
 saved=os.getcwd()
 try:
  s=importlib.util.spec_from_file_location('darts'+str(n),P/f'Stage{n}/engine.py')
  m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
 finally:os.chdir(saved)
stat=mod(2);anal=mod(4);struct=mod(6)
LEGS={'Players Championship':[11,13,15],'European Tour':[11,13,15],'European Championship':[11,19,21],'Grand Slam':[9,19,31],'UK Open':[11,19,21],'Players Championship Finals':[11,19,21],'Premier League':[11,15,19,21],'World Series':[11,13,15,19,21],'Champions League':[19,21],'Masters':[11,19,21],'Nordic Baltic Pro Tour':[11],'Asia Tour':[9],'Asian Championship':[9,11],'North American Championship':[11]}
SETS={'Masters':[5,7,9,11],'World Championship':[5,7,9,11,13]}
BLOCK=['World Grand Prix','World Matchplay','World Cup','Women’s World Matchplay']
MODELS=['D+X2','A2','M1','D+X0']
def normal(s):return re.sub('[^a-z0-9]','',unicodedata.normalize('NFKD',s.lower().replace('ø','o').replace('ł','l')))
def check(ok,msg):
 if not ok:raise ValueError(msg)
def rules(comp,mode,bo,per,dec,models,year):
 check(type(bo)==int and type(per)==int,'Use integer distances.')
 check(mode in ('legs','sets') and bo in (SETS if mode=='sets' else LEGS).get(comp,[]),'Unsupported competition or best-of distance for this format. No rule substitution.')
 check(isinstance(models,list) and models and set(models)<=set(MODELS) and len(set(models))==len(models),'Select supported models.')
 check(year>=2022,'No approved fit before 2022.')
 if year==2022:check(set(models)<={'D+X2','D+X0'},'2022 supports statistical models only.')
 if mode=='legs':
  check(not per and dec=='none','Leg play cannot include set rules.')
  return bo,0,0
 check(year>=2025,'Set forecasts require the 2025 or later parameter vintage.')
 if comp=='Masters':
  check(per==2 and dec=='standard','Masters sets require first to two legs and a standard decider.')
  return 3,bo,0
 check(per==3 and dec in ['standard','extended'],'World sets require first to three and an explicit decider.')
 check(models==['M1'],'Only M1 represents your explicit World deciding-set policy. Select M1 alone.')
 return 5,bo,6 if dec=='extended' else 0
def version_files(yr):
 if yr>=2025:return [P/'Stage1/models/specifications.json',P/'Stage2/models/count.json',P/'Stage4/models/frozen.json',P/'Stage5/models/final.npz']
 return [Q/f'{n}{yr}.json' for n in ('D','X')]+([Q/f'A{yr}.json',Q/f'M{yr}.npz'] if yr>2022 else [])
class Archive:
 def __init__(self,path=None):
  root=path or ROOT/'data'/(ROOT/'data/current').read_text().strip()
  self.meta=read(root/'manifest.json')
  for k,v in self.meta['hashes'].items():check(sha(root/k)==v,'Data snapshot integrity failed.')
  self.registry={v['player']:v for v in read(root/'players.json')}
  self.names={}
  for k,p in self.registry.items():
   for s in [p['name'],*p['aliases'].split(' | ')]:
    if s:self.names.setdefault(normal(s),set()).add(k)
  self.h=pd.read_parquet(root/'cache/sides.parquet')
  self.v=np.load(root/'cache/visits.npy',mmap_mode='r')
  self.ptr=np.r_[0,np.bincount(self.v[:,0]).cumsum()]
  self.daily=pd.read_parquet(root/'cache/daily.parquet')
  self.bounds=np.r_[0,np.flatnonzero(np.diff(self.h.day.values))+1,len(self.h)]
  self.idx=pd.factorize(self.h.player)[0]
  self.ids=dict(zip(self.h.player,self.idx))
  self.params={}
  baseline=read(P/'Stage7B/models.json');replay=read(Q.parent/'commitment.json')['files']
  self.runtime={}
  for k in ['Stage1/propensity.py','Stage2/engine.py','Stage4/engine.py','Stage5/fit.py','Stage5/transition.py','Stage5/routes.py','Stage6/engine.py','Stage6/sim.dylib']:
   digest=sha(P/k);check(digest==baseline.get('frozen/Phase12/'+k,replay.get(str(P/k))),'Engine hash mismatch '+k)
   self.runtime[k]=digest
  for yr in range(2022,2026):
   files=version_files(yr);hashes={f.name:sha(f) for f in files}
   for f in files:
    want=baseline['frozen/Phase12/'+str(f.relative_to(P))] if yr==2025 else replay[str(f.relative_to(Q.parent))]
    check(want==hashes[f.name],'Parameter hash mismatch '+f.name)
   spec=read(files[0]) if yr==2025 else dict(version=f'13.1B-{yr}',available_from=f'{yr}-01-01',aliases={},specs={'D':read(files[0])['coefficients']})
   if yr==2022:ac=mc=None
   else:
    ac=read(files[2]);ac=ac['final'] if yr==2025 else ac
    mc=dict(np.load(files[3]))
   self.params[yr]=(spec,read(files[1]),ac,mc,hashes)
  # Initialise the original engine with the snapshot's daily cache in memory.
  from propensity import PropensityEngine
  import tempfile
  with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
   folder=Path(tmp);(folder/'models').mkdir();(folder/'cache').symlink_to((root/'cache').resolve(),target_is_directory=True)
   (folder/'models/specifications.json').write_bytes(version_files(2025)[0].read_bytes())
   self.prop=PropensityEngine(folder)
 def resolve(self,label):
  if label in self.registry:key=label
  else:
   matches=self.names.get(normal(label),set())
   check(len(matches)==1,'Unknown or ambiguous name. Select a canonical ID from the player list.')
   key=next(iter(matches))
  check('/' not in self.registry[key]['name'] and '#pair:' not in key,'Team identities are unsupported. Select an individual.')
  return key
 @functools.lru_cache(maxsize=4)
 def snapshot(self,players,cut,day,need_kernel):
  stop=int(np.searchsorted(self.h.day.values,cut))
  check(stop>0,'No certified history before cutoff.')
  h=self.h.iloc[:stop];ids=self.idx[:stop];code=np.full(max(self.idx)+1,2,dtype=int)
  for i,k in enumerate(players):
   if k in self.ids:code[self.ids[k]]=i
  sides=code[ids];v=self.v[:self.ptr[stop]];i,r,y=v.T
  # Phase 11I excludes draw-capable variants from the exact-start finishing vector.
  use=struct.t.finish[r]&h.format.isin(['leg play','standard sets']).to_numpy()[i]
  rr=r[use];yy=y[use];ii=sides[i[use]]
  rate=np.bincount(rr,weights=rr==yy,minlength=171)/np.maximum(1,np.bincount(rr,minlength=171))
  offsets=100*np.bincount(ii,weights=(rr==yy)-rate[rr],minlength=3)/(np.bincount(ii,minlength=3)+200)
  pop=h[['n','legs','pts']].sum();strength=[]
  for pid in players:
   x=h[h.player==pid];a=x[['n','legs','pts']].sum()
   strength.append(((a.n+50*pop.n/pop.legs)/(a.legs+50),(a.pts+300*pop.pts/pop.n)/(a.n+300),int(len(x))))
  sn=None
  if need_kernel:
   # The two selected players and one pooled placeholder preserve the original field totals.
   history=struct.t.History(3)
   for lo,hi in zip(self.bounds,self.bounds[1:]):
    if lo>=stop:break
    assert hi<=stop
    sl=slice(self.ptr[lo],self.ptr[hi])
    history.update(sides[i[sl]],r[sl],y[sl],int(h.day.iat[lo]))
   assert history.day<cut<=day
   sn=history.snapshot(np.arange(2),day)
  return offsets,strength,sn,h.date.iat[-1].date()
 def profile(self,players,date,cut,comp,bo,sets,need_kernel):
  yr=min(cut.year,2025);spec,x,a,m,hashes=self.params[yr]
  import copy
  engine=copy.copy(self.prop);engine.model=spec
  profiles=[];rows=[]
  offsets,strength,sn,last=self.snapshot(players,cut.toordinal(),date.toordinal(),need_kernel)
  for j,p in enumerate(players):
   v=engine.forecast(p,date,comp,cut,'D')
   assert not v['last_observation'] or v['last_observation']<cut.isoformat()
   vl,ability,count=strength[j]
   v.update(name=self.registry[p]['name'],confidence=self.registry[p]['confidence'],matches=count,ability=ability,visits_per_leg=vl,finish_offset=offsets[j])
   profiles.append(v)
   rows.append(dict(D=v['probability'],vpl=vl,ability=ability,opp_ability=strength[1-j][1],finish=offsets[j],ofin=offsets[1-j],scheduled_legs=bo,scheduled_sets=sets,competition=comp))
  return profiles,pd.DataFrame(rows),sn,last
def simulation(kernel,bo,sets,cap,seeds,starter=None,block=1024):
 def sample(s):
  out=np.zeros((block,18),np.int32);d=np.zeros((15,502),np.uint64)
  rc=struct.lib.run(block,int(s),bo//2+1,(sets+1)//2,cap,0,*[q.ctypes.data for q in (*kernel,struct.ok,out,d)])
  assert rc==0 and out[:,2:4].sum()==d[1].sum() and out[:,16].sum()==d[3].sum()
  assert out[:,8:10].sum()==d[1,211:].sum() and out[:,4:6].sum()==d[0,211:].sum()
  assert out[:,6:8].sum()==d[0].sum()
  return out
 w=np.concatenate([sample(s) for s in seeds])
 if starter is not None:w=w[w[:,0]==starter]
 assert (w[:,12:14].sum(1)==w[:,16]).all() and (w[:,14:16].sum(1)==w[:,17]).all()
 units=w[:,14:16] if sets else w[:,12:14]
 assert (units.max(1)==(sets or bo)//2+1).all() and (w[:,1]==units.argmax(1)).all()
 assert (w[:,2:4]>=w[:,8:10]).all() and (w[:,2:4]<=2*w[:,16,None]).all()
 return w
def kernel(m,x,sn,bo):
 p=x.D.values
 k=struct.kernel(m,[sn,None],p,p,bo,old=False,val=False)
 c=k[0][:,:,2:,:]
 assert np.isfinite(c).all() and c.min()>=0 and np.diff(c,axis=-1).min()>=-1e-14 and (c[:,:,:,-1]==1).all()
 return k
