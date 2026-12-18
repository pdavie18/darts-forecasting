"""Offline approval-gated prospective registry and paired scoring. No live odds."""
from service import *
import numpy as np
def code():return digest(Path(__file__).read_text()+(H/'inference.py').read_text())
def write(p,x):
 with open(p,'x') as f:f.write(dumps(x))
def pin():
 q=json.loads((H/'proposal.json').read_text())
 with open(H/'calendar.csv') as f:rows=list(csv.DictReader(f))
 check(rows and len({r['fixture'] for r in rows})==len(rows),'Supply distinct scheduled fixtures')
 for r in rows:
  check(r['fixture'] and r['source'] and r['competition'] in q['competitions'] and r['edition'] and instant(q['from'])<=instant(r['start'])<instant(q['until']) and now()<instant(r['start']),'Missing evidence or outside calendar')
  if not r['exclusion']:check(r['p1'] and r['p2'] and r['p1']!=r['p2'] and r['decider'] and r['bo'],'Missing schedule')
 lock=dict(protocol=q,rows=rows,created=now().isoformat(),model=digest((H/'model_lock.json').read_text()),evaluation=code())
 write(H/'calendar.lock',lock);print(digest(dumps(lock)))
def measure(p,y,draws=None):
 x=np.arange(len(p));p=np.array(p);assert abs(p.sum()-1)<1e-9
 mu=p@x;v=p@(x-mu)**2;lo,hi=np.searchsorted(p.cumsum(),[.025,.975])
 mass=p[y] if y<len(p) else 0
 if draws:
  r=max(mu,.25)/(1+max(mu,.25));mass=(mass*draws+(1-r)*r**y)/(draws+1)
 return dict(loss=-math.log(mass),rps=float(((p.cumsum()-(x>=y))**2).sum()+max(0,y-len(p))),actual=y,mean=mu,bias=mu-y,variance=v,coverage95=int(lo<=y<=hi),**{f'over{i}.5':float(p[i+1:].sum()) for i in range(13)},**{f'hit{i}.5':int(y>i) for i in range(13)})
def eligible(s,r,lock):
 z=r['match']
 return (r['prospective'] and r['fixture']==s['fixture'] and instant(r['start'])==instant(s['start']) and instant(lock['approved'])<=instant(r['created'])<=instant(r['committed'])<instant(s['start']) and all(str(z[k])==s[k] for k in ('p1','p2','competition','mode','bo','per','decider')) and r['modelLock']==lock['model'] and z['starter'] is None and all(r['models'].get(k,{}).get('count')==lock['protocol']['draws'] for k in lock['protocol']['models']))
def status(s,rows,l):
 a=[r for r in rows if r['fixture']==s['fixture']]
 if s['exclusion']:return s['exclusion'],None
 good=[r for r in a if eligible(s,r,l)]
 if not good:return ('schedule, version, timing or model mismatch' if a else 'missing forecast' if instant(s['start'])<=now() else 'pending'),None
 r=good[0]
 if len(good)>1:return 'correction requires independent review',None
 return 'eligible',r
def compare(s,r,y):
 est=[p['history_class']=='Established' for p in r['history'][1]]
 roles=r['models']['C3']['assignment']
 group='established pairs' if all(est) else 'international' if any(est[1-j] and roles[j]=='R4' for j in [0,1]) else 'other'
 for k,m in r['models'].items():
  for j,p in enumerate([*m['players']]+([m['combined']] if 'joint' in m else [])):
   yield dict(fixture=s['fixture'],edition=s['edition'],p1=s['p1'],p2=s['p2'],population=group,model=k,side=['A','B','combined'][j],legError=m['legs']-y['legs'],opportunityError=p['visits']-y['visits'][j] if j<2 else sum(u['visits'] for u in m['players'])-sum(y['visits']),**measure(p['pmf'],y['counts'][j] if j<2 else sum(y['counts']),m.get('count')))
def main(cmd,args):
 if cmd=='lock':return pin()
 path=H/'calendar.lock';l=json.loads(path.read_text());key=digest(path.read_text())
 check(l['evaluation']==code() and l['model']==digest((H/'model_lock.json').read_text()),'Lock mismatch')
 approval=H/'approval.json'
 if cmd=='approve':
  check(args[0]==key and args[1].strip() and now()<min(instant(r['start']) for r in l['rows']),'Approval must precede schedule')
  return write(approval,dict(key=key,approved=now().isoformat(),authority=args[1]))
 l.update(json.loads(approval.read_text()));check(l['key']==key,'Wrong approval')
 book=Book(H/'ledger.sqlite')
 if cmd=='result':
  y=json.loads(Path(args[0]).read_text())
  check(any(s['fixture']==y['fixture'] and s['p1']==y['p1'] and s['p2']==y['p2'] and instant(s['start'])<now() for s in l['rows']),'Result mismatch')
  return book.result(y)
 check(cmd in ('track','score'),'Use track or score')
 with sqlite3.connect(book.path) as db:rows=book.read(db,'forecasts')[0]
 report=[];pairs=[]
 for s in l['rows']:
  label,r=status(s,rows,l);report.append(dict(s,status=label,record=r['id'] if r else ''))
  if r:pairs.append((s,r))
 import pandas as pd
 pd.DataFrame(report).to_csv(H/'tracking.csv',index=False)
 if cmd=='track':return
 check(now()>=instant(l['protocol']['until']),'Horizon is still open')
 results={x['fixture']:x for x in book.export()['results']}
 check(pairs and all(s['fixture'] in results for s,r in pairs),'Missing outcomes or no paired forecasts')
 d=pd.DataFrame([x for s,r in pairs for x in compare(s,r,results[s['fixture']])])
 d.to_csv(H/'paired_metrics.csv',index=False)
 d['endpoint']=np.where(d.side=='combined','combined','individual')
 d=d[d.model.isin(l['protocol']['models'])]
 g=d.groupby(['population','fixture','edition','p1','p2','endpoint','model']).mean(numeric_only=True).reset_index()
 loss=g.pivot(index=['population','fixture','edition','p1','p2','endpoint'],columns='model',values='loss')
 for k in ['M1','C1']:loss[k+' gain']=loss[k]-loss.C3
 from inference import infer
 infer(loss).to_csv(H/'inference.csv',index=False)
 loss.to_csv(H/'paired_gains.csv')
 g.groupby(['population','model','endpoint']).mean(numeric_only=True).to_csv(H/'mean_metrics.csv')
if __name__=='__main__':main(sys.argv[1],sys.argv[2:])
