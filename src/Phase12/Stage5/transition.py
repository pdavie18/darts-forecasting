"""One-step standard-entry double-out transitions, no match loop."""
from dataclasses import dataclass
from fit import *
LEGACY=read('models/S5.json')
def centre(p,d,w):
 z=logit(p)
 for _ in range(7):
  a=expit(z[:,None]+d)
  z+=(p-a@w)/((a*(1-a))@w)
 assert np.max(abs(expit(z[:,None]+d)@w-p))<1e-10
 return z
class History:
 def __init__(self,n):
  self.C=np.zeros((n+1,211,181),np.int32)
  self.W=np.zeros((n+1,4,181))
  self.day=0
 def update(self,i,r,y,day):
  assert day>=self.day
  self.W*=np.exp2((self.day-day)/180);self.day=day
  j=r>210
  for ix in [i,np.full(len(r),len(self.C)-1)]:
   np.add.at(self.C,(ix[~j],r[~j],y[~j]),1)
   np.add.at(self.W,(ix[j],band(r[j]),y[j]),1)
 def snapshot(self,ids,day):
  assert day>self.day
  pop=self.C[-1];prior=pop*mask[:211]
  for lo,hi in [(2,40),(41,60),(61,100),(101,130),(131,170),(171,181),(182,210)]:
   prior[lo:hi+1]=prior[lo:hi+1].sum(0)
  exact=norm((pop+10*norm((prior+.05)*mask[:211])+.01)*mask[:211])
  r=np.flatnonzero(finish);eta=logit((pop[r,r]+.5)/(pop[r].sum(1)+1))
  n=self.C[ids][:,r].sum(2);wins=self.C[ids[:,None],r,r]
  d=np.zeros(len(ids))
  for _ in range(7):
   a=expit(eta+d[:,None])
   d+=((wins-n*a).sum(1)-20*d)/((n*a*(1-a)).sum(1)+20)
  f=np.zeros((len(ids),211));f[:,r]=eta+d[:,None]
  decay=np.exp2((self.day-day)/180)
  high=decay*self.W[ids]+150*norm(decay*self.W[-1]+.05*legal)
  high[:,:,180]=0
  return dict(ids=ids,delta=f,high=norm(high),exact=exact,C=self.C,day=day)
def base(s,i,r):
 q=np.empty((len(i),181));m=r>210
 q[m]=s['high'][i[m],band(r[m])]
 u=r[~m];c=s['C'][s['ids'][i[~m]],u]
 q[~m]=norm((c+np.where(finish[u],120,80)[:,None]*s['exact'][u])*mask[u])
 return q
def assign(q,i,r,p):
 # Each event is inserted only once, after conditional re-normalisation.
 q[i,r]=0
 q[i]*=((1-p)/q[i].sum(1))[:,None]
 q[i,r]=p
def centres(params,p,pc,validation):
 e=params['effect'][211:];w=params['mix'][211:]
 z=centre(p,e,w);u=float(params['opfrac']);a=float(params['opening'])
 zo=centre(p,np.r_[e,e+a],np.r_[w*(1-u),w*u])
 old=centre(pc,*map(np.asarray,LEGACY['basicRef'])) if validation else logit(p)
 return np.c_[old,z,zo]
def legacy_effect(r,l,t,start,fmt):
 v=(t+1)//2
 fields=dict(opening=l==1,secondLeg=l==2,thirdLeg=l==3,elapsed=(l-1)/fmt,late=np.maximum(0,l-6),start=start,turn2=v==2,turn3=v==3,turn4=v==4,turn5=v>=5,semi=fmt==13,final=fmt==15,near250=r<=250,near310=r<=310,near400=r<=400)
 return sum(LEGACY['basic'][key]*val for key,val in fields.items())
def laws(params,expanded,pc,i,r,o,l,t,start,fmt,z,p,validation,config):
 core=r>210;fin=finish[r];win=np.flatnonzero(fin);mx=np.flatnonzero(r>=182)
 plain=None
 for name,(strategic,checkout,opening) in config.items():
  if not strategic:
   q=base(pc,i,r)
   adj=legacy_effect(r,l,t,start,fmt) if validation else 0
   assign(q,np.flatnonzero(core),180,expit(z[:,0]+adj)[core])
  else:
   if plain is None:plain=base(expanded,i,r)
   q=plain.copy()
   q[core]*=params['ratio'][r[core]]
   if opening:
    q[core]*=np.exp(params['tilt']*((l[core]==1)-params['opfrac'])[:,None]*(Y-90))
   eta=np.where(core,z[:,2 if opening else 1],logit(p))+params['effect'][r]
   if opening:eta+=params['opening']*((l==1)&core)
   assign(q,mx,180,expit(eta[mx]))
  hist=expanded if strategic else pc
  b=r[win];oc=opponent(o[win])
  eta=hist['delta'][i[win],b]
  if checkout:
   eta+=params['co'][oc,b]
   q[win]=.35*q[win]+.65*params['shape'][oc,b]
  assign(q,win,b,expit(eta))
  assert np.min(q)>=0 and np.max(abs(q.sum(1)-1))<1e-10
  yield name,q

