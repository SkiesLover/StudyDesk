"""Local management actions. Never receive script or shell commands from the UI."""
import library as l
import json,os,sqlite3,subprocess,sys,time,logging,threading,re,shutil,uuid,math
from pathlib import Path
from contextlib import closing
from datetime import datetime
HOME=l.BASE/'managed'
BACKUPS=HOME/'backups'
VAULT=HOME/'private'
OPENED=HOME/'recovered'
MARKER=HOME/'restore.json'
VERSION='2.0.0'
_guard=threading.RLock()
_options={}
_last=0
_daily_check=0

def _folder(p):
 if p.resolve()!=p or not p.is_relative_to(l.BASE):raise ValueError('无效的系统目录')
 p.mkdir(parents=True,exist_ok=True)
 return p

def settings():
 r=l.rows("select v from prefs where k='management_v2'")
 return dict(dict(paths=[],allow=[],deny=[],auto=False,rates={},feed='',notify=True),**(json.loads(r[0]['v']) if r else {}))

def _save(c):
 l.run("insert or replace into prefs values('management_v2',?)",(l.js(c),))
 begin_scan()

def begin_scan():
 global _options,_last
 _options=settings();_last=time.monotonic()

def custom(p):
 if not _options or time.monotonic()-_last>60:begin_scan()
 return any(Path(p).is_relative_to(a) for a in _options['paths'])

def accept(p):
 ext=p.suffix[1:].lower()
 return ext not in _options.get('deny',[]) and (not _options.get('allow') or ext in _options['allow'])

def extra_candidates():
 for name in _options.get('paths',[]):
  path=Path(name)
  if path.resolve()==path and not _overlap(path):
   yield from l.walk(path)

def _overlap(p):
 return any(p.is_relative_to(x) or x.is_relative_to(p) for x in (l.BASE,l.ROOT,l.DESK,l.WX))

def _table():
 l.run('create table if not exists mg_tokens(day text,model text,p integer,c integer,h integer)')

def record(model,usage):
 try:
  if not usage:return
  _table()
  p,c,h=[max(0,int(usage.get(k,0))) for k in ('prompt_tokens','completion_tokens','prompt_cache_hit_tokens')]
  l.run('insert into mg_tokens values(?,?,?,?,?)',(l.now()[:10],model,p,c,min(h,p)))
 except Exception:logging.exception('usage bookkeeping')

def _snapshot(tag):
 folder=_folder(BACKUPS)
 dest=folder/(datetime.now().strftime('%Y%m%d-%H%M%S-')+tag+'-'+uuid.uuid4().hex[:6]+'.sqlite')
 tmp=dest.with_suffix('.part')
 if shutil.disk_usage(folder).free < 2*l.DB.stat().st_size+32*1024**2:raise ValueError('可用空间不足，未备份')
 try:
  with l.db() as src,closing(sqlite3.connect(tmp)) as dst:
   src.backup(dst,pages=500)
   if dst.execute('pragma quick_check').fetchone()[0]!='ok':raise ValueError('备份完整性检查失败')
  tmp.rename(dest)
 finally:tmp.unlink(missing_ok=True)
 return dest

def daily():
 global _daily_check
 if time.monotonic()-_daily_check<600 and _daily_check:return
 _daily_check=time.monotonic()
 try:
  with _guard:
   if not settings()['auto']:return
   if any(BACKUPS.glob(datetime.now().strftime('%Y%m%d')+'-*-auto-*.sqlite')):return
   _snapshot('auto')
   for old in sorted(BACKUPS.glob('*-auto-*.sqlite'),reverse=True)[7:]:
    if old.resolve()==old and re.fullmatch(r'\d{8}-\d{6}-auto-[a-f0-9]{6}\.sqlite',old.name) and not MARKER.exists():old.unlink()
 except Exception:logging.exception('daily backup')

def _file(directory,name):
 if not isinstance(name,str) or Path(name).name!=name or ':' in name:raise ValueError('文件名无效')
 p=directory/name
 if p.resolve()!=p or not p.is_file():raise ValueError('文件不存在')
 return p

