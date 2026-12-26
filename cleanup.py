"""Only newly archived files are eligible. Recycle through Windows Shell."""
from library import *
import ctypes as C
import ctypes.wintypes as W
SOURCES=['桌面','微信','ChatGPT']
def setup_clean():
 with db() as c:
  c.execute("""create table if not exists cleanup(path text primary key collate nocase,h text,stamp text,identity text,due real,stage text,note text,at text)""")
  c.execute("insert or ignore into prefs values('clean_since',?)",(str(time.time()),))
def active():
 return [s for s in SOURCES if not rows('select 1 from prefs where k=? and v=?',('clean_'+s,'0'))]
def config():
 return dict(enabled=active(),waiting=rows("select count(*) n from cleanup where stage='wait'")[0]['n'],last=[dict(name=Path(r['path']).name,source=source(r['path']),at=r['at'],note=r['note']) for r in rows("select * from cleanup order by at desc limit 12")])
def toggle(s,on):
 if s not in SOURCES or type(on)!=bool:raise ValueError('请选择来源')
 with lock,db() as c:
  c.execute("insert or replace into prefs values(?,?)",('clean_'+s,'1' if on else '0'))
  if not on:
   for (p,) in c.execute("select path from cleanup where stage='wait'").fetchall():
    if source(p)==s:c.execute("update cleanup set stage='skip',note='已取消，保留原稿',at=? where path=?",(now(),p))
def eligible(p):
 if __import__("management").custom(p):return False
 if not p.is_file() or not allowed(p) or p.resolve()!=p or p.is_symlink():return False
 if p.is_relative_to(ROOT) or p.is_relative_to(DESK/'其他资料') or p.is_relative_to(DESK/'快捷'):return False
 if not (p.is_relative_to(DESK) or p.is_relative_to(WX/'file') or ((p.is_relative_to(GPT) or p.is_relative_to(CODEX)) and any(n.lower() in ('output','outputs') for n in p.parts))):return False
 st=p.stat()
 return st.st_nlink==1 and st.st_size>0 and not st.st_file_attributes & (1|2|4|1024|4096) and len(str(p))<250
def identity(p):
 st=p.stat();return f'{st.st_dev}:{st.st_ino}:{st.st_ctime_ns}'
def schedule(p,h,stamp):
 with lock:
  if __import__('organize').trashed(h):return
  if source(p) not in active() or not eligible(p):return
  if p.stat().st_ctime<float(rows("select v from prefs where k='clean_since'")[0]['v']):return
  if sig(p)!=stamp or rows('select 1 from cleanup where path=? and h=?',(str(p),h)):return
  run("insert or replace into cleanup values(?,?,?,?,?,'wait','等待二次校验',?)",(str(p),h,stamp,identity(p),time.time()+60,now()))
def recycle(p):
 # IFileOperation / FOFX_RECYCLEONDELETE, never retry by permanently deleting.
 from uuid import UUID
 ptr=C.c_void_p;hr=C.c_long;ole=C.OleDLL('ole32');shell=C.OleDLL('shell32')
 def guid(s):return C.create_string_buffer(UUID(s).bytes_le)
 def invoke(obj,index,types,*args):
  vtbl=C.cast(obj,C.POINTER(C.POINTER(ptr))).contents
  rc=C.WINFUNCTYPE(hr,ptr,*types)(vtbl[index])(obj,*args)
  if rc<0:raise OSError('Windows 回收站不可用')
 op=ptr();item=ptr()
 ole.CoInitializeEx(None,2)
 try:
  ole.CoCreateInstance(guid('3ad05575-8857-4850-9277-11b85bdb8e09'),None,1,guid('947aab5f-0a5c-4c13-b4d6-4bf7836fc9f8'),C.byref(op))
  shell.SHCreateItemFromParsingName(C.c_wchar_p(str(p)),None,guid('43826d1e-e718-42ee-bc55-a1e261c37bfe'),C.byref(item))
  invoke(op,5,[W.DWORD],0x00080000|0x40|0x04|0x10|0x400|0x00100000)
  invoke(op,18,[ptr,ptr],item,None)
  invoke(op,21,[])
  aborted=W.BOOL();invoke(op,22,[ptr],C.byref(aborted))
  if aborted.value or p.exists():raise OSError('未能回收')
 finally:
  for obj in (item,op):
   if obj:invoke(obj,2,[])
  ole.CoUninitialize()
def shared_read(path,share):
 k=C.WinDLL('kernel32',use_last_error=True)
 fn=k.CreateFileW;fn.restype=C.c_void_p
 handle=fn(C.c_wchar_p(str(path)),0x80000000,share,None,3,0,None)
 if handle in (None,C.c_void_p(-1).value):raise OSError('占用中')
 return handle
@contextmanager
def guard(path,share):
 h=shared_read(path,share)
 try:yield
 finally:C.windll.kernel32.CloseHandle(C.c_void_p(h))
def clean_one(r):
 p=Path(r['path']);h=r['h']
 if source(p) not in active() or not eligible(p) or sig(p)!=r['stamp'] or identity(p)!=r['identity']:return '原稿有变动，跳过'
 import organize
 if organize.trashed(h):return '已在资料库回收站，保留原稿'
 file=one(h);dest=safe(file['rel'])
 if file['subject'] in PRIVATE:return '专栏原件保留'
 if str(p) not in json.loads(file['orig']) or not dest.is_file() or p.samefile(dest):return '未确认独立副本，跳过'
 if any(w in file['read'] for w in ['损坏','无法读取','读取失败','加密','异常','无法解析']):return '副本解析异常，跳过'
 if file['read']=='排队中':return None
 with guard(dest,1),guard(p,5):
  if digest(dest)!=h or digest(p)!=h or identity(p)!=r['identity']:return '内容不一致，跳过'
  recycle(p)
 return '已移入回收站'
def process():
 for r in rows("select * from cleanup where stage='wait' and due<=?",(time.time(),)):
  with lock:
   try:note=clean_one(r)
   except Exception:note='文件占用或回收失败，请核对原稿'
   if note is None:continue
   ok=note=='已移入回收站'
   with db() as c:
    c.execute('update cleanup set stage=?,note=?,at=? where path=?',('done' if ok else 'skip',note,now(),r['path']))
    if ok:c.execute('insert into events values(?,?,?,?)',(now(),r['h'],'原稿已回收',r['path']))
