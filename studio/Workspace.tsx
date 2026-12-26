import React,{useState,useEffect,useRef} from 'react'
import {Star,Pin,Folder,FileText,BookOpen,Search,Clock,ChevronRight,Plus,Trash2,Layers,FolderOpen,Settings2,ArrowUpRight,History,PanelsTopLeft,Library,Table2,Sparkles,Files,Square,SquareCheck,X} from 'lucide-react'
import {brand} from './Brand'
import Intelligence from './Intelligence'
import Organize from './Organize'
import Management from './Management'
const desk=(window as any).desk
const modules:any={intel:['智能研读',Sparkles],similar:['相似文件',Files],history:['操作历史',History],trash:['回收站',Trash2],manage:['系统管理',Settings2]}
const tools=Object.keys(modules)
export const moreIcons={home:PanelsTopLeft,favorite:Star,recent:Clock,pin:Pin}
const cache=new Map<string,string>()
function Cover({r}:any){
 const [img,set]=useState(cache.get(r.id)),ref=useRef<HTMLDivElement>(null)
 useEffect(()=>{
 if(img||r.ext!=='pdf'||!ref.current)return
 let active=true
 const io=new IntersectionObserver(([e])=>{
 if(!e.isIntersecting)return
 io.disconnect()
 desk.call('preview',{id:r.id,thumb:true}).then(({result}:any)=>{
 if(!result)return
 if(cache.size>85)cache.delete(cache.keys().next().value!)
 cache.set(r.id,result.url);if(active)set(result.url)})
 })
 io.observe(ref.current)
 return()=>{active=false;io.disconnect()}},[r.id])
 return <div className="book" ref={ref}>{img?<img src={img}/>:<><FileText/>{r.ext.toUpperCase()}</>}</div>
}
function Commands({d,choose,open,go,labels,hotkey}:any){
 const [q,set]=useState(''),[list,L]=useState<any[]>([])
 useEffect(()=>{let live=true;const t=setTimeout(async()=>{
 const r=await desk.call('state',{view:'all',q,page:1,pageSize:15})
 if(live)L(r.result?.items||[])
 },150);return()=>{live=false;clearTimeout(t)}},[q])
 const cmds=[...tools,'prefs',...Object.keys(labels),...d.subjects,...Object.keys(d.shelves)].map(k=>({k,title:modules[k]?.[0]||labels[k]||d.shelves[k]?.title||(k==='prefs'?'设置':k)})).filter(x=>x.title.toLowerCase().includes(q.trim().toLowerCase()))
 const run=(k:string)=>tools.includes(k)||k==='prefs'?go(k):choose(k)
 return <><h2>快速查找</h2><p>Ctrl + K　{hotkey?'全局快捷键 '+hotkey:'全局快捷键不可用'}</p>
 <div className="row"><Search/><input autoFocus placeholder="查找文件、学科或命令" value={q} onChange={e=>set(e.target.value)} onKeyDown={e=>{if(e.key==='Enter'&&!e.nativeEvent.isComposing){if(cmds.length)run(cmds[0].k);else if(list[0])open(list[0])}}}/></div>
 <h3>命令与位置</h3><div className="row flexwrap">{cmds.slice(0,10).map(x=><button key={x.k} onClick={()=>run(x.k)}>{x.title}</button>)}</div>
 <h3>文件</h3>{list.map(r=><button key={r.id} className="resultLine" onClick={()=>open(r)}><FileText/><b>{r.name}</b><small>{r.subject}</small></button>)}{!list.length&&!cmds.length&&<p>没有找到匹配项</p>}</>
}
function Quick({r,open}:any){
 const [page,P]=useState(1),[res,R]=useState<any>(),[err,E]=useState('')
 useEffect(()=>{let alive=true;R(undefined)
 desk.call(r.ext==='pdf'?'preview':'detail',{id:r.id,page}).then((a:any)=>{if(alive){R(a.result);E(a.error||'')}})
 return()=>{alive=false}},[page])
 return <><h2>快速预览</h2><p>{r.name}</p><div className="row"><button onClick={()=>open(r)}>文件详情</button>{res?.total&&<><button disabled={page===1} onClick={()=>P(page-1)}>上一页</button>{page} / {res.total}<button disabled={page>=res.total} onClick={()=>P(page+1)}>下一页</button></>}</div>
 {err?<p>{err}</p>:res?.url?<img style={{width:'100%'}} src={res.url}/>:<p>{res?res.text||'暂无文字预览，可从详情打开副本。':'加载中…'}</p>}</>
}
export function useWorkspace({d,hits,act,choose,F,filter,labels,D,drawer,R,A,clear,toast,p}:any){
 for(const k of tools)modules[k][0]=brand[k]
 const visible=hits?hits.map((x:any)=>x.item):d?.items||[]
 const [selected,select]=useState<any[]>([]),[mode,M]=useState(''),[target,T]=useState<any>(),[menu,m]=useState<any>(),[gallery,G]=useState(false),[multi,B]=useState(false)
 const [tabs,tabsSet]=useState<string[]>([]),[saved,save]=useState<any>({}),[hotkey,hot]=useState(''),[title,name]=useState(''),[parent,par]=useState('')
 const hover=useRef<any>(null),drag=useRef<any>(null)
 const v=filter.view
 function close(){M('');m(null);name('')}
 function go(k:string,r?:any){D('');close();T(r);if(k==='prefs')D(k);else M(k)}
 function open(r:any){if(!r)return;hover.current=null;close();R(r);D('detail');if(r.subject)desk.call('org_recent',{id:r.id}).then((x:any)=>{if(x.result)document.dispatchEvent(new Event('visibilitychange'))})}
 function navigate(k:string){close();choose(k)}
 function switchTo(k:string){if(k===v){close();return}
 const keep=saved[k];save({...saved,[v]:filter});tabsSet(Array.from(new Set([...tabs,v,k])));navigate(k);if(keep&&k!==v)F(keep)
 }
 function reset(){select([]);B(false)}
 useEffect(()=>{desk.call('shortcut',{}).then((a:any)=>hot(a.result?.key||''));return desk.onCommand(()=>go('command'))},[])
 useEffect(()=>{hover.current=null;reset();close()},[v])
 useEffect(()=>{const listener=(e:KeyboardEvent)=>{
 if(e.key==='Escape'){close();reset();return}
 if(e.ctrlKey&&e.key.toLowerCase()==='k'){e.preventDefault();go('command');return}
 if(e.ctrlKey&&[',','f'].includes(e.key)){close();return}
 if(e.target instanceof HTMLInputElement||e.target instanceof HTMLTextAreaElement||e.target instanceof HTMLSelectElement||mode||drawer&&drawer!=='ai')return
 if(e.code==='Space'&&!menu){
 const focused=(document.activeElement as HTMLElement)?.dataset?.doc
 const current=hover.current||visible.find((x:any)=>x.id===focused)
 if(current){e.preventDefault();go('quick',current)}
 }
 if(e.ctrlKey&&e.key.toLowerCase()==='a'&&v!=='pending'&&v!=='home'){e.preventDefault();B(true);select(visible)}
 };window.addEventListener('keydown',listener)
 return()=>window.removeEventListener('keydown',listener)})
 if(!d)return {} as any
 const {flags,shelves}=d
 const titleFor=(k:string)=>labels[k]||shelves[k]?.title||k
 const has=(r:any)=>selected.some(i=>i.id===r.id)
 const toggle=(r:any)=>select(has(r)?selected.filter(i=>i.id!==r.id):[...selected,r])
 function context(e:any,r:any){e.preventDefault();T(r);m({left:Math.min(e.clientX,innerWidth-240),top:Math.max(44,Math.min(e.clientY,innerHeight-445))})}
 function file(r:any){
 return {draggable:true,"data-doc":r.id,onDragStart:(e:any)=>{drag.current=r;e.dataTransfer.setData('text/plain',r.name);e.dataTransfer.effectAllowed='move'},onDragEnd:()=>drag.current=null,onContextMenu:(e:any)=>context(e,r),onMouseEnter:()=>hover.current=r,onMouseLeave:()=>hover.current=null,onFocus:()=>hover.current=r,onBlur:()=>hover.current=null,onClick:(e:any)=>multi||e.ctrlKey?toggle(r):open(r),onKeyDown:(e:any)=>{if(e.code==='Space'){e.preventDefault();e.stopPropagation();go('quick',r);return}if(e.key==='Enter'){e.preventDefault();if(multi)toggle(r);else act('open',{id:r.id})}},'data-chosen':has(r)}
 }
 async function drop(k:string,r:any){
 if(!r)return
 if(shelves[k])return act('shelf_files',{shelf:k,ids:[r.id]})
 if(k===r.subject)return
 const leaving=['个人资料','店铺资料'].includes(r.subject)&&!['个人资料','店铺资料'].includes(k)
 if(confirm('将「'+r.name+'」的副本移到「'+k+'」？'+(leaving?'移出独立资料后，已授权的云端检索可能使用其内容。':'')))await act('reclassify',{id:r.id,subject:k,previous:r.subject,confirmed:leaving})
 }
 function navProps(k:string){const allow=shelves[k]||d.subjects.includes(k)
 return {onAuxClick:(e:any)=>{if(e.button===1)switchTo(k)},onClick:(e:any)=>{if(e.ctrlKey||tabs.length)switchTo(k);else navigate(k)},onDragOver:(e:any)=>{if(allow&&drag.current){e.preventDefault();e.currentTarget.classList.add('droptarget')}},onDragLeave:(e:any)=>e.currentTarget.classList.remove('droptarget'),onDrop:(e:any)=>{e.preventDefault();e.currentTarget.classList.remove('droptarget');if(allow)drop(k,drag.current)}}}
 function newShelf(k=''){par(k);go('new')}
 function tree(parent='',level=0):any{return Object.keys(shelves).filter(k=>shelves[k].parent===parent).map(k=><React.Fragment key={k}><div className="shelfRow" style={{paddingLeft:Math.min(42,level*10)}}><button title={titleFor(k)} className={v===k?'active':''} {...navProps(k)}><Folder/><b>{titleFor(k)}</b><small>{d.counts[k]}</small></button><button title="新建子栏目" onClick={()=>newShelf(k)}><Plus/></button></div>{tree(k,level+1)}</React.Fragment>)}
 const side=<><h4>{brand.shelves}</h4>{tree()}<button onClick={()=>newShelf()}><Plus/>创建栏目</button></>
 const toolsNav=<>{tools.map(k=>{const [t,I]=modules[k];return <button key={k} id={'tool-'+k} onClick={()=>go(k)}><I/>{t}</button>})}</>
 const top=<div className="workspaceTabs">{Array.from(new Set([...tabs,v])).filter(k=>!k.startsWith('shelf-')||shelves[k]).map(k=><div key={k} className={k===v?'active':''}><button onClick={()=>switchTo(k)}>{titleFor(k)}</button>{tabs.length>1&&<button title="关闭标签" onClick={()=>{const left=tabs.filter(i=>i!==k);tabsSet(left);if(v===k&&left.length)navigate(left[left.length-1])}}><X/></button>}</div>)}<button title="新建标签，也可按住 Ctrl 点击左侧栏目" onClick={()=>go('tab')}><Plus/></button></div>
 const home=<div className="homeBoard">
 <div className="homeActions">{['today','pending','favorite','health'].map(k=><button key={k} onClick={()=>navigate(k)}>{titleFor(k)}<strong>{k==='pending'?d.status.pending:d.counts[k]}</strong><ChevronRight/></button>)}</div>
 {['recent','pin','favorite'].map(k=><div key={k}><h3><button onClick={()=>navigate(k)}>{titleFor(k)} <ArrowUpRight/></button></h3>{!d.desk[k].length&&<p>{k==='recent'?'打开文件详情后会显示在这里。':'右键点击文件，选择'+titleFor(k)+'。'}</p>}{d.desk[k].map((r:any)=><button key={r.id} className="resultLine" {...file(r)}><FileText/><b>{r.name}</b><small>{r.subject}</small></button>)}</div>)}
 </div>
 const badge=(r:any)=><>{(multi||has(r))&&(has(r)?<SquareCheck/>:<Square/>)}{flags.pin.includes(r.id)&&<Pin/>}{flags.favorite.includes(r.id)&&<Star/>}</>
 const cards=(rows:any[])=><div className="gallery">{rows.map(r=><button key={r.id} {...file(r)} title={r.name}><Cover r={r}/><b>{r.name}</b><small>{badge(r)}{r.subject}</small></button>)}</div>
 const selectedBar=<>{(multi||selected.length>0)&&v!=='pending'&&<div className="selection row">已选 {selected.length} 份<button onClick={()=>select(visible)}>全选本页</button><button disabled={!selected.length} onClick={()=>go('batch')}>批量操作</button><button disabled={!selected.length} onClick={()=>go('intel')}>研读</button><button disabled={!selected.length} onClick={()=>go('assign')}>加入栏目</button><button onClick={reset}><X/></button></div>}</>
 const common={d,act,close,selected,open,clear:reset,mode,local:p.local}
 const ids=target?[target.id]:selected.map(x=>x.id)
 const panel=mode&&<div className="shade workShade" onMouseDown={e=>{if(e.target===e.currentTarget)close()}}><div className="sheet workSheet"><button id="close" onClick={close}><X/></button>
 {mode==='command'&&<Commands {...{d,labels,choose:navigate,open,go,hotkey}}/>}
 {mode==='quick'&&<Quick r={target} open={open}/>}
 {mode==='intel'&&<Intelligence {...common}/>}
 {mode==='manage'&&<Management {...common}/>}
 {['similar','trash','history','batch'].includes(mode)&&<Organize {...common}/>}
 {mode==='tab'&&<><h2>在新标签打开</h2><div className="row flexwrap">{[...Object.keys(labels),...d.subjects,...Object.keys(shelves)].map(k=><button key={k} onClick={()=>switchTo(k)}>{titleFor(k)}</button>)}</div></>}
 {mode==='new'&&<><h2>{parent?'在「'+titleFor(parent)+'」新建子栏目':'创建栏目'}</h2><p>栏目保存文件引用，原学科和存放位置不变。</p><form className="row" onSubmit={async e=>{e.preventDefault();await act('shelf_new',{title,shelf:parent});close()}}><input autoFocus placeholder="栏目名称" maxLength={30} value={title} onChange={e=>name(e.target.value)}/><button disabled={!title.trim()} className="primary">创建</button></form></>}
 {mode==='assign'&&<><h2>加入栏目</h2><p>已选 {ids.length} 份。栏目不会复制文件或更改隐私范围。</p>{!Object.keys(shelves).length&&<p>请先从侧栏创建栏目。</p>}{Object.keys(shelves).map(k=><button key={k} onClick={async()=>{await act('shelf_files',{shelf:k,ids});close();reset()}}><Folder/>{shelves[k].parent?titleFor(shelves[k].parent)+' / ':''}{titleFor(k)}</button>)}</>}
 </div></div>
 const popup=menu&&target&&<div className="menuWrap" onMouseDown={e=>{if(e.target===e.currentTarget)m(null)}} onContextMenu={e=>{e.preventDefault();m(null)}}><div className="fileMenu" style={menu} onClick={()=>m(null)}>
 <button onClick={()=>open(target)}><FileText/>详情与分类</button><button onClick={()=>go('quick',target)}><BookOpen/>快速预览</button>
 <button onClick={()=>act('open',{id:target.id})}><ArrowUpRight/>打开副本</button><button onClick={()=>act('reveal',{id:target.id})}><FolderOpen/>所在文件夹</button>
 {['favorite','pin'].map(k=><button key={k} onClick={()=>act('org_flag',{kind:k,id:target.id,enabled:!flags[k].includes(target.id)})}>{k==='favorite'?<Star/>:<Pin/>}{flags[k].includes(target.id)?'取消':''}{titleFor(k)}</button>)}
 <button onClick={()=>{select([target]);B(true);go('intel')}}><Sparkles/>智能研读</button>
 <button onClick={()=>go('assign',target)}><Plus/>加入栏目</button>
 {shelves[v]&&<button onClick={()=>act('shelf_files',{shelf:v,ids:[target.id],remove:true})}>从当前栏目移除</button>}
 <button onClick={()=>{B(true);toggle(target)}}><SquareCheck/>{has(target)?'取消选择':'多选'}</button>
 <button onClick={()=>{if(confirm('移入资料库回收站？可恢复，不删除磁盘文件。'))act('org_trash',{id:target.id}).then(reset)}}><Trash2/>移入回收站</button>
 </div></div>
 return {side,top,home,toolsNav,go,file,badge,cards,navProps,selectedBar,panel,popup,gallery,G,open,hotkey,actions:<>
 {shelves[v]&&<button onClick={async()=>{if(confirm('删除此栏目？保留所有文件。')){await act('shelf_remove',{shelf:v});navigate('all')}}}>删除栏目</button>}
 {!['pending','home'].includes(v)&&<button onClick={()=>multi||selected.length?reset():B(true)}><SquareCheck/>多选</button>}</>}
}

