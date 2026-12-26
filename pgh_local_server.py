"""PGH local development server: password-protected admin and SQLite content snapshots.
Run: PGH_ADMIN_PASSWORD='choose-a-long-private-password' python pgh_local_server.py
No public deployment; binds 127.0.0.1. No patient information should be entered.
"""
import re, os, json, html, hmac, hashlib, secrets, sqlite3, time, mimetypes, threading, base64, io, zipfile, shutil, tempfile, gzip, struct
from pathlib import Path
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from http.cookies import SimpleCookie
from urllib.parse import urlsplit, parse_qs, urlencode

ROOT=Path(__file__).resolve().parent
from pgh_storage import db, media_read, media_write, media_names, media_exists, media_inventory, media_delete, DB_URL, BUCKET
from pgh_slide_media import validate_video, video_name, MAX_VIDEO, MAX_TOTAL, VIDEO_URL, VIDEO_NAME
import pgh_operations as ops
from pgh_portals import portal_urls
ADMIN_FILES={'admin.html','doctor-content-editor.html','floor-admin.html','media-admin.html','specialties-admin.html','pgh-backup-center.html','pgh-sync.html','contact-admin.html','pgh-modules-admin.html','phase1-4-admin.html','website-control-center.html','doctor-photo-server.html','pgh-server-recovery.html','pgh-about-admin.html','appointment-settings.html','operations-admin.html'}
SESSIONS={}
LOGIN_ATTEMPTS={}
LOCK=threading.RLock()
MAX_BODY=8*1024*1024
MEDIA_DIR=Path(os.environ.get('PGH_MEDIA_DIR', str(ROOT/'uploaded_media')))
MEDIA_LIMIT=5*1024*1024


PACKAGE_KEY='pgh_packages_approved_v2'
LEGACY_PACKAGE_KEY='pgh_packages_approved_v1'
PACKAGE_FIELDS={'id','code','codeSuffix','name','name_bn','name_en','category','originalPrice','discountPrice','pricePending','tests','description','description_bn','description_en','note_bn','note_en','doctorFee','image','active'}
def valid_packages(items):
 if not isinstance(items,list) or len(items)>200:return False
 ids=set();codes=set()
 for p in items:
  if not isinstance(p,dict) or not isinstance(p.get('id'),str) or not re.fullmatch(r'[a-zA-Z0-9_-]{1,60}',p['id']) or not isinstance(p.get('code'),str) or not re.fullmatch(r'PG [0-9]{3}',p['code']) or p['id'] in ids or p['code'] in codes:return False
  if any(not isinstance(p.get(k),str) or not p[k].strip() or len(p[k])>20000 for k in ('name_bn','name_en','tests','image')):return False
  if p.get('pricePending') is True:
   if p.get('originalPrice') is not None or p.get('discountPrice') is not None:return False
  elif any(type(p.get(k)) is not int for k in ('originalPrice','discountPrice')) or not 0<=p['discountPrice']<=p['originalPrice'] or p['originalPrice']<=0:return False
  if p.get('doctorFee') is not None and (type(p['doctorFee']) is not int or p['doctorFee']<0):return False
  if '..' in p['image'] or not re.fullmatch(r'(assets/packages/[\w./-]+|/uploaded_media/[a-f0-9]{32}\.webp|https://[^\s]+)',p['image']):return False
  ids.add(p['id']);codes.add(p['code'])
 return True

