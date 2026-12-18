"""Private batch preview and explicit result reconciliation."""
from pathlib import Path
import sys,json,os,math
root=Path(__file__).resolve().parents[1]/'runtime/Phase15/Stage2'
sys.path.insert(0,str(root))
import service
from evaluation import measure
os.umask(0o077)
if not __debug__:raise RuntimeError('Enable assertions')
def settle(x):
 book=service.Book(root/'ledger.sqlite')
 r=next(r for r in book.export()['forecasts'] if r['id']==x['forecast_id'])
 assert r['fixture']==x['fixture'] and [r['request'][k] for k in ['p1','p2']]==x['players']
 assert service.instant(x['completed'])<=service.now() and service.instant(x['completed'])>service.instant(r['start'])
 assert x['winner'] in [0,1] and x['source'].strip()
 scores={}
 for k,m in r['models'].items():
  q=[measure(p['pmf'],y,m.get('count')) for p,y in zip(m['players'],x['counts'])]
  if 'combined' in m:
   q.append(measure(m['combined']['pmf'],sum(x['counts']),m['count']))
   p=m['winner'][x['winner']]
   q.append(dict(winner_brier=(1-p)**2,winner_loss=-math.log(max(p,.5/(m['count']+1)))))
  scores[k]=q
 book.result(x)
 return dict(forecast=r['id'],prospective_flag=r['prospective'],scores=scores)
action={'preview':service.forecast,'settle':settle}[sys.argv[1]]
with open(sys.argv[2]) as src,open(sys.argv[3],'x') as out:
 for row in src:
  if row.strip():print(service.dumps(action(json.loads(row))),file=out,flush=True)
