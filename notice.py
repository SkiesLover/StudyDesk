"""Native non-activating notices, created exclusively on the Tk UI thread."""
import tkinter as tk, tkinter.font as tf
import json,time,ctypes as C,ctypes.wintypes as W,queue,logging
from PIL import ImageTk,Image,ImageDraw
from library import BASE,rows,run,imported
U=C.windll.user32
def enabled():
 return not rows("select 1 from prefs where k='import_notice' and v='0'")
def toggle(on):
 run("insert or replace into prefs values('import_notice',?)",('1' if on else '0',))
 if not on and active:active.close()
active=None
DEFAULTS=dict(duration=4.4,position='br',privacy=False,motion=True)
def validate(p):
 if not isinstance(p,dict) or p.get('duration') not in (3,4.4,7,10) or p.get('position') not in ('br','bl','tr','tl') or any(type(p.get(k)) is not bool for k in ('privacy','motion')):
  raise ValueError('提醒设置无效')
 return {k:p[k] for k in DEFAULTS}
def preferences():
 r=rows("select v from prefs where k='noticePrefs'")
 try:return validate(json.loads(r[0]['v'])) if r else DEFAULTS.copy()
 except (TypeError,ValueError):return DEFAULTS.copy()
def configure(p):
 cfg=validate(p)
 run("insert or replace into prefs values('noticePrefs',?)",(json.dumps(cfg),))
 if active:active.apply(cfg)
 return cfg
def pump(root,callback):
 global active
 if imported.empty():return
 batch=[]
 while not imported.empty():
  try:batch.append(imported.get_nowait())
  except queue.Empty:break
 if not batch or not enabled():return
 try:
  if active is not None and active.win.winfo_exists():
   active.merge(batch)
  else:active=Notice(root,callback,batch)
 except Exception:logging.exception('import notice')
