from library import *
import brain,jobs,subprocess,cleanup,login_pref,sections
def rec(r):
 p=Path(r['rel']);health=r['health']
 if health=='正常' and any(t in r['read'] for t in ('无法解析','无法读取','损坏','结构异常','读取失败','已加密')):health='解析异常'
 return dict(id=r['id'],name=p.name,subject=r['subject'],folder=str(p.parent),sources=sorted(set(map(source,json.loads(r['orig'])))),ext=p.suffix[1:].lower(),size=r['size'],added=r['added'],health=health,read=r['read'],pages=r['pages'])
def info(h):
 r=one(h);t=rows('select body from texts where id=?',(h,))
 item=rec(r);item['texts']=json.loads(t[0]['body']) if t else []
 return item
import lite
_cache={}
_version=None
_cachelock=threading.RLock()
def metadata():
 global _version
 with _cachelock:
  if _version is None:_version=sqlite3.connect(DB,check_same_thread=False)
  ver=(_version.execute('pragma data_version').fetchone()[0],now()[:10],(BASE/'deepseek.json').stat().st_mtime_ns if (BASE/'deepseek.json').exists() else 0)
  if ver!=_cache.get('ver'):
   items=[rec(r) for r in rows('select * from files order by added desc,rel')]
   import organize,shelves
   flags=organize.flags()
   groups=shelves.read()
   hidden=set(flags['trash'])
   items=[r for r in items if r['id'] not in hidden]
   byid={r['id']:r for r in items}
   for key in ('favorite','pin','recent'):flags[key]=[i for i in flags[key] if i in byid]
   counts=Counter(r['subject'] for r in items)
   counts.update({key:len(flags[key]) for key in ('favorite','pin','recent')})
   counts.update({key:sum(i in byid for i in group['ids']) for key,group in groups.items()})
   health=Counter(r['health'] for r in items)
   errors=len(items)-health['正常']-health['待检查']
   counts.update(all=len(items),today=sum(x['added'][:10]==ver[1] for x in items),health=errors)
   data=dict(autostart=login_pref.enabled(),cleanup=cleanup.config(),settings=brain.settings(),today=ver[1],subjects=SUBJECTS,counts=counts,healthCounts={'全部':len(items),**health},types=sorted(set(x['ext'] for x in items)))
   data.update(flags=flags,shelves=groups,desk={k:[byid[i] for i in flags[k][:6]] for k in ('favorite','recent','pin')})
   st=dict(watch=jobs.watching(),indexed=sum(r['read']!='排队中' for r in items),checked=len(items)-health['待检查'],errors=errors,pending=len(jobs.pending()))
   _cache.update(ver=ver,stamp=uuid.uuid4().hex[:12],items=items,data=data,st=st,err=rows("select count(*) n from inputs where state in ('error','large')")[0]['n'])
  return _cache.copy()
