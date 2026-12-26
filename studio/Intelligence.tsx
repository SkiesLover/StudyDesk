import React,{useState,useEffect} from 'react'
const modes=['跨文件问答','摘要与校对','智能专题','试卷配对','批量归类','长期偏好']
const ops=['qa','summary','topics','pairs','move','prefs']
export default function Intelligence({d,act,close,open,local:forceLocal=false,selected=[]}:any){
 const [tab,T]=useState(0),[q,Q]=useState(''),[result,R]=useState<any>(),[busy,W]=useState(false),[mark,M]=useState<string[]>([]),[topic,J]=useState(0)
 const ids=selected.map((i:any)=>i.id)
 const local=forceLocal||(()=>{try{return JSON.parse(localStorage.getItem('library.v2')||'{}').local}catch{return true}})()
 async function go(i:number,options:any={}){
 if(busy)return
 W(true);J(0);M([]);R(undefined)
 try{R(await act('ai_'+ops[i],{ids,q,...options}))}catch{}finally{W(false)}
 }
 function change(i:number){if(busy)return;T(i);Q('');R(undefined);M([]);if(![0,4].includes(i))go(i,{q:''})}
 function file(it:any,hit?:any){
 return <button style={{whiteSpace:'normal',overflowWrap:'anywhere',textAlign:'left',maxWidth:'100%',margin:'5px 0'}} onClick={()=>open(hit?{...it,hit}:it)}>{it.name}{hit?' · 第 '+hit.page+' 页':''}</button>}
 const section:React.CSSProperties={padding:'12px 0',borderBottom:'1px solid var(--edge)'}
 const row:React.CSSProperties={flexWrap:'wrap',gap:6,margin:'10px 0'}
 const r=result
 return <div className="studyTools">
 <h2>学习助手</h2><p>{ids.length?'限定所选 '+ids.length+' 份中的普通资料':'全部普通资料'}　独立资料不参与分析</p>
 <div className="row" style={row}>{modes.map((s,i)=><button key={s} disabled={busy} className={i===tab?'primary':''} onClick={()=>change(i)}>{s}</button>)}</div>
 {[0,2,4].includes(tab)&&<div className="row" style={row}>
 <input style={{flex:'1 1 240px'}} disabled={busy} maxLength={tab===2?30:300} placeholder={tab===0?'例如，电磁感应中如何判断电流方向？':tab===2?'输入专题关键词，留空浏览常见专题':'例如，把上周微信的电磁感应试卷归到物理'} value={q} onChange={e=>{Q(e.target.value);R(undefined)}} onKeyDown={e=>{if(e.key==='Enter'&&!e.nativeEvent.isComposing)go(tab)}}/>
 <button disabled={busy} onClick={()=>go(tab)}>{tab===0?'本机摘录':tab===2?'生成专题':'预览范围'}</button>
 {tab===0&&d.settings.share&&!local&&<button className="primary" disabled={busy||!q.trim()} onClick={()=>confirm('将脱敏问题和最多 8 份资料片段发送至 DeepSeek 生成回答，可能产生费用。确认发送？')&&go(0,{cloud:true})}>DeepSeek 综合回答</button>}</div>}
 {tab===0&&<p>本机按关键词选出相关原文并标明页码。{(!d.settings.share||local)&&'如需综合回答，请先在设置中授权 DeepSeek 并关闭仅本机查找。'}</p>}
 {busy&&<p>正在处理…</p>}
 {r&&tab===0&&<><p style={{whiteSpace:'pre-wrap',color:'var(--ink)'}}>{r.answer}</p>{r.refs.map((a:any,i:number)=><div key={a.id} style={section}>[{i+1}] {file(a.item,a)}<p>{a.snippet}</p></div>)}</>}
 {r&&tab===1&&<>
 <p>从前六页摘录重点。难度取自原文标识，置信度依据学科词频和标题判断，供人工复核。点击文件可更改学科。</p>
 <div className="row" style={row}><button disabled={!r.offset} onClick={()=>go(1,{offset:r.offset-12})}>上一页</button>{r.offset/12+1} / {Math.max(1,Math.ceil(r.total/12))}<button disabled={r.offset+12>=r.total} onClick={()=>go(1,{offset:r.offset+12})}>下一页</button></div>
 {r.items.map((a:any)=><div key={a.item.id} style={section}>{file(a.item)}<small>{a.item.subject}　{a.review?'建议复核':'匹配'}　{a.suggested||'学科不明确'} · 置信度{a.confidence}　难度 {a.difficulty}</small><p>{a.tags.join('　')}</p><p>{a.summary}</p></div>)}</>}
 {r&&tab===2&&<>{!r.topics.length?<p>没有命中专题</p>:<>
 <div className="row" style={row}><select value={topic} onChange={e=>J(+e.target.value)}>{r.topics.map((x:any,i:number)=><option key={i} value={i}>{x.topic} · {x.count} 份</option>)}</select>按正文和标题匹配，最多展示 60 份</div>
 {q&&r.topics[0].topic!==q.trim().toLowerCase()&&<p>未匹配到该关键词，以下为已有专题。</p>}
 {r.topics[topic]?.items.map((x:any)=><div key={x.id}>{file(x)}</div>)}</>}</>}
 {r&&tab===3&&<><p>按同一学科的文件名相似度推荐，所选文件可匹配库内其他答案。请核对版本，最多显示 100 对。</p>
 {!r.pairs.length&&<p>未发现相近版本</p>}{r.pairs.map((a:any,i:number)=><div key={i} style={section}><small>标题相似度 {a.score}%</small>{file(a.paper)}{file(a.answer)}</div>)}</>}
 {tab===4&&<p>支持整理日期、来源、科目和常见知识点。请核对实际识别的条件，勾选确认后才会移动副本，最多预览 60 份。</p>}
 {r&&tab===4&&r.items&&<>
 <p>{r.conditions} → {r.target}　{r.total} 份</p>
 {r.items.map((a:any)=><label key={a.id} style={section}><input type="checkbox" checked={mark.includes(a.id)} onChange={e=>M(e.target.checked?[...mark,a.id]:mark.filter(h=>h!==a.id))}/>{a.subject} · {a.name}</label>)}
 <div className="row" style={row}><button onClick={()=>M(mark.length===r.items.length?[]:r.items.map((a:any)=>a.id))}>{mark.length===r.items.length?'取消全选':'全选当前预览'}</button>
 <button className="primary" disabled={!mark.length} onClick={()=>confirm('确认将 '+mark.length+' 份副本移动至'+r.target+'？')&&go(4,{confirmed:mark,previous:Object.fromEntries(r.items.map((i:any)=>[i.id,i.subject]))})}>移动已选 {mark.length} 份</button></div></>}
 {r&&tab===4&&r.failures&&<p>{r.message}　{r.failures.join('、')}</p>}
 {r&&tab===5&&<>
 <p>偏好保存在本机，跨会话生效。收藏的专题会优先展示。回答风格仅用于云端综合回答。</p>
 <label style={section}>偏好专题<input value={r.focus} maxLength={32} placeholder="例如，数列" onChange={e=>R({...r,focus:e.target.value})}/></label>
 <label style={section}>回答风格<select value={r.style} onChange={e=>R({...r,style:e.target.value})}><option>简明</option><option>详细推导</option><option>对照比较</option></select></label>
 <label style={section}><input type="checkbox" checked={r.learn} onChange={e=>R({...r,learn:e.target.checked})}/>根据改科记录学习同系列分类</label>
 <p>开启后，名称去除数字及课次后相同、至少六个字符且没有冲突的新资料会沿用更正后的学科。关闭即可停用。独立资料不作为样本。</p>
 <button className="primary" onClick={()=>go(5,{save:true,focus:r.focus,style:r.style,learn:r.learn})}>保存并刷新偏好</button>
 {r.learn&&Object.entries(r.rules).map(([name,sub])=><p key={name}>{name} → {String(sub)}</p>)}</>}
 </div>
}

