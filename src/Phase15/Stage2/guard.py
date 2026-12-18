"""CDF-1. Flip the last attainable cumulative boundary to one."""
import numpy as np
def guard(K,ok):
 a=K[0][:,:,2:];legal=ok[None,None,2:].astype(bool)
 old=np.diff(a,axis=-1,prepend=0)
 positive=(old>0)&legal
 assert positive.any(-1).all()
 end=180-positive[...,::-1].argmax(-1)
 bad=np.sum((old>0)&~legal)
 a[np.arange(181)>=end[...,None]]=1.
 mass=np.diff(a,axis=-1,prepend=0)
 change=np.max(abs(old-mass))
 assert change<1e-12 and np.all(mass>=0) and np.max(abs(mass.sum(-1)-1))<1e-12
 assert not np.any((mass>0)&~legal)
 for u in [0.,np.nextafter(1.,0.)]:
  sel=(a>u).argmax(-1)
  assert ok[np.arange(2,502),sel].all()
 return bad,change

def install(module):
 original=module.kernel
 def guarded(*args,**kwargs):
  k=original(*args,**kwargs)
  guard(k,module.ok)
  return k
 module.kernel=guarded
