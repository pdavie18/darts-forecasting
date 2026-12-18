from pathlib import Path
import sys,hashlib,json
import pandas as pd,numpy as np
ROOT=Path(__file__).resolve().parent
R=ROOT.parents[1]
sys.path.insert(0,str(R/'Phase11E-B/scripts'))
import jet
sys.path.insert(0,str(R/'Phase14/Stage1'))
SRC=R/'Additional Data/Phase11E/PaddyPowerWorldDartsChampionship2027.dfw'
def read(path=SRC):
 data=path.read_bytes();p=jet.pages(data);db={}
 for i,t in jet.catalog(p).items():
  if t.lower() not in 'matchlog savedlegs tournament tourformat singlestats dartsout draw players'.split():continue
  db[t]=list(jet.rows(p,i))
  assert len(db[t])==jet.l(p[i],16)
 return db,hashlib.sha256(data).hexdigest()
import adapters as ad
from calculator import calculate,dumps
BASE=ROOT.parent/'Stage1/data/b2b8676f4113d156'
def archive(path=BASE):
 ad.ROOT=ROOT
 return ad.Archive(path)
from collections import defaultdict,Counter
CAN=R/'Phase11E-B/canonical'
def need(ok,msg):
 if not ok:raise ValueError(msg)
def digest(b):return hashlib.sha256(b).hexdigest()
def extract(db,a,out):
 need(db['Tournament'][0]['Name']=='Paddy Power World Darts Championship 2027','Wrong tournament')
 reg={};names={};people=[]
 for p in db['Players']:
  i=p['ID'];s=p['Name'];hits=[k for k in a.names.get(ad.normal(s),[]) if '/' not in a.registry[k]['name']]
  hist=[k for k in hits if k in a.ids]
  if len(hist)==1:key=hist[0];method='unique history match'
  elif len(hits)==1:key=hits[0];method='canonical without history'
  else:key='WC27-'+ad.normal(s);method='ambiguous' if hits else 'local prior only'
  names[i]=s;reg[i]=key
  people.append(dict(id=i,name=s,player=key,method=method,candidates='|'.join(sorted(hits)),matches=a.registry.get(key,{}).get('matches',0)))
 pd.DataFrame(people).to_csv(out/'players.csv',index=False)
 assert len(set(reg.values()))==len(reg)==128
 ambiguous={p['id'] for p in people if p['method']=='ambiguous'}
 logs={m['ID']:m for m in db['Matchlog']}
 draw=defaultdict(list);legs=defaultdict(lambda:defaultdict(list))
 for r in db['Draw']:draw[r['Matchnum']].append(r)
 for r in db['Savedlegs']:legs[r['FMatchId']][r['FLegnum']].append(r)
 stats={(r['MatchId'],r['PlayerId']):r for r in db['SingleStats']}
 co={(r['MatchId'],r['Legnum']):r for r in db['DartsOut']}
 sched={i:(v['Startfrom'],v['BestOfLegs'],v['BestOfSets']) for v in db['Tourformat'] for i in range(v['FormatFrom'],v['FormatTo']+1)}
 old=pd.read_parquet(ROOT.parent/'Stage2/data/c3071e3d4aa3ed5a/expanded/cache/sides.parquet',columns=['date','player','opponent']).rename(columns={'player':'player1','opponent':'player2'})
 old['trajectory']=''
 visits=[];results=[];fixtures=[];legdata=[];seen=set();used=set()
 for slot in range(127):
  rd=int(np.searchsorted([64,96,112,120,124,126],slot,side='right'))
  bo=[5,5,7,7,9,11,13][rd];label=['R1','R2','R3','R4','QF','SF','Final'][rd]
  rows=sorted(draw[slot],key=lambda r:-r['Playerpos']);ids=[r['PlayerId'] for r in rows]
  mid=rows[0]['MatchId'] if rows else 0
  key=f'WC27-{slot:03}';f=dict(fixture=key,slot=slot,round=label,bo=bo,match_id=mid,status='pending' if len(rows)==2 else 'awaiting pairing',date='',flag='')
  for j,i in enumerate(ids[:2]):f['name'+str(j+1)]=names.get(i,'');f['p'+str(j+1)]=reg.get(i,'')
  fixtures.append(f)
  if not mid:continue
  used.add(mid)
  try:
   need(len(rows)==2 and len(set(ids))==2 and all(r['MatchId']==mid for r in rows) and mid in logs,'unresolved draw')
   m=logs[mid];day=m['TheDate'].date().isoformat();f['date']=day
   need('2026-12-11'<=day<='2027-01-03','date')
   need(not any((v['PlayerId'] not in names) for v in rows),'unresolved player')
   need(sched.get(slot)==(501,5,bo) and m['LegFormat']==501 and m['MatchType']==0 and m['Gametype']==1,'schedule')
   target=bo//2+1
   if max(m['LegSetL'],m['LegSetR'])<target:f['status']='incomplete';continue
   need(not ambiguous.intersection(ids),'ambiguous identity')
   sets=[0,0];wins=[0,0];seq=[];ll=[];raw=b'';mx=Counter();darts=Counter();starter=None;within=0
   need(sorted(legs[mid])==list(range(1,len(legs[mid])+1)),'leg sequence')
   for leg,pair in sorted(legs[mid].items()):
    need(max(sets)<target and len(pair)==2 and {b['FPlayerId'] for b in pair}==set(ids),'leg pair')
    for b in pair:
     i=b['FPlayerId'];need(b['FPlayerName']==names[i] and b['FLegStartPoints']==501 and b['FIsSetActive'] and b['FBestOfLegs']==5,'side settings')
     if b['FBestOfSets']!=bo:f['flag']='Savedlegs BO'+str(b['FBestOfSets'])+' overridden by Tourformat and published round'
     grid=list(map(int,b['Gridtext'].rstrip(';').split(';')))
     need(len(grid)%2==0 and len(grid)//2==(b['FDartsUsed']+2)//3,'grid length')
     b['grid']=list(zip(grid[::2],grid[1::2]));darts[i]+=b['FDartsUsed']
    pair.sort(key=lambda b:(-len(b['grid']),b['FGameShot']))
    first=ids.index(pair[0]['FPlayerId'])
    if starter==None:starter=first
    need(first==(starter^(sum(sets)%2)^(within%2)),'throw order')
    rem=[501,501];scores=[];leaves=[];within+=1
    for k in range(len(pair[0]['grid'])):
     for z,b in enumerate(pair):
      if k>=len(b['grid']):continue
      i=b['FPlayerId'];y,end=b['grid'][k];r=rem[z]
      need(min(rem)>0 and 0<=y<=180 and r-y==end and ad.struct.ok[r,y],'illegal visit')
      scores.append(y);leaves.append(end);rem[z]=end;mx[i]+=int(y==180)
      seq.append((key,day,sum(sets)+1,leg,within,len(scores),reg[i],r,y,end,r>210,y==180,bool(ad.struct.t.finish[r]),end==0))
    w=next((b for b in pair if b['FGameShot']),None)
    need(w and leaves[-1]==0 and sum(b['FGameShot'] for b in pair)==1 and seq[-1][6]==reg[w['FPlayerId']],'winner')
    c=co[mid,leg];need((c['PlayerId'],c['Outshot'],c['Darts'])==(w['FPlayerId'],scores[-1],w['FDartsUsed']),'checkout')
    raw+=len(scores).to_bytes(2,'little')+bytes(scores)+np.array(leaves,'<i2').tobytes()
    j=ids.index(w['FPlayerId']);wins[j]+=1
    ll.append((key,leg,sum(sets)+1,within,reg[ids[first]],reg[ids[j]],scores[-1],w['FDartsUsed']))
    if ad.struct.lib.done(wins[j],wins[1-j],3,6 if sum(sets)==bo-1 else 0):
     sets[j]+=1;wins=[0,0];within=0
    need(all(b['FSetsWon']==sets[ids.index(b['FPlayerId'])] for b in pair),'set boundary')
   need(sets==[m['LegSetL'],m['LegSetR']]==[v['Legswon'] for v in rows] and max(sets)==target,'sets')
   for i in ids:
    v=stats[mid,i];need((v['Maxs'],v['Darts'],v['LegsPlayed'])==(mx[i],darts[i],len(ll)),'summary')
   sig=digest(raw);f['trajectory']=sig
   pairids=[reg[i] for i in ids]
   legacy=digest('|'.join(f'{v[3]}.{v[5]}.{v[8]}.{v[9]}' for v in seq).encode())
   dup=old[old.trajectory.isin([sig,legacy])|(old.date.eq(day)&old.player1.isin(pairids)&old.player2.isin(pairids))]
   need(dup.empty and sig not in seen,'possible duplicate')
   seen.add(sig);visits.extend(seq);legdata.extend(ll)
   results.append(dict(fixture=key,date=day,legs=len(ll),sets=sum(sets),sets1=sets[0],sets2=sets[1],y1=mx[ids[0]],y2=mx[ids[1]],combined=sum(mx.values()),**{'visits'+str(j+1):sum(v[6]==reg[i] and v[10] for v in seq) for j,i in enumerate(ids)}))
   f['status']='completed'
  except (ValueError,KeyError,IndexError) as e:f['status']='review';f['flag']=str(e)
 assert set(logs)==used and set(legs)<=used
 F=pd.DataFrame(fixtures);F.to_csv(out/'fixtures.csv',index=False)
 V=pd.DataFrame(visits,columns='fixture date set leg within turn player before credit after eligible maximum checkout_possible finish'.split())
 V.to_parquet(out/'visits.parquet',index=False)
 pd.DataFrame(legdata,columns='fixture leg set within starter winner checkout winning_darts'.split()).to_csv(out/'legs.csv',index=False)
 result=pd.DataFrame(results)
 if len(result):result=result.merge(F[['fixture','round','name1','name2','p1','p2']],validate='1:1')
 return F,V,result
