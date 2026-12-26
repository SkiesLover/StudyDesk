"""Current-user login launch preference for YC Study Desk."""
from pathlib import Path
import sys,winreg
KEY=r'Software\Microsoft\Windows\CurrentVersion\Run'
NAME='YCStudyDeskSource'
EXE=Path(__file__).resolve().with_name('YCStudyDesk.exe')
SCRIPT=EXE.with_name('bridge.py')
CMD=f'"{EXE}" --background'
def current():
 try:
  with winreg.OpenKey(winreg.HKEY_CURRENT_USER,KEY) as k:return winreg.QueryValueEx(k,NAME)[0]
 except FileNotFoundError:return ''
def enabled():return current()==CMD
def set_enabled(flag):
 if type(flag)!=bool:raise ValueError('无效的启动选项')
 if current() not in ('',CMD):raise ValueError('已存在同名启动项，未覆盖')
 if flag==enabled():return
 if flag and not (EXE.is_file() and SCRIPT.is_file()):raise ValueError('未找到服务程序')
 with winreg.OpenKey(winreg.HKEY_CURRENT_USER,KEY,0,winreg.KEY_SET_VALUE) as k:
  if flag:winreg.SetValueEx(k,NAME,0,winreg.REG_SZ,CMD)
  else:winreg.DeleteValue(k,NAME)
 if enabled()!=flag:raise ValueError('开机设置未生效')