def state(rev,q=None):
 c=metadata();st=c['st'].copy()
 st.update(scanSeconds=jobs.interval(),scan=jobs.stats['deep'] or jobs.stats['scan'] or jobs.stats['checking'] or jobs.stats['warn'] or '空闲',last=jobs.stats['last'])
 if c['err']:st['scan']=str(c['err'])+' 个文件待重试或超过 1 GB'
 if rev==c['stamp']:return dict(same=True,status=st)
 data=dict(c['data'],rev=c['stamp'],status=st)
 a=c['items']
 if q and 'page' in q:
  v=q.get('view','all');sub=q.get('health','全部')
  if v in ('favorite','pin','recent'):
   order={h:i for i,h in enumerate(data['flags'][v])}
   a=sorted([r for r in a if r['id'] in order],key=lambda r:order[r['id']])
  if v.startswith('shelf-'):
   ids=set(data['shelves'].get(v,{}).get('ids',[]));a=[r for r in a if r['id'] in ids]
  if v in SUBJECTS:a=[r for r in a if r['subject']==v]
  if v=='today':a=[r for r in a if r['added'][:10]==data['today']]
  if v=='health' and sub!='全部':a=[r for r in a if r['health']==sub]
  if q.get('src'):a=[r for r in a if q['src'] in r['sources']]
  if q.get('type'):a=[r for r in a if q['type']==r['ext']]
  def norm(x):return re.sub(r'unit\s*(\d+)',r'unit\1',x.lower())
  for t in norm(q.get('q','')[:180]).split():a=[r for r in a if t in norm(' '.join([r[k] for k in ('name','subject','folder','added','ext')]))]
  if q.get('sort')=='size':a=sorted(a,key=lambda r:-r['size'])
  if q.get('sort')=='name':a=sorted(a,key=lambda r:r['name'].lower().encode('gb18030','replace'))
  if v not in ('recent','pin') and data['flags']['pin']:
   pinned=set(data['flags']['pin']);a=sorted(a,key=lambda r:r['id'] not in pinned)
  size=q.get('pageSize',30)
  if type(size) is not int or size not in (15,30,50,100):size=30
  n=max(1,min(int(q['page']),max(1,(len(a)+size-1)//size)))
  data.update(total=len(a),page=n,pageSize=size)
  a=a[size*(n-1):size*n]
 return dict(data,items=a)
def talk(d):
 q=d.get('q');history=d.get('history',[])
 if not isinstance(q,str) or not q.strip() or len(q)>1200:raise ValueError('请输入 1 至 1200 字的描述')
 if not isinstance(history,list):history=[]
 local=d.get('local',False);instructions=d.get('instructions','')
 if type(local) is not bool:raise ValueError('无效的检索模式')
 if not isinstance(instructions,str) or len(instructions)>300:raise ValueError('查找偏好最多 300 字')
 match=lite.lookup()
 scope=d.get('scope','')
 catalog=[a for a in metadata()['items'] if (a['subject']==scope if scope in PRIVATE else a['subject'] not in PRIVATE)]
 corpus=[dict(a,idx=lite.Body(a['id'],match)) for a in catalog if a['health'] not in ('副本缺失','空文件','内容已变更')]
 ans=brain.chat(q,history[-4:],corpus,local=local or scope in PRIVATE,instructions=instructions)
 by={r['id']:r for r in catalog}
 for hit in ans['hits']:hit['item']=by[hit['id']]
 return ans
def act(name,d):
 if name.startswith('org_'):
  import organize
  return organize.act(name,d)
 if name.startswith('ai_'):
  import intelligence
  return intelligence.act(name,d)
 if name.startswith('mg_'):
  import management
  return management.act(name,d)
 if name.startswith('shelf_'):
  import shelves
  return shelves.act(name,d)
 h=d.get('id','')
 if not isinstance(h,str):raise ValueError('无效的文件编号')
 if name=='reclassify':return reclassify(h,d.get('previous'),d.get('subject'),d.get('confirmed'))
 if name=='autostart':
  login_pref.set_enabled(d.get('enabled'))
  with _cachelock:_cache.clear()
  return dict(message='已开启登录自启' if login_pref.enabled() else '已关闭登录自启')
 if name=='pick':return sections.pick(d.get('subject'))
 if name=='chat':return talk(d)
 if name=='scan':
  jobs.request_scan();return dict(message='正在检查桌面、微信和 ChatGPT 输出')
 if name=='check':
  jobs.full.set();return dict(message='已开始逐份校验副本和来源')
 if name=='scanSeconds':
  seconds=d.get('seconds')
  if type(seconds) is not int or seconds not in jobs.INTERVALS:raise ValueError('不支持的整理间隔')
  run("insert or replace into prefs values('scanSeconds',?)",(str(seconds),))
  jobs.reschedule.set()
  return dict(message='已更新自动整理间隔')
 if name=='watch':
  on=d.get('enabled') is True
  run("insert or replace into prefs values('watch',?)",('1' if on else '0',))
  if on:jobs.request_scan()
  return dict(message='已开启实时整理' if on else '已暂停监测')
 if name=='cleanup':
  cleanup.toggle(d.get('source'),d.get('enabled'))
  return dict(message='已更新原稿清理设置')
 if name=='settings':
  brain.configure(key=d.get('key',''),share=d.get('share',False),model=d.get('model','deepseek-flash'),clear=d.get('clear',False))
  return dict(message='设置已保存在本机')
 if name=='test':return dict(message=brain.test() or '连接成功')
 if name in ('pending','reject','restore'):
  rejected=name=='restore' or (name=='pending' and d.get('rejected') is True)
  state='rejected' if rejected else 'pending'
  found=rows('select path,stamp from inputs where state=? order by rowid desc',(state,))
  by_id={hashlib.sha256(r['path'].encode()).hexdigest():r for r in found}
  if name=='pending':
   return dict(items=[dict(id=i,name=Path(r['path']).name,source=source(r['path']),stamp=r['stamp'],rejected=rejected) for i,r in by_id.items()])
  ent=by_id.get(h)
  if not ent or d.get('stamp')!=ent['stamp']:raise ValueError('记录已变化，请刷新列表')
  p=Path(ent['path'])
  if not p.is_file() or p.is_symlink() or sig(p)!=ent['stamp']:raise ValueError('原稿已移动或修改，请重新扫描')
  with db() as c:
   changed=c.execute('update inputs set state=? where path=? and state=? and stamp=?',('pending' if rejected else 'rejected',str(p),state,ent['stamp']))
   if changed.rowcount!=1:raise ValueError('已处理，请刷新列表')
  return dict(message='已恢复至待分类' if rejected else '已拒绝收录，原稿已保留')
 if name=='collect':
  ent=jobs.pending().get(h);sub=d.get('subject')
  if not ent or sub not in SUBJECTS:raise ValueError('请刷新列表并选择学科')
  p=Path(ent['path'])
  if not p.is_file() or sig(p)!=ent['stamp'] or p.is_symlink() or p.resolve()!=p:raise ValueError('来源已变化，请重新扫描')
  if sub in PRIVATE:return dict(message=sections.collect(p,sub))
  jobs.ingest(p,ent['stamp'],sub);return dict(message='已收录到'+sub)
 r=one(h);p=safe(r['rel'])
 if name=='detail':
  it=info(h)
  return dict(path=str(p),orig=json.loads(r['orig']),text='\n'.join('第 '+str(n)+' 页  '+t[:700] for n,t in it['texts'][:3]),previous=r['previous'])
 if name=='suggest':
  if r['subject'] in PRIVATE:raise ValueError('专栏资料仅支持本机手动改名')
  it=info(h)
  if not it['texts'] and it['read']=='排队中':jobs.wake(h,True,0);raise ValueError('正在优先读取该文件，请稍后再试')
  result=brain.suggest(it);result['name']=clean(result['name']);return result
 if name in ('rename','undo'):
  if name=='rename' and not d.get('name'):raise ValueError('请填写新名称')
  n=rename(h,None if name=='undo' else d.get('name'))
  return dict(message='副本已改名为 '+n)
 if not p.is_file():raise ValueError('找不到副本，请检查文件状态')
 if name=='deep':
  jobs.wake(h,True,0);return dict(message='已加入深读队列，扫描版最多识别 50 页')
 if name=='open':
  if p.suffix.lower() in ['.html','.md']:subprocess.Popen(['explorer.exe','/select,',str(p)])
  elif p.suffix.lower()[1:] in ALLOWED:os.startfile(str(p))
  else:raise ValueError('不支持打开此格式')
  return dict(message='已在系统中打开')
 if name=='reveal':
  subprocess.Popen(['explorer.exe','/select,',str(p)]);return dict(message='已定位到副本')
 raise ValueError('不支持的操作')

