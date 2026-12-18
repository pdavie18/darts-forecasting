from pathlib import Path
import os,sys,json,hashlib
import pandas as pd,numpy as np
H=Path(__file__).resolve().parent;R=H.parents[1];I=R/'Phase13I';B=R/'Phase12/Stage7B';V=R/'Phase13D/Stage3/v1';M=R/'Phase13M';A=R/'Phase14/Stage1'
def sha(f):
 with open(f,'rb') as k:return hashlib.file_digest(k,'sha256').hexdigest()
def save(x,k):pd.DataFrame(x).to_csv(H/(k+'.csv'),index=False,float_format='%.12g')
def reserves():
 r=pd.read_parquet(V/'original_partitions.parquet',columns=['fixture','proposal']).query("proposal=='reserve 2026'")
 assert r.fixture.nunique()==1609
 return set(r.fixture)
