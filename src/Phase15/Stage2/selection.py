"""Resolve dated evidence. Only the frozen selector can authorise a substitute."""
import datetime as dt,json,hashlib
from pathlib import Path
H=Path(__file__).resolve().parent
key='Phase16/Automatic/routes.json'
data=(H.parents[1]/key).read_bytes()
revision=hashlib.sha256(data).hexdigest()
if revision!=json.loads((H.parents[2]/'configs/private.json').read_text())[key]:
 raise ValueError('Qualification review release mismatch')
bank=json.loads(data)
def evidence(pid,comp,date,cut):
 day=date.isoformat()
 if comp=='World Championship' and '2026-12-11'<=day<='2027-01-03':
  r=bank['world'].get(pid)
  if r and r['published']<cut.isoformat():
   return dict(r,opening=r['openingDay']==day and cut>dt.date(2026,12,10))
 # Archived entries are tied to that opening day only. Do not carry them to another event.
 if date==cut:
  rows=[r for r in bank['rows'] if (pid,comp,day)==(r['id'],r['comp'],r['day'])]
  if len(rows)==1:return rows[0]
 return {}
def resolve(pid,comp,date,cut,requested):
 r=evidence(pid,comp,date,cut)
 choice=requested.get('path') or 'Automatic'
 if choice=='Unverified':choice='Automatic'
 profile=requested.get('profile') or 'Automatic'
 manual=choice!='Automatic'
 if choice not in ['Automatic','None','International','Q School','Development','Challenge','Series']:raise ValueError('Unsupported route')
 path=choice if manual else r.get('path','')
 source=requested.get('source','').strip() if manual else r.get('source','')
 if manual and choice!='None':
  if not source or requested.get('confirm') is not True:raise ValueError('Confirm the route and enter dated evidence.')
  if path=='International' and bank['cards'].get(pid,9999)<=date.year:raise ValueError('International substitution conflicts with Tour Card evidence.')
  if path in ('Q School','Development','Challenge') and bank['cards'].get(pid,9999)<date.year:raise ValueError('Earlier Tour Card found. First listing required.')
  if r and r.get('path')!=path:raise ValueError('Override conflicts with the verified register. Review the source first.')
 return dict(path=path if path!='None' else '',source=source,confirm=bool(source and path and path!='None'),
             opening=requested.get('opening') is True if manual else bool(r.get('opening')),
             label=choice if manual else r.get('label','Unavailable'),registered=r.get('label','Unavailable'),
             routeMode='Manual' if manual else 'Automatic',profile=profile,manual=manual or profile!='Automatic')
def choose(select,r,protected,prior_pc,comp,date,cut):
 kind=r['path'];ok=r['confirm']
 opening=ok and r['opening']
 if kind in ('Q School','Development','Challenge'):opening=opening and comp=='Players Championship' and not prior_pc
 if kind=='Series':opening=opening and comp=='World Championship'
 if kind=='International':ok=ok and comp in ('World Championship','World Series','European Tour')
 method,note=select(kind if ok else '',protected,opening,opening,ok and kind=='International')
 if method!='individual' and cut.year!=date.year:method='individual';note='Donor vintage unavailable at cutoff'
 override=r['profile']
 if override=='individual':method='individual';note='Manual individual profile'
 elif override not in ('Automatic',method):raise ValueError('Requested representative profile is ineligible. Use Automatic or check route, opening date and protection.')
 return method,note,ok
def versions():
 current=(H/'data/current').read_text().strip()
 return list(dict.fromkeys([current,'0e018e6c23887dda','c3071e3d4aa3ed5a']))
def options():
 return [dict(id=v,last=json.loads((H/'data'/v/'expanded/manifest.json').read_text())['last']) for v in versions()]
def overrides(a):
 changes=[]
 for j,r in enumerate(a['routes']):
  if r['manual']:changes.append('Player '+'AB'[j]+' · route '+(r['label'] if r['routeMode']=='Manual' else 'Automatic')+' · profile '+r['profile'])
 for k,label in [('snapshotChoice','Snapshot'),('seed','Seed'),('starter','First throw')]:
  if a.get(k) is not None and a.get(k)!='':changes.append(label+' '+str(a[k]))
 if a.get('customCutoff'):changes.append('Cutoff '+a['cutoff'])
 if a['count']!=65536:changes.append('Draws '+str(a['count']))
 default=['C3','A2','D+X2','M1'] if a['competition']!='World Championship' else (['C3','M1'] if a['bo']==5 and a['decider']=='extended' else ['M1'])
 if set(a['models'])!=set(default):changes.append('Models '+', '.join(a['models']))
 return changes
