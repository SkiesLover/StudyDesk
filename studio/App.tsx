import {brand,visual} from './Brand'
import {useWorkspace,moreIcons} from './Workspace'
import {Images} from 'lucide-react'
import React,{useEffect,useState as state,useRef} from 'react'
import {createRoot} from 'react-dom/client'
import {PanelLeft,ChevronRight,ChevronLeft,Search,Settings2,Library,Folder,CalendarDays,Activity,Inbox,Store,User,Power,Plus,Table2,List,FileText,ArrowUpDown,SlidersHorizontal,RefreshCw,Clock,Tag,HardDrive,X,Sparkles,Send,ChevronsUpDown,BookOpen,MoreHorizontal,FolderOpen,ArrowUpRight} from 'lucide-react'
import Settings,{readPrefs} from './Prefs'
const native=(window as any).desk
const names:any={home:'工作台',all:'全部资料',today:'今日整理',health:'文件健康',pending:'待分类',favorite:'收藏',pin:'置顶',recent:'最近打开'}
const icons:any={...moreIcons,all:Library,today:CalendarDays,health:Activity,pending:Inbox,店铺资料:Store,个人资料:User}
const privateView=(v:string)=>['店铺资料','个人资料'].includes(v)
const colors=['rose','sky','green','purple','sand','orange']
const size=(v:number)=>v>=1048576?(v/1048576).toFixed(1)+' MB':Math.ceil(v/1024)+' KB'
const defaults={rejected:false,q:'',src:'',type:'',health:'全部',sort:'time',page:1}
function App(){
 const [appearance,redraw]=state(0)
 for(const k of Object.keys(names))names[k]=brand[k]

 const [p,U]=state<any>(readPrefs),ps=p.pageSize
 function update(change:any){
 const next={...p,...change}
 try{localStorage.setItem('library.v2',JSON.stringify(next))}catch{toast('无法保存本机设置');return}
 U(next)
 if('compact'in change)C(next.compact)
 if('sort'in change||'pageSize'in change)F({...filter,page:1,sort:change.sort??filter.sort})
 }
 function clear(){generation.current++;W(false);H([]);Q('');A(undefined)}
 async function exportData(kind:string){
 const {instructions,...safe}=p
 const result=await native.call('saveExport',{kind,body:JSON.stringify(kind==='chat'?chat:safe,null,2)})
 if(result.error)toast(result.error);else if(result.result)toast('已导出到所选位置')
 }
 useEffect(()=>{
 const mq=matchMedia('(prefers-color-scheme: light)')
 function apply(){
 const el=document.documentElement
 el.classList.toggle('light',p.theme==='light'||p.theme==='system'&&mq.matches)
 el.classList.toggle('contrast',p.contrast);el.classList.toggle('still',!p.motion)
 el.classList.toggle('noIntro',!p.intro);el.classList.toggle('mono',!p.colors)
 el.classList.toggle('noCounts',!p.counts)
 el.style.setProperty('--accent',brand.accent||p.accent);el.style.setProperty('--text',p.font+'px')
 }
 apply();mq.addEventListener('change',apply);return()=>mq.removeEventListener('change',apply)
 },[p,appearance])

 const [d,set]=state<any>(),[filter,F]=state({...defaults,view:p.home,sort:p.sort}),[drawer,D]=state(''),[row,R]=state<any>(),[msg,M]=state(''),[fold,B]=state(p.fold),[compact,C]=state(p.compact),[filters,T]=state(false)
 const [chat,H]=state<any[]>([]),[ask,Q]=state(''),[busy,W]=state(false),[hits,A]=state<any[]>()
 const current=useRef(filter);current.current=filter
 const generation=useRef(0),serial=useRef(0),timer=useRef<any>(null),search=useRef<HTMLInputElement>(null)
 const v=filter.view,title=names[v]||d?.shelves?.[v]?.title||v,Icon=icons[v]||Folder
 function toast(s:string){M(s);clearTimeout(timer.current);timer.current=setTimeout(()=>M(''),3600)}
 async function call(op:string,data:any={}){
 if(op==='open'&&p.confirmOpen&&!confirm('使用系统应用打开这份副本？'))return {}
 const r=await native.call(op,data)
 if(r.error){toast(r.error);throw Error(r.error)}
 return r.result}
 async function refresh(){if(current.current!==filter)return;
 const id=++serial.current
 let res=await call('state',{...filter,pageSize:ps})
 if(v==='pending'){const a=(await call('pending',{rejected:filter.rejected})).items.filter((i:any)=>i.name.includes(filter.q));res.pageSize=ps;res.items=a.slice((filter.page-1)*ps,filter.page*ps);res.total=a.length;res.page=filter.page;if(!res.items.length&&filter.page>1){change({page:1});return}}
 if(id===serial.current)set(res)}
 async function act(op:string,data:any={}){const res=await call(op,data);if(['reclassify','org_trash','org_batch','org_undo','ai_apply','ai_move','rename','undo'].includes(op)){generation.current++;W(false);A(undefined)}if(res.message)toast(res.message)
 if(op==='open')await call('org_recent',{id:data.id})
 if(!['mg_report','ai_qa','ai_topics','ai_pairs','org_history','org_list','org_similar','ai_summary'].includes(op))await refresh()
 return res}
 function change(p:any){A(undefined);F({...filter,page:1,...p})}
 function choose(k:string){generation.current++;W(false);H([]);Q('');A(undefined);D('');T(false);F({...defaults,view:k,sort:p.sort})}
 function find(){D('');search.current?.focus();search.current?.select()}
 useEffect(()=>{const delay=setTimeout(refresh,filter.q?180:0),tick=setInterval(()=>{if(!document.hidden)refresh()},p.refresh*1000)
 document.addEventListener('visibilitychange',refresh)
 return()=>{serial.current++;clearTimeout(delay);clearInterval(tick);document.removeEventListener('visibilitychange',refresh)}},[filter,p.refresh,ps])
 useEffect(()=>{window.onkeydown=e=>{if(e.ctrlKey&&e.key===','){e.preventDefault();D('prefs')}if(e.key==='Escape')D('');if(e.ctrlKey&&e.key==='f'){e.preventDefault();find()}}},[])
 async function send(){
 const q=ask.trim(),g=generation.current;if(!q||busy)return
 W(true);Q('');H([...chat,{q}])
 try{const a=await call('chat',{q,history:p.context?chat.map(i=>i.q).slice(-4):[],scope:v,local:p.local,instructions:p.custom?p.instructions:""})
 if(g!==generation.current)return
 H([...chat,{q,a:a.answer}]);A(a.hits.slice(0,p.limit))}
 catch{if(g===generation.current){H(chat);Q(q)}}finally{if(g===generation.current)W(false)}}
 const ws=useWorkspace({d,hits,act,choose,F,filter,labels:names,D,drawer,R,A,clear,toast,p})
 if(!d)return <div className="loading"><img src={visual()}/>{brand.loading}</div>
 const queueView=v==='pending'&&!hits
 const st=d.status,rows=hits?hits.map(i=>i.item):d.items,total=hits?hits.length:d.total
 function nav(k:string){const I=icons[k]||Folder;return <button key={k} className={v===k?'active':''} {...ws.navProps(k)}><I/>{names[k]||k}{k!=='home'&&<small>{k==='pending'?st.pending:d.counts[k]||0}</small>}</button>}
 return <div className={'layout '+(fold?'fold ':'')+(drawer==='ai'?'talk':'')}>
 <aside><div className="brand"><img src={visual()}/>{brand.brand}</div>
 <button id="command" onClick={()=>ws.go("command")}><Search/>{brand.command}<small>Ctrl K</small></button>
 <button id="ai" onClick={()=>D(drawer==='ai'?'':'ai')}><Sparkles/>{brand.ai}</button>
 <nav>{ws.toolsNav}<h4>{brand.library}</h4>{Object.keys(names).map(nav)}{ws.side}<h4>{brand.private}</h4>{d.subjects.filter(privateView).map(nav)}<h4>{brand.groups}</h4>{d.subjects.filter((s:string)=>!privateView(s)).map(nav)}</nav>
 <footer><button id="prefs" onClick={()=>D('prefs')}><Settings2/>{brand.settings}</button><button title="退出并停止整理" onClick={()=>confirm('退出后会暂停实时整理，确定退出？')&&native.exit()}><Power/></button></footer></aside>
 <main><header><button title="切换侧栏" onClick={()=>B(!fold)}><PanelLeft/></button>{brand.brand} <ChevronRight/><Icon/>{title}<span className="space"/><button onClick={()=>D('ai')}><Sparkles/>{brand.ai}</button><button title="资料库设置" onClick={()=>D('prefs')}><MoreHorizontal/></button></header>{ws.top}
 {v==='home'?<article className="dash"><div className="heading"><Icon/><h1>{brand.home}</h1></div>{ws.home}</article>:<article key={v}><div className="heading"><Icon/><h1>{hits?'匹配结果':queueView&&filter.rejected?'已拒绝收录':title}</h1><span>{total.toLocaleString()} 份</span><i className="space"/>
 {queueView&&<button className="queueToggle" onClick={()=>change({rejected:!filter.rejected,q:''})}>{filter.rejected?'返回待分类':'已拒绝收录'}</button>}
 {ws.actions}
 {privateView(v)&&<button className="primary" onClick={()=>act('pick',{subject:v})}><Plus/>导入</button>}
 <button onClick={()=>act(v==='health'?'check':'scan')}><RefreshCw/>{v==='health'?'重新检查':brand.scan}</button></div>
 {ws.selectedBar}<div className="tools"><button className={!compact&&!ws.gallery?'tab':''} onClick={()=>{ws.G(false);C(false)}}><Table2/>{brand.table}</button><button className={compact&&!ws.gallery?'tab':''} onClick={()=>{ws.G(false);C(true)}}><List/>{brand.list}</button>{!queueView&&<button id="gallery" className={ws.gallery?'tab':''} onClick={()=>ws.G(true)}><Images/>{brand.gallery}</button>}<i className="space"/>
 {hits?<button onClick={()=>A(undefined)}><X/>退出结果</button>:<>
 {v!=='pending'&&<><button className={filters||filter.src||filter.type?'blue':''} onClick={()=>T(!filters)}><SlidersHorizontal/>筛选</button>
 <label><ArrowUpDown/><select value={filter.sort} onChange={e=>change({sort:e.target.value})}><option value="time">最新整理</option><option value="name">按名称</option><option value="size">按大小</option></select></label></>}
 </>}<label className="search"><Search/><input ref={search} value={filter.q} placeholder={brand.search} onChange={e=>change({q:e.target.value})}/></label></div>
 {(filters||v==='health')&&!hits&&<div className="row filters">{['src','type',...(v==='health'?['health']:[])].map(k=><select key={k} value={(filter as any)[k]} onChange={e=>change({[k]:e.target.value})}>{k!=='health'&&<option value="">{k==='src'?'全部来源':'全部格式'}</option>}{(k==='src'?['微信','桌面','ChatGPT','自定义','手动导入']:k==='type'?d.types:Object.keys(d.healthCounts)).map((x:string)=><option key={x}>{x}</option>)}</select>)}<button onClick={()=>change(defaults)}>重置</button></div>}
 {!queueView&&!compact&&!ws.gallery&&<div className="columnFrame"><div className="grid columns"><span><FileText/>{brand.file}</span><span><Tag/>{brand.category}</span><span><HardDrive/>{brand.source}</span><span><Clock/>{v==='health'?'健康状态':brand.time}</span><span>{brand.size}</span></div></div>}
 <section key={d.page} className={compact?'compact':''}>
 {queueView?<><p className="queueHelp">{filter.rejected?'恢复后文件会回到待分类。原稿修改后将按新版本重新判断。':'拒绝后保留原稿，后续扫描跳过当前版本。可在「已拒绝收录」中恢复。'}</p>
 {rows.map((r:any)=><div className="queueRow" key={r.id}>
 <button className="file" onClick={()=>{R(r);D('detail')}}><FileText/><b className="filename" title={r.name}>{r.name}</b></button>
 <span>{r.source}</span>
 {!r.rejected&&<button onClick={()=>{R(r);D('detail')}}>选择栏目</button>}
 <button className="queueAction" onClick={()=>act(r.rejected?'restore':'reject',{id:r.id,stamp:r.stamp}).catch(()=>refresh())}>{r.rejected?'恢复到待分类':'拒绝收录'}</button></div>)}</>:ws.gallery?ws.cards(rows):<>
 
 {rows.map((r:any,i:number)=><button key={r.id} className="grid file" {...ws.file({...r,hit:hits?.[i]})}>
 <span title={r.name}>{ws.badge(r)}<FileText className={r.ext==='pdf'?'rose':r.ext?.startsWith('xls')?'green':'sky'}/><b className="filename">{r.name}</b></span>
 <span><em className={colors[d.subjects.indexOf(r.subject)%6]}>{r.subject||'待分类'}</em></span><span>{r.sources?.join('、')||r.source}</span><span>{v==='health'?r.health:p.date==='date'?r.added?.slice(0,10):r.added?.replace(d.today,'今天').slice(0,r.added?.startsWith(d.today)?8:10)}</span><span>{r.size?size(r.size):'—'}</span></button>)}</>}
 {!rows.length&&<center>{filter.q?brand.noMatch:brand.empty}</center>}</section>
 <footer><span className={st.watch?'dot':''}/>{st.scan!=='空闲'?st.scan:st.watch?'实时整理中':'已暂停'}　已索引 {st.indexed} 份<i className="space"/>{!hits&&<><button disabled={d.page<=1} onClick={()=>change({page:d.page-1})}><ChevronLeft/></button>{d.page} / {Math.max(1,Math.ceil(total/ps))}<button disabled={d.page*ps>=total} onClick={()=>change({page:d.page+1})}><ChevronRight/></button></>}</footer></article>}</main>
 {drawer==='ai'&&<div className="chat"><div className="row"><Sparkles/><h2>{brand.ai}</h2><i className="space"/><button onClick={()=>{generation.current++;W(false);H([]);Q('');A(undefined)}}><Plus/></button><button onClick={()=>D('')}><X/></button></div><p>{privateView(v)||p.local||!d.settings.share?'仅在本机检索':'DeepSeek · 已授权发送片段'}</p>
 <div className="history" ref={el=>{if(el)el.scrollTop=el.scrollHeight}}>{!chat.length&&p.examples&&<><h3>{brand.welcome}</h3>{[brand.example1,brand.example2,brand.example3].map(x=><button key={x} onClick={()=>Q(x)}><ArrowUpRight/>{x}</button>)}</>}{chat.map((x,i)=><div key={i}><b>{x.q}</b><p>{x.a||'正在查找…'}</p></div>)}</div><div className="row"><input placeholder={brand.prompt} value={ask} onKeyDown={e=>e.key==='Enter'&&(p.enter||e.ctrlKey)&&!e.nativeEvent.isComposing&&send()} onChange={e=>Q(e.target.value)}/><button disabled={busy} onClick={send}><Send/></button></div></div>}
 {['prefs','detail'].includes(drawer)&&<div className="shade" onMouseDown={e=>e.target===e.currentTarget&&D('')}><div className={drawer==='prefs'?'sheet prefSheet':'sheet'}><button id="close" onClick={()=>D('')}><X/></button>{drawer==='prefs'?<Settings onSave={()=>redraw(x=>x+1)} d={d} act={act} p={p} update={update} clear={clear} chat={chat} exportData={exportData}/>:<Detail r={row} act={act} call={call} close={()=>D('')} subjects={d.subjects}/>}</div></div>}
 {ws.panel}{ws.popup}
 {msg&&<div className="toast">{msg}</div>}</div>}
