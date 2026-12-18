from common3 import *
import restricted_wc as wc
from types import SimpleNamespace
from collections import defaultdict
def rawfiles():
 folder=H/'raw';folder.mkdir(exist_ok=True);seen={};inv=[]
 for source in sorted([wc.SRC,wc.SRC.with_suffix('.zip'),*(H/'inbox').rglob('*')]):
  if not source.is_file() or source.suffix.lower() not in ('.zip','.dfw'):continue
  h=sha(source);p=folder/(h+source.suffix.lower())
  if not p.exists():shutil.copyfile(source,p);p.chmod(0o444)
  assert sha(p)==h
  row=dict(source=str(source),sha256=h,size=p.stat().st_size);inv.append(row)
  try:
   if p.suffix=='.zip':
    with zipfile.ZipFile(p) as z:
     assert sum(x.file_size for x in z.infolist())<128000000 and z.testzip()==None
     files=[x for x in z.namelist() if x.lower().endswith('.dfw')]
     assert len(files)==1
     b=z.read(files[0]);p=folder/(hashlib.sha256(b).hexdigest()+'.dfw')
     if not p.exists():p.write_bytes(b);p.chmod(0o444)
   sig=sha(p);row.update(database=sig,status='duplicate' if sig in seen else 'candidate')
   seen[sig]=p
  except Exception as e:row.update(status='quarantine '+type(e).__name__)
 pd.DataFrame(inv).to_csv('inventory.csv',index=False)
 return seen
def dry():
 root=verify(base);reg=read(root/'players.json');names=defaultdict(set)
 for p in reg:
  for s in [p['name'],*p['aliases'].split(' | ')]:names[wc.ad.normal(s)].add(p['player'])
 old=pd.read_parquet(root/'original/cache/sides.parquet')
 ar=SimpleNamespace(names=names,registry={p['player']:p for p in reg},ids=set(old.player))
 previous=pd.read_csv(B/'fixtures.csv').fillna('')
 # Keep the Phase 14 identity crosswalk stable. Additional exact identities checked separately.
 pp=read(root/'original/players.json');names.clear()
 for p in pp:
  for s in [p['name'],*p['aliases'].split(' | ')]:names[wc.ad.normal(s)].add(p['player'])
 registry=pd.DataFrame(reg);registry=registry[~registry.name.str.contains('/',regex=False)]
 found=[];seen={}
 for digest,p in rawfiles().items():
  folder=H/'safe_extracts'/digest;folder.mkdir(parents=True,exist_ok=True)
  try:
   if not (folder/'complete').exists():
    db,sig=wc.read(p);assert sig==digest
    f,v,y=wc.extract(db,ar,folder);y.to_csv(folder/'results.csv',index=False);(folder/'complete').write_text(digest)
   f=pd.read_csv(folder/'fixtures.csv').fillna('')
   assert len(f)==127 and f.fixture.is_unique
   for row in f.query("status=='completed'").itertuples():
    fingerprint=(row.p1,row.p2,row.date,row.trajectory)
    seen.setdefault(row.fixture,set()).add(fingerprint)
   found.append((sum(f.status=='completed'),digest,folder,f))
  except Exception as ex:audit('unsupported extract',database=digest,error=str(ex))
 assert found and all(len(z)==1 for z in seen.values()),'Conflict across versions – held for review'
 n,sig,path,f=max(found,key=lambda x:x[:2]);assert len(seen)==n,'No cumulative version'
 before=previous.query("status=='completed'").set_index('fixture')
 assert (f.set_index('fixture').loc[before.index,['p1','p2','date','trajectory']]==before[['p1','p2','date','trajectory']]).all().all()
 d=H/'clean'/sig;d.mkdir(parents=True,exist_ok=True)
 m=pd.read_csv(path/'players.csv');alias={}
 for r in m.itertuples():
  if r.method=='local prior only':
   a=registry[registry.name.map(wc.ad.normal)==wc.ad.normal(r.name)]
   if len(a)==1 and a.confidence.iat[0]=='supported new':alias[r.player]=a.player.iat[0]
 m['resolved']=m.player.replace(alias);assert m.resolved.is_unique
 if not (d/'snapshot.json').exists():m.to_csv(d/'identities.csv',index=False)
 v=pd.read_parquet(path/'visits.parquet');l=pd.read_csv(path/'legs.csv');y=pd.read_csv(path/'results.csv')
 for frame,cols in [(v,['player']),(l,['starter','winner']),(y,['p1','p2']),(f,['p1','p2'])]:
  for col in cols:frame[col]=frame[col].replace(alias)
 assert len(y)==n and y.combined.sum()==v.maximum.sum() and len(l)==v.finish.sum()
 assert (v.before-v.credit==v.after).all() and (v.before.gt(210)==v.eligible).all()
 assert (pd.to_datetime(y.date).dt.date<dt.datetime.now(dt.timezone.utc).date()).all(),'Only completed previous dates'
 assert set(y.fixture).isdisjoint(pd.read_csv(R/'Phase12/Stage8A/blind/allocation.csv',usecols=['fixture']).fixture)
 if Path('review').exists() and (nowdir()/'actual.csv').exists():
  prior=pd.read_csv(nowdir()/'actual.csv').set_index('fixture')
  assert y.set_index('fixture').loc[prior.index,prior.drop(columns='database').columns].equals(prior.drop(columns='database')),'Earlier results changed'
 y['database']=sig;v['database']=sig;l['database']=sig
 if (d/'snapshot.json').exists():
  for n,h in read(d/'snapshot.json')['inputs'].items():assert sha(R/n)==h
  print(read(d/'dry.json'));Path('review').write_text(sig);audit('duplicate',database=sig);return
 v.to_parquet(d/'visits.parquet',index=False);l.to_csv(d/'legs.csv',index=False);y.to_csv(d/'actual.csv',index=False);f.to_csv(d/'draw.csv',index=False)
 stats=dict(database=sig,parent=base,fixtures=n,previous=len(before),sets=int(y.sets.sum()),legs=len(l),visits=len(v),core=int(v.eligible.sum()),all180=int(v.maximum.sum()),outside=int((v.maximum&~v.eligible).sum()),quarantine=int((f.status=='review').sum()),addedIdentities=alias)
 put(d/'dry.json',stats);print(stats)
 Path('review').write_text(sig);audit('dry',**stats)
if __name__=='__main__':dry()
