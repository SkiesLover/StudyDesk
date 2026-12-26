"""Local study tools. External synthesis is requested individually, never automatically."""
from pathlib import Path
from datetime import date,timedelta
from collections import Counter,defaultdict
import re,json,difflib
import library as lib,brain,lite

def prefs():
    row=lib.rows("select v from prefs where k='studyPreferences'")
    return json.loads(row[0]['v']) if row else dict(learn=False,focus='',style='简明')

def family(path):
    title=brain._norm(re.sub(r'第?[0-9一二三四五六七八九十]+[讲节课期次套卷]?','#',Path(path).stem))
    return title if len(title)>=6 else ''

def patterns():
    out={}
    for r in lib.rows("select e.note,f.subject from events e join files f on f.id=e.h where e.kind='更改学科' order by e.rowid desc limit 500"):
        try:
            old,new,path,_=json.loads(r['note'])
            key=family(path)
            if key and old not in lib.PRIVATE and new==r['subject'] and new in lib.SUBJECTS and new not in lib.PRIVATE:
                out.setdefault(key,set()).add(new)
        except (ValueError,TypeError):continue
    return {k:next(iter(v)) for k,v in out.items() if len(v)==1}

def learned(path):
    if not prefs()['learn'] or not family(path):return ''
    return patterns().get(family(path),'')

def docs(ids):
    import api
    items=[a for a in api.metadata()['items'] if a['subject'] not in lib.PRIVATE and a['health'] not in ('副本缺失','内容已变更','空文件')]
    if ids:
        keys=set(ids)
        items=[a for a in items if a['id'] in keys]
        if not items:raise ValueError('请先选择可读的普通学科资料，独立资料不参加分析')
    return items

def detail(it):
    hit=lib.rows('select body from texts where id=?',(it['id'],))
    return json.loads(hit[0]['body']) if hit else []

def abstract(it):
    body=' '.join(t for _,t in detail(it)[:6])[:18000]
    title=it['name']
    src=title+' '+body.lower()
    tags=sorted(set(brain._TOPICS),key=lambda x:(-int(x in title),-src.count(x),-len(x),x))
    tags=[x for x in tags if x in src][:6]
    scores=Counter({k:len(re.findall(rx,src,re.I))+5*int(k in title) for k,rx in lib.RULES.items()})
    (sub,x),(_,y)=scores.most_common(2)
    level='高' if x>=5 and x>=2*y else '中' if x>y and x>=2 else '低'
    diff=next((v for rx,v in [('压轴|拔高|竞赛|难题','挑战'),('提高|进阶|综合训练','进阶'),('基础|入门|巩固','基础')] if re.search(rx,src[:1800])),'未标明')
    phrases=[s.strip() for s in re.split(r'[。！？；\n]',body) if 12<=len(s.strip())<=220]
    top=sorted(phrases,key=lambda s:-sum(s.count(t) for t in tags))
    summary='。'.join(dict.fromkeys(top[:2]))[:240] or re.sub(r'\s+',' ',body).strip()[:170] or '未提取到正文，可在详情中深度读取。'
    return dict(item=it,summary=summary,tags=tags,difficulty=diff,confidence=level,suggested=sub if x>y else '',review=x<=y or sub!=it['subject'] or level=='低')

def qa(items,q,cloud):
    plan=brain._plan(q,[])
    match=lite.lookup()
    hits,_=brain._rank(plan,[dict(it,idx=lite.Body(it['id'],match)) for it in items])
    by={i['id']:i for i in items}
    refs=[dict(a,item=by[a['id']]) for a in hits if a['snippet']][:8]
    if not refs:return dict(answer='没有找到正文依据。请换用具体知识点或先对扫描件进行深度读取。',refs=[])
    terms=[k for k in sorted(plan[5],key=plan[5].get,reverse=True) if len(k)>=2]
    phrases=[]
    for i,a in enumerate(refs):
        sentences=re.split(r'[。！？；]',a['snippet'])
        best=max(sentences,key=lambda x:sum(plan[5][t] for t in terms if t in x.lower()))
        if best and best not in [s for _,s in phrases]:phrases.append((i+1,best))
    answer='本机摘录\n'+'\n'.join('['+str(i)+'] '+s for i,s in phrases[:3])
    if cloud:
        if not brain.settings()['share']:raise ValueError('请先在设置中授权 DeepSeek')
        data=[]
        for n,a in enumerate(refs,1):
            c=brain._cloud_item(a['item'],a['snippet'])
            if c.get('excerpt') and not lib.PRIV.search(a['snippet']):data.append(dict(c,index=n))
        if not data:raise ValueError('没有适合发送的片段，请使用本机摘录')
        obj=brain._ask('只依据所给片段用中文回答，明确证据不足之处。每条结论以 [序号] 标注其对应的 index。返回 {"answer":"..."}。',dict(question=brain._redact(q,300),style=prefs()['style'],sources=data))
        val=obj.get('answer','')
        citations=set(re.findall(r'\[(\d+)\]',val)) if isinstance(val,str) else set()
        if citations and citations<={str(d['index']) for d in data}:answer='DeepSeek 综合回答\n'+val[:1600]
        else:answer='云端未给出有效引用。'+answer
    return dict(answer=answer,refs=refs)