def restore_pending():
 if not MARKER.is_file():return
 try:
  data=json.loads(MARKER.read_text('utf8'))
  src=_file(BACKUPS,data['name'])
  if src.suffix!='.sqlite' or l.digest(src)!=data['checksum']:raise ValueError('备份已变化')
  with closing(sqlite3.connect(src.as_uri()+'?mode=ro&immutable=1',uri=True)) as backup:
   if backup.execute('pragma integrity_check').fetchone()[0]!='ok':raise ValueError('备份异常')
   backup.execute('select id,rel,subject from files limit 1')
   if l.DB.is_file():
    _snapshot('safety')
    current={i['id']:(i['rel'],i['subject']) for i in l.rows('select id,rel,subject from files')}
    known={i[0]:(i[1],i[2]) for i in backup.execute('select id,rel,subject from files')}
    if any(known.get(i)!=v for i,v in current.items()):raise ValueError('现有文件已新增或移动，不能覆盖')
   for rel, in backup.execute('select rel from files'):
    if not l.safe(rel).is_file():raise ValueError('缺失副本')
   import tempfile
   with tempfile.TemporaryDirectory(dir=HOME) as temp,closing(sqlite3.connect(Path(temp)/'staging.sqlite')) as staged:
    backup.backup(staged)
    with staged:
     staged.execute("update cleanup set stage='skip',note='恢复备份后保留原稿' where stage='wait'")
     for k in ('watch','clean_桌面','clean_微信','clean_ChatGPT'):
      staged.execute("insert or replace into prefs values(?,'0')",(k,))
    with l.db() as live:staged.backup(live)
  MARKER.unlink()
  (HOME/'restore.txt').write_text('已于 '+l.now()+' 恢复 '+src.name+'，实时整理和原稿清理已暂停',encoding='utf8')
 except Exception:
  logging.exception('restore database')
  if MARKER.is_file():MARKER.replace(HOME/'restore-failed.json')
  (HOME/'restore.txt').write_text('恢复失败，未覆盖当前库。请核对文件路径、版本与磁盘空间。',encoding='utf8')

def _archive(h):
 import brain
 with l.lock:
  if __import__('organize').trashed(h):raise ValueError('请先从回收站恢复')
  r=l.one(h)
  if r['subject']!='个人资料':raise ValueError('仅可归档个人资料')
  p=l.safe(r['rel'])
  if p.stat().st_size>64*1024**2:raise ValueError('单份上限为 64 MB')
  data=p.read_bytes()
  if l.hashlib.sha256(data).hexdigest()!=h:raise ValueError('内容已变化')
  target=_folder(VAULT)/(datetime.now().strftime('%Y%m%d-%H%M%S-')+uuid.uuid4().hex[:6]+'.ycprivate')
  encrypted=brain._protect(p.name.encode('utf8')+b'\x00'+data)
  with target.open('xb') as fh:fh.write(encrypted)
  return target.name

def _decrypt(name):
 import brain
 src=_file(VAULT,name)
 if src.suffix!='.ycprivate' or src.stat().st_size>66*1024**2:raise ValueError('归档格式异常')
 name,body=brain._protect(src.read_bytes(),True).split(b'\x00',1)
 filename=Path(name.decode('utf8'))
 if filename.suffix[1:].lower() not in l.ALLOWED or filename.suffix.lower()=='.html':raise ValueError('不支持还原此格式')
 out=_folder(OPENED/uuid.uuid4().hex[:12])/(l.clean(filename.stem)+filename.suffix)
 with out.open('xb') as f:f.write(body)
 return out

def check_update():
 source=settings()['feed']
 if not source:return None
 folder=Path(source)
 manifest=_file(folder,'update.json')
 if manifest.stat().st_size>65536:raise ValueError('版本清单过大')
 info=json.loads(manifest.read_text('utf-8-sig'))
 version=info.get('version','')
 if not re.fullmatch(r'\d{1,5}\.\d{1,5}\.\d{1,5}',version):raise ValueError('版本号格式错误')
 p=_file(folder,info.get('file'))
 if p.suffix.lower() not in ('.zip','.exe','.msi'):raise ValueError('仅支持 zip、exe 或 msi 发布包')
 sha=l.digest(p)
 if sha!=str(info.get('sha256','')).lower():raise ValueError('发布包与清单校验值不一致')
 return dict(version=version,path=str(p),sha256=sha,available=tuple(map(int,version.split('.')))>tuple(map(int,VERSION.split('.'))),verified=True)

