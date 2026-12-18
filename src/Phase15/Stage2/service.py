from pathlib import Path
import datetime as dt,hashlib,json,sqlite3,uuid,math,sys,os,csv,io,subprocess,threading,webbrowser,traceback
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from fractions import Fraction
H=Path(__file__).resolve().parent;A=H.parents[1]/'Phase14/Stage1'
def dumps(x):return json.dumps(x,sort_keys=True,allow_nan=False,separators=(',',':'))
def digest(s):return hashlib.sha256(s.encode()).hexdigest()
def now():return dt.datetime.now(dt.timezone.utc)
def check(x,m):
 if not x:raise ValueError(m)
def instant(x):
 t=dt.datetime.fromisoformat(x)
 check(t.tzinfo is not None,'Timestamp needs UTC Z or offset')
 return t
def quotes(r,rows):
 out=[];groups={}
 for row in rows:
  src,ts,k,side,rule,price=[str(row[x]).strip() for x in ('source','captured','market','selection','rule','odds')]
  check(src and instant(ts)<=now(),'Enter source and a valid capture time')
  dec=1+float(Fraction(price)) if '/' in price else float(price)
  check(math.isfinite(dec) and dec>1,'Enter decimal odds above one or positive fractions')
  if k=='most':
   check(rule in ('three-way','tie-void'),'Choose three-way or tie-void')
   choices=['A','B']+(['tie'] if rule=='three-way' else []);line=None
  else:
   check(k in ['A','B','combined'] and rule=='half','Use A, B or combined with half settlement')
   line=float(row['line']);check(0<line<128 and line%1==.5,'Half-integer lines only');choices=['over','under']
  check(side in choices,'Selection and settlement disagree')
  key=(src,ts,k,line,rule);g=groups.setdefault(key,{})
  check(side not in g,'Duplicate selection at this timestamp')
  rec=dict(raw=row,decimal=dec,implied=1/dec,pre_start=instant(ts)<instant(r['start']),prices={})
  for tag,m in r['models'].items():
   if k in ['combined','most'] and 'joint' not in m:continue
   if k=='most':
    a=m['most'];prob=a[choices.index(side)]/(1 if len(choices)==3 else sum(a[:2]))
   else:
    p=(m['combined'] if k=='combined' else m['players'][int(k=='B')])['pmf']
    prob=sum(p[int(line)+1:]) if side=='over' else sum(p[:int(line)+1])
   rec['prices'][tag]=dict(probability=prob,fair=1/prob if prob else None)
  check(rec['prices'],'No selected model supports this market')
  g[side]=rec;out.append(rec)
  if len(g)==len(choices):
   total=sum(u['implied'] for u in g.values())
   for u in g.values():
    u.update(overround=total-1,normalised=u['implied']/total)
    for j in u['prices'].values():j['difference']=j['probability']-u['normalised']
 return out
def legacy():
 if not (A/'ledger.sqlite').exists():return [],''
 db=sqlite3.connect('file:'+str(A/'ledger.sqlite')+'?mode=ro&immutable=1',uri=True)
 data=[];prev=''
 for body,h in db.execute('select body,hash from forecasts order by seq'):
  assert digest(prev+body)==h;prev=h;data.append(json.loads(body))
 db.close();return data,prev
class Book:
 def __init__(self,path):
  self.path=path
  with sqlite3.connect(path) as db:
   db.execute('create table if not exists anchor(hash text)')
   if not db.execute('select 1 from anchor').fetchone():db.execute('insert into anchor values(?)',(legacy()[1],))
   for table in ['forecasts','results']:
    db.execute(f'create table if not exists {table}(seq integer primary key,id text unique,body text,hash text)')
    for op in ['update','delete']:
     db.execute(f"create trigger if not exists {table}_{op} before {op} on {table} begin select raise(abort,'immutable');end")
 def read(self,db,t):
  prev=db.execute('select hash from anchor').fetchone()[0];rows=[]
  for key,b,h in db.execute(f'select id,body,hash from {t} order by seq'):
   assert digest(prev+b)==h and json.loads(b)['id']==key
   prev=h;rows.append(json.loads(b))
  return rows,prev
 def export(self):
  with sqlite3.connect(self.path) as db:
   return dict(anchor=db.execute('select hash from anchor').fetchone()[0],legacy=legacy()[0],**{k:self.read(db,k)[0] for k in ['forecasts','results']})
 def commit(self,r,lines,confirmed,link='',reason=''):
  data=quotes(r,lines)
  with sqlite3.connect(self.path) as db:
   db.execute('begin immediate')
   rows,h=self.read(db,'forecasts')
   same=[u for u in rows if u['fixture']==r['fixture']]
   if link or same:
    check(same and link==same[-1]['id'] and reason.strip(),'Link the latest forecast for this fixture and give a reason.')
   check(not confirmed or (r['request'].get('scheduleConfirmed') is True and not r['request'].get('dateOnly') and not r['request'].get('previewOnly')),'Confirm the start and schedule in Advanced settings and recalculate.')
   stamp=now();start=instant(r['start'])
   check(not confirmed or r['cutoff']>='2026-12-17','Operational history release requires a cutoff of 17 December 2026 or later.')
   check(not confirmed or not any(u['fixture']==r['fixture'] for u in self.read(db,'results')[0]),'Result already recorded')
   prospective=confirmed is True and instant(r['created'])<=stamp<start and all(x['pre_start'] for x in data) and all(x['prospective'] and stamp<instant(x['start']) for x in same)
   if confirmed:check(prospective,'Prospective commitment blocked. Check start, earlier records and price timestamps.')
   check(r.get('operational')=='16.2-CDF-1' and r['modelLock']==digest((H/'model_lock.json').read_text()),'Outdated preview. Recalculate before committing.')
   rec=dict(r,quotes=data,committed=stamp.isoformat(),prospective=prospective,parent=link,reason=reason)
   body=dumps(rec);db.execute('insert into forecasts(id,body,hash) values(?,?,?)',(r['id'],body,digest(h+body)))
   return rec
 def result(self,x):
  with sqlite3.connect(self.path) as db:
   db.execute('begin immediate')
   rows,h=self.read(db,'results')
   prior=[r for r in rows if r['fixture']==x['fixture']]
   if prior:check(x.get('parent')==prior[-1]['id'] and x.get('reason'),'Missing result correction link')
   check(x['source'] and len(x['counts'])==len(x['visits'])==2 and all(type(n)==int and n>=0 for n in [*x['counts'],*x['visits'],x['legs']]),'Invalid result')
   x.update(id=uuid.uuid4().hex,recorded=now().isoformat());body=dumps(x)
   db.execute('insert into results(id,body,hash) values(?,?,?)',(x['id'],body,digest(h+body)))
