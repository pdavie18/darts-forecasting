import hashlib,json,os,shutil,subprocess,sys
from pathlib import Path
if not __debug__:raise RuntimeError('Enable assertions')
os.umask(0o077)
base=Path(__file__).resolve().parents[1]
source=Path(sys.argv[1]).resolve()
dest=base/'runtime'
assert not dest.exists(),'Use a fresh copy, never overwrite a running installation'
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(p):return json.loads(p.read_text())
work=base/'private'/'installing'
assert not work.exists(),'Move aside incomplete installation before retrying'
shutil.copytree(base/'src',work)
for k,h in read(base/'configs/private.json').items():
 f=source/k;g=work/k
 assert f.resolve().is_relative_to(source) and g.resolve().is_relative_to(work.resolve())
 g.parent.mkdir(parents=True,exist_ok=True)
 shutil.copyfile(f,g);assert sha(g)==h,k
O=work/'Phase15/Stage2'
(O/'data/current').write_text('0e018e6c23887dda')
P=work/'Phase12'
f=P/'Stage7B/models.json';a=read(f)
for k,v in a.items():assert sha(work/k[7:])==v,k
subprocess.run(['clang','-O3','-dynamiclib','sim.c','-o','sim.dylib'],cwd=P/'Stage6',check=True)
from observer import observe
observe(P/'Stage6')
subprocess.run(['clang','-O3','-dynamiclib','observe.c','-o','observe.dylib'],cwd=P/'Stage6',check=True)
a['frozen/Phase12/Stage6/sim.dylib']=sha(P/'Stage6/sim.dylib')
f.write_text(json.dumps(a,indent=2))
files=[work/p.relative_to(base/'src') for p in (base/'src').rglob('*') if p.is_file()]+[work/'Phase13M/Stage3/windows.csv',work/'Phase16/Automatic/routes.json',work/'Phase16/IdentityAudit/identity.json',P/'Stage6/observe.dylib',P/'Stage6/sim.dylib',work/'Phase13M/Stage6/routes.csv',work/'Phase13I/sides.parquet']
(O/'model_lock.json').write_text(json.dumps({str(p.relative_to(work)):sha(p) for p in sorted(files)},indent=2))
sig=read(O/'data/0e018e6c23887dda/manifest.json')['wc']
I=work/'Phase15/Stage3'
(I/'review').write_text(sig)
(I/'clean'/sig/'snapshot.json').write_bytes((O/'data/0e018e6c23887dda/manifest.json').read_bytes())
(I/'inbox').mkdir()
work.rename(dest)
print('Prepared private runtime',dest)
