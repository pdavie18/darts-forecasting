"""Create a candidate copy without modifying either calculator's selected snapshot."""
import sys
from build import *
def stage(src):
 sys.path.insert(0,str(A))
 import refresh
 # Preserve native Stage 14 canonical filtering. Redirect output only.
 refresh.ROOT=H/'imports';refresh.ROOT.mkdir(exist_ok=True)
 refresh.build(Path(src).resolve())
 import build as b
 b.build(refresh.ROOT/'data'/(refresh.ROOT/'data/current').read_text().strip())
def activate(version):
 root=H/'data'/version
 assert len(version)==16 and int(version,16)>=0
 meta=json.loads((root/'manifest.json').read_text())
 assert version==meta.pop('version')==hashlib.sha256(json.dumps(meta,sort_keys=True).encode()).hexdigest()[:16]
 for k,v in meta['files'].items():assert sha(root/k)==v
 for k,v in meta['inputs'].items():assert sha(R/k)==v
 tmp=H/'data/next';tmp.write_text(version);tmp.replace(H/'data/current')
if __name__=='__main__':
 if not __debug__:raise RuntimeError('Assertions required')
 {'stage':stage,'activate':activate}[sys.argv[1]](sys.argv[2])