class Notice:
 def __init__(self,root,callback,batch):
  self.cb=callback;self.total=0;self.hover=False
  root.update_idletasks()
  w=self.win=tk.Toplevel(root);w.withdraw();w.overrideredirect(True)

  w.attributes('-disabled',True)
  import base64,io
  try:
   file=BASE/'branding'/'brand.json'
   self.style=json.loads((file if file.exists() else BASE/'brand-defaults.json').read_text(encoding='utf8'))
   image=self.style.get('logo') or self.style.get('symbol')
   logo=Image.open(io.BytesIO(base64.b64decode(image.split(',')[1]))) if image else Image.open(BASE/'YC-Library256.png')
  except Exception:self.style={};logo=Image.open(BASE/'YC-Library256.png')
  w.title(self.style.get('product','资料库')+' · 导入提醒')
  w.configure(bg='#010103');w.attributes('-toolwindow',True,'-topmost',True,'-transparentcolor','#010103','-alpha',0.0)
  self.width=392;self.height=118
  self.position(preferences())
  w.geometry(f'{self.width}x{self.height}+{self.x}+{self.y}')
  c=self.c=tk.Canvas(w,bg='#010103',highlightthickness=0,cursor='hand2');c.pack(fill='both',expand=True)
  img=Image.new('RGB',(392,118),'#010103');g=ImageDraw.Draw(img)
  g.rounded_rectangle((0,0,391,117),15,fill='#202020',outline='#494949')
  g.line((18,105,373,105),fill='#404040',width=2)
  self.back=ImageTk.PhotoImage(img);c.create_image(0,0,image=self.back,anchor='nw')
  self.logo=ImageTk.PhotoImage(logo.resize((46,46),Image.Resampling.LANCZOS))
  c.create_image(38,46,image=self.logo)
  c.create_oval(41,49,65,73,fill='#202020',outline='')
  c.create_text(76,24,text=self.style.get('product','资料库')[:21],font=('Microsoft YaHei UI',-12),anchor='w',fill='#b3b2ae')
  c.create_text(367,22,text='×',font=('Segoe UI',-20),fill='#b3b2ae')
  self.font=tf.Font(family='Microsoft YaHei UI',size=-15,weight='bold')
  self.title=c.create_text(76,51,text='',anchor='w',fill='#faf8f2',font=self.font)
  self.sub=c.create_text(76,78,text='',anchor='w',fill='#b3b2ae',font=('Microsoft YaHei UI',-12))
  self.ring=c.create_arc(44,52,62,70,outline='#faf8f2',width=2,start=90,extent=1,style='arc')
  self.tick=c.create_line(49,61,49,61,fill='#faf8f2',width=2,capstyle='round',joinstyle='round')
  self.bar=c.create_line(18,105,373,105,fill='#d1cfc9',width=2)
  c.bind('<ButtonRelease-1>',self.click);c.bind('<Enter>',self.enter);c.bind('<Leave>',self.leave)
  w.withdraw();w.update_idletasks();self.hwnd=U.GetParent(w.winfo_id())
  U.SetWindowLongW(self.hwnd,-20,U.GetWindowLongW(self.hwnd,-20)|0x08000080)
  self.merge(batch);self.start=time.monotonic()
  U.ShowWindow(self.hwnd,4);U.EnableWindow(self.hwnd,True)
  U.SetWindowLongW(self.hwnd,-20,U.GetWindowLongW(self.hwnd,-20)|0x08000080)
  self.animate()
 def position(self,cfg):
  self.cfg=cfg
  rc=W.RECT();U.SystemParametersInfoW(48,0,C.byref(rc),0)
  self.dx=1 if cfg['position'][1]=='r' else -1
  self.dy=1 if cfg['position'][0]=='b' else -1
  self.x=(rc.right or self.win.winfo_screenwidth())-self.width-19 if self.dx==1 else rc.left+19
  self.y=(rc.bottom or self.win.winfo_screenheight())-self.height-18 if self.dy==1 else rc.top+18
 def apply(self,cfg):
  self.position(cfg)
  self.merge([])
  U.SetWindowPos(self.hwnd,-1,self.x,self.y,0,0,0x11)
 def merge(self,batch):
  if batch:self.total+=len(batch);self.h,self.name,self.subject=batch[-1]
  name,sub=self.name,self.subject
  prefix=self.style.get('notice','已导入')+'  ';end=f'   等 {self.total} 份' if self.total>1 else ''
  text=prefix+name+end
  if self.font.measure(text)>296:
   tail='…'+name[-8:]+end
   while name and self.font.measure(prefix+name+tail)>296:name=name[:-1]
   text=prefix+name+tail
  if self.cfg['privacy']:text=prefix+f'{self.total} 份资料';sub='资料库'
  self.c.itemconfigure(self.title,text=text)
  self.c.itemconfigure(self.sub,text=sub+'   ·   '+('定位最新文件' if self.total>1 else '打开所在文件夹')+'  ↗')
  self.until=time.monotonic()+self.cfg['duration']
  if self.hover:self.paused=time.monotonic()
 def enter(self,e):self.hover=True;self.paused=time.monotonic()
 def leave(self,e):self.hover=False;self.until+=time.monotonic()-getattr(self,"paused",time.monotonic())
 def click(self,e):
  self.close()
  if not (e.x>338 and e.y<44):self.cb(self.h)
 def close(self):
  global active
  if active is self:active=None
  self.win.destroy()
 def animate(self):
  now=time.monotonic();t=now-self.start;remain=self.until-(self.paused if self.hover else now)
  if remain<=0 and not self.hover:self.close();return
  a=min(1,t/.34);a=1-(1-a)**3
  b=1 if self.hover else min(1,remain/.32)
  if not self.cfg['motion']:a=b=t=1
  self.win.attributes('-alpha',a*b)
  U.SetWindowPos(self.hwnd,-1,self.x+self.dx*int(48*(1-a)),self.y+self.dy*int(16*(1-b)),0,0,0x11)
  self.c.itemconfig(self.ring,extent=-359.8*min(1,t/.52))
  f=max(0,min(1,(t-.2)/.27))
  self.c.coords(self.tick,49,61,49+3*min(1,3*f),61+3*min(1,3*f),49+3*min(1,3*f)+5*max(0,1.5*f-.5),61+3*min(1,3*f)-6*max(0,1.5*f-.5))
  self.c.coords(self.bar,18,105,18+355*max(0,min(1,remain/self.cfg['duration'] if self.cfg['motion'] else 1)),105)
  self.win.after(28 if t<.6 or b<1 else 86,self.animate)
