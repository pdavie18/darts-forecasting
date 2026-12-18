"""Reject accidental private material in the release tree and reachable history."""
import subprocess as sp,re,sys
from pathlib import Path
def git(*a):return sp.check_output(['git',*a])
bad=re.compile(rb'(/Use[r]s/|-----BEGIN [A-Z ]*PRIVATE KEY|gh[pousr]_[A-Za-z0-9]{24}|github_pat_[A-Za-z0-9_]{30}|AKIA[A-Z0-9]{16}|(?i:(?:api[_-]?key|ssoid|access[_-]?token|password)\s*[:=]\s*["\x27]?[\w.-]{9,}))')
def check(k,b):
 assert not re.search(r'(^|/)(private/|runtime/|ledger|raw/|commits/|\.venv|\.env$)|\.(csv|sqlite|dylib|dfw|zip|log|parquet|npy|pem|jsonl)$',k),k
 assert len(b)<4000000 and not bad.search(b),k
 if k.endswith('.npz'):
  import zipfile,io
  with zipfile.ZipFile(io.BytesIO(b)) as z:
   for item in z.namelist():assert not bad.search(z.read(item)),item
for k in git('ls-files','--cached','--others','--exclude-standard').decode().splitlines():
 check(k,Path(k).read_bytes())
for c in git('rev-list','--all').decode().splitlines():
 for k in git('ls-tree','-r','--name-only',c).decode().splitlines():
  check(k,git('show',c+':'+k))
print('Publication scan passed')
