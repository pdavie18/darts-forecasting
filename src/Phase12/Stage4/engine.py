"""Deterministic duration, visit and count mixtures. Prediction uses pre-match fields only."""
import math
from functools import lru_cache
import numpy as np
from scipy.special import expit
from scipy.stats import binom,poisson

def race(k,plus,minus,cap=None):
 # At a tie of k-1 extend to a margin of two or first to cap.
 cap=cap or k
 n=len(plus);a=np.zeros((n,2*cap));b=np.zeros_like(a)
 active={0:np.ones(n)}
 for j in range(2*cap-1):
  temp={}
  p=plus if j%2==0 else minus
  for i,v in active.items():
   for win,prob,pm in [(1,p,a),(0,1-p,b)]:
    left=i+win;right=j+1-left
    if max(left,right)>=k and (abs(left-right)>=2 or max(left,right)==cap):
     pm[:,j+1]+=v*prob
    else:temp[left]=temp.get(left,0)+v*prob
  active=temp
 assert not active and np.allclose((a+b).sum(1),1)
 return a,b

def sets(k,r,p,policy):
 # Independent legs, joint set outcome and length. Optional margin in deciding set only.
 w,l=[v[0] for v in race(k,p,p)]
 if policy=='standard':u,v=w,l
 else:
  u,v=[a[0] for a in race(k,p,p,6)]
  if policy=='mixture':
   u=.5*(u+np.pad(w,(0,len(u)-len(w))))
   v=.5*(v+np.pad(l,(0,len(v)-len(l))))
 result=np.zeros((2*r,(2*r-2)*(2*k-1)+len(u)))
 cur={0:np.ones(1)}
 for j in range(2*r-1):
  nxt={}
  for i,prob in cur.items():
   for won,kernel in enumerate((v,u) if j==2*r-2 else (l,w)):
    new=np.convolve(prob,kernel)
    if max(i+won,j+1-i-won)==r:result[j+1,:len(new)]+=new
    else:nxt[i+won]=nxt.get(i+won,0)+new
  cur=nxt
 assert not cur and abs(result.sum()-1)<1e-11
 return result

def design(x,fin=True):
 z=np.array([np.ones(len(x)),(x.vpl-3.3)/.25,(x.ability-95)/10,(x.opp_ability-95)/10,abs(x.ability-x.opp_ability)/10,x.scheduled_sets.gt(0),x.finish/5,x.ofin/5],float).T
 return z if fin else z[:,:6]
def balance(x):
 return np.array([(x.ability-x.opp_ability)/10,(x.finish-x.ofin)/5]).T