function Detail({r,act,call,close,subjects}:any){
 const [info,I]=state<any>(),[name,N]=state(r.name),[pdf,P]=state<any>(),[sub,S]=state(r.subject||subjects[0]),[moving,move]=state(false)
 async function changeSubject(){
 if(moving||sub===r.subject)return
 const leaving=privateView(r.subject)&&!privateView(sub)
 if(leaving&&!confirm('移出独立资料后，这份文件将参与普通检索。若已授权 DeepSeek，其标题和正文片段可能发送到云端。确认移动？'))return
 move(true)
 try{await act('reclassify',{id:r.id,previous:r.subject,subject:sub,confirmed:leaving});close()}
 catch{}finally{move(false)}
 }
 const id=r.id,preview=(page:number)=>call('preview',{id,page}).then(P)
 useEffect(()=>{if(r.subject)call('detail',{id}).then(I)},[])
 return <><h2>文件详情</h2><h3>{r.name}</h3>
 {r.rejected?<button onClick={()=>act('restore',{id,stamp:r.stamp}).then(close)}>恢复到待分类</button>:!r.subject?<div className="row"><button onClick={()=>act('reject',{id,stamp:r.stamp}).then(close)}>拒绝收录</button><select value={sub} onChange={e=>S(e.target.value)}>{subjects.map((k:string)=><option key={k}>{k}</option>)}</select><button className="primary" onClick={()=>act('collect',{id,subject:sub}).then(close)}>收录</button></div>:<>
 <p>{r.health}　{r.read}　{size(r.size)}</p>
 <div className="row" style={{marginBottom:14}}><label>学科 / 栏目<select id="subjectChoice" value={sub} disabled={moving} onChange={e=>S(e.target.value)}>
 {['学科与专题','独立资料'].map((g,i)=><optgroup key={g} label={g}>{subjects.filter((k:string)=>privateView(k)===!!i).map((k:string)=><option key={k}>{k}</option>)}</optgroup>)}</select></label>
 <button id="moveSubject" className={sub===r.subject?'':'primary'} disabled={moving||sub===r.subject} onClick={changeSubject}>{moving?'正在移动…':'更改学科'}</button></div>
 {sub!==r.subject&&<p>将副本从「{r.subject}」移至「{sub}」{privateView(sub)?'，仅在本机查找。':'的「手动归类」文件夹。'}不会移动原稿。</p>}
 <div className="row"><button className="primary" onClick={()=>act('open',{id})}>打开文件</button><button onClick={()=>act('reveal',{id})}><FolderOpen/>定位副本</button>{r.ext==='pdf'&&<button onClick={()=>act('deep',{id})}>深度读取</button>}{r.ext==='pdf'&&<button onClick={()=>preview(r.hit?.page||1)}>预览 PDF</button>}</div>
 {r.hit&&<p>第 {r.hit.page} 页　{r.hit.snippet}</p>}
 {pdf&&<><div className="row"><button disabled={pdf.page===1} onClick={()=>preview(pdf.page-1)}>上一页</button>{pdf.page} / {pdf.total}<button disabled={pdf.page===pdf.total} onClick={()=>preview(pdf.page+1)}>下一页</button></div><img width="100%" src={pdf.url}/></>}
 <h3>副本名称</h3><div className="row"><input value={name} onChange={e=>N(e.target.value)}/><button onClick={()=>act('rename',{id,name}).then(close)}>保存</button>{!privateView(r.subject)&&<button onClick={()=>call('suggest',{id}).then((a:any)=>N(a.name))}><Sparkles/>建议名称</button>}{info?.previous&&<button onClick={()=>act('undo',{id}).then(close)}>撤销</button>}</div>
 <h3>文件位置</h3><p>{info?.path}</p><h3>原稿</h3><p>{info?.orig.join('\n')}</p><h3>正文摘录</h3><p>{info?.text||'暂无正文'}</p></>}</>}
createRoot(document.getElementById('root')!).render(<App/>)