RETIRED_ASSET_ALIASES={'assets/doctors/doctor-2.png': 'assets/doctors/doctor-033.webp', 'assets/doctors/doctor-3.png': 'assets/doctors/doctor-032.webp', 'assets/doctors/doctor-4.png': 'assets/doctors/doctor-034.webp', 'assets/doctors/doctor-5.png': 'assets/doctors/doctor-020.webp', 'assets/doctors/doctor-6.png': 'assets/doctors/doctor-016.webp', 'assets/sliders/PGH_Slider_02.webp': 'assets/sliders/PGH_Diagnostic_1224.webp', 'assets/sliders/PGH_Slider_04.webp': 'assets/sliders/PGH_Emergency_1224.webp'}
SLIDE_KEY='pgh_v3_slides'
SLIDE_FIELDS={'id','title','title_bn','title_en','image','video','active'}
SLIDE_MIGRATION='pgh_slides_update_20261226'
def slide_seed():return json.loads((ROOT/'pgh-slides-seed.json').read_text(encoding='utf-8'))
def migrate_slides():
 # One-time: preserve all existing custom slides and deliberately empty lists.
 with db() as c:
  mark=c.execute('SELECT value FROM content WHERE id=?',(SLIDE_MIGRATION,)).fetchone()
  if mark:return
  row=c.execute('SELECT value FROM content WHERE id=?',(SLIDE_KEY,)).fetchone()
  if row:
   rows=json.loads(row[0]);seed=slide_seed()
   if isinstance(rows,list) and rows:
    replacements={'assets/sliders/PGH_Slider_02.webp':seed[2],'assets/sliders/PGH_Slider_04.webp':seed[4]}
    wanted=[seed[2],seed[4],seed[-1]]
    def match(x,v):return isinstance(x,dict) and (x.get('id')==v['id'] or x.get('image')==v['image'] or bool(v.get('video') and x.get('video')==v['video']))
    migrated=[]
    for x in rows:
     v=(replacements.get(x.get('image')) or next((v for v in wanted if match(x,v)),None)) if isinstance(x,dict) else None
     migrated.append(dict(x,**{k:value for k,value in v.items() if k!='id'}) if v else x)
    rows=migrated
    for bundled in (seed[0],*wanted):
     if not any(match(x,bundled) for x in rows):
      if bundled==seed[0]:rows.insert(0,bundled)
      else:rows.append(bundled)
    c.execute('UPDATE content SET value=?,updated=? WHERE id=?',(json.dumps(rows,ensure_ascii=False),int(time.time()),SLIDE_KEY))
  c.execute('INSERT INTO content VALUES (?,?,?) ON CONFLICT(id) DO NOTHING',(SLIDE_MIGRATION,'true',int(time.time())))
def stored_slides():
 with db() as c:row=c.execute('SELECT value FROM content WHERE id=?',(SLIDE_KEY,)).fetchone()
 return (json.loads(row[0]) if row else slide_seed(),row is not None)
def video_referenced(rows,url):return isinstance(rows,list) and any(isinstance(x,dict) and x.get('video')==url for x in rows)

def valid_slides(items,check_files=True,restore_media=None):
 if not isinstance(items,list) or len(items)>30:return False
 ids=set()
 for item in items:
  if not isinstance(item,dict) or not isinstance(item.get('id'),str) or not re.fullmatch(r'[a-zA-Z0-9_-]{1,80}',item['id']) or item['id'] in ids:return False
  if any(k in item and (not isinstance(item[k],str) or len(item[k])>300) for k in ('title','title_bn','title_en','image','video')):return False
  if 'active' in item and not isinstance(item['active'],bool):return False
  if not (item.get('title') or item.get('title_bn') or item.get('title_en')):return False
  image=item.get('image','');video=item.get('video','')
  if image and not re.fullmatch(r'(assets/sliders/[a-zA-Z0-9_-]+\.(?:webp|png|jpg|jpeg)|/uploaded_media/[a-f0-9]{32}\.webp|https://[^\s]+)',image):return False
  if image.startswith('assets/sliders/') and check_files and not (ROOT/RETIRED_ASSET_ALIASES.get(image,image)).is_file():return False
  if image.startswith('/uploaded_media/') and check_files and image.rsplit('/',1)[-1] not in (restore_media or {}) and not media_exists(image.rsplit('/',1)[-1]):return False
  if video:
   if re.fullmatch(r'assets/sliders/[a-zA-Z0-9_-]+\.mp4',video):
    if check_files and not (ROOT/video).is_file():return False
   elif VIDEO_URL.fullmatch(video):
    if check_files and video.rsplit('/',1)[-1] not in (restore_media or {}) and not media_exists(video.rsplit('/',1)[-1]):return False
   else:return False
  if not image:return False
  ids.add(item['id'])
 return True

def hashpw(password,salt):return hashlib.pbkdf2_hmac('sha256',password.encode(),salt,240000)

def validate_operational_backup(data):
 if not isinstance(data,dict) or set(data)!={'feedback','analytics'}:raise ValueError('Invalid operations')
 if not isinstance(data['feedback'],list) or not isinstance(data['analytics'],list) or len(data['feedback'])>100000 or len(data['analytics'])>100000:raise ValueError('Too many records')
 for row in data['feedback']:
  if not isinstance(row,list) or len(row)!=7 or not re.fullmatch('[A-F0-9]{16}',row[0]) or type(row[1])!=int or row[2] not in ops.CATEGORIES or row[3] not in ('feedback','complaint') or type(row[4])!=int or not 1<=row[4]<=5 or not ops.short(row[5],600) or row[6] not in ('new','reviewing','resolved'):raise ValueError('Invalid feedback')
 for row in data['analytics']:
  if not isinstance(row,list) or len(row)!=3 or not re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}',row[0]) or row[1] not in ops.TRACK or type(row[2])!=int or row[2]<0:raise ValueError('Invalid analytics')

