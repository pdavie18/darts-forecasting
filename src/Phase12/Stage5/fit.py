from prepare import *
from routes import *
def norm(x):return x/np.maximum(1e-100,x.sum(-1,keepdims=True))
def group(r):
 return np.select([np.isin(r,[188,196,200,204]),np.isin(r,[211,213,214,215,217]),np.isin(r,[299,302,303,305,306,308,309]),np.isin(r,[212,220]),r<=210,r<=250,r<=310,r<=400],[1,2,3,4,5,6,7,8],default=9)
def band(r):return np.searchsorted([250,310,400],r)
def opponent(o):return np.where(finish[o],1+(o<=60).astype(int),0)
def fit(h,v,final):
 sel=h.main&h.supported&h.split.isin(['fit','screen'] if final else ['fit'])
 i=v.id.values;keep=sel.values[i];i=i[keep]
 r,y,o,l=(v[c].values[keep] for c in ['r','y','opp','leg'])
 p=h['final' if final else 'D'].values[i]
 assert np.all(np.isfinite(p))
 # State-specific odds relative to D with group pseudo-visits.
 def count(k,n):return np.bincount(k,minlength=n)
 def estimate(k,size):
  vol=count(k,size);hit=np.bincount(k,weights=y==180,minlength=size)
  expected=np.bincount(k,weights=p,minlength=size)
  return vol,hit,expected
 gr=group(R)
 n,a,b=estimate(r,502)
 ng,ag,bg=estimate(gr[r],10)
 adj=logit((ag+.5)/(ng+1))-logit(bg/ng.clip(1))
 prior=expit(logit(np.divide(b,n,out=np.full(502,.065),where=n>0).clip(.001,.99))+adj[gr])
 effect=logit((a+400*prior)/(n+400))-logit(np.divide(b,n,out=np.full(502,.065),where=n>0).clip(.001,.99))
 effect[:182]=0
 mix=n.copy();mix[:211]=0
 # Match-opening adjustment shared across core states.
 m=r>210;u=m&(l==1)
 def gap(k):return logit((np.sum(y[k]==180)+.5)/(k.sum()+1))-logit(p[k].mean())
 opening=gap(u)-gap(m&~u)
 opfrac=u.sum()/m.sum()
 z=m&(y!=180)
 tilt=(y[z&(l==1)].mean()-y[z&(l!=1)].mean())/y[z].var()
 # Population distribution for exact starts. Separate the maximum before pooling.
 pop=np.zeros((502,181));np.add.at(pop,(r,y),1)
 broad=np.array([pop[(R>210)&(band(R)==k)].sum(0) for k in range(4)])
 broad[:,180]=0; broad=norm(broad+.05*legal);broad[:,180]=0;broad=norm(broad)
 high=pop.copy();high[:,180]=0
 q=norm(high+300*broad[band(R)])
 ratio=np.ones_like(q);ratio[:,legal]=q[:,legal]/np.maximum(broad[band(R)][:,legal],1e-20)
 ratio[:,180]=1
 # Finish logits conditional on opponent reach; leave kernels exclude wins.
 strike=np.zeros((3,211,181));k=r<=210
 np.add.at(strike,(opponent(o[k]),r[k],y[k]),1)
 legal_r=np.flatnonzero(finish)
 uses=strike.sum(2);won=strike[:,legal_r,legal_r]
 common=(won.sum(0)+.5)/(uses[:,legal_r].sum(0)+1)
 co=np.zeros((3,211))
 co[:,legal_r]=logit((won+100*common)/(uses[:,legal_r]+100))-logit(common)
 failures=strike*mask[:211]
 field=norm(failures.sum(0)+.02*mask[:211])
 shape=norm(failures+100*field)
 return dict(effect=effect,mix=mix/mix.sum(),opening=opening,opfrac=opfrac,tilt=tilt,ratio=ratio,co=co,shape=shape,fit_visits=len(r))
if __name__=='__main__':
 inventory()
 h,v=load()
 for final,name in [(False,'early'),(True,'final')]:
  params=fit(h,v,final)
  np.savez_compressed('models/'+name+'.npz',**params)
  print(name,params['opening'],params['tilt'],params['fit_visits'])
