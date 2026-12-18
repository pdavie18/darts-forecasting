"""Run against authorised local archives only. No simulator imports."""
from pathlib import Path
import numpy as np,pandas as pd,json,sys
R=Path(sys.argv[1]).resolve()
A=R/'Phase15/Stage4A'; B=A.parent/'Stage4B'; O=A.parent/'Stage2/data'
O=O/(O/'current').read_text().strip()/'expanded'
assert O.parent.name=='0e018e6c23887dda'
names={x['player']:x['name'] for x in json.load(open(O/'players.json'))}
f=pd.read_csv(R/'Phase12/Stage8A/eligible.csv').set_index('row')
h=pd.read_csv(B/'inputs.csv')
out=dict(matches=[],profiles={},traces={},stats={})
ids=[200,6,956,1061,1074,1269,597,600]
direct=np.load(B/'direct.npz')
def pm(a):
 assert min(a)>=-1e-13 and abs(sum(a)-1)<1e-9
 return np.trim_zeros(a.clip(0),'b').tolist()
def sparse(a):return [[int(i),int(j),a[i,j]] for i,j in zip(*np.where(a>0))]
for i in ids:
 x=f.loc[i];v=h[h.row==i].sort_values('side')
 assert list(v.player)==[x.a,x.b]
 out['matches'].append(dict(names=[names[x.a],names[x.b]],date=x.date,comp=x.competition,round=x.round_label,format=f'Best of {x.scheduled_sets} sets · BO{x.scheduled_legs} legs per set' if x.scheduled_sets else f'Best of {x.scheduled_legs} legs',evidence=x.evidence,models={k:[pm(a) for a in direct[k.replace('+','_')][2*i:2*i+2]] for k in ['A2','D+X2','D+X0']},p=[v.E1.tolist(),v.D.tolist()]))
for name,key in [('M3','C1'),('M1','M1')]:
 z=np.load(B/(key+'.npz'));z={k:z[k][ids] for k in z.files}
 for j,m in enumerate(out['matches']):
  a,b=z['individual'][j];q=z['joint'][j].reshape(64,64);c=z['combined'][j]
  assert np.allclose(q.sum(0),b[:64]) and np.allclose(q.sum(1),a[:64]) and np.allclose(np.bincount(np.indices(q.shape).sum(0).flatten(),q.flatten(),minlength=128),c)
  batch=z['batch'][j,2];assert np.allclose(batch.sum(0)/batch.sum(),c)
  m['models'][name]=[pm(a),pm(b),pm(c),pm(z['winner'][j]),*[pm(z[k][j]) for k in ['legs','sets','exposureA','exposureB']],sparse(q),sparse(z['score'][j].reshape(32,32)),(batch[:,6:].sum(1).cumsum()/batch.sum(1).cumsum()).tolist()]
def vec(a):return [float('%.8g'%x) if x>1e-14 else 0 for x in a]
laws=np.load(A/'laws.npz');exact=pd.read_csv(A/'exact.csv.gz')
for p in pd.read_csv(A/'propensities.csv').itertuples():
 key=p.model+' '+p.name;w=laws[key]
 d=exact[(exact.model==p.model)&(exact.name==p.name)&(exact.opening==0)&(exact.r==501)]
 raw=exact[(exact.model==p.model)&(exact.name==p.name)&(exact.opening==0)&(exact.r<=170)]
 raw=raw[~raw.r.isin([159,162,163,165,166,168,169])]
 out['profiles'][key]=dict(n=p.historical_visits,m=p.historical_matches,e=round(p.effective_visits),p=p.probability,last=p.last_observation,status=p.history_class,checkout=raw[raw.score==raw.r].stateCount.sum()/raw.stateCount.sum(),layers=[vec(d[k]) for k in ['rawProb','decayedProb','finalPopulation','finalPersonal','nonMax']],states={str(r):[vec(w[o,r]) for o in [0,1]] for r in [501,361,309,302,299,221,211,204,197,196,188,180,170,65,40,32,16]})
z=np.load(A/'trace_laws.npz')
for k,g in pd.read_csv(A/'traces.csv',dtype={'seed':str}).groupby('trace'):
 if k not in ['sets_M3','established_M1','qualifier_M3','close_M3']:continue
 law=z[k];rows=[]
 for t in g.itertuples():
  p=law[int(t.leg==1),t.side,t.before]
  assert abs(p[t.credit]-t.probability)<1e-10 and t.before-t.credit==t.after
  rows.append([t.leg,t.player,t.before,t.credit,t.after,vec(p),t.set])
 out['traces'][k]=[t.seed,rows]
for k in ['scores','structure','thresholds']:
 d=pd.read_csv(B/(k+'.csv'))
 if k=='thresholds':d=d[d.line.isin([.5,1.5,2.5,3.5,4.5,5.5,6.5,7.5])]
 out['stats'][k]=json.loads(d.to_json(orient='records',double_precision=8))
Path('demo/data.js').write_text('const db='+json.dumps(out,separators=(',',':'),allow_nan=False).replace('<','\\u003c')+';')
