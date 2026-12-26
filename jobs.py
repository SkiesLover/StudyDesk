from library import *
import reader,cleanup,lite,ctypes
import itertools
urgent=queue.PriorityQueue()
serial=itertools.count()
queued=set()
trigger=threading.Event();full=threading.Event();quit=threading.Event()
reschedule=threading.Event()
stats={'last':'','scan':'','deep':'','checking':'','warn':''}
def wake(h,deep=False,priority=1):
 with lock:
  if (h,deep) not in queued:
   queued.add((h,deep));urgent.put((priority,next(serial),h,deep))
def throttle():
 # Yield background work during short bursts of high system CPU usage.
 def times():
  a,b,c=[ctypes.c_ulonglong() for _ in range(3)]
  ctypes.windll.kernel32.GetSystemTimes(ctypes.byref(a),ctypes.byref(b),ctypes.byref(c))
  return a.value,b.value+c.value
 a,b=times()
 for _ in range(5):
  if quit.wait(.3):return
  x,y=times()
  if (x-a)>.20*(y-b):return
  a,b=x,y
def worker():
 ctypes.windll.kernel32.SetThreadPriority(ctypes.windll.kernel32.GetCurrentThread(),-1)
 lite.prepare()
 for r in rows("select id from files where read in ('排队中','深读中') order by case when rel like '%.pdf' then 1 when rel like '%.jpg' or rel like '%.png' then 2 else 0 end,added desc"):
  wake(r['id'],priority=5)
 while not quit.is_set():
  try:_,__,h,deep=urgent.get(timeout=1)
  except queue.Empty:continue
  try:
   r=one(h);p=safe(r['rel'])
   if not p.exists() or r['health']=='内容已变更':continue
   def prog(i,n):
    if deep:stats['deep']=f'深读第 {i} / {n} 页'
   if deep:stats['deep']='正在深读 PDF'
   if not deep:throttle()
   texts,n,state=reader.extract(p,deep=deep,progress=prog)
   with db() as c:
    c.execute('insert or replace into texts values(?,?)',(h,js(texts)))
    c.execute("update files set read=?,pages=? where id=?",(state,n,h))
   try:lite.update(h)
   except Exception:logging.exception('index')
  except ValueError as e:
   run('update files set read=? where id=?',(str(e)[:50],h))
  except Exception:
   logging.exception('reader '+h[:8]);run("update files set read='读取失败' where id=?",(h,))
  finally:
   with lock:queued.discard((h,deep))
   if deep:stats['deep']=''
def health():
 ctypes.windll.kernel32.SetThreadPriority(ctypes.windll.kernel32.GetCurrentThread(),-1)
 while not quit.is_set():
  force=full.is_set();full.clear()
  try:
   rr=rows('select id,rel,orig,stamp,health,read from files')
   intentional={a['h'] for a in rows("select h from events where kind='原稿已回收'")}
   updates=[]
   for i,r in enumerate(rr):
    if quit.is_set():return
    if force and i%80==0:throttle()
    if force:stats['checking']=f'校验副本 {i+1} / {len(rr)}'
    try:
     p=safe(r['rel'])
     if not p.is_file():state='副本缺失'
     elif p.stat().st_size==0:state='空文件'
     elif (force or r['health'] in ('待检查','内容已变更','副本缺失','暂时无法读取') or sig(p)!=r['stamp']) and digest(p)!=r['id']:state='内容已变更'
     elif r['id'] not in intentional and not any(Path(s.split(' ▸ ')[0]).is_file() for s in json.loads(r['orig'])):state='来源缺失'
     else:state='正常'
    except Exception:state='暂时无法读取'
    if r['health']!=state:updates.append((state,r['id']))
    if len(updates)>=30:
     with db() as c:c.executemany('update files set health=? where id=?',updates)
     updates=[]
   if updates:
    with db() as c:c.executemany('update files set health=? where id=?',updates)
  except Exception:logging.exception('health')
  finally:stats['checking']=''
  full.wait(300)
def mark(p,stamp,state,h=''):
 run('insert or replace into inputs values(?,?,?,?)',(str(p),stamp,state,h))
