from pathlib import Path
import sys,json,datetime as dt,tempfile
D=Path(__file__).resolve().parents[1]
O=D/'runtime/Phase15/Stage2'
sys.path.insert(0,str(O))
import service,selection as s,worker as w,identity16 as i
names={p['name']:k for k,p in i.allowed.items()}
def test(name,date,comp,expected,protected=False,prior=False,override=None,cut=None):
 pid=names[name];day=dt.date.fromisoformat(date);c=dt.date.fromisoformat(cut or date)
 r=s.resolve(pid,comp,day,c,override or {})
 method,_,_=s.choose(w.research.select,r,protected,prior,comp,day,c)
 print(name,date,r['label'],method)
 assert method==expected
 if method!='individual':
  b=w.m3.library(method,day.year,pid);assert str(b['last'])<str(c)
wc='World Championship';pc='Players Championship'
test('Luke Humphries','2026-12-18',wc,'individual',True)
test('Ryuta Arihara','2026-12-18',wc,'R4')
test('Ryuta Arihara','2026-12-18',wc,'individual',True)
test('Ryuta Arihara','2026-12-18',wc,'individual',cut='2026-11-30')
test('Ryuta Arihara','2026-12-18',pc,'individual')
test('Ryuta Arihara','2026-12-18',wc,'individual',override={'profile':'individual'})
test('Charlie Manby','2026-02-09',pc,'J1')
test('Charlie Manby','2026-02-10',pc,'individual')
test('Charlie Manby','2026-02-09',pc,'individual',prior=True)
test('Owen Bates','2026-02-09',pc,'individual')
test('Beau Greaves','2026-02-09',pc,'Development')
test('Stefan Bellmont','2026-02-09',pc,'Challenge')
test('Fallon Sherrock','2026-12-18',wc,'Women')
test('Fallon Sherrock','2026-12-19',wc,'individual')
try:test('Luke Humphries','2026-12-18',wc,'R4',True,override={'profile':'R4'})
except ValueError:pass
else:raise AssertionError
print('Selection passed')
if '--preview' in sys.argv:
 a=dict(fixture='QA only',p1=names['Brendan Dolan'],p2=names['Ryuta Arihara'],competition=wc,start='2026-12-18T00:00:00Z',dateOnly=True,previewOnly=True,cutoff='2026-12-18',mode='sets',per=3,decider='extended',bo=5,count=65536,starter=None,models=['C3','M1'],routes=[{},{}])
 result=service.forecast(a)
 print(result['models']['C3']['assignment'],result['overrides'])
 assert result['models']['C3']['assignment']==['individual','R4']
 with tempfile.TemporaryDirectory() as tmp:
  book=service.Book(Path(tmp)/'qa.sqlite')
  try:book.commit(result,[],True,'','')
  except ValueError:pass
  else:raise AssertionError
  a.update(models=['D+X2'],competition=pc,bo=11,mode='legs',per=0,decider='none',snapshotChoice='c3071e3d4aa3ed5a',routes=[{},dict(profile='individual')])
  result=service.forecast(a);book.commit(result,[],False,'','')
  row=book.export()['forecasts'][0];assert row['overrides'] and row['snapshot']['version']==a['snapshotChoice'] and row['request']['routes'][1]['manual']
 print('Preview and temporary ledger passed')
