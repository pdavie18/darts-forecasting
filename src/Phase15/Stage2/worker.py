"""One isolated forecast. Never instantiate the Phase 14 ledger service."""
from build import *
import sys,datetime as dt,secrets
S=H.parent/'Stage1'
sys.path[:0]=[str(A),str(S)]
import calculator as c,adapters as ad
import interface as research
import m3,guard,identity16,selection
for engine in {ad.struct,m3.e}:guard.install(engine)
os.chdir(H)

import tempfile
# Archive's only temporary write is redirected to this process's private directory.
from propensity import PropensityEngine
class Operational(ad.Archive):
 def __init__(self,folder):
  orig=tempfile.TemporaryDirectory
  def local(*a,**kw):
   kw['dir']=H
   return orig(*a,**kw)
  tempfile.TemporaryDirectory=local
  try:super().__init__(folder)
  finally:tempfile.TemporaryDirectory=orig
  identity16.consolidate(self,folder,ad.normal)
def load(version=None):
 version=version or selection.versions()[0]
 ad.check(version in selection.versions(),'Unknown historical snapshot')
 root=H/'data'/version
 manifest=ad.read(root/'manifest.json')
 checklock=ad.read(H/'model_lock.json')
 for path,value in checklock.items():ad.check(sha(R/path)==value,'Model version changed. Stop for review.')
 ad.check(root.name==manifest['version']==hashlib.sha256(json.dumps({k:v for k,v in manifest.items() if k!='version'},sort_keys=True).encode()).hexdigest()[:16],'Snapshot fingerprint mismatch')
 for base,files in [(R,manifest['inputs']),(root,manifest['files'])]:
  for k,v in files.items():ad.check(sha(base/k)==v,'History integrity failed '+k)
 ar=[Operational(root/k) for k in ['original','expanded']]
 ar[0].registry=ar[1].registry
 ar[0].names=ar[1].names
 return manifest,ar