lock=threading.Lock();cache={}
import selection
from identity16 import selected,allowed
def forecast(a):
 if not all(k in allowed for k in (a.get('p1'),a.get('p2'))):
  raise ValueError('Select two verified canonical players. Refresh the calculator.')

 with lock:
  check(a['fixture'].strip() and len(a['fixture'])<=128,'Enter a fixture ID')
  check(a.get('scheduleConfirmed') is True or a.get('previewOnly') is True,'Check the scheduled format and both identities')
  p=subprocess.run([sys.executable,'-B','worker.py'],cwd=H,input=dumps(a),text=True,capture_output=True,timeout=180,env={'PATH':'/usr/bin:/bin','OPENBLAS_NUM_THREADS':'1','VECLIB_MAXIMUM_THREADS':'1'})
  if p.returncode:print(p.stderr[-900:]);raise ValueError('Forecast integrity check failed. Check inputs and local version.')
  r=json.loads(p.stdout);check('error' not in r,r.get('error'))
  r['config']=json.loads((H/'config.json').read_text())
  r['integration_hashes']={k:hashlib.sha256((H/k).read_bytes()).hexdigest() for k in ['service.py','worker.py','config.json','index.html','identity16.py','selection.py']}
  r['modelLock']=digest((H/'model_lock.json').read_text())
  if len(cache)>=30:cache.pop(next(iter(cache)))
  cache[r['id']]=r;return r
# Serve the UI and its metadata from the same process generation on desktop and phone.
PAGE=(H/'index.html').read_bytes()
def metadata():
 root=H/'data'/(H/'data/current').read_text().strip()
 return dict(uiVersion='16.2.1',versions=selection.options(),players=selected(root),
             config=json.loads((H/'config.json').read_text()),
             snapshots=[json.loads((root/k/'manifest.json').read_text()) for k in ['original','expanded']])
class Handler(BaseHTTPRequestHandler):
 def log_message(self,*a):pass
 def reply(self,x,status=200):
  html=isinstance(x,bytes);body=x if html else dumps(x).encode()
  self.send_response(status);self.send_header('Content-Type',('text/html' if html else 'application/json')+';charset=utf-8');self.send_header('Content-Length',str(len(body)));self.send_header('Cache-Control','no-store')
  self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'")
  if self.path=='/export':self.send_header('Content-Disposition','attachment; filename=forecast-ledger.json')
  self.end_headers();self.wfile.write(body)
 def handleit(self,post=False):
  host='127.0.0.1:'+str(self.server.server_port)
  if self.headers.get('Host')!=host or self.headers.get('Origin','http://'+host)!='http://'+host:return self.reply({},403)
  try:
   if not post:
    if self.path=='/guide':return self.reply((H.parents[2]/'scripts/guide.html').read_bytes())
    if self.path=='/':return self.reply(PAGE)
    if self.path=='/meta':
     if PAGE!=(H/'index.html').read_bytes():return self.reply(dict(error='Update installed. Restart the calculator and use the new address.'),409)
     return self.reply(meta)
    if self.path=='/export':return self.reply(book.export())
    if self.path=='/history':
     d=book.export();return self.reply([{k:r.get(k) for k in ('id','fixture','created','prospective','start','parent','overrides')} for r in (d['legacy']+d['forecasts'])[::-1]])
   else:
    size=int(self.headers.get('Content-Length',0));check(0<size<1000000 and self.headers.get_content_type()=='application/json','Invalid request')
    a=json.loads(self.rfile.read(size))
    if self.path=='/forecast':return self.reply(forecast(a))
    r=cache.get(a['id']);check(r,'Preview expired. Recalculate.')
    if self.path=='/prices':return self.reply(quotes(r,a['rows']))
    if self.path=='/commit':
     rec=book.commit(r,a['rows'],a['confirmed'],a['parent'],a['reason']);cache.pop(r['id'],None)
     return self.reply(dict(id=r['id'],prospective=rec['prospective']))
   self.reply({},404)
  except Exception as ex:self.reply(dict(error=str(ex) or 'Invalid request'),400)
 def do_GET(self):self.handleit()
 def do_POST(self):self.handleit(True)
if __name__=='__main__':
 meta=metadata()
 book=Book(H/('test.sqlite' if '--test' in sys.argv else 'ledger.sqlite'));book.export()
 server=ThreadingHTTPServer(('127.0.0.1',8152 if '--test' in sys.argv else 0),Handler)
 url='http://127.0.0.1:'+str(server.server_port)+'/';print(url,flush=True)
 if '--test' not in sys.argv:webbrowser.open(url)
 server.serve_forever()
