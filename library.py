"""YC local library. Nothing here edits an input file."""
import os,sys,re,json,sqlite3,time,threading,hashlib,shutil,queue,logging,uuid
from pathlib import Path
from contextlib import contextmanager
from datetime import datetime
from collections import Counter
BASE=Path(__file__).resolve().parent
HOME=Path.home()
DESK=HOME/'Desktop'
ROOT=DESK/'学习资料（按学科整理）-Source'
def source_path(key,default):
 return Path(os.environ.get(key) or default).expanduser().resolve()
WX=source_path('YC_WECHAT_MSG',HOME/'Documents'/'xwechat_files'/'msg')
GPT=source_path('YC_GPT_OUTPUT',HOME/'Documents'/'ChatGPT')
CODEX=HOME/'Documents'/'Codex'
DB=BASE/'catalog.sqlite'
SUBJECTS='语文 数学 英语 物理 化学 生物 政治 历史 地理 音乐 综合资料 升学与选科 学习安排与通知'.split()
PRIVATE=["店铺资料","个人资料"]
SUBJECTS+=PRIVATE
ALLOWED=set('pdf doc docx xls xlsx ppt pptx txt md html jpg jpeg png webp mp3 wps rar zip'.split())
PRIV=re.compile(r'身份证|毕业证|结婚证|户口|合同|账单|保险单|保单|收据|付款|报价单|签[到退]|缴费|费用表|银行卡|工资|收入|还款|借款|结算|询价|密码|账号|征信|健康码|病历|名单|成绩单|登记表|学生信息|投资协议|电子发票|个人简历|申请表|护照|财务|缴款|承诺书|座位表|通讯录|准考证打印|(?<!\d)\d{17}[\dXx]|(?<!\d)1[3-9]\d{9}(?!\d)')
SKIP={'node_modules','.venv','venv','__pycache__','tools','.git','temp','tmp','cache','dist','__macosx','build','appdata','wx-channels-download','class-checkin'}
RULES={
'数学':'等比数列|数列|立体几何|抛物线|椭圆|双曲线|圆锥曲线|三角函数|导数|单项式|二次函数|等差|函数|有理数|解析几何|因式分解|直线与圆|向量|一元一次|平行四边形|相似三角形|余弦定理|韦达定理|二次方程|概率统计|集合运算',
'物理':'牛顿|匀加速|摩擦力|电磁感应|动能定理|电场强度|磁感应|受力分析|动量守恒|万有引力|匀变速|欧姆定律|洛伦兹力|安培力|机械能守恒|圆周运动|电容器|电势差|并联电路|电阻率|动摩擦|楞次定律|简谐运动|质点|向心力',
'英语':r'英语|单词|英译|译英|词汇|听力|读后续写|语法填空|完形填空|七选五|语法练习|定语从句|不定式|\bunit\s*\d|words and expressions|english test|vocabulary|阅读理解.*短文',
'化学':'电离平衡|周期表|离子反应|化合物|氧化还原|摩尔|烷烃|有机物|电解质|化合价|水溶液|电解池|氧化剂|反应速率|离子方程式|原子结构|反应物|物质的量|电化学|氢氧化|氯化钠|共价键',
'生物':'细胞|叶绿体|减数分裂|遗传规律|遗传物质|基因|光合作用|染色体|DNA复制|生态系统|血糖调节|酶促反应|微生物|种群|基因型',
'语文':'文言文|古诗|现代文阅读|诗歌鉴赏|名句默写|高考作文|病句|古文|散文阅读|字音字形|语用题|作文素材|名著阅读',
'历史':'中国古代史|近代史|世界史|辛亥革命|北魏改革|朝代更替|纲要上册',
'地理':'地球运动|季风气候|板块构造|锋面气旋|等高线|洋流|自然带|地形地貌',
'政治':'道德与法治|思想政治|政治生活|哲学与文化|逻辑与思维|唯物辩证|依法治国',
'音乐':'乐理|视唱练耳|声乐练习|音乐教学'}
LESSON=re.compile('试卷|练习|课时|考试|中考|高考|[七八九]年级|[初高][一二三]|期[中末]|测试|试题|作业|知识点|默写|检测|选择题|填空题|题型|错题|教材|学案|复习|教学|考点|讲义|专项|课本|答题|试题|解答题|数学|英语|化学|生物|物理|语文|政治|地理|历史')
def classify(n,body=''):
 if PRIV.search(n) or PRIV.search(body[:1200]):return ''
 if re.search('录取分数|报考指南|强基计划|院校分数|选科要求|志愿填报',n):return '升学与选科'
 if re.search('课表|课程表|上课时间表|学习计划|复习计划',n):return '学习安排与通知'
 for t in (n,body[:200],body[:3500]):
  subject=[s for s in SUBJECTS[:10] if s in t and not (s=='历史' and '历史记录' in t)]
  if subject and (t==n or LESSON.search(t)):
   if len(subject)==1:return subject[0]
   if t==n:return '综合资料'
  scores=Counter({s:len(re.findall(rx,t,re.I)) for s,rx in RULES.items()})
  top=scores.most_common(2)
  if top[0][1]>top[1][1] and (t==n or top[0][1]>=2 or LESSON.search(t)):return top[0][0]
 return ''
