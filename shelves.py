"""Virtual nested shelves. Membership never changes disk paths or sharing scope."""
import library as lib
import json,uuid
def read():
 rows=lib.rows("select v from prefs where k='shelves.v1'")
 return json.loads(rows[0]['v']) if rows else {}
def act(op,d):
 with lib.lock:
  shelves=read()
  k=d.get('shelf','')
  if op=='shelf_new':
   name=str(d.get('title','')).strip()
   if not name or len(name)>30:raise ValueError('请输入 1 到 30 个字符的栏目名称')
   if k and k not in shelves:raise ValueError('父栏目已删除')
   if any(x['parent']==k and x['title']==name for x in shelves.values()):raise ValueError('已有同名栏目')
   if len(shelves)>=200:raise ValueError('已达到 200 个栏目')
   k2='shelf-'+uuid.uuid4().hex[:16]
   shelves[k2]=dict(title=name,parent=k,ids=[])
   message='已创建 '+name
  elif k not in shelves:raise ValueError('找不到栏目')
  elif op=='shelf_remove':
   if any(x['parent']==k for x in shelves.values()):raise ValueError('请先移除子栏目')
   del shelves[k];message='栏目已移除，文件仍在原学科'
  elif op=='shelf_files':
   ids=d.get('ids',[])
   if not ids or not isinstance(ids,list):raise ValueError('请先选择文件')
   old=shelves[k]['ids']
   if d.get('remove') is True:
    shelves[k]['ids']=[i for i in old if i not in ids];message='已从栏目移除，原文件不变'
   else:
    valid={r['id'] for r in lib.rows('select id from files')}
    if not set(ids)<=valid:raise ValueError('文件已变化')
    shelves[k]['ids']=list(dict.fromkeys(old+ids));message='已加入 '+shelves[k]['title']
  else:raise ValueError('无效操作')
  lib.run("insert or replace into prefs values('shelves.v1',?)",(lib.js(shelves),))
  return dict(message=message)

