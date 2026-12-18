from setup15 import *
sys.path.insert(0,str(M/'Stage5'))
cwd=os.getcwd()
try:import profiles as lib
finally:os.chdir(cwd)
e=lib.M;t=lib.t;norm=lib.norm;expit=lib.expit
P=dict(np.load(R/'Phase12/Stage5/models/final.npz'))
def blend(b,B,C,strength=300):
 X=B.sum(0);N=X.sum()
 p=(X[180]+strength*b['D'][0])/(N+strength)
 high=B+strength*b['bandMix'][:,None]*(1-b['D'][0])*b['high'][0];high[:,180]=0
 high=norm(high)
 mix=norm(B.sum(1)-B[:,180]+strength*(1-b['D'][0])*b['bandMix'])
 cp=b['checkout'][0].copy();legal=t.finish[:211];r=np.flatnonzero(legal)
 n=C[r].sum(1);y=C[r,r];delta=0
 for _ in range(7):
  q=expit(t.logit(cp[r])+delta)
  delta+=((y-n*q).sum()-20*delta)/((n*q*(1-q)).sum()+20)
 cp[r]=expit(t.logit(cp[r])+delta)
 L=C*t.mask[:211];L[:,180]=0
 base=norm(L+np.where(legal,120,80)[:,None]*b['base'][0])
 non=mix@high;score=(1-p)*non;score[180]=p
 v=dict(high=high[None],base=base[None],D=np.array([p]),checkout=cp[None],non=non[None],score=score[None],bandMix=mix,startMix=b['startMix'])
 assert np.allclose(score.sum(),1) and np.allclose(base[2:].sum(1),1) and not base[~t.mask[:211]].any()
 return v
def legal(k):
 q=np.diff(k[:,:,2:],axis=-1,prepend=0)
 assert np.isfinite(q).all() and q.min()>-1e-12 and abs(q.sum(-1)-1).max()<1e-12 and abs(q[:,:,~e.ok[2:].astype(bool)]).max()<1e-12
def make(b):
 n=len(b['D']);z=np.empty((n,2,502,181))
 for j in range(0,n,2):
  sn,p=lib.snapshot(b,[j,min(n-1,j+1)])
  k=e.kernel(P,[sn,None],p,p,11,val=False)[0];legal(k)
  z[j:j+2]=k.transpose(1,0,2,3)[:min(2,n-j)]
 return z
def library(kind,year,target):
 if kind in ['J0','J1']:b=lib.ref.build(year,target)
 elif kind in ['R2','R3','R4']:b=lib.bundle(year,target)
 elif kind in ['Women','Development','Challenge']:b=lib.oldbuild(kind,year,target)
 else:raise ValueError('unsupported route')
 assert target and target not in b['people'] and target not in b.get('fieldIDs',[]) and str(b['last'])<f'{year}-01-01'
 return b
def forecast(pair,data,expanded,representative=False,cap=0,batches=32):
 a=pair.iloc[0];bo=int(a.scheduled_legs);st=int(a.scheduled_sets)
 assert data['latest']<a.ord and pair.player.nunique()==2
 ix=pd.Index(data['id']).get_indexer(pair.id);assert min(ix)>=0
 sn=dict(ids=np.arange(2),exact=data['exact'],**{l:data[l][ix] for l in ['delta','high','C']})
 p=pair['E1' if expanded else 'D'].values.copy()
 k=e.kernel(P,[sn,None],p,p,bo,val=False);legal(k[0])
 zz={};meta=[]
 for j,r in enumerate(pair.itertuples()):
  kind=r.method
  if not representative or kind=='individual':continue
  assert not r.protect
  b=library(kind,pd.Timestamp(r.date).year,r.player)
  meta.append([r.player,kind,str(b['last']),str(len(b['D'])-1),str(data['raw'][ix[j]].sum())])
  if kind=='R4':
   u=blend(b,data['raw'][ix[j]],sn['C'][j])
   if not data['raw'][ix[j]].sum() and not sn['C'][j].sum():assert np.allclose(make(u),make(b)[:1])
   b=u
  sl=slice(1,None) if kind in ['J1','R3','Challenge','Development','Women'] else slice(0,1)
  zz[j]=make(b)[sl];p[j]=b['D'][sl].mean()
 keep={j:k[0][:,j].copy() for j in range(2) if j not in zz}
 blocks=[];d=0
 for l in range(batches):
  key=f'M1|{a.fixture}|{l}'
  rng=np.random.default_rng(e.seed(key+'|profile'))
  counts=np.ones(1,int)*1024
  if zz:
   combos=np.array(np.unravel_index(np.arange(np.prod([len(z) for z in zz.values()])),tuple(len(z) for z in zz.values()))).T
   counts=rng.multinomial(1024,np.ones(len(combos))/len(combos))
  for u in np.flatnonzero(counts):
   for j,i in zip(zz,combos[u] if zz else []): k[0][:,j]=zz[j][i]
   w,diag=e.simulate(k,int(counts[u]),key if len(counts)==1 else key+'|'+str(u),bo,st,cap)
   blocks.append(w);d+=diag
 for j,z in keep.items():assert np.array_equal(z,k[0][:,j])
 w=np.vstack(blocks)
 assert w.max()<256 and w.min()>=0 and w[:,2:4].sum(1).max()<64 and w[:,4:6].sum()==d[0,211:].sum() and (w[:,2:4]>=w[:,8:10]).all() and w[:,8:10].sum()==d[1,211:].sum()
 return dict(w=w.astype('uint8'),d=d.astype('uint32'),p=p,meta=np.array(meta,dtype=str))