def source(p):
 if str(p).lower().startswith(str(DESK).lower()+'\\'):return '桌面'
 if str(p).lower().startswith(str(WX).lower()+'\\'):return '微信'
 if __import__('management').custom(p):return '自定义'
 return 'ChatGPT'
def now():return datetime.now().strftime('%Y-%m-%d %H:%M:%S')
def digest(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def safe(rel):
 p=ROOT/rel
 if ROOT.is_symlink() or ROOT.is_junction() or not p.resolve().is_relative_to(ROOT.resolve()) or p.is_symlink():raise ValueError('无效的副本位置')
 return p
def allowed(p):
 return p.suffix[1:].lower() in ALLOWED and not p.name.startswith(('~','.')) and not PRIV.search(p.name)
def walk(folder):
 if not folder.is_dir() or folder.is_symlink() or folder.is_junction():return
 for base,dirs,files in os.walk(folder):
  par=Path(base)
  dirs[:]=[n for n in dirs if n.lower() not in SKIP and not n.startswith(('.','~','tmp_')) and not n.startswith('学习资料（按学科整理）') and not (par/n).is_symlink() and not (par/n).is_junction()]
  for n in files:
   p=par/n
   if allowed(p) and not p.is_symlink():yield p
def candidates():
 yield from walk(DESK)
 for loc in ('file','attach'):yield from walk(WX/loc)
 for p in walk(GPT):
  if p.parent in (GPT,GPT/'学习类') or any(q.lower() in ('output','outputs') for q in p.parts):yield p
 for name in ('outputs','output'):
  for d in CODEX.glob('*/*/'+name):yield from walk(d)
def sig(p):
 st=p.stat();return f'{st.st_size}/{st.st_mtime_ns}'
def js(x):return json.dumps(x,ensure_ascii=False)
@contextmanager
def db():
 c=sqlite3.connect(DB,timeout=25);c.row_factory=sqlite3.Row
 try:
  with c:yield c
 finally:c.close()
def run(q,args=()):
 with db() as c:c.execute(q,args)
def rows(q,args=()):
 with db() as c:return [dict(r) for r in c.execute(q,args)]
def one(h):
 r=rows('select * from files where id=?',(h,))
 if not r:raise ValueError('没有找到这份资料')
 return r[0]
def setup():
 with db() as c:
  c.executescript("""pragma journal_mode=WAL;
  create table if not exists files(id text primary key, rel text unique collate nocase,subject text,orig text,size integer,added text,stamp text,health text default '待检查',read text default '排队中',pages integer default 0,previous text default '');
  create table if not exists texts(id text primary key,body text);
  create table if not exists inputs(path text primary key collate nocase,stamp text,state text,h text);
  create table if not exists prefs(k text primary key,v text);
  create table if not exists events(t text,h text,kind text,note text);""")
  for key in ['watch','clean_桌面','clean_微信','clean_ChatGPT']:
   c.execute("insert or ignore into prefs values(?,'0')",(key,))
def unique(folder,name):
 p=folder/name;j=1
 while p.exists() or rows('select 1 from files where rel=?',(str(p.relative_to(ROOT)),)):
  j+=1;p=folder/(Path(name).stem+f'（版本{j}）'+Path(name).suffix)
 return p
def clean(s):
 s=re.sub(r'[<>:"/\\|?*\x00-\x1f]', ' ',str(s)).strip(' .')[:95].rstrip(' .')
 if not s or s.startswith(('~','.')) or re.match(r'^(con|aux|prn|nul|com\d|lpt\d)(\.|$)',s,re.I):raise ValueError('请换一个文件名')
 return s
imported=queue.SimpleQueue()
lock=threading.RLock()
def add(p,h,sub,stamp):
 if sub not in SUBJECTS or (sub not in PRIVATE and not allowed(p)) or p.suffix[1:].lower() not in ALLOWED or p.suffix.lower()=='.html' and sub in PRIVATE or p.is_symlink() or not p.is_file() or sig(p)!=stamp:raise ValueError('来源文件已变化，请重新扫描')
 with lock:
  old=rows('select * from files where id=?',(h,))
  if old:
   if sub in PRIVATE and old[0]['subject']!=sub:raise ValueError('同一内容已在'+old[0]['subject']+'，没有重复导入')
   orig=json.loads(old[0]['orig'])
   if str(p) not in orig:
    orig.append(str(p));run('update files set orig=? where id=?',(js(orig),h))
   return False
  base=safe(f'{SUBJECTS.index(sub)+1:02} {sub}')
  if sub not in PRIVATE:base=base/'自动整理'/now()[:7]
  safe(base.relative_to(ROOT)).mkdir(parents=True,exist_ok=True)
  dest=unique(base,clean(p.stem)+p.suffix.lower());tmp=base/('.'+uuid.uuid4().hex+'.part')
  try:
   shutil.copyfile(p,tmp)
   if digest(tmp)!=h or sig(p)!=stamp:raise ValueError('文件还在写入')
   tmp.rename(dest)
   try:
    with db() as c:
     c.execute("insert into files(id,rel,subject,orig,size,added,stamp,health) values(?,?,?,?,?,?,?,'正常')",(h,str(dest.relative_to(ROOT)),sub,js([str(p)]),dest.stat().st_size,now(),sig(dest)))
     c.execute('insert into events values(?,?,?,?)',(now(),h,'新增',dest.name))
   except Exception:
    if dest.exists() and digest(dest)==h:dest.unlink()
    raise
  finally:tmp.unlink(missing_ok=True)
  imported.put((h,dest.name,sub))
  return True
def reclassify(h,previous,subject,confirmed=False):
 if subject not in SUBJECTS:raise ValueError('请选择有效的学科或栏目')
 with lock:
  r=one(h)
  if r['subject']!=previous:raise ValueError('学科已变更，请刷新后重试')
  if previous==subject:raise ValueError('请选择其他学科')
  if previous in PRIVATE and subject not in PRIVATE and confirmed is not True:
   raise ValueError('移出独立资料前请确认共享范围')
  src=safe(r['rel'])
  if not src.is_file() or digest(src)!=h:raise ValueError('副本缺失或内容已变化，请先检查文件健康')
  if subject in PRIVATE and src.suffix.lower()=='.html':raise ValueError('独立资料不支持 HTML')
  folder=Path(f'{SUBJECTS.index(subject)+1:02} {subject}')
  if subject not in PRIVATE:folder/='手动归类'
  base=safe(folder)
  base.mkdir(parents=True,exist_ok=True)
  dst=unique(base,src.name)
  rel=str(dst.relative_to(ROOT))
  safe(rel)
  try:src.rename(dst)
  except PermissionError:raise ValueError('无法移动副本，请关闭占用该文件的程序后重试')
  try:
   with db() as c:
    if c.execute('update files set subject=?,rel=?,stamp=? where id=? and rel=? and subject=?',(subject,rel,sig(dst),h,r['rel'],previous)).rowcount!=1:
     raise ValueError('文件信息已变化，请刷新')
    c.execute('insert into events values(?,?,?,?)',(now(),h,'更改学科',js([previous,subject,r['rel'],rel])))
    if subject in PRIVATE:
     c.execute("update cleanup set stage='skip',note='移入独立资料，保留原稿',at=? where h=? and stage='wait'",(now(),h))
  except Exception:
   dst.rename(src)
   raise
  return dict(message='已移至'+subject+('，同名副本已保留，新文件名为 '+dst.name if dst.name!=src.name else ''),subject=subject)
def rename(h,name=None):
 with lock:
  r=one(h);p=safe(r['rel'])
  if not p.is_file() or digest(p)!=h:raise ValueError('副本已变化或缺失，请先检查')
  if name is None:
   if not r['previous']:raise ValueError('暂无可以还原的名称')
   n=r['previous']
  else:
   if not isinstance(name,str):raise ValueError('需要新名称')
   if name.lower().endswith(p.suffix.lower()):name=name[:-len(p.suffix)]
   n=clean(name)+p.suffix
  q=p.with_name(n)
  if q==p:raise ValueError('名称没有变化')
  if q.exists() or rows('select 1 from files where rel=?',(str(q.relative_to(ROOT)),)):raise ValueError('已有同名资料，请换个名字')
  p.rename(q)
  try:
   with db() as c:
    c.execute('update files set rel=?,previous=? where id=?',(str(q.relative_to(ROOT)),p.name,h))
    c.execute('insert into events values(?,?,?,?)',(now(),h,'改名',js([p.name,q.name])))
  except Exception:q.rename(p);raise
  return q.name
if __name__=='__main__':
 setup();print(rows('select substr(added,1,10),count(*) from files group by 1')); print(rows('select state,count(*) from inputs group by 1'))

