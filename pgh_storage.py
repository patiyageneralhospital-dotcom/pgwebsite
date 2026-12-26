"""Storage adapters: local SQLite/filesystem or configured PostgreSQL/S3.
Cloud backends are opt-in; credentials come only from the runtime environment.
"""
import os, re, sqlite3
from pathlib import Path
ROOT=Path(__file__).resolve().parent
DB=Path(os.getenv('PGH_DB_PATH',str(ROOT/'pgh_content.sqlite3')))
MEDIA=Path(os.getenv('PGH_MEDIA_DIR',str(ROOT/'uploaded_media')))
DB_URL=os.getenv('PGH_DATABASE_URL','')
BUCKET=os.getenv('PGH_S3_BUCKET','')
PREFIX=os.getenv('PGH_S3_PREFIX','pgh-media/').strip('/')+'/'
class Postgres:
 def __init__(self):
  import psycopg
  self.conn=psycopg.connect(DB_URL)
 def execute(self,sql,params=()):
  return self.conn.execute(sql.replace('?','%s'),params)
 def __enter__(self):return self
 def __exit__(self,typ,val,tb):
  try:self.conn.rollback() if typ else self.conn.commit()
  finally:self.conn.close()
class SQLite:
 def __init__(self):
  DB.parent.mkdir(parents=True,exist_ok=True)
  self.conn=sqlite3.connect(DB,timeout=20)
 def execute(self,sql,params=()):return self.conn.execute(sql,params)
 def __enter__(self):return self
 def __exit__(self,typ,val,tb):
  try:self.conn.rollback() if typ else self.conn.commit()
  finally:self.conn.close()
def db():
 c=Postgres() if DB_URL else SQLite()
 c.execute('CREATE TABLE IF NOT EXISTS content (id TEXT PRIMARY KEY, value TEXT NOT NULL, updated BIGINT NOT NULL)')
 c.execute('CREATE TABLE IF NOT EXISTS pgh_feedback (id TEXT PRIMARY KEY, created BIGINT NOT NULL, category TEXT NOT NULL, kind TEXT NOT NULL, rating INTEGER NOT NULL, message TEXT NOT NULL, status TEXT NOT NULL)')
 c.execute('CREATE TABLE IF NOT EXISTS pgh_analytics (day TEXT NOT NULL, page TEXT NOT NULL, views INTEGER NOT NULL, PRIMARY KEY(day,page))')
 return c
def client():
 import boto3
 return boto3.client('s3',endpoint_url=os.getenv('PGH_S3_ENDPOINT') or None)
def valid_name(name):return bool(re.fullmatch(r'[a-f0-9]{32}\.(?:webp|mp4)',name))
def media_read(name):
 if not valid_name(name):raise ValueError('Invalid media name')
 if BUCKET:
  try:return client().get_object(Bucket=BUCKET,Key=PREFIX+name)['Body'].read()
  except Exception as e:
   if getattr(e,'response',{}).get('Error',{}).get('Code') in ('NoSuchKey','404','NotFound'):return None
   raise
 p=MEDIA/name
 return p.read_bytes() if p.is_file() else None
def media_write(name,data):
 if not valid_name(name):raise ValueError('Invalid media name')
 if BUCKET:client().put_object(Bucket=BUCKET,Key=PREFIX+name,Body=data,ContentType='video/mp4' if name.endswith('.mp4') else 'image/webp',CacheControl='private, no-store')
 else:
  MEDIA.mkdir(parents=True,exist_ok=True)
  import tempfile
  fd,tmp=tempfile.mkstemp(prefix='.pgh-media-',dir=MEDIA)
  try:
   with os.fdopen(fd,'wb') as f:f.write(data)
   os.replace(tmp,MEDIA/name)
  finally:
   if os.path.exists(tmp):os.unlink(tmp)
def media_inventory(extension):
 if extension not in ('.webp','.mp4'):raise ValueError('Invalid extension')
 if BUCKET:
  pages=client().get_paginator('list_objects_v2').paginate(Bucket=BUCKET,Prefix=PREFIX)
  return sorted((o['Key'][len(PREFIX):],o['Size']) for p in pages for o in p.get('Contents',[]) if valid_name(o['Key'][len(PREFIX):]) and o['Key'].endswith(extension))
 return sorted((p.name,p.stat().st_size) for p in MEDIA.glob('*'+extension) if p.is_file() and valid_name(p.name))
def media_names():return [name for name,_ in media_inventory('.webp')]
def video_names():return [name for name,_ in media_inventory('.mp4')]
def media_exists(name):
 if not valid_name(name):return False
 if BUCKET:
  try:client().head_object(Bucket=BUCKET,Key=PREFIX+name);return True
  except Exception as e:
   if getattr(e,'response',{}).get('Error',{}).get('Code') in ('NoSuchKey','404','NotFound'):return False
   raise
 return (MEDIA/name).is_file()
def media_delete(name):
 if not valid_name(name):raise ValueError('Invalid media name')
 if BUCKET:client().delete_object(Bucket=BUCKET,Key=PREFIX+name)
 else:(MEDIA/name).unlink(missing_ok=True)
