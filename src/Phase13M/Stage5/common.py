from pathlib import Path
import sys,os,numpy as np,pandas as pd
root=Path(__file__).resolve().parent;os.chdir(root)
R=root.parents[1];V=R/'Phase13D/Stage3/v1'
sys.path.insert(0,str(root.parent/'Stage4'))
from library import ref,M,t,norm,expit,snapshot,check,build as oldbuild
def save(x,f):x.to_csv(f+'.csv',index=False)
a=pd.read_parquet('../Stage1/appearances.parquet')
res=set(pd.read_parquet(V/'original_partitions.parquet',columns=['fixture','proposal']).query("proposal=='reserve 2026'").fixture)
assert len(res)==1609 and not set(a.fixture)&res
a=a[a.date<'2026-01-01'].sort_values(['date','archive_no']).set_index('side',drop=False)
people=pd.read_csv('../Stage1/register.csv')
