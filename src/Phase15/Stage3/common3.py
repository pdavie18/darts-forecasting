from pathlib import Path
import json,hashlib,datetime as dt,os,sys,shutil,tempfile,zipfile,re
import numpy as np,pandas as pd
H=Path(__file__).resolve().parent;R=H.parents[1];D=H.parent/'Stage2';B=R/'Phase14/Stage1B';data=D/'data'
base='c3071e3d4aa3ed5a';os.chdir(H);sys.path[:0]=[str(D),str(B)]
from build import sha
def stamp():return dt.datetime.now(dt.timezone.utc).isoformat()
def read(f):return json.loads(Path(f).read_text())
def put(p,d):
 s=json.dumps(d,sort_keys=True,default=str,indent=2,allow_nan=False)
 if p.exists():assert p.read_text()==s,p
 else:
  with p.open('x') as f:f.write(s)
def current():return (data/'current').read_text().strip()
def audit(action,**kw):
 with open('activity.jsonl','a') as f:print(json.dumps(dict(utc=stamp(),action=action,**kw)),file=f)
def verify(v):
 assert re.fullmatch('[0-9a-f]{16}',v)
 p=data/v;m=read(p/'manifest.json')
 assert m.pop('version')==v==hashlib.sha256(json.dumps(m,sort_keys=True).encode()).hexdigest()[:16]
 for origin,d in [(p,m['files']),(R,m['inputs']),(R,read(D/'model_lock.json'))]:
  for name,h in d.items():assert sha(origin/name)==h,name
 return p
def nowdir():return H/'clean'/Path('review').read_text().strip()
