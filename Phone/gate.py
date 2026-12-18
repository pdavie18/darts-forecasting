import secrets,threading,time,collections,json,http.client
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from http.cookies import SimpleCookie
from urllib.parse import parse_qs
from backend import start
LOGIN=b'''<!doctype html><html lang="en"><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>Oche | Private calculator</title><style>body{background:#f4f6f3;color:#103b3a;font:17px/1.5 system-ui;margin:8vh auto;width:min(90%,400px)}form{background:white;border-radius:16px;padding:24px}h1{font:38px Georgia}input,button{display:block;font:inherit;border:1px solid #bbcaca;border-radius:8px;width:100%;padding:12px;margin:15px 0;box-sizing:border-box}button{background:#103b3a;color:white}</style><h1>Oche</h1><form method=post action="/enter"><strong>Private forecast desk</strong><p>Enter the single-use code shown on your Mac.</p><input name=code type=password autocomplete=one-time-code autocapitalize=none placeholder="Sign-in code" required><button>Open calculator</button></form>'''
class Gate(BaseHTTPRequestHandler):
 def log_message(self,*a):pass
 def setup(self):
  super().setup();self.connection.settimeout(20)
 def send(self,status,body=b'',mime='text/plain',cookie=None):
  self.send_response(status)
  self.send_header('Content-Type',mime+'; charset=utf-8')
  self.send_header('Cache-Control','private, no-store')
  self.send_header('X-Content-Type-Options','nosniff')
  self.send_header('X-Robots-Tag','noindex, nofollow')
  self.send_header('Referrer-Policy','same-origin')
  self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
  if cookie:
   self.send_header('Set-Cookie','__Host-oche='+cookie+'; Path=/; Secure; HttpOnly; SameSite=Strict; Max-Age='+str(max(1,int(self.server.until-time.monotonic()))))
   self.send_header('Location','/')
  if self.path=='/export' and status==200:self.send_header('Content-Disposition','attachment; filename=phone-ledger.json')
  self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)
 def route(self,post):
  g=self.server
  if not g.host or self.headers.get('Host')!=g.host or self.headers.get('X-Forwarded-Proto')!='https':return self.send(403)
  if post and self.headers.get('Origin')!='https://'+g.host:return self.send(403)
  now=time.monotonic()
  if now>=g.until:return self.send(403)
  raw=self.headers.get('Content-Length','0')
  if not raw.isdecimal() or len(raw)>7 or int(raw)>=1000000 or self.headers.get('Transfer-Encoding'):return self.send(400)
  if post and self.path=='/enter':
   if int(raw)>150 or self.headers.get_content_type()!='application/x-www-form-urlencoded':return self.send(400)
   code=parse_qs(self.rfile.read(int(raw)).decode('ascii',errors='ignore')).get('code',[''])[0].strip()
   with g.mutex:
    if len(g.attempts)==8 and now-g.attempts[0]<60:return self.send(429)
    if g.used or now>=g.deadline or not secrets.compare_digest(code.encode(),g.code.encode()):
     g.attempts.append(now);return self.send(403,b'Invalid, expired or already used code.')
    g.used=True;g.code=None
    return self.send(303,cookie=g.token)
  jar=SimpleCookie();jar.load(self.headers.get('Cookie',''))
  if not g.used or '__Host-oche' not in jar or not secrets.compare_digest(jar['__Host-oche'].value.encode(),g.token.encode()):
   if not post and self.path=='/':return self.send(200,LOGIN,'text/html')
   return self.send(401)
  if self.path not in (('/forecast','/commit','/prices') if post else ('/','/guide','/meta','/export','/history')):return self.send(404)
  if post and self.headers.get_content_type()!='application/json':return self.send(400)
  c=http.client.HTTPConnection('127.0.0.1',g.desk.server_port,timeout=195)
  try:
   c.request('POST' if post else 'GET',self.path,self.rfile.read(int(raw)) if post else None,{'Content-Type':'application/json'})
   r=c.getresponse();body=r.read()
   if self.path=='/':body=body.replace(b'16.2.1 ',b'Phone ledger only - 16.2.1 ')
   self.send(r.status,body,'text/html' if self.path in ('/','/guide') else 'application/json')
  finally:c.close()
 def do_GET(self):self.route(False)
 def do_POST(self):self.route(True)
def create(test=False,hours=4):
 if hours not in (4,12):raise ValueError('Unsupported duration')
 g=ThreadingHTTPServer(('127.0.0.1',0),Gate)
 g.host=None;g.used=False;g.mutex=threading.Lock();g.attempts=collections.deque(maxlen=8)
 g.token=secrets.token_urlsafe(32);g.code=secrets.token_hex(8)
 g.deadline=time.monotonic()+900;g.until=time.monotonic()+hours*3600
 g.desk=start(test)
 threading.Thread(target=g.serve_forever,daemon=True).start()
 return g
