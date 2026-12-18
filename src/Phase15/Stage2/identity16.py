"""Verified singles only. Preserve source files and combine only reviewed Phase 13C links."""
import json,hashlib
from pathlib import Path
H=Path(__file__).resolve().parent
path=H.parents[1]/'Phase16/IdentityAudit/identity.json'
raw=path.read_bytes()
revision=hashlib.sha256(raw).hexdigest()
if revision!=json.loads((H.parents[2]/'configs/private.json').read_text())['Phase16/IdentityAudit/identity.json']:
 raise ValueError('Incorrect player review release')
policy=json.loads(raw)
allowed=policy['approved'];links=policy['links']
if set(allowed)&links.keys() or set(links.values())&links.keys():raise ValueError('Identity conflict')
def selected(root):
 players=json.loads((root/'players.json').read_text())
 result=[];seen=set()
 for p in players:
  k=p['player']
  if k not in allowed:continue
  if k in seen or p['name']!=allowed[k]['name'] or p.get('component_label') or '/' in p['name'] or '#pair:' in k:
   raise ValueError('Identity review required')
  seen.add(k)
  result.append(dict(player=k,name=p['name'],aliases='',verified=True,confidence=allowed[k]['evidence']))
 if seen!=set(allowed):raise ValueError('Register version mismatch')
 return result
def consolidate(ar,folder,normal):
 import pandas as pd,numpy as np
 from propensity import cumulative
 for key in ['player','opponent']:ar.h[key]=ar.h[key].replace(links)
 if ar.h.duplicated(['fixture','player']).any() or (ar.h.player==ar.h.opponent).any():raise ValueError('Invalid opposition after identity resolution')
 ar.idx=pd.factorize(ar.h.player)[0];ar.ids=dict(zip(ar.h.player,ar.idx))
 cols=['n','hits','matches','non180_points']
 ar.daily['player']=ar.daily.player.replace(links)
 ar.daily=ar.daily.groupby(['player','day','competition'],as_index=False)[cols].sum()
 # Only personal histories change. Earlier field and competition totals are invariant.
 from propensity import PC
 for source,d in [('Expanded',ar.daily),('PC',ar.daily[ar.daily.competition==PC])]:
  store=ar.prop.players[source]
  for alias in links:store.pop(alias,None)
  rows=d[d.player.isin(links.values())].groupby(['player','day'],as_index=False)[cols].sum()
  for pid,q in rows.groupby('player'):store[pid]=q[['day',*cols]].to_numpy(dtype=np.int64,copy=True).T
 ar.prop.own=cumulative(ar.daily,['player','competition'])
 for a in ar.prop.own.values():a[1:]=a[1:].cumsum(axis=1)
 ar.prop._history.cache_clear()
 ar.registry={k:v for k,v in ar.registry.items() if k in allowed and v['name']==allowed[k]['name']}
 ar.names={}
 for k,p in ar.registry.items():
  ar.names.setdefault(normal(p['name']),set()).add(k)
