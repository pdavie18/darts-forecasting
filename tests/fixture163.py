"""An installation smoke test. No result join, network or ledger commitment."""
from pathlib import Path
import sys,datetime as dt
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'runtime/Phase15/Stage2'))
import service
m=service.metadata()
assert m['uiVersion']=='16.3' and m['versions']
def player(name):
 p,=[p['player'] for p in m['players'] if p['verified'] and p['name']==name]
 return p
d=min('2026-12-18',dt.datetime.now(dt.timezone.utc).date().isoformat())
a=dict(p1=player('Luke Littler'),p2=player('Luke Humphries'),fixture='Installation check',competition='Players Championship',mode='legs',bo=11,per=0,decider='none',starter=None,start=d+'T00:00Z',cutoff=d,models=['C3','A2','D+X2','M1'],count=65536,seed=163,previewOnly=True,dateOnly=True)
r=service.forecast(a)
assert set(r['models'])==set(a['models'])
for k,v in r['models'].items():
 assert len(v['players'])==2
 if k in ('C3','M1'):
  assert abs(sum(v['winner'])-1)<1e-10
  assert abs(sum(x['mean'] for x in v['players'])-v['combined']['mean'])<1e-9
print('Verified players',len(m['players']),'models',list(r['models']),'release',r['operational'])
