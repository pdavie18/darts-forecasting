"""Build an immutable, versioned local snapshot from an approved canonical export."""
from pathlib import Path
import json,hashlib,sys,tempfile,shutil,os
import pandas as pd,numpy as np
ROOT=Path(__file__).resolve().parent
R=ROOT.parents[1];P=R/'Phase12'; A=P/'Stage8A'
def sha(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def build(source):
 store=ROOT/'data';store.mkdir(exist_ok=True)
 with tempfile.TemporaryDirectory(dir=store) as tmp:
  out=Path(tmp);cache=out/'cache';cache.mkdir();(out/'models').mkdir()
  f=pd.read_parquet(source/'fixtures.parquet',columns='fixture date competition format partition eligible is_team unsupported entry quarantine proposal'.split())
  keep=pd.read_csv(A/'eligible.csv').fixture
  allocation=set(pd.read_csv(A/'blind/allocation.csv').fixture)
  assert len(keep)==1422 and len(allocation)==1609
  f=f[f.eligible&~f.is_team&~f.quarantine&~f.unsupported&f.entry.eq('standard 501')&(~(f.fixture.isin(allocation)|f.proposal.eq('reserve 2026'))|f.fixture.isin(keep))]
  assert f.fixture.is_unique and set(keep)<=set(f.fixture) and f.date.eq(f.date.dt.normalize()).all()
  players=pd.read_parquet(source/'players.parquet',columns=['player','name','confidence','component_label'])
  assert players.player.is_unique
  p=pd.read_parquet(source/'player_match.parquet',columns='fixture player opponent n hits total legs'.split(),filters=[('fixture','in',f.fixture.tolist())])
  h=p.merge(f[['fixture','date','competition','format','partition']],validate='m:1').sort_values(['date','fixture','player']).reset_index(drop=True)
  assert len(h)==2*len(f) and h.groupby('fixture').player.nunique().eq(2).all()
  assert np.array_equal(h.player.values,h.opponent.values[np.arange(len(h))^1]) and set(h.player)<=set(players.player)
  h['day']=h.date.map(pd.Timestamp.toordinal);h['id']=h.index
  visits=[]
  for part,g in h.groupby('partition'):
   for path in sorted((source/part/'visits').glob('*.parquet')):
    v=pd.read_parquet(path,columns='fixture player before credit eligible'.split(),filters=[('fixture','in',g.fixture.unique().tolist())])
    if v.empty:continue
    assert (v.before.gt(210)==v.eligible).all()
    visits.append(v.merge(g[['fixture','player','id']],validate='m:1')[['id','before','credit']].to_numpy(np.int32))
  v=np.concatenate(visits);v=v[np.argsort(v[:,0],kind='stable')]
  i,r,y=v.T;core=r>210
  for c,mask in [('n',core),('total',y==180),('hits',core&(y==180))]:
   assert np.array_equal(np.bincount(i[mask],minlength=len(h)),h[c])
  h['pts']=np.bincount(i[core],weights=y[core],minlength=len(h)).astype(int)
  h['non180_points']=h.pts-180*h.hits
  hist=h.groupby(['player','day','competition'],as_index=False).agg(n=('n','sum'),hits=('hits','sum'),matches=('id','size'),non180_points=('non180_points','sum'))
  hist.to_parquet(cache/'daily.parquet',index=False)
  h.groupby(['player','day'],as_index=False)[['n','legs','pts']].sum().to_parquet(cache/'exposure_history.parquet',index=False)
  h.to_parquet(cache/'sides.parquet',index=False);np.save(cache/'visits.npy',v)
  names=pd.read_parquet(source/'identities.parquet',columns=['player','original','ambiguity'])
  aliases=names[names.ambiguity.fillna('').eq('')].groupby('player').original.agg(lambda v:' | '.join(sorted(set(v.dropna()))))
  players['aliases']=players.player.map(aliases).fillna('')
  players['matches']=players.player.map(h.player.value_counts()).fillna(0).astype(int)
  players.to_json(out/'players.json',orient='records',force_ascii=False)
  files={str(p.relative_to(out)):sha(p) for p in out.rglob('*') if p.is_file()}
  version=hashlib.sha256(json.dumps(files,sort_keys=True).encode()).hexdigest()[:16]
  manifest=dict(version=version,source=str(source),matches=len(f),visits=len(v),identities=len(players),last=f.date.max().date().isoformat(),first=f.date.min().date().isoformat(),hashes=files)
  (out/'manifest.json').write_text(json.dumps(manifest,indent=2))
  if not (store/version).exists():os.rename(out,store/version)
  for k,d in files.items():assert sha(store/version/k)==d
  (store/'current.tmp').write_text(version);os.replace(store/'current.tmp',store/'current')
  print(version,len(f),len(v),manifest['last'],h.player.nunique())
if __name__=='__main__':
 if not __debug__:raise RuntimeError('Run with assertions enabled')
 build(Path(sys.argv[1]).resolve() if len(sys.argv)>1 else R/'Phase11E-B/canonical')
