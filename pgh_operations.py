"""PGH operational modules. No patient record, identifier, treatment or booking data."""
import html, json, os, re, secrets, time, zipfile, io, base64, threading, datetime
from pathlib import Path
from urllib.parse import urlsplit, urlencode
from pgh_storage import db, media_names, video_names, media_read, media_write
ROOT=Path(__file__).resolve().parent
PAGES=('index.html','doctors.html','specialties.html','directory.html','services.html','contacts.html','visitor-guide.html','about-story.html','about-founder.html','about-values.html','about-leadership.html','events.html','gallery.html','feedback.html')
TRACK=PAGES+('doctor-profile.html','package-details.html','appointment.html','report-guide.html','service-detail.html','event-detail.html','story-detail.html','stories.html')
ORIGIN=os.getenv('PGH_PUBLIC_ORIGIN','').rstrip('/')
if ORIGIN and not re.fullmatch(r'https://[a-zA-Z0-9.-]+(?::[0-9]+)?',ORIGIN):raise RuntimeError('PGH_PUBLIC_ORIGIN must use https and a domain only')
PRODUCTION=os.getenv('PGH_PRODUCTION')=='1'
BACKUPS=Path(os.getenv('PGH_BACKUP_DIR',str(ROOT/'private_backups')))
BACKUP_LOCK=threading.Lock()
ROLES={
 'owner':{'schedule','gallery','feedback','analytics','backup','legacy'},
 'scheduler':{'schedule'}, 'gallery_editor':{'gallery'},'feedback_manager':{'feedback'},'analyst':{'analytics'}
}
CATEGORIES={'reception','waiting','cleanliness','staff_communication','facilities','website','other'}
RATE={};RATE_LOCK=threading.Lock()
def allowed(session,perm):return bool(session and perm in ROLES.get(session.get('role',''),set()))
def require(handler,session,perm):
 if not session:handler.respond(401,{'error':'Login required'});return False
 if not allowed(session,perm):handler.respond(403,{'error':'Permission denied'});return False
 return True
def take_rate(h,bucket,limit,window=3600):
 now=time.time()
 # Bounded memory; reverse proxy only supplies a trusted client address when deployed with private app network.
 ip=h.client_address[0]
 if PRODUCTION:
  ip=h.headers.get('X-Real-IP','').strip() or ip
 if len(ip)>64:ip=h.client_address[0]
 with RATE_LOCK:
  for k in list(RATE):
   if not RATE[k] or RATE[k][-1]<now-window:RATE.pop(k,None)
  key=(bucket,ip)
  if key not in RATE and len(RATE)>=10000:return False
  a=[t for t in RATE.get(key,[]) if t>now-window]
  if len(a)>=limit:return False
  RATE[key]=a+[now];return True
def read_content(key,default):
 with db() as c:r=c.execute('SELECT value FROM content WHERE id=?',(key,)).fetchone()
 return json.loads(r[0]) if r else default
def save_content(key,value):
 with db() as c:c.execute('INSERT INTO content VALUES (?,?,?) ON CONFLICT(id) DO UPDATE SET value=excluded.value,updated=excluded.updated',(key,json.dumps(value,ensure_ascii=False),int(time.time())))
def doctor_rows():
 seed=json.loads((ROOT/'pgh-doctor-import-seed.js').read_text(encoding='utf8').split('=',1)[1].strip().rstrip(';'))
 return read_content('pgh_v3_doctors',seed)
def indexable_routes():
 # Use only published, valid records. No private pages or draft profiles are indexed.
 pages=[('' if p=='index.html' else p) for p in PAGES if p!='directory.html']
 for d in doctor_rows():
  id=d.get('id','')
  if d.get('active') is not False and d.get('publication_status') not in ('draft','hidden') and isinstance(id,str) and re.fullmatch('[a-zA-Z0-9_-]{1,100}',id):
   pages.append('doctor-profile.html?'+urlencode({'id':id}))
 seed=json.loads((ROOT/'pgh-packages-seed.json').read_text(encoding='utf-8'))
 packages=read_content('pgh_packages_approved_v2',read_content('pgh_packages_approved_v1',seed))
 if not any(p.get('id')=='pg019' for p in packages) and read_content('pgh_packages_approved_v2',None) is None:
  packages=packages+[p for p in seed if p.get('id')=='pg019']
 pages.append('directory.html?type=packages')
 for p in packages:
  id=p.get('id','')
  if p.get('active') is not False and isinstance(id,str) and re.fullmatch('[a-zA-Z0-9_-]{1,60}',id):
   pages.append('directory.html?'+urlencode({'type':'packages','id':id}))
 return list(dict.fromkeys(pages))