def report(day):
 day=datetime.strptime(day or l.now()[:10],'%Y-%m-%d').date().isoformat()
 c=settings()
 usage=[]
 if l.rows("select 1 from sqlite_master where type='table' and name='mg_tokens'"):
  usage=l.rows("select model,count(*) n,sum(p) p,sum(c) c,sum(h) h from mg_tokens where day=? group by model",(day,))
 return dict(config=c,day=day,usage=usage,types=sorted(l.ALLOWED),private=[dict(id=x['id'],name=Path(x['rel']).name) for x in l.rows("select id,rel from files where subject='个人资料' and not exists (select 1 from prefs where k='org:trash:'||files.id)")],report=l.rows("select subject,count(*) n,sum(size) bytes from files where substr(added,1,10)=? and not exists (select 1 from prefs where k='org:trash:'||files.id) group by subject order by n desc",(day,)),events=l.rows("select kind,count(*) n from events where substr(t,1,10)=? group by kind",(day,)),storage=l.rows('select count(*) n,sum(size) bytes from files')[0],db=l.DB.stat().st_size,free=shutil.disk_usage(l.ROOT).free,backups=[dict(name=p.name,size=p.stat().st_size) for p in sorted(BACKUPS.glob('*.sqlite'),reverse=True) if p.is_file()],vault=[p.name for p in sorted(VAULT.glob('*.ycprivate'),reverse=True)],version=VERSION,restore=json.loads(MARKER.read_text('utf8'))['name'] if MARKER.exists() else '',last=(HOME/'restore.txt').read_text('utf8') if (HOME/'restore.txt').is_file() else '')

def act(name,d):
 global _daily_check
 if name=='mg_report':return report(d.get('day'))
 if name=='mg_pick':
  selected=subprocess.run([str(Path(sys.executable).with_name('python.exe')),str(Path(__file__).resolve())],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW,check=True)
  return dict(path=json.loads(selected.stdout.decode('utf8')))
 with _guard:
  cfg=settings()
  if name=='mg_rules':
   paths=d['paths'];a,b=d['allow'],d['deny']
   if not all(isinstance(i,list) for i in [paths,a,b]) or len(paths)>24 or not set(a+b)<=l.ALLOWED or set(a)&set(b):raise ValueError('请检查路径和文件格式设置')
   for n in paths:
    p=Path(n)
    if n not in cfg['paths'] and (not p.is_absolute() or p.resolve()!=p or not p.is_dir() or _overlap(p) or str(p).startswith('\\') or p==Path(p.anchor)):raise ValueError('请选择本机普通文件夹，避开系统盘根目录、桌面、微信和资料库')
   cfg.update(paths=list(dict.fromkeys(paths)),allow=a,deny=b)
  elif name=='mg_feed':
   n=d['path'];p=Path(n)
   if n and (not p.is_absolute() or p.resolve()!=p or not p.is_dir() or str(p).startswith('\\')):raise ValueError('仅可选择本机发布目录')
   cfg.update(feed=n)
  elif name=='mg_check':return dict(update=check_update())
  elif name=='mg_auto':cfg.update(auto=d.get('enabled') is True);_daily_check=0
  elif name=='mg_backup':return dict(message='已备份 '+_snapshot('manual').name)
  elif name=='mg_restore':
   if not d.get('name'):MARKER.unlink(missing_ok=True);return dict(message='已取消恢复')
   p=_file(BACKUPS,d['name'])
   if p.suffix!='.sqlite':raise ValueError('无效的备份')
   with closing(sqlite3.connect(p.as_uri()+'?mode=ro&immutable=1',uri=True)) as backup:
    known={i[0]:(i[1],i[2]) for i in backup.execute('select id,rel,subject from files')}
    if any(known.get(i['id'])!=(i['rel'],i['subject']) for i in l.rows('select id,rel,subject from files')):raise ValueError('与此快照相比有新增文件、移动或改名，为保护当前资料已拒绝覆盖。')
   tmp=_folder(HOME)/'restore.part'
   tmp.write_text(l.js(dict(name=p.name,checksum=l.digest(p))),encoding='utf8')
   tmp.replace(MARKER)
   return dict(message='已安排下次启动时恢复，请完全退出并重新打开')
  elif name=='mg_vault':return dict(message='已加密归档 '+_archive(d['id']))
  elif name=='mg_recover':
   out=_decrypt(d['name'])
   os.startfile(str(out.parent))
   return dict(message='明文副本已另存到 '+str(out))
  elif name=='mg_open':
   os.startfile(str(_folder({'vault':VAULT,'backup':BACKUPS,'opened':OPENED}[d['which']])))
   return {}
  elif name=='mg_price':
   model=d['model'];v=d['values']
   if model not in ['deepseek-flash','deepseek-v4-pro'] or not isinstance(v,list) or len(v)!=3 or not all(type(x) in (float,int) and math.isfinite(x) and 0<=x<=1e6 for x in v):raise ValueError('请输入非负单价')
   cfg['rates'][model]=v
  else:raise ValueError('未知管理操作')
  _save(cfg)
  return dict(message='已保存系统设置')

if __name__=='__main__':
 import tkinter as tk
 from tkinter.filedialog import askdirectory
 root=tk.Tk();root.withdraw();root.attributes('-topmost',True)
 selected=askdirectory(parent=root,title='选择本机目录',mustexist=True)
 root.destroy()
 print(json.dumps(str(Path(selected)) if selected else ''))
