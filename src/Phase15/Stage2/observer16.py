"""Record the first existing M3 draw without advancing a second stream."""
import ctypes as ct,numpy as np
def capture(e):
 trace=[]
 original=e.simulate
 def first(k,n,key,bo,sets,cap):
  e.simulate=original
  fn=ct.CDLL(str(e.ROOT/'observe.dylib')).record
  fn.argtypes=[ct.c_void_p]*2+e.lib.run.argtypes
  log=np.empty((81920,8),np.int32);pos=ct.c_int()
  w=np.zeros((n,18),np.int32);d=np.zeros((15,502),np.uint64)
  err=fn(log.ctypes.data,ct.byref(pos),n,e.seed(key),bo//2+1,(sets+1)//2,cap,0,*[i.ctypes.data for i in [*k,e.ok,w,d]])
  assert err==0 and w[:,2:4].sum()==d[1].sum() and w[:,6:8].sum()==d[0].sum() and w[:,16].sum()==d[3].sum()
  assert np.all(w[:,12:14].sum(1)==w[:,16]) and np.all(w[:,14:16].sum(1)==w[:,17])
  units=w[:,14:16] if sets else w[:,12:14]
  assert np.all(units.max(1)==(sets or bo)//2+1) and np.array_equal(units.argmax(1),w[:,1])
  for _,ss,ll,within,turn,u,b,y in log[:pos.value].tolist():
   p=np.diff(k[0][int(ll==1),u,b],prepend=0)
   assert p[y]>0 and e.ok[b,y]
   trace.append([ss if sets else 0,ll,u,b,y,b-y,p.tolist()])
  assert sum(v[4]==180 for v in trace)==sum(w[0,2:4])
  return w,d
 e.simulate=first
 return trace