class Handler(BaseHTTPRequestHandler):
 def respond(self,code,data,ctype='application/json',headers=None):
  body=(json.dumps(data,ensure_ascii=False).encode() if ctype=='application/json' else data)
  path=urlsplit(self.path).path
  ctype=ctype+'; charset=utf-8' if (ctype.startswith('text/') or ctype=='application/json') and 'charset' not in ctype else ctype
  extra=dict(headers or {})
  if len(body)>1024 and ('text/' in ctype or 'javascript' in ctype or 'json' in ctype or 'xml' in ctype) and 'gzip' in self.headers.get('Accept-Encoding',''):
   body=gzip.compress(body,compresslevel=5);extra['Content-Encoding']='gzip';extra['Vary']='Accept-Encoding'
  self.send_response(code);self.send_header('Content-Type',ctype);self.send_header('Content-Length',str(len(body)));self.send_header('X-Content-Type-Options','nosniff')
  cache='no-store' if path.startswith(('/assets/gallery/','/uploaded_media/','/report-portal','/booking-portal')) else 'public, max-age=3600' if path.startswith('/assets/') and code==200 else 'no-store' if path.startswith('/api/') or path.lstrip('/') in ADMIN_FILES or path=='/login.html' else 'no-cache'
  self.send_header('Cache-Control',cache)
  self.send_header('Content-Security-Policy',"frame-ancestors 'none'; base-uri 'self'; object-src 'none'; form-action 'self'")
  self.send_header('Referrer-Policy','no-referrer' if path in ('/report-portal','/booking-portal') else 'strict-origin-when-cross-origin');self.send_header('X-Frame-Options','DENY');self.send_header('Permissions-Policy','camera=(), microphone=(), geolocation=()')
  if ops.PRODUCTION:self.send_header('Strict-Transport-Security','max-age=31536000')
  if not ops.ORIGIN or path.lstrip('/') in ADMIN_FILES or path=='/login.html' or path.startswith('/api/'):self.send_header('X-Robots-Tag','noindex, nofollow')
  headers=extra
  for k,v in (headers or {}).items():self.send_header(k,v)
  self.end_headers()
  if self.command!='HEAD':self.wfile.write(body)
 def respond_video(self,data,mime='video/mp4'):
  size=len(data);requested=self.headers.get('Range','')
  if requested:
   m=re.fullmatch(r'bytes=(\d{0,12})-(\d{0,12})',requested)
   if not m or not any(m.groups()):return self.respond(416,b'',mime,{'Content-Range':f'bytes */{size}','Accept-Ranges':'bytes'})
   lo,hi=m.groups()
   if lo:a=int(lo);b=min(int(hi) if hi else size-1,size-1)
   else:a=max(0,size-int(hi));b=size-1
   if a>=size or b<a:return self.respond(416,b'',mime,{'Content-Range':f'bytes */{size}','Accept-Ranges':'bytes'})
   return self.respond(206,data[a:b+1],mime,{'Content-Range':f'bytes {a}-{b}/{size}','Accept-Ranges':'bytes'})
  return self.respond(200,data,mime,{'Accept-Ranges':'bytes'})
 def session(self):
  cookie=SimpleCookie()
  try:cookie.load(self.headers.get('Cookie',''))
  except Exception:return None
  sid=cookie.get('pgh_session')
  with LOCK:value=SESSIONS.get(sid.value) if sid else None
  if value and value['expires']>time.time():return value
  return None
 def body(self):
  n=int(self.headers.get('Content-Length','0'))
  if n<0 or n>MAX_BODY:raise ValueError('Request too large')
  return json.loads(self.rfile.read(n) or b'{}')
 def protected(self,path):return path in ADMIN_FILES or path.startswith('api/content') or path=='api/media' or path in {'api/logout','api/backup','api/restore'}
 def do_HEAD(self):
  return self.do_GET()
 def do_GET(self):
  path=urlsplit(self.path).path.lstrip('/') or 'index.html'
  # Reject ambiguous aliases that could bypass protected media or admin routing.
  if any(part in ('','.','..') for part in path.split('/')):return self.respond(404,b'Not found','text/plain')
  path=RETIRED_ASSET_ALIASES.get(path,path)
  if path=='api/public/slides':
   try:
    rows,configured=stored_slides()
    if not isinstance(rows,list):raise ValueError('Invalid slides')
    slides=[{k:v for k,v in item.items() if k in SLIDE_FIELDS} for item in rows if isinstance(item,dict) and item.get('active') is not False]
   except Exception:return self.respond(503,{'error':'Slides unavailable'})
   return self.respond(200,{'configured':configured,'slides':slides if configured else []})
  if path=='api/admin/slides':
   if not ops.require(self,self.session(),'legacy'):return
   try:
    rows,configured=stored_slides()
    is_used=lambda name:video_referenced(rows,'/uploaded_media/'+name)
    unused=[{'name':name,'bytes':size} for name,size in media_inventory('.mp4') if not is_used(name)]
    return self.respond(200,{'configured':configured,'slides':rows,'unused':unused})
   except Exception:return self.respond(503,{'error':'Slides unavailable'})
  if path=='api/public/integration-status':
   urls=portal_urls()
   return self.respond(200,{'report_portal_configured':bool(urls['report']),'booking_portal_configured':bool(urls['booking'])})
  if path in ('report-portal','booking-portal'):
   target=portal_urls()[path.split('-')[0]]
   if not target:return self.respond(302,b'','text/plain',{'Location':'/report-guide.html' if path=='report-portal' else '/appointment.html'})
   return self.respond(302,b'','text/plain',{'Location':target})
  if path=='api/ops/roles':
   if not ops.require(self,self.session(),'legacy'):return
   return self.respond(200,{'roles':[{'user':role,'configured':role in ACCOUNTS,'permissions':sorted(perms)} for role,perms in ops.ROLES.items()]})
  if ops.get(self,path):return
  if path=='api/public/packages':
   with db() as c:
    row=c.execute('SELECT value FROM content WHERE id=?',(PACKAGE_KEY,)).fetchone()
    legacy=c.execute('SELECT value FROM content WHERE id=?',(LEGACY_PACKAGE_KEY,)).fetchone() if not row else None
   try:
    seed=json.loads((ROOT/'pgh-packages-seed.json').read_text(encoding='utf-8'))
    items=json.loads(row[0]) if row else json.loads(legacy[0]) if legacy else seed
    if legacy and isinstance(items,list) and not any(isinstance(p,dict) and (p.get('id')=='pg019' or p.get('code')=='PG 019') for p in items):items=items+[next(p for p in seed if p['id']=='pg019')]
    if not valid_packages(items):raise ValueError('Invalid package data')
    items=[{k:v for k,v in p.items() if k in PACKAGE_FIELDS} for p in items if p.get('active') is not False]
   except Exception:return self.respond(500,{'error':'Invalid package data'})
   return self.respond(200,{'packages':items,'configured':row is not None})
  if path=='api/public/about':
   with db() as c:row=c.execute('SELECT value FROM content WHERE id=?',('pgh_about_v1',)).fetchone()
   try:
    data=json.loads(row[0]) if row else json.loads((ROOT/'pgh-about-seed.json').read_text(encoding='utf-8'))
    if not isinstance(data,dict):data={}
    # Draft/unpublished members are never included in public API.
    for group in ('founding','board'):
     data[group]=[{k:v for k,v in x.items() if k in ('name','role','bio','photo','order','active')} for x in data.get(group,[]) if isinstance(x,dict) and x.get('active') is not False and x.get('published') is True]
    if not data.get('founder',{}).get('published'):data['founder']={'published':False}
    for k,v in data.get('sections',{}).items():
     if isinstance(v,dict) and v.get('published') is False:data['sections'][k]={'published':False}
   except Exception:data={}
   return self.respond(200,{'about':data})
  if path=='api/public/management':
   with db() as c:row=c.execute('SELECT value FROM content WHERE id=?',('pgh_v3_management',)).fetchone()
   try:
    items=json.loads(row[0]) if row else []
    if not isinstance(items,list):items=[]
    items=[{k:v for k,v in x.items() if k in ('id','name','name_bn','name_en','designation','designation_bn','designation_en','role','bio','photo','image','order','active','message','message_bn','message_en')} for x in items if isinstance(x,dict) and x.get('active') is not False and x.get('publication_status') not in ('draft','hidden')]
   except Exception:items=[]
   return self.respond(200,{'management':items,'configured':row is not None})
  if path=='api/public/doctors':
   with db() as c:
    row=c.execute('SELECT value FROM content WHERE id=?',('pgh_v3_doctors',)).fetchone()
    featured=c.execute('SELECT value FROM content WHERE id=?',('pgh_v3_featured_doctors',)).fetchone()
   try:
    docs=json.loads(row[0]) if row else []
    if not isinstance(docs,list):docs=[]
    docs=[{k:v for k,v in d.items() if k in {'id','name','name_bn','name_en','degree','degree_bn','degree_en','specialty','specialty_bn','specialty_en','designation','designation_bn','designation_en','days','days_bn','days_en','hours','hours_bn','hours_en','photo','image','publication_status','active','website','pgh_department_revision','pgh_panel_revision','display_order','bio','bio_bn','bio_en','education','education_bn','education_en','professional_experience','professional_experience_bn','professional_experience_en','expertise','expertise_bn','expertise_en','bmdc','bmdc_bn','bmdc_en'}} for d in docs if isinstance(d,dict) and d.get('active') is not False and d.get('publication_status') not in ('draft','hidden')]
   except Exception:docs=[]
   try:
    featured_ids=json.loads(featured[0]) if featured else None
    if not isinstance(featured_ids,list) or any(not isinstance(i,str) for i in featured_ids):featured_ids=None
   except Exception:featured_ids=None
   return self.respond(200,{'doctors':docs,'configured':row is not None,'featured':featured_ids})
  if path.startswith('assets/gallery/'):
   if not ops.safe_gallery_image(path):return self.respond(404,b'Not found','text/plain')
   if not ops.allowed(self.session(),'gallery') and not any(x.get('active') and x.get('image')==path for x in ops.gallery()):
    return self.respond(404,b'Not found','text/plain')
  if path.startswith('uploaded_media/') and VIDEO_URL.fullmatch('/'+path):
   try:
    rows,_=stored_slides()
    if not ops.allowed(self.session(),'legacy') and not any(isinstance(x,dict) and x.get('active') is not False and x.get('video')=='/'+path for x in rows):return self.respond(404,b'Not found','text/plain')
    data=media_read(path.rsplit('/',1)[-1])
    if data is None:return self.respond(404,b'Not found','text/plain')
    return self.respond_video(data)
   except Exception:return self.respond(503,b'Video unavailable','text/plain')
  if path.startswith('uploaded_media/'):
   name=path.split('/')[-1]
   if path != 'uploaded_media/'+name or len(name)!=37 or not name.endswith('.webp') or any(c not in '0123456789abcdef' for c in name[:-5]):
    return self.respond(404,b'Not found','text/plain')
   try:
    if not ops.can_view_upload(self.session(),'/'+path):return self.respond(404,b'Not found','text/plain')
    b=media_read(name)
   except Exception:return self.respond(503,b'Media unavailable','text/plain')
   if b is None:return self.respond(404,b'Not found','text/plain')
   return self.respond(200,b,'image/webp')
  if path=='api/status':return self.respond(200,{'authenticated':bool(self.session()),'database':'postgresql' if DB_URL else 'sqlite','role':self.session()['role'] if self.session() else None})
  if self.protected(path) and not self.session():
   if path.startswith('api/'):return self.respond(401,{'error':'Login required'})
   return self.respond(302,b'', 'text/plain',{'Location':'/login.html'})
  if self.protected(path) and path not in {'operations-admin.html','api/logout'} and not ops.allowed(self.session(),'legacy'):
   if path.startswith('api/'):return self.respond(403,{'error':'Permission denied'})
   return self.respond(302,b'','text/plain',{'Location':'/operations-admin.html'})
  if path=='api/backup':
   return self.respond(200,ops.snapshot_bytes(),'application/zip',{'Content-Disposition':'attachment; filename=PGH_SERVER_BACKUP.zip'})
  if path=='api/media':
   return self.respond(200,{'files':media_names()})
  if path=='api/content':
   with db() as c:rows=c.execute('SELECT id,value FROM content').fetchall()
   return self.respond(200,{'content':{k:v for k,v in rows}})
  if '..' in Path(path).parts or any(part.startswith('.') for part in Path(path).parts):return self.respond(403,b'Forbidden','text/plain')
  file=(ROOT/path).resolve()
  if not file.is_relative_to(ROOT) or not file.is_file() or file.suffix.lower() in {'.py','.pyc','.sqlite3','.db','.md','.txt','.csv','.json','.zip','.log','.bak','.env','.sh','.sql','.pem','.key','.toml','.ini','.yml','.yaml'} or any(part in {'private_backups','qa','qa-screenshots','__pycache__','.git','node_modules'} for part in Path(path).parts) or file.name.startswith('pgh_content.sqlite3'):return self.respond(404,b'Not found','text/plain')
  if file.suffix.lower() not in {'.html','.js','.css','.png','.webp','.jpg','.jpeg','.svg','.ico','.woff','.woff2','.mp4','.webm'}:return self.respond(404,b'Not found','text/plain')
  mime=mimetypes.guess_type(str(file))[0] or 'application/octet-stream'
  data=file.read_bytes()
  if file.suffix.lower() in ('.mp4','.webm'):return self.respond_video(data,mime)
  if ops.ORIGIN and path in (*ops.PAGES,'doctor-profile.html'):
   route='' if path=='index.html' else path
   query=parse_qs(urlsplit(self.path).query)
   if path=='doctor-profile.html' and query.get('id'):
    route+='?'+urlencode({'id':query['id'][0]})
   elif path=='directory.html' and query.get('type')==['packages']:
    route+='?'+urlencode({'type':'packages',**({'id':query['id'][0]} if query.get('id') else {})})
   if path in ops.PAGES and path!='directory.html' or route in ops.indexable_routes():
    canonical=html.escape(ops.ORIGIN+'/'+route,quote=True)
    tag='<link rel="canonical" href="'+canonical+'">'
    if path in ('index.html','doctors.html'):tag+='<meta property="og:url" content="'+canonical+'">'
    data=data.replace(b'</head>',tag.encode()+b'</head>',1)
  return self.respond(200,data,mime)
 def do_POST(self):
  path=urlsplit(self.path).path
  if ops.public_post(self,path):return
  if path=='/api/login':
   try:
    info=self.body();password=info.get('password','');username=info.get('username','owner')
   except Exception:return self.respond(400,{'error':'Invalid JSON'})
   with LOCK:
    now=time.time();attempts=[t for t in LOGIN_ATTEMPTS.get(self.client_address[0],[]) if now-t<900];LOGIN_ATTEMPTS[self.client_address[0]]=attempts
    if len(attempts)>=8:return self.respond(429,{'error':'Too many attempts; try later'})
   account=ACCOUNTS.get(username) if isinstance(username,str) else None
   candidate=hashpw(password,SALT) if isinstance(password,str) and len(password)<=512 else b''
   if not account or not hmac.compare_digest(candidate,account['hash']):
    with LOCK:LOGIN_ATTEMPTS[self.client_address[0]].append(time.time())
    return self.respond(403,{'error':'Incorrect password'})
   with LOCK:LOGIN_ATTEMPTS.pop(self.client_address[0],None)
   sid=secrets.token_urlsafe(32);csrf=secrets.token_urlsafe(24)
   with LOCK:
    for old in [k for k,v in SESSIONS.items() if v['expires']<time.time()]:SESSIONS.pop(old,None)
    SESSIONS[sid]={'expires':time.time()+8*3600,'csrf':csrf,'role':account['role'],'user':username}
   return self.respond(200,{'ok':True,'csrf':csrf,'role':account['role']},headers={'Set-Cookie':f'pgh_session={sid}; HttpOnly; SameSite=Strict; Path=/; Max-Age=28800'+('; Secure' if ops.PRODUCTION else '')})
  session=self.session()
  if not session:return self.respond(401,{'error':'Login required'})
  if self.headers.get('X-PGH-CSRF')!=session['csrf']:return self.respond(403,{'error':'CSRF token required'})
  if path=='/api/logout':
   cookie=SimpleCookie();cookie.load(self.headers.get('Cookie',''));sid=cookie.get('pgh_session')
   if sid:
    with LOCK:SESSIONS.pop(sid.value,None)
   return self.respond(200,{'ok':True},headers={'Set-Cookie':'pgh_session=; HttpOnly; SameSite=Strict; Path=/; Max-Age=0'})
  if ops.private_post(self,path,session):return
  if path=='/api/media' and ops.allowed(session,'gallery'):pass
  elif not ops.allowed(session,'legacy'):return self.respond(403,{'error':'Permission denied'})
  if path=='/api/slide-video':
   if not ops.take_rate(self,'slide-video-upload',20,3600):return self.respond(429,{'error':'Upload limit; try later'})
   if self.headers.get('Content-Type','').split(';')[0]!='video/mp4' or self.headers.get('X-PGH-Public-Media')!='approved':return self.respond(400,{'error':'Approved public MP4 required'})
   try:
    n=int(self.headers.get('Content-Length','0'))
    if not 32<=n<=MAX_VIDEO:return self.respond(413,{'error':'MP4 must be at most 20 MB'})
    self.connection.settimeout(60)
    data=self.rfile.read(n)
    if len(data)!=n:raise ValueError('Incomplete upload')
    info=validate_video(data);name=video_name(data)
    with LOCK:
     inventory=dict(media_inventory('.mp4'))
     if name not in inventory:
      if sum(inventory.values())+len(data)>MAX_TOTAL:return self.respond(413,{'error':'Video storage limit (60 MB). Remove unused uploads first.'})
      media_write(name,data)
    return self.respond(201,{'ok':True,'url':'/uploaded_media/'+name,'bytes':len(data),**info})
   except (ValueError,struct.error,TimeoutError) as e:return self.respond(400,{'error':str(e)[:180]})
   except Exception:return self.respond(503,{'error':'Video storage unavailable'})
  if path=='/api/slide-video/delete':
   try:
    name=self.body().get('name','')
    if not isinstance(name,str) or not VIDEO_NAME.fullmatch(name):return self.respond(400,{'error':'Invalid video name'})
    with LOCK:
     rows,_=stored_slides()
     if video_referenced(rows,'/uploaded_media/'+name):return self.respond(409,{'error':'Video still referenced by a slide'})
     media_delete(name)
    return self.respond(200,{'ok':True})
   except Exception:return self.respond(503,{'error':'Storage unavailable'})
  if path=='/api/restore':
   try:
    if self.headers.get('Content-Type','').split(';')[0]=='application/zip':
     n=int(self.headers.get('Content-Length','0'))
     if not 0<n<=80*1024*1024:raise ValueError('Backup too large')
     raw=self.rfile.read(n)
    else:
     payload=self.body();raw=base64.b64decode(payload.get('archive',''),validate=True)
    if len(raw)>80*1024*1024:raise ValueError('Backup too large')
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
     names=z.namelist()
     if len(names)>5000 or len(names)!=len(set(names)) or 'content.json' not in names or any(n not in ('content.json','operations.json') and not (n.startswith('media/') and re.fullmatch(r'media/[a-f0-9]{32}\.(webp|mp4)',n)) for n in names):raise ValueError('Invalid archive structure')
     if sum(i.file_size for i in z.infolist())>200*1024*1024:raise ValueError('Archive too large')
     content=json.loads(z.read('content.json'))
     if not isinstance(content,dict) or len(content)>250 or any(not isinstance(k,str) or not k.startswith('pgh_') or len(k)>110 or not isinstance(v,str) or len(v.encode())>MAX_BODY for k,v in content.items()):raise ValueError('Invalid content')
     if PACKAGE_KEY in content and not valid_packages(json.loads(content[PACKAGE_KEY])):raise ValueError('Invalid packages')
     media={}
     for n in names:
      if n.startswith('media/'):
       if not re.fullmatch(r'media/[a-f0-9]{32}\.(webp|mp4)',n):raise ValueError('Invalid media name')
       b=z.read(n);name=n.split('/')[-1]
       if name.endswith('.mp4'):
        validate_video(b)
        if video_name(b)!=name:raise ValueError('Invalid video identity')
       elif len(b)>5*1024*1024 or not b.startswith(b'RIFF') or b[8:12]!=b'WEBP':raise ValueError('Invalid media')
       media[name]=b
     if SLIDE_KEY in content and not valid_slides(json.loads(content[SLIDE_KEY]),restore_media=media):raise ValueError('Invalid slides')
     operational=json.loads(z.read('operations.json')) if 'operations.json' in names else None
     if operational is not None:validate_operational_backup(operational)
     if 'pgh_gallery_v1' in content and not ops.validate_gallery(json.loads(content['pgh_gallery_v1'])):raise ValueError('Invalid gallery')
    # Capture a pre-restore snapshot, then restore logical data atomically.
    ops.make_backup()
    # Restore is additive for media; DB content is replaced atomically.
    for name,b in media.items():
     if not media_exists(name):media_write(name,b)
    with db() as c:
     c.execute('DELETE FROM content')
     for k,v in content.items():c.execute('INSERT INTO content VALUES (?,?,?)',(k,v,int(time.time())))
     if operational is not None:
      c.execute('DELETE FROM pgh_feedback');c.execute('DELETE FROM pgh_analytics')
      for row in operational['feedback']:c.execute('INSERT INTO pgh_feedback VALUES (?,?,?,?,?,?,?)',tuple(row))
      for row in operational['analytics']:c.execute('INSERT INTO pgh_analytics VALUES (?,?,?)',tuple(row))
    migrate_slides()
    return self.respond(200,{'ok':True,'records':len(content),'media':len(media)})
   except Exception as e:return self.respond(400,{'error':'Invalid or unsupported backup'})
  if path=='/api/media':
   try:
    payload=self.body(); raw=base64.b64decode(payload['data'],validate=True)
    if len(raw)>MEDIA_LIMIT or not raw:raise ValueError('Invalid media size')
    from PIL import Image,UnidentifiedImageError
    with Image.open(io.BytesIO(raw)) as img:
     img.verify()
    with Image.open(io.BytesIO(raw)) as img:
     if img.format not in ('JPEG','PNG','WEBP') or img.width>6000 or img.height>6000:raise ValueError('Unsupported media')
     img.load()
     if img.width*img.height>20000000:raise ValueError('Too many pixels')
     import PIL.ImageOps
     img=PIL.ImageOps.exif_transpose(img).convert('RGB')
     out=io.BytesIO();img.save(out,format='WEBP',quality=86,method=4)
    name=secrets.token_hex(16)+'.webp'
    media_write(name,out.getvalue())
    if session.get('role')=='gallery_editor':ops.save_content('pgh_media_gallery_'+name[:-5],True)
    return self.respond(201,{'ok':True,'url':'/uploaded_media/'+name,'bytes':len(out.getvalue())})
   except Exception:return self.respond(400,{'error':'Invalid image; JPEG, PNG or WEBP up to 5 MB required'})
  if path=='/api/content':
   try:
    content=self.body().get('content');assert isinstance(content,dict) and len(content)<=250
    for k,v in content.items():assert isinstance(k,str) and k.startswith('pgh_') and len(k)<=110 and isinstance(v,str) and len(v.encode('utf-8'))<=MAX_BODY
    if PACKAGE_KEY in content and not valid_packages(json.loads(content[PACKAGE_KEY])):raise ValueError('Invalid packages')
    if any(k in content for k in ('pgh_schedule_overrides_v1','pgh_gallery_v1')):raise ValueError('Use operations endpoints')
    with LOCK:
     if SLIDE_KEY in content and not valid_slides(json.loads(content[SLIDE_KEY])):raise ValueError('Invalid homepage slides')
     with db() as c:
      for k,v in content.items():c.execute('INSERT INTO content VALUES (?,?,?) ON CONFLICT(id) DO UPDATE SET value=excluded.value,updated=excluded.updated',(k,v,int(time.time())))
    return self.respond(200,{'ok':True,'saved':len(content)})
   except Exception:return self.respond(400,{'error':'Invalid content'})
  return self.respond(404,{'error':'Unknown endpoint'})

