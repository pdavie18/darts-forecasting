from pathlib import Path
import os,sys,json,hashlib
import pandas as pd,numpy as np
from scipy.special import expit,logit
ROOT=Path(__file__).resolve().parent
os.chdir(ROOT)
M=Path('../Stage2');P=Path('../Stage1');J=Path('../../Phase11J')
def read(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(n,a):pd.DataFrame(a).to_csv('tables/'+n+'.csv',index=False,float_format='%.11g')
def load(val=False):
 spec=read(P/'models/specifications.json')
 assert read(M/'models/dataset.json')['reserve_excluded']==1609
 mm=[]
 for k,d in spec['manifests'].items():
  f=J/'Stage2A/manifests'/k
  assert sha(f)==d
  mm.append(pd.read_csv(f,parse_dates=['date']))
 m=pd.concat(mm);assert len(m)==41709 and m.fixture.is_unique
 h=pd.read_parquet(M/'cache/observations.parquet')
 assert len(h.merge(m,validate='m:1'))==len(h)==2*len(m) and set(h.fixture)==set(m.fixture)
 h=h[h.date.dt.year<=(2026 if val else 2024)].sort_values(['date','fixture','player']).reset_index(drop=True)
 h['id']=h.index
 h['main']=~h.competition.isin(['Asia Tour','Asian Championship','North American Championship','Nordic Baltic Pro Tour'])
 h['pc']=h.competition.eq('Players Championship')
 h['supported']=h['format'].isin(['leg play','standard sets'])
 h['pid']=pd.factorize(h.player)[0]
 h['oid']=h.pid.values[np.arange(len(h))^1]
 assert (h.player.values[np.arange(len(h))^1]==h.opponent).all()
 if val:
  b=pd.read_parquet(P/'cache/validation.parquet')
  h=h.merge(b[['player','fixture','date','status','D','PC180']],how='left',validate='1:1')
  assert h.D.notna().equals(h.split.eq('validation')) and h.D.count()==21126
 else:
  b=pd.read_parquet(J/'Stage3/cache/priors.parquet')
  h=h.merge(b[['fixture','player','date','block','status','H3_rate','H3_ess','P1']],how='left',validate='1:1')
  u=h.split.ne('warmup')
  a=h[u];e=a.H3_ess;r=a.H3_rate.fillna(0);est=a.status.eq('Established')
  raw=np.where(est,r,(r*e+150*a.P1)/(e+150))
  z=pd.read_parquet(J/'Stage2B/cache/window_10.parquet').iloc[a.block.astype(int)]
  for name,d in [('D',read(M/'models/screen.json')['propensity']),('final',spec['specs']['D'])]:
   def eta(co):return co[0]+co[1]*logit(np.clip(raw,.0001,.9999))
   l=np.where(est,eta(d['established']),eta(d.get('limited',d.get('sparse'))))
   h.loc[u,name]=expit(l+d.get('D',d.get('maximum'))*np.where(z.available,(z.rate.to_numpy()-expit(l))/.03,0))
  assert h.D[u].between(0,1).all()
  h['PC180']=h.D
 assert np.array_equal(h.id,h.index)
 frames=[]
 for part,g in h.groupby('partition'):
  f=Path('cache')/(part+('_all' if val else '_dev')+'.parquet')
  source=Path('../../Phase11E-B/canonical')/part
  if not f.exists():
   batch=[]
   for file in sorted((source/'visits').glob('*.parquet')):
    a=pd.read_parquet(file,columns='fixture player leg turn starter before opponent_before credit after maximum finish'.split(),filters=[('fixture','in',g.fixture.unique().tolist())])
    if a.empty:continue
    b=a.merge(g[['fixture','player','id']],validate='m:1')
    assert len(b)==len(a) and (b.maximum==b.credit.eq(180)).all()
    assert (b.before-b.credit==b.after).all() and (b.finish==b.after.eq(0)).all()
    b['starts']=b.starter.eq(b.player)
    assert (b.starts==b.turn.mod(2).eq(1)).all()
    batch.append(b[['id','leg','turn','starts','before','opponent_before','credit']].astype('int32'))
   pd.concat(batch,ignore_index=True).to_parquet(f,index=False)
  frames.append(pd.read_parquet(f))
 v=pd.concat(frames,ignore_index=True).sort_values(['id','leg','turn']).reset_index(drop=True)
 v.columns=['id','leg','turn','starts','r','opp','y']
 assert v.r.between(2,501).all() and v.opp.between(2,501).all()
 v['core']=v.r>210;v['hit']=v.y==180;v['ch']=v.hit&v.core
 assert np.array_equal(v.groupby('id')[['core','hit','ch']].sum().values,h[['n','total','hits']].values)
 v['prior']=v.r.shift().where(v.id.eq(v.id.shift())&v.leg.eq(v.leg.shift()),501).astype(int)
 assert np.array_equal(v.r,np.where(v.turn<=2,501,v.prior-v.y.shift().fillna(0)))
 return h,v
if __name__=='__main__':
 h,v=load();print(v.shape,h.shape)