def get_schedules():return read_content('pgh_schedule_overrides_v1',{})
def gallery_seed():return json.loads((ROOT/'pgh-gallery-seed.json').read_text(encoding='utf-8'))
def gallery():return read_content('pgh_gallery_v1',gallery_seed())
def gallery_upload_reference(url):
 return any(isinstance(x,dict) and x.get('image')==url for x in gallery())
def gallery_upload_permission(url):
 return gallery_upload_reference(url) or read_content('pgh_media_gallery_'+url.rsplit('/',1)[-1][:-5],False) is True
def can_view_upload(session,url):
 # Only active, public-facing records can expose an upload anonymously.
 # Owner may preview drafts. Gallery role may preview its own uploads and existing gallery records.
 if allowed(session,'legacy'):return True
 if allowed(session,'gallery') and gallery_upload_permission(url):return True
 if any(isinstance(x,dict) and x.get('active') is True and x.get('image')==url for x in gallery()):return True
 def matches(x,fields=('photo','image'),published=False):
  return isinstance(x,dict) and x.get('active') is not False and x.get('published') is not False and x.get('publication_status') not in ('draft','hidden') and (not published or x.get('published') is True) and any(x.get(k)==url for k in fields)
 for key in ('pgh_v3_doctors','pgh_v3_management','pgh_v3_slides'):
  rows=read_content(key,[])
  if isinstance(rows,list) and any(matches(x) for x in rows):return True
 packages=read_content('pgh_packages_approved_v2',None)
 if packages is None:packages=read_content('pgh_packages_approved_v1',[])
 if isinstance(packages,list) and any(matches(x,('image',)) for x in packages):return True
 about=read_content('pgh_about_v1',{})
 if isinstance(about,dict):
  if matches(about.get('founder'),('photo',),True):return True
  for key in ('founding','board'):
   rows=about.get(key,[])
   if isinstance(rows,list) and any(matches(x,('photo',),True) for x in rows):return True
 return False
def migrate_legacy_gallery():
 # Only the known pre-facility gallery is migrated. Any newly saved gallery is authoritative.
 seed=gallery_seed()
 old_ids={x['id'] for x in seed if x.get('category')=='events'}
 additions=[x for x in seed if x.get('category')!='events']
 with db() as conn:
  mark=conn.execute('SELECT value FROM content WHERE id=?',('pgh_gallery_facilities_20261222',)).fetchone()
  if mark:return
  stored=conn.execute('SELECT value FROM content WHERE id=?',('pgh_gallery_v1',)).fetchone()
  if stored:
   rows=json.loads(stored[0])
   # Nonempty legacy event-only gallery; do not override deliberate empty/custom/facility galleries.
   if validate_gallery(rows) and rows and all(x['id'] in old_ids and not x.get('tour') and x.get('category','events')=='events' for x in rows):
    merged=rows+additions
    conn.execute('UPDATE content SET value=?,updated=? WHERE id=?',(json.dumps(merged,ensure_ascii=False),int(time.time()),'pgh_gallery_v1'))
    print('PGH gallery upgrade: added',len(additions),'packaged facility photographs; preserved event edits.',flush=True)
  conn.execute('INSERT INTO content VALUES (?,?,?) ON CONFLICT(id) DO NOTHING',('pgh_gallery_facilities_20261222','true',int(time.time())))

def safe_gallery_image(s):
 return isinstance(s,str) and bool(re.fullmatch(r'/uploaded_media/[a-f0-9]{32}\.webp|assets/(?:events|sliders|gallery)/[a-zA-Z0-9_.-]+\.(?:webp|jpg|jpeg|png)',s))
def short(s,n=180):return isinstance(s,str) and len(s)<=n
GALLERY_CATEGORIES={'exterior','reception','emergency','specialists','pathology','sample','radiology','dental','maternity','ot','wards','corridors','pharmacy','conference','admin','other','events'}
def validate_gallery(rows):
 if not isinstance(rows,list) or len(rows)>100:return False
 ids=set()
 for x in rows:
  if not isinstance(x,dict) or not {'id','title_bn','title_en','image','tour','active'}<=set(x) or set(x)-{'id','title_bn','title_en','image','tour','active','category','cover'}:return False
  if 'category' in x and (not isinstance(x['category'],str) or x['category'] not in GALLERY_CATEGORIES):return False
  if 'cover' in x and type(x['cover'])!=bool:return False
  if x.get('category')=='events' and (x.get('tour') or x.get('cover')):return False
  if not isinstance(x['id'],str) or not re.fullmatch(r'[a-zA-Z0-9_-]{1,60}',x['id']) or x['id'] in ids:return False
  if not all(short(x[k]) and x[k].strip() for k in ('title_bn','title_en')) or not safe_gallery_image(x['image']) or type(x['tour'])!=bool or type(x['active'])!=bool:return False
  ids.add(x['id'])
 return True
