import React,{useEffect,useState} from 'react'
import {ArrowUpRight,Undo2} from 'lucide-react'
const privateView=(s:string)=>['个人资料','店铺资料'].includes(s)
const titles:any={batch:'批量操作',trash:'资料库回收站',history:'操作历史',similar:'相似文件'}
const ops:any={move:'更改学科',rename:'批量改名',favorite:'加入收藏',pin:'置顶',trash:'移入回收站'}
const warn='移出独立资料后，若已授权 DeepSeek，文件标题和正文片段可能发送到云端。'
const trashNote='文件会从资料库和查找结果中隐藏，磁盘副本保留，可在这里恢复。已回收的原稿不会还原。'
const divider={borderBottom:'1px solid var(--edge)',padding:'12px 0',gap:12}
export default function Organize({d,act,close,open,selected,mode,clear}:any){
 const [list,L]=useState<any[]>([]),[busy,B]=useState(false),[error,E]=useState(''),[q,Q]=useState(''),[op,O]=useState('move'),[sub,S]=useState(d.subjects[0]),[prefix,P]=useState(''),[suffix,F]=useState(''),[number,N]=useState(false),[failures,Y]=useState<string[]>([])
 const load=async()=>{
 if(mode==='batch')return
 const a=await act(mode==='trash'?'org_list':'org_'+mode,{})
 L(a.items)}
 async function run(fn:()=>Promise<any>){
 if(busy)return
 B(true);E('')
 try{await fn()}catch(e:any){E(e.message||'操作失败，请重试')}finally{B(false)}}
 useEffect(()=>{run(load)},[mode])
 const items=(selected||[]).map((r:any,i:number)=>({id:r.id,name:r.name,subject:r.subject,target:prefix+(number?String(i+1).padStart(2,'0')+' ':'')+r.name.replace(/\.[^.]+$/,'')+suffix}))
 function submit(){
 const leaving=op==='move'&&!privateView(sub)&&items.some((r:any)=>privateView(r.subject))
 if(!confirm('确认对 '+items.length+' 份副本执行「'+ops[op]+'」？'+(op==='move'?'目标栏目为「'+sub+'」。':'')+(leaving?warn:'')+(op==='trash'?trashNote:'')))return
 run(async()=>{const a=await act('org_batch',{op,items,subject:sub,confirmed:leaving});clear();if(a.failures.length)Y(a.failures);else close()})}
 const matches=list.filter((x:any)=>[x.name,x.kind,x.detail,x.subject,x.a?.name,x.b?.name].join(' ').toLowerCase().includes(q.toLowerCase()))
 const entry=(r:any)=><button key={r.id} title={r.name} style={{width:'100%',whiteSpace:'normal',textAlign:'left',marginTop:5}} onClick={()=>open(r)}><ArrowUpRight/>{r.name}<small style={{marginLeft:'auto',whiteSpace:'nowrap'}}>{r.subject}</small></button>
 function mutate(op:string,data:any,prompt?:string){if(prompt&&!confirm(prompt))return;run(async()=>{await act(op,data);await load()})}
 return <div>
 <h2>{titles[mode]}</h2>
 {mode==='batch'&&(!failures.length?<><p>已选择 {items.length} 份。只修改资料库中的副本，逐份执行。可在操作历史中逐条撤销。</p>
 <div className="row" style={{flexWrap:'wrap'}}>
 <select value={op} onChange={e=>O(e.target.value)}>{Object.entries(ops).map(([k,t])=><option value={k} key={k}>{String(t)}</option>)}</select>
 {op==='move'&&<select value={sub} onChange={e=>S(e.target.value)}>{d.subjects.map((s:string)=><option key={s}>{s}</option>)}</select>}
 {op==='rename'&&<><input placeholder="前缀" value={prefix} onChange={e=>P(e.target.value)}/><input placeholder="后缀" value={suffix} onChange={e=>F(e.target.value)}/><label><input type="checkbox" checked={number} onChange={e=>N(e.target.checked)}/>编号</label></>}
 <button className="primary" disabled={busy||!items.length||op==='rename'&&!prefix&&!suffix&&!number} onClick={submit}>确认操作</button></div>
 {op==='trash'&&<p>{trashNote}</p>}
 <div style={{maxHeight:'44vh',overflow:'auto'}}>{items.map((x:any)=><div key={x.id} style={divider}>{x.name}{op==='rename'&&<p>→ {x.target}{x.name.match(/\.[^.]+$/)?.[0]}</p>}{op==='move'&&<p>{x.subject} → {sub}</p>}</div>)}</div></>:<><h3>未处理的文件</h3>{failures.map((x,i)=><p key={i}>{x}</p>)}</>)}
 {mode!=='batch'&&<>
 <p>{{trash:trashNote,history:'显示最近 500 条操作。可撤销最近的更名、归类和标记操作。原稿回收记录仅供查询。',similar:'在本机对比规范化文件名和已索引正文前 3,000 字的片段，最多显示 120 组。相似度仅供参考，请打开核对。'}[mode as 'trash'|'history'|'similar']}</p>
 <div className="row"><input value={q} placeholder="筛选文件或操作" onChange={e=>Q(e.target.value)}/><button disabled={busy} onClick={()=>run(load)}>刷新</button></div>
 {!busy&&!matches.length&&!error&&<p>{q?'没有匹配的记录':'暂无记录'}</p>}
 <div style={{maxHeight:'52vh',overflow:'auto'}}>
 {mode==='trash'&&matches.map(r=><div className="row" key={r.id} style={divider}><div style={{flex:1}}>{r.name}<p>{r.subject} · {r.health}</p></div><button disabled={busy} onClick={()=>mutate('org_restore',{id:r.id})}><Undo2/>恢复</button></div>)}
 {mode==='history'&&matches.map(x=><div key={x.seq} style={divider} className="row"><div style={{flex:1}}><b>{x.kind}</b>　<small>{x.time}</small><p style={{margin:'5px 0'}}>{x.name}{x.detail?'\n'+x.detail:''}</p></div>{x.undo&&<button disabled={busy} onClick={()=>mutate('org_undo',{seq:x.seq,confirmed:!!x.leaving},'撤销「'+x.kind+'」？'+(x.leaving?warn:''))}><Undo2/>撤销</button>}</div>)}
 {mode==='similar'&&matches.map((x,i)=><div key={i} style={divider}><small>{x.score?'正文片段相似度约 '+x.score+'%':'文件名相似'}</small>{entry(x.a)}{entry(x.b)}</div>)}
 </div></>}
 {busy&&<p>正在处理…</p>}{error&&<p role="alert">{error}</p>}
 </div>}
