from pathlib import Path
import json,hashlib,numpy as np,pandas as pd,shutil,tempfile,os
H=Path(__file__).resolve().parent;R=H.parents[1];A=R/'Phase14/Stage1';I=R/'Phase13I';V=R/'Phase13D/Stage3/v1'
def sha(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def build(src=None):
 src=src or A/'data'/(A/'data/current').read_text().strip()
 meta=json.loads((src/'manifest.json').read_text())
 for k,d in meta['hashes'].items():assert sha(src/k)==d
 allr=set(pd.read_csv(R/'Phase12/Stage8A/blind/allocation.csv',usecols=['fixture']).fixture)
 ok=set(pd.read_csv(R/'Phase12/Stage8A/eligible.csv',usecols=['fixture']).fixture)
 assert len(allr)==1609 and len(ok)==1422 and ok<allr
 assert set(pd.read_parquet(src/'cache/sides.parquet',columns=['fixture']).fixture)&allr==ok
 h=pd.read_parquet(src/'cache/sides.parquet')
 assert set(h.fixture)&allr==ok
 v=np.load(src/'cache/visits.npy')
 s=pd.read_parquet(I/'sides.parquet');x=pd.read_parquet(I/'extra.parquet')
 q=s[(s.origin!='legacy')&(s.scope=='joint')].copy()
 assert set(q.side)==set(x.side) and len(q)==171102 and not set(q.fixture)&(allr|set(h.fixture))
 m=pd.read_parquet(V/'fixture_manifest.parquet',columns=['fixture','format','band','competition','scope','date'])
 q['format']=q.fixture.map(m.set_index('fixture').format)
 q['date']=pd.to_datetime(q.date);q['player']=q.person;q['n']=q.core;q['total']=q.maxima;q['hits']=q.core180;q['pts']=q.points;q['non180_points']=q.points-180*q.hits
 q['opponent']=q.groupby('fixture').person.transform(lambda z:z.iloc[::-1].values)
 q['id']=np.arange(len(q))+len(h);q['partition']='E1'
 vv=np.column_stack([x.side.map(q.set_index('side').id),x.before,x.credit]).astype('int32')
 data=H/'data';data.mkdir(exist_ok=True)
 with tempfile.TemporaryDirectory(dir=data) as tmp:
  root=Path(tmp);shutil.copytree(src,root/'original')
  players={p['player']:p for p in json.loads((src/'players.json').read_text())}
  for p in pd.read_parquet(V/'players.parquet').itertuples():
   players.setdefault(p.person,dict(player=p.person,name=p.name,aliases='',confidence=p.grade,matches=0))
  (root/'players.json').write_text(json.dumps(list(players.values())))
  ex=root/'expanded';cache=ex/'cache';cache.mkdir(parents=True)
  (ex/'players.json').write_bytes((root/'players.json').read_bytes())
  g=pd.concat([h,q[h.columns]],ignore_index=True).sort_values(['day','fixture','id']).reset_index(drop=True)
  assert (g.player.values[np.arange(len(g))^1]==g.opponent.values).all() and not g.duplicated(['fixture','player']).any()
  w=np.vstack([v,vv]);w[:,0]=np.argsort(g.id.values)[w[:,0]];w=w[w[:,0].argsort(kind='stable')]
  g['id']=g.index;i,r,y=w.T
  for k,b in [('hits',(r>210)&(y==180)),('total',y==180),('n',r>210)]:assert np.array_equal(np.bincount(i[b],minlength=len(g)),g[k])
  g.to_parquet(cache/'sides.parquet',index=False);np.save(cache/'visits.npy',w)
  g.groupby(['player','day','competition'],as_index=False).agg(n=('n','sum'),hits=('hits','sum'),matches=('id','size'),non180_points=('non180_points','sum')).to_parquet(cache/'daily.parquet',index=False)
  hashes={str(f.relative_to(ex)):sha(f) for f in ex.rglob('*') if f.is_file()}
  eid=hashlib.sha256(json.dumps(hashes,sort_keys=True).encode()).hexdigest()[:16]
  (ex/'manifest.json').write_text(json.dumps(dict(version=eid,hashes=hashes,matches=len(g)//2,visits=len(w),last=str(g.date.max().date()),parent=meta['version'])))
  m[m.fixture.isin(g.fixture)].to_parquet(root/'classification.parquet')
  supp=[R/'Phase13M/Stage4/QUALIFICATION_PATHWAYS.csv',R/'Phase13M/Stage5/locked.csv',R/'Phase13M/Stage6/appearances.parquet',R/'Phase12/Stage8A/eligible.csv',R/'Phase12/Stage8A/blind/allocation.csv',I/'extra.parquet',I/'sides.parquet']
  for d in ['Stage3B','Stage4','Stage5']:
   supp.extend([R/'Phase13M'/d/k for k in ['donors.csv','raw.npz' if d=='Stage5' else 'evidence.npz']])
  # Conservative screen for a repeated sporting observation carried under another fixture key.
  pairs=g[['day','player','opponent','legs','n','hits','pts','total','fixture']].copy()
  dup=pairs.duplicated(['day','player','opponent','legs','n','hits','pts','total'],False).values.reshape(-1,2)
  assert not dup.all(1).any(),'Repeated both-side scoring signature requires review'
  manifest=dict(original=meta['version'],expanded=eid,release=len(ok),excluded=len(allr-ok),inputs={str(f.relative_to(R)):sha(f) for f in supp},files={str(f.relative_to(root)):sha(f) for f in root.rglob('*') if f.is_file()})
  version=hashlib.sha256(json.dumps(manifest,sort_keys=True).encode()).hexdigest()[:16]
  manifest.update(version=version);(root/'manifest.json').write_text(json.dumps(manifest,indent=2))
  if not (data/version).exists():root.rename(data/version)
  print(version,len(g)//2,len(w))
  if not (data/'current').exists():(data/'current').write_text(version)
if __name__=='__main__':build()
