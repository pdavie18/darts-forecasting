from common3 import *
def build():
 b=verify(base);d=nowdir();sig=d.name;assert sha(H/'raw'/(sig+'.dfw'))==sig
 y=pd.read_csv(d/'actual.csv');v=pd.read_parquet(d/'visits.parquet')
 assert set(y.database)=={sig} and y.fixture.is_unique
 m=read(b/'manifest.json');m.pop('version');m['wc']=sig;m['baseline']=base
 for name in ['actual.csv','draw.csv','legs.csv','visits.parquet','identities.csv','dry.json']:
  m['inputs'][str((d/name).relative_to(R))]=sha(d/name)
 m['inputs'][str((H/'raw'/(sig+'.dfw')).relative_to(R))]=sig
 ids=pd.read_csv(d/'identities.csv');pl=read(b/'players.json');existing={p['player'] for p in pl}
 for r in ids.itertuples():
  if r.resolved not in existing and r.method=='local prior only':pl.append(dict(player=r.resolved,name=r.name,confidence='local',matches=0,aliases=''))
 assert set(v.player)<={p['player'] for p in pl}
 with tempfile.TemporaryDirectory(dir=data) as td:
  root=Path(td);put(root/'players.json',pl)
  cls=pd.read_parquet(b/'classification.parquet');new=y[['fixture','date']].assign(format='standard sets',scope='joint',competition='World Championship',band='05 World Championship')
  pd.concat([cls,new],ignore_index=True).to_parquet(root/'classification.parquet',index=False)
  for tag in ['original','expanded']:
   cache=root/tag/'cache';cache.mkdir(parents=True)
   h=pd.read_parquet(b/tag/'cache/sides.parquet');w=np.load(b/tag/'cache/visits.npy')
   assert not set(y.fixture)&set(h.fixture)
   more=[];add=[]
   for r in y.itertuples():
    for j,p in enumerate([r.p1,r.p2]):
     a=v[(v.fixture==r.fixture)&(v.player==p)];z=a[a.eligible]
     assert len(z)==getattr(r,'visits'+str(j+1)) and a.maximum.sum()==getattr(r,'y'+str(j+1))
     i=len(h)+len(more);date=pd.Timestamp(r.date)
     more.append(dict(fixture=r.fixture,player=p,opponent=[r.p2,r.p1][j],n=len(z),hits=z.maximum.sum(),total=a.maximum.sum(),legs=r.legs,date=date,competition='World Championship',format='standard sets',partition='WC27',day=date.toordinal(),id=i,pts=z.credit.sum(),non180_points=z.credit.sum()-180*z.maximum.sum()))
     add.append(np.column_stack([np.full(len(a),i),a.before,a.credit]))
   g=pd.concat([h,pd.DataFrame(more)],ignore_index=True).sort_values('day',kind='stable').reset_index(drop=True)
   assert not g.duplicated(['fixture','player']).any() and (g.player.values[np.arange(len(g))^1]==g.opponent.values).all()
   allv=np.vstack([w,*add]).astype('int32');allv[:,0]=np.argsort(g.id.values)[allv[:,0]];allv=allv[allv[:,0].argsort(kind='stable')]
   g.id=g.index;i,r,t=allv.T
   for k,u in [('n',r>210),('hits',(r>210)&(t==180)),('total',t==180)]:assert np.array_equal(g[k],np.bincount(i[u],minlength=len(g)))
   np.save(cache/'visits.npy',allv);g.to_parquet(cache/'sides.parquet',index=False)
   g.groupby(['player','day','competition'],as_index=False).agg(n=('n','sum'),hits=('hits','sum'),matches=('id','size'),non180_points=('non180_points','sum')).to_parquet(cache/'daily.parquet',index=False)
   g.groupby(['player','day'],as_index=False)[['n','legs','pts']].sum().to_parquet(cache/'exposure_history.parquet',index=False)
   counts=g.player.value_counts();put(root/tag/'players.json',[dict(p,matches=int(counts.get(p['player'],0))) for p in pl])
   hashes={str(f.relative_to(root/tag)):sha(f) for f in (root/tag).rglob('*') if f.is_file()}
   version=hashlib.sha256(json.dumps(hashes,sort_keys=True).encode()).hexdigest()[:16]
   put(root/tag/'manifest.json',dict(version=version,matches=len(g)//2,visits=len(allv),last=str(g.date.max().date()),hashes=hashes,parent=m[tag]))
   m[tag]=version
   print(tag,len(g)//2,len(allv),version,flush=True)
  m['files']={str(f.relative_to(root)):sha(f) for f in root.rglob('*') if f.is_file()}
  k=hashlib.sha256(json.dumps(m,sort_keys=True).encode()).hexdigest()[:16];m['version']=k
  put(root/'manifest.json',m)
  if not (data/k).exists():root.rename(data/k)
  verify(k);put(d/'snapshot.json',m);Path('candidate').write_text(k);print('candidate',k)
def switch(k):
 verify(k);old=current();verify(old)
 assert k==base or read(data/k/'manifest.json').get('baseline')==base
 tmp=data/'stage3.next';tmp.write_text(k);tmp.replace(data/'current')
 audit('switch',previous=old,active=k)
if __name__=='__main__':
 if len(sys.argv)==1:build()
 else:switch(sys.argv[1])
