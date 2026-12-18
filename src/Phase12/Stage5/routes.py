from itertools import product
import numpy as np
from pathlib import Path
import csv,gzip
S=[(f'S{i}',i) for i in range(1,21)]+[('25',25)]
T=[(f'T{i}',3*i) for i in range(1,21)]
D=[(f'D{i}',2*i) for i in [20,16]+[j for j in range(1,21) if j not in (16,20)]]+[('Bull',50)]
A=S+T+D+[('Miss',0)]
Y=np.arange(181);R=np.arange(502)
possible={a+b+c for (_,a),(_,b),(_,c) in product(A,repeat=3)}
legal=np.isin(Y,list(possible))
mask=(R[:,None]-Y>=2)&legal
minimum=np.zeros(502,int)
for k in range(1,4):
 for z in product(A,repeat=k-1):
  for _,v in D:
   r=sum(a for _,a in z)+v
   if not minimum[r]:minimum[r]=k
finish=minimum>0
bogey=(R>=2)&(R<=170)&~finish
def category(r):
 return np.select([np.isin(r,[32,40]),minimum[r]==1,minimum[r]==2,minimum[r]==3,bogey[r]],[1,2,3,4,5],default=0)
def inventory():
 folder=Path(__file__).resolve().parent/'tables'
 with gzip.open(folder/'checkout_paths.csv.gz','wt') as f:
  w=csv.writer(f);w.writerow(['start','used','path','last','preferred','route'])
  for k in range(1,4):
   for z in product(A,repeat=k-1):
    for name,v in D:
     r=sum(a for _,a in z)+v
     w.writerow([r,k,' '.join([a for a,_ in z]+[name]),name,name in ('D16','D20'),'direct' if k==1 else 'three' if k==3 else z[0][0][0]+'-double'])
 with gzip.open(folder/'setup_paths.csv.gz','wt') as f:
  w=csv.writer(f);w.writerow(['remaining','darts_left_before','target','treble_leave','single_leave','treble_status','single_status','treble_can_finish_now','single_can_finish_now'])
  def tag(x):
   return 'bust' if x<2 else 'D20/D16' if x in [32,40] else 'double/bull' if minimum[x]==1 else 'two' if minimum[x]==2 else 'three' if minimum[x]==3 else 'bogey' if x<=170 else 'above'
  for r,k,d in product(range(2,502),[1,2,3],range(1,21)):
   t,s=r-3*d,r-d
   w.writerow([r,k,d,t,s,tag(t),tag(s),0<minimum[max(t,0)]<k,0<minimum[max(s,0)]<k])
if __name__=='__main__':inventory()
