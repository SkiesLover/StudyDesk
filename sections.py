from library import *
import subprocess
picker_lock=threading.Lock()
def collect(p,sub):
 import jobs
 if sub not in PRIVATE or not p.is_file() or p.resolve()!=p or p.is_relative_to(ROOT) or p.is_symlink() or not p.stat().st_size:raise ValueError('请选择资料库以外的普通文件')
 stamp=sig(p);h=digest(p)
 with lock:
  fresh=add(p,h,sub,stamp)
  jobs.mark(p,stamp,'done',h)
  if fresh:jobs.wake(h)
 return '已导入'+sub if fresh else '此栏目已有相同文件'
def pick(sub):
 if sub not in PRIVATE:raise ValueError('请选择独立资料栏目')
 if not picker_lock.acquire(False):raise ValueError('已有文件选择窗口打开')
 try:
  proc=subprocess.run([str(Path(sys.executable).with_name('python.exe')),str(BASE/'sections.py'),sub],stdout=subprocess.PIPE,stderr=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW)
  if proc.returncode:raise ValueError('无法启动 Windows 文件选择窗口')
  paths=json.loads(proc.stdout.decode('utf8'))
  if not paths:return dict(message='已取消导入')
  ok=dup=0;failed=[]
  for name in paths:
   try:
    msg=collect(Path(name),sub)
    if msg.startswith('已导入'):ok+=1
    else:dup+=1
   except (ValueError,OSError) as e:failed.append(str(e) if isinstance(e,ValueError) else '无法读取文件')
  return dict(message=f'已导入 {ok} 份，重复 {dup} 份，跳过 {len(failed)} 份'+(' · '+failed[0] if failed else ''))
 finally:picker_lock.release()
if __name__=='__main__':
 import tkinter as tk
 from tkinter.filedialog import askopenfilenames
 root=tk.Tk();root.withdraw();root.attributes('-topmost',True)
 names=askopenfilenames(parent=root,title='导入'+sys.argv[1]+' · 复制到本机并保留原件',initialdir=str(DESK),filetypes=[('支持的文件',' '.join('*.'+f for f in sorted(ALLOWED-{'html'})))])
 root.destroy()
 print(json.dumps(list(names)))