def snapshot_bytes():
 # Logical snapshot can restore to either DB; includes operational records and media.
 with db() as c:
  content=dict(c.execute('SELECT id,value FROM content').fetchall())
  feedback=c.execute('SELECT id,created,category,kind,rating,message,status FROM pgh_feedback').fetchall()
  analytics=c.execute('SELECT day,page,views FROM pgh_analytics').fetchall()
 out=io.BytesIO()
 with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
  z.writestr('content.json',json.dumps(content,ensure_ascii=False))
  z.writestr('operations.json',json.dumps({'feedback':feedback,'analytics':analytics},ensure_ascii=False))
  for name in media_names()+video_names():
   b=media_read(name)
   if b is not None:z.writestr('media/'+name,b)
 return out.getvalue()
def make_backup():
 # Serialize scheduled and manual snapshots; retain the 14 newest by actual
 # modification time, including this snapshot even when several share a second.
 with BACKUP_LOCK:
  BACKUPS.mkdir(parents=True,exist_ok=True,mode=0o700)
  stamp=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S')
  target=BACKUPS/('PGH_'+stamp+'_'+secrets.token_hex(3)+'.zip')
  temp=target.with_suffix('.tmp')
  data=snapshot_bytes()
  with zipfile.ZipFile(io.BytesIO(data)) as z:
   if z.testzip() is not None or 'content.json' not in z.namelist():raise ValueError('Backup validation failed')
  fd=os.open(temp,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
  try:
   with os.fdopen(fd,'wb') as f:f.write(data)
   os.replace(temp,target)
  finally:
   temp.unlink(missing_ok=True)
  older=sorted((p for p in BACKUPS.glob('PGH_*.zip') if p!=target),key=lambda p:(p.stat().st_mtime_ns,p.name),reverse=True)
  for old in older[13:]:old.unlink()
  return target
def prune():
 with db() as c:
  c.execute('DELETE FROM pgh_feedback WHERE created<?',(int(time.time())-90*86400,))
  c.execute('DELETE FROM pgh_analytics WHERE day<?',((datetime.date.today()-datetime.timedelta(days=365)).isoformat(),))
def periodic():
 interval=max(3600,int(os.getenv('PGH_BACKUP_INTERVAL_SECONDS','86400')))
 while True:
  try:prune();make_backup()
  except Exception as e:print('PGH automatic backup failed:',type(e).__name__,flush=True)
  time.sleep(interval)
def get(h,path):
 if path=='api/public/schedules':h.respond(200,{'schedules':get_schedules()});return True
 if path=='api/public/gallery':h.respond(200,{'gallery':[x for x in gallery() if x['active']]});return True
 if path=='robots.txt':
  rules='User-agent: *\n'+('Disallow: /\n' if not ORIGIN else 'Allow: /\nDisallow: /api/\nDisallow: /admin.html\nDisallow: /operations-admin.html\nDisallow: /login.html\nSitemap: '+ORIGIN+'/sitemap.xml\n')
  h.respond(200,rules.encode(),'text/plain; charset=utf-8');return True
 if path=='sitemap.xml':
  if not ORIGIN:h.respond(404,b'Configure PGH_PUBLIC_ORIGIN first','text/plain');return True
  urls=''.join('<url><loc>'+html.escape(ORIGIN+'/'+p)+'</loc></url>' for p in indexable_routes())
  h.respond(200,('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+urls+'</urlset>').encode(),'application/xml');return True
 if not path.startswith('api/ops/'):return False
 s=h.session(); act=path.removeprefix('api/ops/')
 perm={'session':None,'schedule':'schedule','gallery':'gallery','feedback':'feedback','analytics':'analytics','backups':'backup'}.get(act,'invalid')
 if act=='session':
  if not s:h.respond(401,{'error':'Login required'})
  else:h.respond(200,{'role':s['role'],'user':s['user'],'permissions':sorted(ROLES[s['role']])})
  return True
 if not require(h,s,perm):return True
 if act=='schedule':
  docs=doctor_rows()
  h.respond(200,{'doctors':[{k:x.get(k,'') for k in ('id','name','name_bn','name_en','days','days_bn','days_en','hours','hours_bn','hours_en')} for x in docs if x.get('active') is not False and x.get('publication_status') not in ('draft','hidden')],'schedules':get_schedules()})
 elif act=='gallery':h.respond(200,{'gallery':gallery(),'prepared':[x for x in gallery_seed() if x.get('tour') or x.get('category') not in (None,'events')]})
 elif act=='feedback':
  with db() as c:rows=c.execute('SELECT id,created,category,kind,rating,message,status FROM pgh_feedback ORDER BY created DESC LIMIT 300').fetchall()
  h.respond(200,{'items':[dict(zip(('id','created','category','kind','rating','message','status'),x)) for x in rows]})
 elif act=='analytics':
  cutoff=(datetime.date.today()-datetime.timedelta(days=29)).isoformat()
  with db() as c:rows=c.execute('SELECT page,SUM(views) FROM pgh_analytics WHERE day>=? GROUP BY page ORDER BY SUM(views) DESC',(cutoff,)).fetchall()
  h.respond(200,{'period_days':30,'views':sum(x[1] for x in rows),'pages':[{'page':x[0],'views':x[1]} for x in rows]})
 elif act=='backups':h.respond(200,{'backups':[{'name':p.name,'bytes':p.stat().st_size} for p in sorted(BACKUPS.glob('PGH_*.zip'),reverse=True)],'automatic':True})
 else:h.respond(404,{'error':'Unknown endpoint'})
 return True
def public_post(h,path):
 if path not in ('/api/public/feedback','/api/public/view'):return False
 try:
  # Same origin browser JSON only; avoid cross-site form spam.
  if not h.headers.get('Content-Type','').startswith('application/json'):raise ValueError()
  origin=h.headers.get('Origin')
  if origin and origin not in (ORIGIN,'http://'+h.headers.get('Host','')):h.respond(403,{'error':'Invalid origin'});return True
  if not take_rate(h,'feedback' if path.endswith('feedback') else 'analytics',8 if path.endswith('feedback') else 600):
   h.respond(429,{'error':'Please try later'});return True
  if int(h.headers.get('Content-Length','0'))>4096:raise ValueError()
  p=h.body()
  if path.endswith('/view'):
   page=p.get('page')
   if page not in TRACK:raise ValueError()
   day=datetime.date.today().isoformat()
   with db() as c:c.execute('INSERT INTO pgh_analytics VALUES (?,?,?) ON CONFLICT(day,page) DO UPDATE SET views=pgh_analytics.views+1',(day,page,1))
   h.respond(200,{'ok':True});return True
  kind=p.get('kind');category=p.get('category');rating=p.get('rating');msg=p.get('message','')
  if kind not in ('feedback','complaint') or category not in CATEGORIES or type(rating)!=int or not 1<=rating<=5 or not short(msg,600) or p.get('privacy') is not True:raise ValueError()
  # No identifying fields, medical history or contact detail accepted; simple numeric contact filter.
  if re.search(r'\d{7,}|[\w.+-]+@[\w.-]+\.[a-zA-Z]{2,}',msg):raise ValueError()
  token=secrets.token_hex(8).upper()
  with db() as c:c.execute('INSERT INTO pgh_feedback VALUES (?,?,?,?,?,?,?)',(token,int(time.time()),category,kind,rating,msg.strip(),'new'))
  h.respond(201,{'ok':True,'reference':token})
 except Exception:h.respond(400,{'error':'Invalid submission. Use the provided categories, avoid personal or medical information.'})
 return True
def private_post(h,path,s):
 if not path.startswith('/api/ops/'):return False
 act=path.removeprefix('/api/ops/');perm={'schedule':'schedule','gallery':'gallery','feedback':'feedback','backup':'backup'}.get(act,'invalid')
 if not require(h,s,perm):return True
 try:
  p=h.body()
  if act=='schedule':
   id=p.get('id')
   if id not in {x.get('id') for x in doctor_rows() if x.get('active') is not False and x.get('publication_status') not in ('draft','hidden')}:raise ValueError()
   rows=get_schedules()
   if p.get('reset') is True:rows.pop(id,None)
   else:
    fields=('days_bn','days_en','hours_bn','hours_en')
    if any(not short(p.get(k),160) or not p[k].strip() for k in fields) or p.get('status') not in ('scheduled','unavailable'):raise ValueError()
    rows[id]={**{k:p[k].strip() for k in fields},'status':p['status'],'updated':int(time.time())}
   save_content('pgh_schedule_overrides_v1',rows)
  elif act=='gallery':
   rows=p.get('gallery')
   if not validate_gallery(rows):raise ValueError()
   for x in rows:
    if x['image'].startswith('/uploaded_media/'):
     if not allowed(s,'legacy') and not gallery_upload_permission(x['image']):raise ValueError()
     if media_read(x['image'].split('/')[-1]) is None:raise ValueError()
    if x['image'].startswith('assets/') and not (ROOT/x['image']).is_file():raise ValueError()
   save_content('pgh_gallery_v1',rows)
  elif act=='feedback':
   if p.get('status') not in ('new','reviewing','resolved') or not re.fullmatch('[A-F0-9]{16}',p.get('id','')):raise ValueError()
   with db() as c:c.execute('UPDATE pgh_feedback SET status=? WHERE id=?',(p['status'],p['id']))
  elif act=='backup':
   target=make_backup();h.respond(200,{'ok':True,'name':target.name});return True
  else:h.respond(404,{'error':'Unknown endpoint'});return True
  h.respond(200,{'ok':True})
 except Exception:h.respond(400,{'error':'Invalid or unavailable operation'})
 return True
