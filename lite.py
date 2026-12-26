from library import *
import functools
def key(a,b):return 'x'+format(ord(a)*1114112+ord(b),'x')
def build():
 with db() as c:
  c.executescript("""
  create table if not exists normdocs(id text unique,body text);
  create virtual table if not exists grams using fts5(keys,tokenize='ascii',detail=none,columnsize=0);
  create trigger if not exists normdrop after delete on normdocs begin delete from grams where rowid=old.rowid;end;
  create trigger if not exists invalidate after insert on texts begin delete from normdocs where id=new.id;end;
  create trigger if not exists invalidateupdate after update on texts begin delete from normdocs where id=new.id;end;
  create trigger if not exists invalidateold after delete on texts begin delete from normdocs where id=old.id;end;
  """)
def update(h):
 with db() as c:
  row=c.execute('select body from texts where id=?',(h,)).fetchone()
  if not row:return
  t='\n'.join(re.sub(r'\s+','',x).lower() for _,x in json.loads(row[0]) if x)
  pairs=' '.join({key(a,b) for a,b in set(zip(t,t[1:]))})
  c.execute('begin immediate')
  if c.execute('select body from texts where id=?',(h,)).fetchone()!=row:return
  cur=c.execute('insert or ignore into normdocs(id,body) values(?,?)',(h,t))
  if cur.rowcount:c.execute('insert into grams(rowid,keys) values(?,?)',(cur.lastrowid,pairs))
def prepare():
 build()
 for row in rows('select id from texts where id not in (select id from normdocs)'):update(row['id'])
def lookup():
 missing=rows('select id,body from texts where id not in (select id from normdocs)')
 raw={r['id']:'\n'.join(re.sub(r'\s+','',x).lower() for _,x in json.loads(r['body'])) for r in missing}
 @functools.lru_cache(None)
 def match(t):
  if len(t)<2:r=rows("select id from normdocs where instr(body,?)",(t,))
  else:
   cond=' AND '.join(dict.fromkeys(key(a,b) for a,b in zip(t,t[1:])))
   sql="select d.id from grams g join normdocs d on g.rowid=d.rowid where grams match ?"
   r=rows(sql,(cond,)) if len(t)==2 else rows(sql+" and instr(d.body,?)",(cond,t))
  return {a['id'] for a in r}|{h for h,b in raw.items() if t in b}
 return match
class Body:
 def __init__(self,h,match):self.h=h;self.match=match
 def __contains__(self,t):return self.h in self.match(t)
 def load(self):
  r=rows('select body from texts where id=?',(self.h,))
  return json.loads(r[0]['body']) if r else []
if __name__=='__main__':prepare();print(rows('select count(*) from normdocs'))
