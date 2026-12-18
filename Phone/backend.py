"""Loopback calculator for a single authenticated user. No original ledger access."""
from pathlib import Path
import os,sys,json,threading
os.umask(0o077)
if not __debug__:raise RuntimeError('Enable assertions')
HOME=Path(__file__).resolve().parent
O=HOME.parent/'runtime/Phase15/Stage2'
sys.path.insert(0,str(O))
import service as app
def start(test=False):
 app.meta=app.metadata()
 app.book=app.Book(HOME/('test.sqlite' if test else 'phone.sqlite'))
 app.book.export()
 server=app.ThreadingHTTPServer(('127.0.0.1',0),app.Handler)
 threading.Thread(target=server.serve_forever,daemon=True).start()
 return server