def preview(items,q,selected=False):
    m=re.search(r'(?:归到|归入|移到|移入|改成|改为|分到|放到|整理到|划到|归为|归类到)\s*('+ '|'.join(s for s in lib.SUBJECTS if s not in lib.PRIVATE)+r')(?:学科|栏目|文件夹)?[。！! ]*$',q)
    if not m:raise ValueError('请明确目标，例如“把上周微信的电磁感应试卷归到物理”')
    target=m[1]
    text=q[:m.start()]
    subject,source,day,ext,noanswer,content,related,_=brain._plan(text,[])
    today=date.today()
    monday=today-timedelta(days=today.weekday())
    start,end=(monday-timedelta(days=7),monday) if '上周' in text else (monday,today+timedelta(days=1)) if '本周' in text or '这周' in text else (day,day+timedelta(days=1)) if day else (None,None)
    if selected and re.search('已选|选中|这些',text) and not any((subject,source,start,ext)):
        text=re.sub('已选中|已选|选中|这些|请|帮我|全部|都|把|将|文件|资料|的|[“” ]','',text)
        if not text:
            found=[f for f in items if f['subject']!=target]
            return dict(target=target,conditions='已选资料',items=found[:60],total=len(found))
    terms=[t for t in content if t in brain._TOPICS or t in brain._KINDS or re.fullmatch(brain._GRADE,t)]
    if not any((subject,source,start,ext,terms)):
        phrase=re.sub('请|帮我|全部|都|把|将|包含|有关|关于|名字里|标题|文件|资料|的|叫|[“” ]','',text)
        if len(phrase)<2:raise ValueError('请提供明确的来源、关键词、日期或原学科')
        terms=[phrase.lower()]
    found=[]
    lookup=lite.lookup()
    for f in items:
        if f['subject']==target:continue
        if source and source not in f['sources']:continue
        if start and not start.isoformat()<=f['added'][:10]<end.isoformat():continue
        if ext and f['ext'] not in (('docx','doc','wps') if ext=='word' else ('jpg','jpeg','png') if ext=='图片' else (ext,)):continue
        if subject and subject!=f['subject'] and subject not in f['name']:continue
        if noanswer and re.search('答案|解析',f['name']):continue
        if not all(t in f['name'].lower() or f['id'] in lookup(t) for t in terms):continue
        found.append(f)
    conditions=[source,subject,ext,*(terms or []),f'{start} 至 {end-timedelta(days=1)}' if start else '']
    return dict(target=target,conditions=' · '.join(filter(None,conditions)),items=found[:60],total=len(found))

def act(name,d):
    if name=='ai_prefs':
        if d.get('save') is True:
            style=d.get('style')
            if style not in ('简明','详细推导','对照比较'):raise ValueError('无效的回答方式')
            data=dict(style=style,learn=d.get('learn') is True,focus=str(d.get('focus','')).strip()[:32])
            lib.run("insert or replace into prefs values('studyPreferences',?)",(lib.js(data),))
        return dict(**prefs(),rules=patterns() if prefs()['learn'] else {})
    ids=d.get('ids') or []
    items=docs(ids)
    q=str(d.get('q','')).strip()[:300]
    if name=='ai_qa':
        if not q:raise ValueError('请输入问题')
        return qa(items,q,d.get('cloud') is True)
    if name=='ai_move':
        plan=preview(items,q,bool(ids))
        if not d.get('confirmed'):return plan
        chosen=set(d['confirmed'])
        current={i['id']:i for i in plan['items']}
        if not chosen<=current.keys():raise ValueError('范围有变化，请重新预览')
        failures=[]
        for h in chosen:
            it=current[h]
            if it['subject']!=d.get('previous',{}).get(h):failures.append(it['name']);continue
            try:lib.reclassify(h,it['subject'],plan['target'])
            except (ValueError,OSError):failures.append(it['name'])
        return dict(message=f'已移动 {len(chosen)-len(failures)} 份，跳过 {len(failures)} 份',failures=failures)
    if name=='ai_summary':
        start=max(0,int(d.get('offset',0)))
        return dict(items=[abstract(it) for it in items[start:start+12]],total=len(items),offset=start)
    if name=='ai_topics':
        lookup=lite.lookup()
        configured=prefs()['focus'].lower()
        out=[]
        for t in dict.fromkeys(([q.lower()] if q else [])+([configured] if configured else [])+brain._TOPICS):
            matches=lookup(t)
            files=[f for f in items if t in f['name'].lower() or f['id'] in matches]
            if files:out.append(dict(topic=t,count=len(files),items=files[:60]))
        return dict(topics=sorted(out,key=lambda a:(a['topic'] not in [q.lower(),configured],-a['count'])))
    if name=='ai_pairs':
        def norm(it):return brain._norm(re.sub('参考答案|答案|解析|详解|教师版|学生版|试题版|试题|试卷|原卷|不含|含|版','',Path(it['name']).stem))
        def answer(it):return re.search('答案|解析|详解|教师版',it['name']) and not re.search('无答案|不含答案',it['name'])
        groups=defaultdict(list)
        for doc in docs([]):groups[doc['subject']].append((doc,norm(doc),bool(answer(doc))))
        pairs=[];seen=set()
        for a in items:
            key=norm(a)
            if len(key)<3:continue
            options=[(difflib.SequenceMatcher(None,key,k).ratio(),b) for b,k,ans in groups[a['subject']] if ans!=bool(answer(a)) and len(k)>=3 and re.findall(r'\d+',key)==re.findall(r'\d+',k)]
            if not options:continue
            ratio,b=max(options,key=lambda p:p[0])
            pair=tuple(sorted([a['id'],b['id']]))
            if ratio>=.76 and pair not in seen:
                seen.add(pair)
                pairs.append(dict(paper=b if answer(a) else a,answer=a if answer(a) else b,score=round(100*ratio)))
        return dict(pairs=sorted(pairs,key=lambda a:-a['score'])[:100])
    raise ValueError('未知学习工具')
