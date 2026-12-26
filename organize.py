"""Local library organization. Removing from view never removes a source or copy."""
import json,re,time,zlib
from pathlib import Path
from collections import defaultdict,Counter
import library as lib

KINDS={'trash':('恢复收录','移入资料库回收站'),'favorite':('取消收藏','收藏'),'pin':('取消置顶','置顶')}
LABELS={v:(k,bool(i)) for k,pair in KINDS.items() for i,v in enumerate(pair)}
def key(kind,h):return 'org:'+kind+':'+h
def flags():
 out={k:[] for k in (*KINDS,'recent')}
 for r in lib.rows("select k from prefs where k glob 'org:*' order by v desc"):
  _,k,h=r['k'].split(':',2)
  if k in out:out[k].append(h)
 out['recent']=out['recent'][:40]
 return out
def trashed(h):return bool(lib.rows('select 1 from prefs where k=?',(key('trash',h),)))

def flag(h,kind,on):
 if kind not in (*KINDS,'recent') or type(on)!=bool:raise ValueError('无效操作')
 with lib.lock:
  lib.one(h)
  if kind!='trash' and trashed(h):raise ValueError('请先恢复资料')
  k=key(kind,h)
  with lib.db() as c:
   exists=bool(c.execute('select 1 from prefs where k=?',(k,)).fetchone())
   if exists==on and kind!='recent':return False
   if on:c.execute('insert or replace into prefs values(?,?)',(k,str(time.time_ns())))
   else:c.execute('delete from prefs where k=?',(k,))
   if kind=='recent':
    c.execute("delete from prefs where k in (select k from prefs where k glob 'org:recent:*' order by v desc limit -1 offset 40)")
   else:
    if kind=='trash' and on:
     c.execute("delete from prefs where k=?",(key('recent',h),))
     c.execute("update cleanup set stage='skip',note='资料已移入资料库回收站，保留原稿',at=? where h=? and stage='wait'",(lib.now(),h))
    c.execute('insert into events values(?,?,?,?)',(lib.now(),h,KINDS[kind][int(on)],''))
  return True

def history():
 rows=lib.rows("select e.rowid as seq,e.h,e.t,e.kind,e.note,f.rel,f.subject from events e join files f on f.id=e.h order by e.rowid desc limit 500")
 seen=set();out=[];hidden=set(flags()['trash'])
 for r in rows:
  k=r['kind'];h=r['h'];a=b=''
  if k in ('更改学科','改名'):
   try:a,b,*_=json.loads(r['note'])
   except (TypeError,ValueError):continue
  group=LABELS[k][0] if k in LABELS else 'file'
  allowed=(k in LABELS or k in ('更改学科','改名')) and (h,group) not in seen and (group=='trash' or h not in hidden)
  out.append(dict(seq=r['seq'],id=h,name=Path(r['rel']).name,kind=k,time=r['t'],undo=allowed,detail=f'{a} → {b}' if a else '',leaving=k=='更改学科' and b in lib.PRIVATE and a not in lib.PRIVATE))
  seen.add((h,group))
 return out

def undo(seq,confirmed):
 with lib.lock:
  item=next((e for e in history() if e['seq']==seq and e['undo']),None)
  if not item:raise ValueError('记录已变更，请重新打开操作历史')
  h=item['id'];kind=item['kind']
  if kind in LABELS:
   keyname,on=LABELS[kind];flag(h,keyname,not on)
  else:
   if trashed(h):raise ValueError('请先恢复副本')
   r=lib.one(h)
   note=json.loads(lib.rows('select note from events where rowid=?',(seq,))[0]['note'])
   if kind=='改名':
    if Path(r['rel']).name!=note[1] or r['previous']!=note[0]:raise ValueError('名称已变化')
    lib.rename(h)
   else:
    old,new,oldpath,newpath=note
    if old not in lib.SUBJECTS or new!=r['subject'] or r['rel']!=newpath:raise ValueError('副本位置已变化')
    if item['leaving'] and confirmed is not True:raise ValueError('请先确认共享范围')
    src=lib.safe(newpath);dest=lib.safe(oldpath)
    if not src.is_file() or lib.digest(src)!=h:raise ValueError('副本缺失或已变化')
    if dest.exists() or lib.rows('select 1 from files where rel=?',(oldpath,)):raise ValueError('原位置已有同名文件，未覆盖')
    dest.parent.mkdir(parents=True,exist_ok=True);src.rename(dest)
    try:
     with lib.db() as c:
      c.execute('update files set rel=?,subject=?,stamp=? where id=?',(oldpath,old,lib.sig(dest),h))
      c.execute('insert into events values(?,?,?,?)',(lib.now(),h,kind,lib.js([new,old,newpath,oldpath])))
      if old in lib.PRIVATE:c.execute("update cleanup set stage='skip',note='独立资料保留原稿',at=? where h=? and stage='wait'",(lib.now(),h))
    except Exception:dest.rename(src);raise
 return dict(message='已撤销「'+kind+'」')

