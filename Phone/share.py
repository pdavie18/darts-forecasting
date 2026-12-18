from gate import create
import subprocess,shutil,sys,time,re,threading,queue,os
if not sys.stdin.isatty():raise SystemExit('Use the Mac launcher interactively.')
print('This shares the private calculator through a temporary internet address. Cloudflare relays the traffic. Keep the code private. Close with Control-C.')
hours=12 if sys.argv[1:]==['--12h'] else 4
if input(f'Type SHARE to enable access for {hours} hours: ').strip()!='SHARE':raise SystemExit()
tool=shutil.which('cloudflared') or '/opt/homebrew/bin/cloudflared'
g=create(hours=hours)
q=queue.Queue()
p=subprocess.Popen([tool,'tunnel','--no-autoupdate','--url','http://127.0.0.1:'+str(g.server_port)],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
def read():
 for line in p.stdout:
  m=re.search(r'https://([a-z0-9-]+\.trycloudflare\.com)\b',line)
  if m:q.put(m[1])
  if 'Registered tunnel connection' in line:q.put('ready')
threading.Thread(target=read,daemon=True).start()
try:
 ready=False
 while not ready or not g.host:
  msg=q.get(timeout=55)
  if msg=='ready':ready=True
  else:g.host=msg
 g.until=time.monotonic()+hours*3600
 g.deadline=time.monotonic()+900
 print('Automatic stop',time.strftime('%a %d %b %H:%M %Z',time.localtime(time.time()+hours*3600)))
 print('On your phone open https://'+g.host,flush=True)
 print('One-use code, valid for 15 minutes:',g.code,flush=True)
 print('Keep your Mac awake and this window open. Control-C stops sharing.')
 while time.monotonic()<g.until and (g.used or time.monotonic()<g.deadline) and p.poll() is None:time.sleep(1)
except queue.Empty:print('No tunnel connection. Check your network and Cloudflare installation.')
except KeyboardInterrupt:pass
finally:
 g.until=0
 if p.poll() is None:
  p.terminate()
  try:p.wait(timeout=5)
  except subprocess.TimeoutExpired:p.kill()
 g.shutdown();g.desk.shutdown()
 print('Access stopped.')
