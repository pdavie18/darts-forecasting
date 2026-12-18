"""Single-process forecasting service. Forecasts are committed before being returned."""
from adapters import *
import sqlite3,secrets,uuid,threading
VERSION='14.1.0'
def dumps(obj):return json.dumps(obj,default=lambda x:x.tolist(),allow_nan=False,sort_keys=True,separators=(',',':'))
def pmf(a):
 a=np.asarray(a,float)
 assert a.min()>=0 and abs(a.sum()-1)<1e-10
 return a/a.sum()
def hist(x):return pmf(np.bincount(x)/len(x))
def avg(p):return p@np.arange(len(p))
def summary(p):
 p=pmf(p);mu=avg(p);var=p@(np.arange(len(p))-mu)**2
 q=np.searchsorted(p.cumsum(),[.025,.1,.5,.9,.975])
 return dict(pmf=p,mean=mu,median=q[2],mode=p.argmax(),variance=var,sd=np.sqrt(var),p0=p[0],interval80=q[[1,3]],interval95=q[[0,4]])
def joint(a):
 u,n=np.unique(a,axis=0,return_counts=True)
 assert n.sum()==len(a)
 return [[int(x),int(y),int(z)/len(a)] for (x,y),z in zip(u,n)]
def monte(k,legs,sets,cap,n,seed,starter,replay):
 seeds=[];blocks=[];left=n
 while left>0:
  batch=replay if replay is not None else [int(hashlib.sha256(f'14.1|{seed}|{i}'.encode()).hexdigest()[:16],16) for i in range(len(seeds),len(seeds)+(left*(2 if starter!=None else 1)+1023)//1024)]
  seeds.extend(batch)
  b=simulation(k,legs,sets,cap,batch,starter);blocks.append(b);left-=len(b)
  assert len(seeds)<=4*n//1024+4 and (replay is None or left<=0)
 w=np.concatenate(blocks)[:n];a=w[:,2:4]
 return dict(players=[dict(**summary(hist(a[:,i])),visits=w[:,4+i].mean(),visit_pmf=hist(w[:,4+i]),mean_se=a[:,i].std(ddof=1)/np.sqrt(n)) for i in range(2)],
  combined=summary(hist(a.sum(1))),joint=joint(a),correct=joint(w[:,14:16] if sets else w[:,12:14]),
  winner=[(w[:,1]==i).mean() for i in (0,1)],most=[(a[:,0]>a[:,1]).mean(),(a[:,0]<a[:,1]).mean(),(a[:,0]==a[:,1]).mean()],
  legs=w[:,16].mean(),leg_pmf=hist(w[:,16]),sets=w[:,17].mean(),set_pmf=hist(w[:,17]),
  seed=None if replay is not None else seed,seeds=list(map(str,seeds)),count=n,max_probability_se=.5/np.sqrt(n))
def calculate(a,args,replay=None):
 extra=set(args)-set('date cutoff p1 p2 competition mode bo per decider starter count seed models fixture'.split())
 check(not extra,'Unsupported input or rule: '+', '.join(sorted(extra)))
 date=dt.date.fromisoformat(args['date']);today=dt.datetime.now(dt.timezone.utc).date()
 cut=dt.date.fromisoformat(args['cutoff']) if args.get('cutoff') else min(date,today)
 check(cut<=min(today,date),'Use a cutoff no later than today or the forecast date.')
 yr=min(cut.year,2025);comp=args['competition'];models=args.get('models',MODELS[:3])
 mode=args['mode'];bo=args['bo'];per=args.get('per',0);dec=args.get('decider','none')
 legs,sets,cap=rules(comp,mode,bo,per,dec,models,yr)
 players=(a.resolve(args['p1']),a.resolve(args['p2']))
 check(players[0]!=players[1],'Select two different players.')
 starter=args.get('starter');check(starter is None or (type(starter)==int and starter in (0,1)),'Invalid starter.')
 n=args.get('count',65536);seed=args.get('seed')
 if seed is None:seed=secrets.randbits(52)
 check(type(seed)==int and 0<=seed<2**53,'Use a whole seed below 2^53.')
 check(type(n)==int and 1024<=n<=524288 and n%1024==0,'Use 1,024–524,288 simulations in blocks of 1,024.')
 profiles,x,sn,last=a.profile(players,date,cut,comp,legs,sets,'M1' in models)
 _,c,ac,m,hashes=a.params[yr];results={};warnings=[]
 if last<date-dt.timedelta(days=1):warnings.append(f'Latest included match is {(date-last).days} days before the forecast date.')
 if date.year>last.year+1:warnings.append('Stale season coverage can change history classification and prior weight.')
 if starter!=None and models!=['M1']:warnings.append('Only M1 conditions on the known starter. Other forecasts ignore this input.')
 if yr<2025:warnings.append('Retrospective reconstruction using annual fits. Architecture selected later.')
 if cut.year!=date.year:warnings.append('Using parameter vintage available at the earlier cutoff.')
 if sets and comp=='World Championship':warnings.append('World decider supplied by user. Verify the edition and round rules.')
 for p in profiles:
  if p['confidence'] in ('local','provisional'):warnings.append(p['name']+' • identity needs confirmation. History may be split across records.')
  if p['history_class']!='Established':warnings.append(p['name']+' • limited history. Check identity and prior reliance.')
 for model in models:
  if model.startswith('D+'):
   family=c['sets' if sets else 'legs'];out=dict(players=[],legs=stat.base_exposure(c,legs,sets)[0]/family['visits'])
   for r in x.itertuples():
    v,o=stat.expected(c,legs,sets,stat.design(r.vpl,r.ability,r.opp_ability),model[2:])
    mu=v*r.D+o;tail=poisson.sf(127,mu)
    assert tail<1e-12
    out['players'].append(dict(**summary(poisson.pmf(np.arange(128),mu)),visits=v,outside=o,poisson_mean=mu,tail_above127=tail))
  elif model=='A2':
   z=anal.forecast(x,ac,'balance','basic',False,'empirical')
   assert np.allclose(z['L'][0],z['L'][1])
   L,S=pmf(z['L'][0]),pmf(z['S'][0])
   out=dict(legs=avg(L),leg_pmf=L,sets=avg(S),set_pmf=S,players=[dict(**summary(y),visits=avg(v),visit_pmf=v) for y,v in zip(z['Y'],z['N'])])
   if sets:out['set_leg_joint']=z['joint'][0]
  else:out=monte(kernel(m,x,sn,legs),legs,sets,cap,n,seed,starter,replay)
  results[model]=out
 match=dict(p1=players[0],p2=players[1],date=str(date),competition=comp,mode=mode,bo=bo,per=per,decider=dec,starter=starter)
 key=args.get('fixture') or 'local-'+hashlib.sha256(dumps(match).encode()).hexdigest()[:20]
 check(isinstance(key,str) and len(key)<=128,'Use a short fixture identifier.')
 return json.loads(dumps(dict(id=uuid.uuid4().hex,created=dt.datetime.now(dt.timezone.utc).isoformat(),version=VERSION,fixture=key,match=match,
  cutoff=str(cut),latest=str(last),data=a.meta,parameters=hashes,vintage='Phase12' if yr==2025 else 'Phase13.1B-'+str(yr),runtime=a.runtime,
  code={f:sha(ROOT/f) for f in ['calculator.py','adapters.py','refresh.py']},profiles=profiles,models=results,warnings=warnings)))
class Calculator:
 def __init__(self,ledger=ROOT/'ledger.sqlite',archive=None):
  self.archive=archive or Archive();self.path=ledger;self.lock=threading.Lock()
  with sqlite3.connect(ledger) as db:
   db.executescript("""CREATE TABLE IF NOT EXISTS forecasts(seq INTEGER PRIMARY KEY,id TEXT UNIQUE,label TEXT,body TEXT,hash TEXT);
   CREATE TRIGGER IF NOT EXISTS immutable BEFORE UPDATE ON forecasts BEGIN SELECT RAISE(ABORT,'immutable'); END;
   CREATE TRIGGER IF NOT EXISTS permanent BEFORE DELETE ON forecasts BEGIN SELECT RAISE(ABORT,'immutable'); END;""")
  self.history()
 def forecast(self,**inputs):
  with self.lock:
   rec=calculate(self.archive,inputs);body=dumps(rec)
   label=' · '.join([rec['match']['date'],*(p['name'] for p in rec['profiles']),rec['match']['competition'],rec['id'][:8]])
   with sqlite3.connect(self.path) as db:
    db.execute('BEGIN IMMEDIATE')
    prev=db.execute('SELECT hash FROM forecasts ORDER BY seq DESC LIMIT 1').fetchone()
    digest=hashlib.sha256(((prev or [''])[0]+body).encode()).hexdigest()
    db.execute('INSERT INTO forecasts(id,label,body,hash) VALUES (?,?,?,?)',(rec['id'],label,body,digest))
   return rec
 def history(self,key=None):
  prev='';result=[]
  with sqlite3.connect(self.path) as db:
   for uid,label,body,digest in db.execute('SELECT id,label,body,hash FROM forecasts ORDER BY seq'):
    prev=hashlib.sha256((prev+body).encode()).hexdigest()
    check(prev==digest and json.loads(body)['id']==uid,'Forecast ledger failed verification.')
    if uid==key:return json.loads(body)
    result.append([uid,label])
  check(key is None,'Unknown forecast.')
  return result[::-1]