IGNORE=re.compile('身份证|[0-9]{17}X')
def ingest(p,stamp,chosen=None):
 if not allowed(p) or IGNORE.search(p.name):mark(p,stamp,'excluded');return
 if p.stat().st_size>1024**3:mark(p,stamp,'large');return
 h=digest(p)
 old=rows('select subject from files where id=?',(h,))
 import intelligence
 sub=old[0]['subject'] if old else chosen or intelligence.learned(p) or classify(p.stem)
 if not sub:
  if re.search('义山杂纂|水云楼词|翠薇雅词|江上.*阅读',p.stem):sub='语文'
  if '库仑定律' in p.stem:sub='物理'
  if 'Dictation' in p.stem:sub='英语'
 if not sub:
  if p.suffix.lower() in ('.pdf','.docx','.pptx','.doc','.txt','.md','.jpg','.jpeg','.png','.webp','.wps'):
   try:
    text=' '.join(t for _,t in reader.extract(p)[0][:3])[:4000]
    if PRIV.search(text[:1250]):mark(p,stamp,'excluded');return
    sub=classify(p.stem,text)
   except ValueError:pass
 if not sub:
  mark(p,stamp,'pending',h);return
 if add(p,h,sub,stamp):wake(h)
 mark(p,stamp,'done',h)
 if sub not in PRIVATE:cleanup.schedule(p,h,stamp)
def watching():return not rows("select 1 from prefs where k='watch' and v='0'")
def scan():
 prev={r['path']:r for r in rows('select path,stamp,state from inputs')}
 batch=[];available=set()
 import management
 management.begin_scan()
 for p in itertools.chain(candidates(),management.extra_candidates()):
  try:
   if str(p) in available or not management.accept(p):continue
   stamp=sig(p);available.add(str(p))
   last=prev.get(str(p))
   if last and last['stamp']==stamp and last['state']!='error':continue
   if not stamp.startswith('0/'):batch.append((p,stamp))
  except OSError:continue
 for n,r in prev.items():
  if r['state']=='pending' and n not in available and not Path(n).exists():run('delete from inputs where path=?',(n,))
 if batch:quit.wait(1.4)
 for i,(p,stamp) in enumerate(batch):
  if quit.is_set():return
  stats['scan']=f'正在整理 {i+1} / {len(batch)}'
  try:
   if sig(p)!=stamp:continue
   ingest(p,stamp)
  except Exception:
   logging.exception('copy input');mark(p,stamp,'error')
 stats['last']=now()[11:]
 stats['warn']=''
INTERVALS=(10,15,30,60,120,300,600,900,1800,3600)
def interval():
 r=rows("select v from prefs where k='scanSeconds'")
 return int(r[0]['v']) if r and str(r[0]['v']) in map(str,INTERVALS) else 30
def request_scan():
 trigger.set();reschedule.set()
def monitor():
 import management
 while not quit.is_set():
  management.daily()
  if watching() or trigger.is_set():
   trigger.clear()
   try:
    stats['scan']='扫描来源中';scan();cleanup.process()
   except Exception:logging.exception('scan');stats['warn']='扫描遇到错误'
   finally:stats['scan']=''
  finished=time.monotonic()
  while not quit.is_set():
   reschedule.clear()
   if trigger.is_set():break
   remaining=finished+interval()-time.monotonic()
   if remaining<=0 or not reschedule.wait(remaining):break
def pending():
 return {hashlib.sha256(r['path'].encode()).hexdigest():r for r in rows("select path,stamp from inputs where state='pending'")}
def start():
 import management
 management.restore_pending()
 ROOT.mkdir(parents=True,exist_ok=True)
 setup();cleanup.setup_clean();lite.build()
 for sub in PRIVATE:safe(f'{SUBJECTS.index(sub)+1:02} {sub}').mkdir(exist_ok=True)
 for target in [worker,monitor,health]:threading.Thread(target=target,daemon=True).start()
def stop():
 quit.set();full.set();request_scan();reader.close()
if __name__=='__main__':
 logging.basicConfig(filename=BASE/'background.log',level=logging.WARNING)
 start()
 while not (BASE/'finish.prepare').exists():
  time.sleep(1)
 stop()


