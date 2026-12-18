from pathlib import Path
import sys,tempfile,numpy as np,json,datetime as dt,os
D=Path(__file__).resolve().parents[1]
o=D/'runtime/Phase15/Stage2';sys.path.insert(0,str(o))
import worker as w,service
manifest,ar=w.load()
assert manifest['version']=='0e018e6c23887dda'
demo=json.loads((D/'demo/data.js').read_text()[9:-1])
for m in demo['matches']:
 for k,a in m['models'].items():
  for p in a[:8]:assert min(p)>=0 and abs(sum(p)-1)<1e-10
  if len(a)>2:
   for j in range(3):
    q=np.zeros(len(a[j]))
    for x,y,p in a[8]:q[[x,y,x+y][j]]+=p
    np.testing.assert_allclose(q,a[j],atol=1e-13)
for seed,rows in demo['traces'].values():
 for l,n,r,c,b,p,_ in rows:assert r-c==b and w.ad.struct.ok[r,c] and abs(sum(p)-1)<1e-6
with tempfile.TemporaryDirectory() as t:
 book=service.Book(Path(t)/'new.sqlite');assert book.export()['forecasts']==[]
ref=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else None
if ref:
 src=ref/'Phase15/Stage4B'
 for i,m in zip([200,6,956,1061,1074,1269,597,600],demo['matches']):
  for k,z in [('M1','M1'),('C1','M3')]:
   r=w.package(np.load(src/f'draws/{i:04}.npz')[k],int('sets' in m['format']),str(i));w.checklaw(r)
   for p,y in zip([*r['players'],r['combined']],m['models'][z]):np.testing.assert_allclose(p['pmf'],y,atol=1e-13)
   assert r['winner']==m['models'][z][3]
 print('16 archived structural distributions reproduced from saved draws')
# Archived first historical demo uses the prior operational snapshot.
root=o/'data/c3071e3d4aa3ed5a'
# Test the preserved 16.0 reference in its original, unmerged archive.
old=w.ad.Archive(root/'original')
ids=['pcp_06c6360c4d636ec3','new_6879c871f33c0955ca6a']
old.registry={p['player']:p for p in json.loads((root/'players.json').read_text())}
verified=service.selected(o/'data'/manifest['version'])
assert [p['name'] for p in verified if p['name'].casefold().startswith('luke hum')]==['Luke Humphries']
for archive in ar:
 assert set(archive.registry)=={p['player'] for p in verified}
 assert not set(w.identity16.links).intersection(archive.ids)
 assert archive.h[archive.h.player=='pcp_c1ad90f229ed979d'].n.sum()==33930
 assert 'E192#5' not in archive.registry

date=dt.date(2026,12,16)
p,x,sn,last=old.profile(tuple(ids),date,date,'World Championship',5,5,True)
k=w.ad.kernel(w.m3.P,x,sn,5)
assert w.guard.guard(k,w.ad.struct.ok)==(0,0)
if ref:
 a=json.loads((ref/'Phase15/Stage2/demo.out').read_text())
 np.testing.assert_allclose(x.D,[t['probability'] for t in a['history'][0]],rtol=0,atol=1e-13)
print('Snapshot, CDF, legal support, profiles and archive checks passed')
import sqlite3
with tempfile.TemporaryDirectory() as folder:
 path=Path(folder)/'test.sqlite'
 book=service.Book(path)
 book.result(dict(fixture='test',counts=[1,2],visits=[30,30],legs=9,source='test'))
 for op in ["update results set body='x'","delete from results"]:
  with sqlite3.connect(path) as db:
   try:db.execute(op)
   except sqlite3.IntegrityError:pass
   else:raise AssertionError('Ledger mutable')
 assert len(book.export()['results'])==1
if ref:
 import pandas as pd
 x=pd.read_csv(src/'inputs.csv',float_precision='round_trip').query('row == 200').reset_index(drop=True)
 _,c,ac,_,_=ar[0].params[2025]
 m=demo['matches'][0]
 for j,r in enumerate(x.itertuples()):
  for name in ['D+X2','D+X0']:
   v,out=w.ad.stat.expected(c,15,0,w.ad.stat.design(r.vpl,r.ability,r.opp_ability),name[2:])
   y=w.ad.poisson.pmf(np.arange(128),r.D*v+out)
   np.testing.assert_allclose(y,np.pad(m['models'][name][j],(0,128-len(m['models'][name][j]))),atol=1e-13,rtol=0)
 y=w.ad.anal.forecast(x,ac,'balance','basic',False,'empirical')['Y']
 for a,b in zip(y,m['models']['A2']):np.testing.assert_allclose(a[:len(b)],b,atol=1e-13,rtol=0)
print('Ledger and individual reference checks passed')
if ref:
 # Reproduce a single already-archived first path with its original seed and law.
 import observer16
 A=ref/'Phase15/Stage4A'
 tr=pd.read_csv(A/'traces.csv',dtype={'seed':str}).query("trace=='established_M1'")
 r=tr.iloc[0];e=w.m3.e
 K=(np.ascontiguousarray(np.minimum(1,np.load(A/'trace_laws.npz')['established_M1'].cumsum(-1))),np.zeros((2,160,10,4)))
 w.guard.guard(K,e.ok)
 oldseed=e.seed
 try:
  e.seed=lambda key:int(r.seed)
  trace=observer16.capture(e)
  e.simulate(K,1,'fixed historical trace',int(r.legsBO),int(r.setsBO),0)
 finally:e.seed=oldseed
 assert [row[:6] for row in trace]==tr[['set','leg','side','before','credit','after']].values.tolist()
 print('Archived first path reproduced, visits',len(trace))