if __name__=='__main__':
 password=os.environ.get('PGH_ADMIN_PASSWORD','')
 if len(password)<12:raise SystemExit('Set PGH_ADMIN_PASSWORD to a private password of at least 12 characters')
 SALT=secrets.token_bytes(16);ACCOUNTS={'owner':{'role':'owner','hash':hashpw(password,SALT)}}
 for role in ('scheduler','gallery_editor','feedback_manager','analyst'):
  pw=os.getenv('PGH_'+role.upper()+'_PASSWORD','')
  if pw:
   if len(pw)<12 or pw==password:raise SystemExit('Role passwords must be distinct and at least 12 characters')
   ACCOUNTS[role]={'role':role,'hash':hashpw(pw,SALT)}
 if len({a['hash'] for a in ACCOUNTS.values()})!=len(ACCOUNTS):raise SystemExit('Distinct role passwords are required')
 portal_urls() # Fail fast on unsafe or incomplete portal configuration.
 if ops.PRODUCTION and not ops.ORIGIN:raise SystemExit('Production requires PGH_PUBLIC_ORIGIN')
 if ops.PRODUCTION and not DB_URL:raise SystemExit('Production requires PGH_DATABASE_URL')
 if ops.PRODUCTION and not BUCKET:raise SystemExit('Production requires PGH_S3_BUCKET (private cloud media bucket)')
 if ops.PRODUCTION:
  # Fail startup if the configured bucket cannot be reached with the configured identity.
  from pgh_storage import client, PREFIX
  client().list_objects_v2(Bucket=BUCKET,Prefix=PREFIX,MaxKeys=1)
 with db():pass
 ops.migrate_legacy_gallery()
 migrate_slides()
 threading.Thread(target=ops.periodic,daemon=True).start()
 port=int(os.environ.get('PGH_PORT','8765'))
 print(f'PGH local server: http://127.0.0.1:{port} (local machine only)')
 ThreadingHTTPServer((os.environ.get('PGH_BIND','127.0.0.1'),port),Handler).serve_forever()
