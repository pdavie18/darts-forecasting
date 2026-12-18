"""M3.1 research interface. Supply a certified, aligned earlier-date snapshot."""
from m3 import *
def select(verified_path,protected,opening,verified_new=False,active=False):
 if protected:return 'individual','Established history protected'
 if active and verified_path=='International':return 'R4','Broad international reference'
 if opening and verified_new and verified_path in ('Q School','Development','Challenge'):
  return ('J1' if verified_path=='Q School' else verified_path),'Limited professional evidence'
 if opening and verified_path=='Series':return 'Women','Provisional Series profile'
 return 'individual','No supported substitution. Check history and pathway.'
def predict(pair,data,*,verified_schedule,source_version,cap=0):
 """pair contains two ordered pre-match rows. Never pass outcome fields to a profile selector."""
 if not verified_schedule or not source_version:raise ValueError('Schedule and source confirmation required')
 if len(pair)!=2 or pair.id.duplicated().any() or pair.fixture.nunique()!=1 or pair.date.nunique()!=1:raise ValueError('Fixture alignment')
 pair=pair.copy()
 methods=[select(r.path,r.protect,r.phase=='opening',r.verified_new,r.international) for r in pair.itertuples()]
 pair['method']=[j[0] for j in methods]
 r=pair.iloc[0]
 if pd.Timestamp(r.date).toordinal()!=r.ord or r.ord<=data['latest'] or r.ord<739252:raise ValueError('Information cutoff')
 if pair.scheduled_legs.nunique()!=1 or pair.scheduled_sets.nunique()!=1:raise ValueError('Schedule mismatch')
 if r.scheduled_sets:
  if (r.competition,r.scheduled_legs,r.scheduled_sets,cap) not in [('Masters',3,s,0) for s in (5,7,9,11)]+[('World Championship',5,5,6)]:raise ValueError('Unsupported set rules')
 elif cap or r.scheduled_legs not in [9,11,13,15,19,21,31]:raise ValueError('Unsupported leg rules')
 if not ((pair.E1>0)&(pair.E1<1)).all():raise ValueError('Frozen D forecast required')
 z=forecast(pair,data,True,True,cap)
 v=z['w'][:,2:4].astype(int)
 joint=np.bincount(64*v[:,0]+v[:,1],minlength=4096).reshape(64,64)/len(v)
 return dict(version='M3.1',fixture=r.fixture,ordered_ids=list(pair.player),source=source_version,as_of=str(r.date),latest_day=int(data['latest']),warnings=[v[1] for v in methods]+['Retrospective research only. Check archive coverage and metadata freshness.'],methods=list(pair.method),joint=joint,first=joint.sum(1),second=joint.sum(0),combined=np.bincount(v.sum(1),minlength=64)/len(v),**z)