def package(w,st,key):
 w=w.astype(int);a=w[:,2:4];n=len(a)
 return dict(players=[dict(**c.summary(c.hist(a[:,i])),visits=w[:,4+i].mean(),visit_pmf=c.hist(w[:,4+i]),mean_se=a[:,i].std(ddof=1)/np.sqrt(n)) for i in range(2)],combined=c.summary(c.hist(a.sum(1))),joint=c.joint(a),correct=c.joint(w[:,14:16] if st else w[:,12:14]),winner=[(w[:,1]==j).mean() for j in range(2)],most=[(a[:,0]>a[:,1]).mean(),(a[:,1]>a[:,0]).mean(),(a[:,0]==a[:,1]).mean()],legs=w[:,16].mean(),leg_pmf=c.hist(w[:,16]),sets=w[:,17].mean(),set_pmf=c.hist(w[:,17]),count=n,seed=key,seeds=[str(m3.e.seed(f'M1|{key}|{l}')) for l in range(n//1024)],max_probability_se=.5/np.sqrt(n))
def checklaw(m):
 for p in m['players']:c.pmf(p['pmf'])
 if 'joint' not in m:return
 j=np.array(m['joint']);a,b=j[:,:2].astype(int).T
 for i,p in zip([a,b,a+b],[*m['players'],m['combined']]):
  assert np.allclose(np.bincount(i,weights=j[:,2]),p['pmf'])
 for k in ['winner','most','leg_pmf','set_pmf']:c.pmf(m[k])
 c.pmf([r[2] for r in m['correct']])
def describe(cdf):
 # Inspect the existing transition CDF for non-opening legs.
 score=np.diff(cdf[501],prepend=0).clip(0)
 r=np.arange(2,171)
 checkout=(cdf[r,r]-cdf[r,r-1]).clip(0,1)
 assert abs(score.sum()-1)<1e-10 and np.isfinite(checkout).all()
 return dict(score=score,checkout=checkout)

def integrity(m,target,sets,per,cap):
 for y in m['players']+([m['combined']] if 'joint' in m else []):
  p=np.asarray(y['pmf'])
  assert np.isfinite(p).all() and min(p)>=0 and abs(p.sum()-1)<1e-10
  assert abs(np.arange(len(p))@p-y['mean'])<1e-9
  assert np.allclose(p.cumsum()[:-1]+p[:0:-1].cumsum()[::-1],1,rtol=0,atol=1e-10)
 if 'joint' not in m:return
 assert abs(sum(x['mean'] for x in m['players'])-m['combined']['mean'])<1e-9
 wins=[0.,0.];duration=np.zeros(len(m['set_pmf' if sets else 'leg_pmf']))
 for a,b,p in m['correct']:
  assert max(a,b)==target and 0<=min(a,b)<target and p>=0
  wins[int(b>a)]+=p;duration[int(a+b)]+=p
 assert abs(sum(wins)-1)<1e-10 and np.allclose(wins,m['winner'])
 assert np.allclose(duration,m['set_pmf' if sets else 'leg_pmf'])
 if sets:
  legs=np.flatnonzero(m['leg_pmf'])
  assert legs.min()>=target*per and legs.max()<=(target*2-1)*(per*2-1)+2*max(0,cap-per)
 for field in ['leg']+(['set'] if sets else []):
  assert abs(c.avg(np.array(m[field+'_pmf']))-m[field+'s'])<1e-9

def run(a,manifest,archives):
 check=ad.check;now=dt.datetime.now(dt.timezone.utc)
 start=dt.datetime.fromisoformat(a['start']);check(start.utcoffset()==dt.timedelta(0),'Enter UTC time')
 date=start.date();cut=dt.date.fromisoformat(a['cutoff'])
 check(dt.date(2025,1,1)<=cut<=min(date,now.date()),'Use an exclusive cutoff from 2025 through the earlier of today or match day.')
 ids=(a['p1'],a['p2']);check(len(set(ids))==2 and all(p in archives[1].registry and archives[1].resolve(p)==p for p in ids),'Select two verified individual IDs.')
 a=dict(a)
 manual=a.get('routes') or [{},{}]
 check(len(manual)==2,'Two profile settings required')
 a['routeRequests']=manual
 a['routes']=[selection.resolve(pid,a['competition'],date,cut,r) for pid,r in zip(ids,manual)]
 changes=selection.overrides(a)
 comp=a['competition'];mods=a['models'];new=[k for k in mods if k in ['C1','C2','C3']];old=[k for k in mods if k not in new]
 check(len(set(mods))==len(mods) and mods,'Choose models')
 bo,st,cap=ad.rules(comp,a['mode'],a['bo'],a['per'],a['decider'],old or ['M1'],2025)
 check(not new or a['starter'] is None,'Challenger comparison requires the unknown starter protocol.')
 check(not new or comp!='World Championship' or (st==5 and cap==6),'Challengers support World BO5 extended only.')
 count=a['count'];seed=a.get('seed')
 if seed is None:seed=secrets.randbits(52)
 check(not new or count>=32768,'Use at least 32,768 challenger draws.')
 key=str(seed);inputs={k:a[k] for k in ['p1','p2','competition','mode','bo','per','decider','starter','count','fixture']}
 inputs.update(date=str(date),cutoff=str(cut),models=old or ['M1'],seed=seed)
 rep=[m3.e.seed(f'M1|{key}|{l}') for l in range(count//1024)] if new and count<=524288 else None
 rec=c.calculate(archives[0],inputs,rep)
 if not old:rec['models']={}
 warnings=rec['warnings']
 if a.get('dateOnly'):warnings.append('Match date only. Add a verified UTC start for prospective commitment.')
 elif start<=now:warnings.append('Retrospective preview only. This is a released operational snapshot.')
 if cut<dt.date(2026,12,17):warnings.append('Release on 16 December postdates the information boundary. Ineligible for prospective evaluation.')
 pair=[];data=[];profiles=[];cached_routes=pd.read_csv(R/'Phase13M/Stage6/routes.csv')
 if st or bo>=19:warnings.append('Limited validation in set play and long formats. Confirm stopping rules.')
 if new:warnings.append('M3 is the operational structural model. Superiority over M1 has not been established.')
 for k,ar in enumerate(archives):
  pp,features,sn,last=ar.profile(ids,date,cut,comp,bo,st,True)
  profiles.append(pp)
  fixed=ad.kernel(ar.params[2025][3],features,sn,bo)[0] if k==0 else None
  if k:
   rates=np.array([x['probability'] for x in pp])
   fixed=m3.e.kernel(m3.P,[sn,None],rates,rates,bo,val=False)[0]
  for j,p in enumerate(pp):p['transition']=describe(fixed[0,j])
  if (date-last).days>1:warnings.append(['Original','Expanded'][k]+' history ends '+str(last)+'. Check missing matches.')
  raw=np.zeros((2,4,181));i,r,y=ar.v.T
  rr=np.flatnonzero(m3.t.finish);pop=sn['C'][-1,rr].sum(1)
  for j,p in enumerate(pp):
   who=ids[j];rows=ar.h.index[(ar.h.player==who)&(ar.h.day<cut.toordinal())]
   ix=np.concatenate([np.arange(ar.ptr[z],ar.ptr[z+1]) for z in rows]) if len(rows) else np.array([],int)
   ix=ix[r[ix]>210];np.add.at(raw[j],(m3.t.band(r[ix]),y[ix]),1)
   assert raw[j].sum()==p['historical_visits']
   p['checkout']=np.average(m3.expit(sn['delta'][j,rr]),weights=pop)
   if p['historical_visits']<500:warnings.append(p['name']+' · sparse history in '+['original','expanded'][k])
   if not p['last_observation'] or (date-dt.date.fromisoformat(p['last_observation'])).days>90:warnings.append(p['name']+' · missing or stale personal history')
  data.append(dict(id=np.arange(2),latest=last.toordinal(),raw=raw,C=sn['C'][:2],high=sn['high'],delta=sn['delta'],exact=sn['exact']))
 for j,who in enumerate(ids):
  route=a['routes'][j];kind=route['path'];source=route['source'].strip()
  protected=any(x[j]['history_class']=='Established' for x in profiles)
  # Include individually supported additional sides for the broad protection test alone.
  ss=pd.read_parquet(I/'sides.parquet',columns=['person','date','core'],filters=[('person','=',who)])
  yrs=ss[ss.date<str(cut)].groupby(ss.date.str[:4]).core.sum()
  prev=[yrs.get(str(date.year-y),0) for y in [1,2]]
  protected=protected or (min(prev)>0 and sum(prev)>=500)
  pc=archives[1].h
  prior_pc=((pc.player==who)&(pc.competition=='Players Championship')&(pc.date>=pd.Timestamp(date.year,1,1))&(pc.day<cut.toordinal())).any()
  method,note,verified=selection.choose(research.select,route,protected,prior_pc,comp,date,cut)
  if not protected and method=='individual':warnings.append(profiles[0][j]['name']+' · '+note)
  pair.append(dict(player=who,id=j,ord=date.toordinal(),fixture=key,scheduled_legs=bo,scheduled_sets=st,protect=protected,date=str(date),D=profiles[0][j]['probability'],E1=profiles[1][j]['probability'],method=method))
  bundle=None
  if method!='individual':
   bundle=m3.library(method,date.year,who)
   assert str(bundle['last'])<str(cut)
   warnings.append(profiles[0][j]['name']+' · '+method+' representative profile. '+str(len(bundle['D'])-1)+' donors. Limited or provisional evidence.')
  for k,pp in enumerate(profiles):
   p=pp[j];n=p['historical_visits']
   p['archived_routes']=cached_routes[(cached_routes.person==who)&(cached_routes.entry<str(cut))].fillna('').to_dict('records')
   p.update(verified=verified,protected=protected,method=method,note=note,donors=0,personal=None,assigned=p['probability'])
   if bundle:
    law=m3.make(m3.blend(bundle,data[k]['raw'][j],data[k]['C'][j]))[0,0] if method=='R4' else m3.make(bundle)[1:,0].mean(axis=0)
    p['representativeTransition']=describe(law)
    p.update(donors=len(bundle['D'])-1,donor_end=str(bundle['last']),personal=n/(n+300) if method=='R4' else 0,assigned=m3.blend(bundle,data[k]['raw'][j],data[k]['C'][j])['D'][0] if method=='R4' else bundle['D'][1:].mean())
 pair=pd.DataFrame(pair)
 for tag in new:
  if tag=='C3':
   import observer16
   rec['trace']=observer16.capture(m3.e)
  k=int(tag!='C2');z=m3.forecast(pair,data[k],k,tag!='C1',cap,count//1024)
  rec['models'][tag]=package(z['w'],st,key)
  if tag=='C2' and all(pair.method=='individual') and 'M1' in old:assert rec['models']['M1']['joint']==rec['models'][tag]['joint']
 for tag,o in rec['models'].items():
  k=int(tag in ('C1','C3'));checklaw(o)
  integrity(o,a['bo']//2+1,st,a['per'],cap)
  o.update(history=archives[k].meta['version'],assignment=list(pair.method) if tag in ('C2','C3') else ['individual']*2)
  if new and tag=='M1':o['seed']=seed
 rec.update(request=a,operational='16.3-CDF-1',overrides=changes,qualification_revision=selection.revision,identity_revision=identity16.revision,snapshot=manifest,history=profiles,start=a['start'],created=dt.datetime.now(dt.timezone.utc).isoformat(),seed=seed)
 return json.loads(c.dumps(rec))
if __name__=='__main__':
 try:
  req=json.load(sys.stdin)
  print(c.dumps(run(req,*load(req.get('snapshotChoice')))))
 except ValueError as ex:print(c.dumps(dict(error=str(ex))))
