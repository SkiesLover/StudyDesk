"""Electron private UTF-8 JSON lines transport."""
import sys,json,threading,ctypes,base64,queue
from concurrent.futures import ThreadPoolExecutor
out,sys.stdout=sys.stdout.buffer,sys.stderr
import api,jobs,notice,reader,tkinter as tk
test='--test' in sys.argv
incoming=queue.Queue(128)
writing=threading.Lock()

def send(i,**payload):
 line=json.dumps(dict(id=i,**payload),ensure_ascii=False).encode('utf8')+b'\n'
 with writing:
  out.write(line)
  out.flush()

def dispatch(op,d):
 if test and op not in ('state','detail','pending','preview','org_list','org_similar','org_history','mg_report'):
  raise ValueError('只读测试模式')
 if op=='state':
  return dict(api.state(d.get('rev',''),d),notice=notice.enabled(),noticePrefs=notice.preferences())
 if op=='noticePrefs':
  return dict(noticePrefs=notice.configure(d),message='已更新提醒样式')
 if op=='notice':
  on=d.get('enabled')
  if type(on) is not bool:raise ValueError('提醒开关无效')
  notice.toggle(on)
  return dict(notice=on,message='已更新导入提醒')
 if op=='preview':
  path=api.safe(api.one(d['id'])['rel'])
  if path.suffix.lower()!='.pdf':raise ValueError('只能预览 PDF 文件')
  with reader._guard,reader.pdf.open(str(path)) as doc:
   page=min(len(doc),max(1,int(d.get('page') or 1)))
   p=doc[page-1]
   scale=min(1,250/p.rect.width,320/p.rect.height) if d.get('thumb') else min(2,1250/p.rect.width,2200/p.rect.height)
   pix=p.get_pixmap(matrix=reader.pdf.Matrix(scale,scale),colorspace=reader.pdf.csRGB,alpha=False)
   url='data:image/png;base64,'+base64.b64encode(pix.tobytes('png')).decode('ascii')
   return dict(url=url,page=page,total=len(doc))
 return api.act(op,d)

def handle(req):
 try:send(req.get('id'),result=dispatch(req['op'],req.get('data') or {}))
 except Exception as exc:send(req.get('id'),error=str(exc))

def listen():
 try:
  for line in sys.stdin.buffer:
   try:
    req=json.loads(line)
    if not isinstance(req,dict) or not isinstance(req.get('data',{}),dict):raise ValueError('请求格式无效')
    incoming.put(req)
   except ValueError as exc:send(None,error=str(exc))
 finally:incoming.put(None)

def main():
 if not test:
  kernel=ctypes.windll.kernel32
  kernel.CreateMutexW.restype=ctypes.c_void_p
  mutex=kernel.CreateMutexW(None,False,'Local\\YCStudyDeskSource1')
  if not mutex or kernel.GetLastError()==183:sys.exit('资料库后台已在运行')
  ctypes.windll.user32.SetProcessDPIAware()
  jobs.start()
 root=tk.Tk()
 root.withdraw()
 pool=ThreadPoolExecutor(max_workers=4)
 def poll():
  for _ in range(24):
   try:req=incoming.get_nowait()
   except queue.Empty:break
   if req is None:
    root.quit()
    return
   if req.get('op') in ('notice','noticePrefs'):handle(req)
   else:pool.submit(handle,req)
  if not test:notice.pump(root,lambda h:pool.submit(api.act,'reveal',dict(id=h)))
  root.after(30,poll)
 threading.Thread(target=listen,daemon=True).start()
 root.after(0,poll)
 try:root.mainloop()
 finally:
  root.destroy()
  pool.shutdown(wait=True)
  if not test:jobs.stop()

if __name__=='__main__':main()