def similar():
 # Inverted index of sampled four-character shingles. Frequent boilerplate has a bounded posting list.
 index=defaultdict(list);titles=defaultdict(list);result=[];skip=set(flags()['trash'])
 norm=lambda s:re.sub(r'[\W_]+','',s.casefold())
 with lib.db() as c:
  for r in c.execute('select f.id,f.rel,f.subject,substr(n.body,1,3000) body from files f left join normdocs n on n.id=f.id order by f.added desc'):
   if r['id'] in skip:continue
   name=Path(r['rel']).name;scope=r['subject'] if r['subject'] in lib.PRIVATE else 'public'
   title=norm(re.sub(r'(?:副本|复印件|copy|[（(](?:版本)?\d+[)）])','',Path(name).stem,flags=re.I))
   body=norm(r['body'] or '')
   tokens={body[i:i+4] for i in range(len(body)-3) if zlib.crc32(body[i:i+4].encode('utf8'))%8==0} if len(body)>=90 else set()
   current=(r['id'],name,r['subject'],len(tokens))
   same=titles[(scope,title)] if len(title)>=4 else []
   votes=Counter()
   for token in tokens:
    hits=index[(scope,token)]
    if len(hits)<40:votes.update(hits);hits.append(current)
   for other in set(same[-4:])|{x for x,_ in votes.most_common(4)}:
    score=round(200*votes[other]/max(1,len(tokens)+other[3]))
    if other in same or (score>=68 and votes[other]>=10):
     result.append(dict(a=current[:3],b=other[:3],score=score if votes[other]>=10 else 0))
   if len(title)>=4:same.append(current)
 result.sort(key=lambda x:-x['score'])
 import api
 pairs=result[:120]
 ids={pair[k][0] for pair in pairs for k in ('a','b')}
 if ids:
  data={x['id']:api.rec(x) for x in lib.rows('select * from files where id in ('+','.join('?' for _ in ids)+')',tuple(ids))}
  for pair in pairs:
   for k in ('a','b'):pair[k]=data[pair[k][0]]
 return dict(items=pairs,total=len(result))

def batch(d):
 items=d.get('items');op=d.get('op')
 if not isinstance(items,list) or not 1<=len(items)<=500:raise ValueError('每次可处理 1 至 500 份')
 if op not in ('move','rename','trash','restore','favorite','pin'):raise ValueError('请选择操作')
 failures=[];done=0;seen=set()
 for x in items:
  h=x['id']
  if h in seen:continue
  seen.add(h)
  try:
   with lib.lock:
    r=lib.one(h)
    if Path(r['rel']).name!=x['name'] or r['subject']!=x['subject']:raise ValueError('信息已变化，请刷新')
    if trashed(h) and op!='restore':raise ValueError('已移入资料库回收站')
    if op=='move':lib.reclassify(h,x['subject'],d.get('subject'),d.get('confirmed'))
    elif op=='rename':
     name=x['target']
     if not name.strip() or len(name)>95:raise ValueError('名称长度应为 1 至 95 字')
     lib.rename(h,name+Path(r['rel']).suffix)
    else:flag(h,'trash' if op=='restore' else op,op!='restore')
    done+=1
  except Exception as exc:failures.append(x['name']+' · '+str(exc))
 return dict(message=f'完成 {done} 份，跳过 {len(failures)} 份',failures=failures)

def act(name,d):
 h=d.get('id')
 if name=='org_flag':
  if d.get('kind') not in ('pin','favorite'):raise ValueError('标记类型无效')
  flag(h,d['kind'],d.get('enabled'));return {}
 if name=='org_recent':flag(h,'recent',True);return {}
 if name in ('org_trash','org_restore'):
  on=name=='org_trash';flag(h,'trash',on);return dict(message='已移入资料库回收站，副本仍保留在磁盘' if on else '已恢复收录')
 if name=='org_history':return dict(items=history())
 if name=='org_undo':return undo(d.get('seq'),d.get('confirmed'))
 if name=='org_similar':return similar()
 if name=='org_list':
  import api
  return dict(items=[api.rec(x) for x in lib.rows("select f.* from files f join prefs p on p.k='org:trash:'||f.id order by p.v desc")])
 if name=='org_batch':return batch(d)
 raise ValueError('不支持此操作')
