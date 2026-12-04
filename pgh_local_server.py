"""PGH local development server: password-protected admin and SQLite content snapshots.
Run: PGH_ADMIN_PASSWORD='choose-a-long-private-password' python pgh_local_server.py
No public deployment; binds 127.0.0.1. No patient information should be entered.
"""
import os, json, hmac, hashlib, secrets, sqlite3, time, mimetypes
from pathlib import Path
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from http.cookies import SimpleCookie
from urllib.parse import urlsplit

ROOT=Path(__file__).resolve().parent
DB=Path(os.environ.get('PGH_DB_PATH', str(ROOT/'pgh_content.sqlite3')))
ADMIN_FILES={'admin.html','doctor-content-editor.html','floor-admin.html','media-admin.html','specialties-admin.html','pgh-backup-center.html','pgh-sync.html'}
SESSIONS={}

def db():
 c=sqlite3.connect(DB);c.execute('CREATE TABLE IF NOT EXISTS content (id TEXT PRIMARY KEY, value TEXT NOT NULL, updated INTEGER NOT NULL)');return c

def hashpw(password,salt):return hashlib.pbkdf2_hmac('sha256',password.encode(),salt,240000)

class Handler(BaseHTTPRequestHandler):
 def respond(self,code,data,ctype='application/json',headers=None):
  body=(json.dumps(data,ensure_ascii=False).encode() if ctype=='application/json' else data)
  self.send_response(code);self.send_header('Content-Type',ctype);self.send_header('Content-Length',str(len(body)));self.send_header('X-Content-Type-Options','nosniff');self.send_header('Cache-Control','no-store' if self.path.startswith('/api/') else 'no-cache');self.send_header('Content-Security-Policy',"frame-ancestors 'none'");
  for k,v in (headers or {}).items():self.send_header(k,v)
  self.end_headers();self.wfile.write(body)
 def session(self):
  cookie=SimpleCookie()
  try:cookie.load(self.headers.get('Cookie',''))
  except Exception:return None
  sid=cookie.get('pgh_session');value=SESSIONS.get(sid.value) if sid else None
  if value and value['expires']>time.time():return value
  return None
 def body(self):
  n=int(self.headers.get('Content-Length','0'))
  if n>12*1024*1024:raise ValueError('Request too large')
  return json.loads(self.rfile.read(n) or b'{}')
 def protected(self,path):return path in ADMIN_FILES or path.startswith('api/content') or path=='/api/logout'
 def do_GET(self):
  path=urlsplit(self.path).path.lstrip('/') or 'index.html'
  if path=='api/status':return self.respond(200,{'authenticated':bool(self.session()),'database':'sqlite'})
  if self.protected(path) and not self.session():
   if path.startswith('api/'):return self.respond(401,{'error':'Login required'})
   return self.respond(302,b'', 'text/plain',{'Location':'/login.html'})
  if path=='api/content':
   with db() as c:rows=c.execute('SELECT id,value FROM content').fetchall()
   return self.respond(200,{'content':{k:v for k,v in rows}})
  if '..' in Path(path).parts:return self.respond(403,b'Forbidden','text/plain')
  file=(ROOT/path).resolve()
  if not file.is_relative_to(ROOT) or not file.is_file() or file.suffix in {'.py','.sqlite3','.db','.md','.txt','.csv','.json','.zip'}:return self.respond(404,b'Not found','text/plain')
  mime=mimetypes.guess_type(str(file))[0] or 'application/octet-stream'
  return self.respond(200,file.read_bytes(),mime)
 def do_POST(self):
  path=urlsplit(self.path).path
  if path=='/api/login':
   try:password=self.body().get('password','')
   except Exception:return self.respond(400,{'error':'Invalid JSON'})
   if not isinstance(password,str) or not hmac.compare_digest(hashpw(password,SALT),PASSWORD_HASH):return self.respond(403,{'error':'Incorrect password'})
   sid=secrets.token_urlsafe(32);csrf=secrets.token_urlsafe(24);SESSIONS[sid]={'expires':time.time()+8*3600,'csrf':csrf}
   return self.respond(200,{'ok':True,'csrf':csrf},headers={'Set-Cookie':f'pgh_session={sid}; HttpOnly; SameSite=Strict; Path=/; Max-Age=28800'})
  session=self.session()
  if not session:return self.respond(401,{'error':'Login required'})
  if self.headers.get('X-PGH-CSRF')!=session['csrf']:return self.respond(403,{'error':'CSRF token required'})
  if path=='/api/logout':
   cookie=SimpleCookie();cookie.load(self.headers.get('Cookie',''));sid=cookie.get('pgh_session')
   if sid:SESSIONS.pop(sid.value,None)
   return self.respond(200,{'ok':True},headers={'Set-Cookie':'pgh_session=; HttpOnly; SameSite=Strict; Path=/; Max-Age=0'})
  if path=='/api/content':
   try:
    content=self.body().get('content');assert isinstance(content,dict) and len(content)<=250
    for k,v in content.items():assert isinstance(k,str) and k.startswith('pgh_') and len(k)<=110 and isinstance(v,str)
    with db() as c:
     for k,v in content.items():c.execute('INSERT INTO content VALUES (?,?,?) ON CONFLICT(id) DO UPDATE SET value=excluded.value,updated=excluded.updated',(k,v,int(time.time())))
    return self.respond(200,{'ok':True,'saved':len(content)})
   except Exception:return self.respond(400,{'error':'Invalid content'})
  return self.respond(404,{'error':'Unknown endpoint'})

if __name__=='__main__':
 password=os.environ.get('PGH_ADMIN_PASSWORD','')
 if len(password)<12:raise SystemExit('Set PGH_ADMIN_PASSWORD to a private password of at least 12 characters')
 SALT=secrets.token_bytes(16);PASSWORD_HASH=hashpw(password,SALT)
 with db():pass
 port=int(os.environ.get('PGH_PORT','8765'))
 print(f'PGH local server: http://127.0.0.1:{port} (local machine only)')
 ThreadingHTTPServer(('127.0.0.1',port),Handler).serve_forever()