@dataclass(frozen=True)
class State:
 player:str
 opponent:str
 date:str
 competition:str
 own:int
 other:int
 turn:int
 leg:int
 starts:bool
 best_of_legs:int
 best_of_sets:int=0
 set_no:int=0
 leg_in_set:int=0
 entry:str='standard 501'

def validate(s):
 if s.entry!='standard 501' or s.player==s.opponent or not s.player or not s.opponent:raise ValueError('Standard individual 501 only')
 if not (2<=s.own<=501 and 2<=s.other<=501 and s.turn>=1 and s.leg>=1 and s.starts==(s.turn%2==1)):raise ValueError('Invalid score or order')
 if s.best_of_legs<1 or s.best_of_legs%2!=1 or s.best_of_sets<0 or (s.best_of_sets and s.best_of_sets%2!=1):raise ValueError('Invalid schedule')
 if s.best_of_sets and not (1<=s.set_no<=s.best_of_sets and 1<=s.leg_in_set<=s.leg):raise ValueError('Set position required')
 if not s.best_of_sets and (s.set_no or s.leg_in_set):raise ValueError('Unexpected set')
 if (s.turn<=2 and s.own!=501) or (s.turn==1 and s.other!=501):raise ValueError('Impossible first visit')
def outcomes(r,q):
 if not 2<=r<=501 or len(q)!=181 or min(q)<0 or abs(q.sum()-1)>1e-10:raise ValueError('Invalid law')
 rows=[]
 for y in np.flatnonzero(q):
  if not(mask[r,y] or (r==y and finish[r])):raise ValueError('Illegal transition')
  rows.append(dict(credit=int(y),remaining=int(r-y),complete=bool(r==y),maximum=bool(y==180),bust=None if y==0 and r<=181 else False,probability=float(q[y])))
 return rows

class TransitionEngine:
 """Create once for a forecast date. Prepare a side once, reuse across visits."""
 def __init__(self,date):
  self.day=pd.Timestamp(date)
  if self.day!=self.day.normalize() or self.day<pd.Timestamp('2025-01-01'):raise ValueError('Use date on or after 2025-01-01')
  self.lock=read('models/frozen.json')
  for k,v in self.lock['hashes'].items():assert sha(k)==v
  self.params=dict(np.load('models/final.npz'))
  self.h,self.v=load(True)
  self.h=self.h[self.h.date<self.day]
  self.v=self.v[self.v.id<len(self.h)]
  sys.path.insert(0,str(P.resolve()))
  from propensity import PropensityEngine
  self.prop=PropensityEngine(P)
 def prepare(self,player,competition):
  day=self.day.toordinal()
  p=self.prop.forecast(player,self.day,competition,specification='D')['probability']
  pc=self.prop.forecast(player,self.day,competition,specification='PC180')['probability']
  z=centres(self.params,np.array([p]),np.array([pc]),True)
  snaps=[]
  for restrict in [False,True]:
   hist=History(2)
   h=self.h;i=self.v.id.values;u=self.v
   ids=np.where(h.player.values[i]==player,0,1)
   keep=h.pc.values[i] if restrict else np.ones(len(i),bool)
   r=u.r.values[keep];y=u.y.values[keep];a=ids[keep]
   weight=np.exp2((h.day.values[i[keep]]-day)/180)
   for j in [a,np.full(len(a),2)]:
    m=r>210
    np.add.at(hist.W,(j[m],band(r[m]),y[m]),weight[m])
    np.add.at(hist.C,(j[~m],r[~m],y[~m]),1)
   hist.day=day-1;hist.W*=np.exp2(1/180)
   snaps.append(hist.snapshot(np.array([0]),day))
  return (player,competition,self.day,z,p,snaps)
 def distribution(self,state,profile,model='selected'):
  validate(state)
  player,comp,date,z,p,(a,b)=profile
  if (state.player,state.competition,pd.Timestamp(state.date))!=(player,comp,date) or date!=self.day:raise ValueError('Wrong historical profile')
  code=self.lock['candidates'][model]
  args=[np.array([k]) for k in [0,state.own,state.other,state.leg,state.turn,state.starts,state.best_of_legs]]
  q=next(laws(self.params,a,b,*args,z,np.array([p]),True,{model:code}))[1][0]
  return outcomes(state.own,q)
