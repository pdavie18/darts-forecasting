from gate import *
import sys
hours=int(sys.argv[1]) if len(sys.argv)>1 else 4
g=create(True,hours);assert hours*3600-10<g.until-time.monotonic()<=hours*3600;g.host='test.invalid'
def call(path,expected,data=None,cookie='',origin='https://test.invalid'):
 c=http.client.HTTPConnection('127.0.0.1',g.server_port)
 c.request('POST' if data else 'GET',path,data,{'Host':g.host,'Origin':origin,'X-Forwarded-Proto':'https','Cookie':cookie,'Content-Type':'application/x-www-form-urlencoded' if path=='/enter' else 'application/json'})
 r=c.getresponse();b=r.read();assert r.status==expected,(path,r.status)
 assert r.getheader('Referrer-Policy')=='same-origin'
 if expected==303:
  age=int(r.getheader('Set-Cookie').split('Max-Age=')[1])
  assert hours*3600-15<age<=hours*3600
 return r.getheader('Set-Cookie','').split(';')[0],b
assert b'Private forecast' in call('/',200)[1]
for p in ['/meta','/history','/guide','/export']:call(p,401)
for p in ['/commit','/forecast','/prices']:call(p,401,'{}')
code='code='+g.code
call('/enter',403,'code=wrong')
call('/enter',403,code,origin='https://wrong.invalid')
cookie,_=call('/enter',303,code)
call('/enter',403,code)
assert b'Preview forecasts' in call('/',200,cookie=cookie)[1]
m=json.loads(call('/meta',200,cookie=cookie)[1])
assert m['uiVersion']=='16.2.1' and m['versions'] and m['players']
assert all(p['verified'] for p in m['players'])
for name in ['Luke Littler','Luke Humphries']:
 assert sum(p['name']==name for p in m['players'])==1
call('/history',200,cookie=cookie)
call('/forecast',403,'{}',cookie,'null')
call('/commit',403,'{}',cookie,'https://wrong.invalid')
g.until-=hours*3600;call('/meta',403,cookie=cookie)
print('Local access checks passed')