def duration(x,cfg,mode):
 z=balance(x);coef=cfg['strength'][mode]
 lin=z@coef[:2];starter=coef[2] if len(coef)>2 else 0
 L=np.zeros((len(x),80));S=np.zeros((len(x),14));S[:,0]=1
 joint={}
 for (bo,bs,comp),i in x.groupby(['scheduled_legs','scheduled_sets','competition']).indices.items():
  k=(bo+1)//2
  if bs:
   for ix in i:
    # no verified extended-edition fixture in permitted window
    mat=sets(k,(bs+1)//2,expit(lin[ix:ix+1]),'mixture' if comp=='World Championship' else 'standard')
    L[ix,:mat.shape[1]]=mat.sum(0);S[ix,:mat.shape[0]]=mat.sum(1)
    joint[ix]=mat
  else:
   cap=k+3 if comp=='World Matchplay' else k
   p=expit(lin[i]+starter);q=expit(lin[i]-starter)
   m=sum(race(k,p,q,cap))
   if starter:m=.5*(m+sum(race(k,q,p,cap)))
   L[i,:m.shape[1]]=m
 assert np.max(abs(L.sum(1)-1))<1e-11 and np.max(abs(S.sum(1)-1))<1e-11
 return L,S,joint

def moments(a):
 j=np.arange(a.shape[1],dtype=float);u=a@j
 return u,a@(j*j)-u*u
def tilt(base,mu):
 j=np.arange(len(base));d=np.zeros(len(mu))
 for _ in range(12):
  a=base[None,:]*np.exp(d[:,None]*j)
  a/=a.sum(1)[:,None]
  m,v=moments(a)
  if np.max(abs(m-mu))<1e-11:break
  d+=np.clip((mu-m)/v,-.7,.7)
 assert np.max(abs(m-mu))<1e-9
 return a,d
def rates(x,cfg,strategic):
 p=x.D.values.copy()
 out=np.where(x.scheduled_sets>0,cfg['outside'][1],cfg['outside'][0])
 if strategic:
  g=cfg['strategy'];w=np.array(g['occupancy'])[x.band.values]
  # Calibrated multinomial marking of core visits and Poisson splitting outside.
  q=expit(np.log(p/(1-p))[:,None]+np.array(g['offsets']))
  p=(1-w[:,0])*q[:,0]+w[:,0]*q[:,1]
  out=(w[:,1:]*q[:,2:]).sum(1)
 return p,out
def exposures(x,cfg,kind):
 v=np.where(x.scheduled_sets>0,cfg['vpl'][1],cfg['vpl'][0])
 if kind!='simple':
  v=np.exp(design(x,kind=='finish')@cfg['exposure'][kind])
 return v
def multiply(a,b):
 # truncation discards positive mass only
 c=np.zeros_like(a)
 for i in range(min(b.shape[1],a.shape[1])):
  c[:,i:]+=a[:,:a.shape[1]-i]*b[:,i,None]
 return c
def forecast(x,cfg,mode,kind,strategic=False,law='empirical',dur=None):
 L,S,joint=dur if dur is not None else duration(x,cfg,mode)
 p,o=rates(x,cfg,strategic);mu=exposures(x,cfg,kind)
 base=np.array(cfg['pmf']);j=np.arange(len(base))
 kernel,theta=tilt(base,mu)
 var=moments(kernel)[1]
 lm,lv=moments(L);cv=mu*p+o
 N=np.zeros((len(x),512));Y=np.zeros((len(x),128))
 # Batch by largest supported duration. Retain exact zeros below support.
 limits=L.shape[1]-1-np.argmax(L[:,::-1]>0,axis=1)
 for cap in np.unique(limits):
  idx=np.where(limits==cap)[0]
  for start in range(0,len(idx),1024):
   i=idx[start:start+1024];a=kernel[i];r=p[i]
   # one leg of binomial thinning, then successive convolutions
   thin=np.zeros_like(a)
   for k in j[2:]:
    thin[:,:k+1]+=a[:,k,None]*binom.pmf(j[:k+1],k,r[:,None])
   core=np.zeros((len(i),128));core[:,0]=1
   exp=np.ones((len(i),1))
   for l in range(1,cap+1):
    if law=='empirical':
     exp=multiply(np.pad(exp,((0,0),(0,min(511+1-exp.shape[1],len(j)-1)))),a)
     core=multiply(core,thin)
    if not np.any(L[i,l]):continue
    w=L[i,l,None]
    if law=='empirical':
     N[i,:exp.shape[1]]+=w*exp
     Y[i]+=w*multiply(core,poisson.pmf(np.arange(32),o[i,None]*l))
    else:
     N[i]+=w*poisson.pmf(np.arange(512),mu[i,None]*l)
     Y[i]+=w*poisson.pmf(np.arange(128),cv[i,None]*l)
 if law=='poisson':var=mu
 for f in [N,Y]:
  assert f.min()>=0 and np.max(abs(f.sum(1)-1))<1e-10
  f/=f.sum(1)[:,None]
 for f,m,v in [(N,lm*mu,lm*var+lv*mu**2),(Y,lm*cv,lm*(mu*p*(1-p)+var*p*p+o)+lv*cv**2)]:
  a,b=moments(f)
  assert np.max(abs(a-m))<1e-8 and np.max(abs(b-v))<1e-6
 return dict(L=L,S=S,N=N,Y=Y,joint=joint,mu=mu,var=var,p=p,o=o,perleg=kernel)
