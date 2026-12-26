import {brand} from './Brand'
import React,{useState,useEffect} from 'react'
function Releases({feed}:any){
 const [opt,U]=useState<any>(),[key,K]=useState(''),[msg,S]=useState('')
 const desk=(window as any).desk
 useEffect(()=>{desk.call('release_read',{}).then(({result}:any)=>{if(result){U(result);K(result.key)}})},[])
 if(!opt)return null
 async function save(enabled:boolean){
 const {result,error}=await desk.call('release_save',{enabled,key:key.trim(),folder:feed})
 if(error)S(error);else{U(result);S(enabled?'已开启签名更新':'已关闭自动更新')}
 }
 return <><h3>启动时自动更新　{opt.enabled?'已启用':'未启用'}</h3>
 <p>应用层版本 {opt.version}。启用后每次启动检查所选目录的 YCStudyDesk.ycup，验证 Ed25519 签名并安装较新版本。只填写独立核实过的发布公钥，不要输入私钥或 API 密钥。</p>
 {opt.enabled&&<p>已信任的目录　{opt.folder}。更换目录请先关闭自动更新再重新授权。</p>}
 <div className="row"><input value={key} disabled={opt.enabled} placeholder="发布公钥（64 位十六进制）" maxLength={64} onChange={e=>K(e.target.value)}/><button disabled={!opt.enabled&&(!feed||!key.trim())} onClick={()=>save(!opt.enabled)}>{opt.enabled?'关闭自动更新':'启用签名更新'}</button></div>
 <p>{msg||opt.message}</p></>
}
const tabs=['整理报告','监测范围','备份恢复','加密归档','API 用量','版本更新']
function bytes(n:number){if(!n)return '0 B';let i=Math.min(4,Math.floor(Math.log(n)/Math.log(1024)));return (n/1024**i).toFixed(1)+' '+['B','KB','MB','GB','TB'][i]}
const priceKeys=['输入未命中','输入缓存命中','输出']
export default function Management({d,act,close}:any){
 const [x,X]=useState<any>(),[tab,T]=useState(0),[busy,B]=useState(false),[rules,R]=useState<any>(),[file,F]=useState(''),[model,M]=useState(d.settings.model),[rate,P]=useState<string[]>(['','','']),[update,U]=useState<any>()
 const run=async(op:string,data:any={},after?:(v:any)=>void)=>{
  if(busy)return
  B(true)
  try{
   const r=await act('mg_'+op,data)
   if(after)after(r)
   else{const a=op==='report'?r:await act('mg_report',{day:x?.day})
    X(a)
    if(!rules||op==='rules')R(a.config)
    if(!x)P(a.config.rates[model]?.map(String)||['','',''])
   }
  }catch{}finally{B(false)}
 }
 useEffect(()=>{run('report')},[])
 if(!x)return <div><h2>系统管理</h2><button disabled={busy} onClick={()=>run('report')}>{busy?'正在读取…':'重新读取'}</button></div>
 const c=x.config
 const day=<div className="row"><input aria-label="报告日期" type="date" max={d.today} value={x.day} onChange={e=>e.target.value&&run('report',{day:e.target.value})}/><button onClick={()=>run('report',{day:d.today})}>今天</button><button onClick={()=>run('report',{day:x.day})}>刷新</button></div>
 const row:React.CSSProperties={display:'flex',alignItems:'center',justifyContent:'space-between',gap:8,padding:'10px 0',borderBottom:'1px solid var(--edge)',fontSize:13}
 const folder=(which:string,label:string)=><button onClick={()=>run('open',{which},()=>{})}>{label}</button>
 return <div><h2>系统管理</h2>
 <fieldset disabled={busy} style={{border:0,padding:0,margin:'16px 0 0',minWidth:0,opacity:busy?.6:1}}>
 <div className="row" style={{flexWrap:'wrap',gap:4,marginBottom:20}}>{tabs.map((s,i)=><button key={s} onClick={()=>T(i)} className={tab===i?'primary':''}>{s}</button>)}</div>
 {tab===0&&<>{day}<h3>当日入库　{x.report.reduce((s:number,r:any)=>s+r.n,0)} 份</h3>
 {x.report.map((r:any)=><div style={row} key={r.subject}><span>{r.subject}</span><span>{r.n} 份　{bytes(r.bytes)}</span></div>)}
 <p>按当前栏目统计当日新增且仍在库的副本。</p>
 <h3>操作记录</h3><p>{x.events.map((r:any)=>r.kind+' '+r.n+' 次').join('　')||'当天暂无操作'}</p>
 <h3>存储空间</h3><p>副本 {x.storage.n} 份，共 {bytes(x.storage.bytes)}　·　数据库 {bytes(x.db)}<br/>备份 {bytes(x.backups.reduce((s:number,r:any)=>s+r.size,0))}　·　资料库所在磁盘剩余 {bytes(x.free)}</p></>}
 {tab===1&&<>
 <h3>附加监测目录</h3><p>在默认来源以外递归扫描本机文件夹，新增来源保留原件。不要添加含私人文件或密钥的文件夹。移除监测不会删除已入库的副本。</p>
 {rules.paths.map((s:string)=><div style={row} key={s}><span>{s}</span><button onClick={()=>R({...rules,paths:rules.paths.filter((p:string)=>p!==s)})}>移除</button></div>)}
 <button onClick={()=>run('pick',{},r=>r.path&&!rules.paths.includes(r.path)&&R({...rules,paths:[...rules.paths,r.path]}))}>＋ 添加文件夹</button>
 <h3>格式白名单和黑名单</h3><p>适用于所有来源的自动扫描。勾选白名单后仅扫描选中格式，留空则扫描除黑名单外的所有支持格式。</p>
 {['allow','deny'].map((k,i)=><div key={k}><h3>{i?'排除格式':'允许格式'}</h3><div className="row" style={{flexWrap:'wrap'}}>{x.types.map((ext:string)=><button key={ext} aria-pressed={rules[k].includes(ext)} className={rules[k].includes(ext)?'primary':''} onClick={()=>{let other=i?'allow':'deny';R({...rules,[k]:rules[k].includes(ext)?rules[k].filter((e:string)=>e!==ext):[...rules[k],ext],[other]:rules[other].filter((e:string)=>e!==ext)})}}>{ext}</button>)}</div></div>)}
 <div style={row}><button onClick={()=>R(c)}>撤销修改</button><button className="primary" onClick={()=>run('rules',{paths:rules.paths,allow:rules.allow,deny:rules.deny})}>保存监测范围</button></div><p>从下一轮扫描起生效。已处理的文件不会重复导入。</p></>}
 {tab===2&&<>
 <h3>数据库快照</h3><p>包含索引、文件路径、正文及数据库设置，以明文保存在当前账户的应用目录。不能恢复丢失的文档，不含 API 密钥。</p>
 <div style={row}><label><input type="checkbox" checked={c.auto} onChange={e=>run('auto',{enabled:e.target.checked})}/>每日自动备份，保留最近七份自动快照</label><button className="primary" onClick={()=>run('backup')}>立即备份</button>{folder('backup','打开目录')}</div>
 {x.last&&<p>{x.last}</p>}
 {x.restore&&<div style={row}>待恢复 {x.restore}<button onClick={()=>run('restore',{name:''})}>取消恢复</button></div>}
 {x.backups.map((b:any)=><div key={b.name} style={row}>{b.name}　{bytes(b.size)}<button onClick={()=>confirm('下次完全退出并重启后，当前索引、监测和清理设置会被备份时的数据覆盖。将先备份当前数据库。若文件新增、移动、改名或缺失，恢复将中止。成功后自动暂停监测和原稿清理。继续？')&&run('restore',{name:b.name})}>恢复</button></div>)}
 </>}
 {tab===3&&<>
 <h3>个人资料的加密副本</h3><p>使用 Windows 当前用户凭据保护单个归档，仅限此电脑此账户解密。原稿、资料库副本及索引仍为明文。同一账户中的应用也可能解密，不能替代独立密码。单个文件不超过 64 MB。</p>
 <div className="row"><select style={{flex:1}} value={file} onChange={e=>F(e.target.value)}><option value="">{x.private.length?'选择个人资料':'暂无个人资料'}</option>{x.private.map((r:any)=><option key={r.id} value={r.id}>{r.name}</option>)}</select><button disabled={!file} className="primary" onClick={()=>run('vault',{id:file})}>加密归档</button></div>
 <h3>本机归档</h3><p>解密会创建新的明文副本并打开所在目录。使用后请自行妥善保管。</p>
 <div className="row">{folder('vault','归档目录')}{folder('opened','已解密目录')}</div>
 {x.vault.map((name:string)=><div key={name} style={row}>{name}<button onClick={()=>confirm('在应用的 recovered 目录另存一份明文副本？')&&run('recover',{name})}>解密另存</button></div>)}</>}
 {tab===4&&<>{day}<h3>DeepSeek 返回的用量</h3>
 {x.usage.length===0&&<p>当天没有用量记录。从此版本开始，仅统计返回用量的请求。</p>}
 {x.usage.map((r:any)=>{const a=c.rates[r.model];return <div style={row} key={r.model}><span>{r.model}　{r.n} 次<br/>输入 {r.p}，其中缓存命中 {r.h}，输出 {r.c}</span><span>{a?'估算 ¥'+(((r.p-r.h)*a[0]+r.h*a[1]+r.c*a[2])/1e6).toFixed(6):'待设置单价'}</span></div>})}
 <h3>估算单价</h3><p>每百万 Token 的人民币价格，按当前填写值回算。仅作参考，以服务商账单为准。</p>
 <select value={model} onChange={e=>{M(e.target.value);P(c.rates[e.target.value]?.map(String)||['','',''])}}><option>deepseek-flash</option><option>deepseek-v4-pro</option></select>
 {priceKeys.map((s,i)=><label style={row} key={s}>{s}<input type="number" min="0" step="any" value={rate[i]} onChange={e=>P(rate.map((v,j)=>i===j?e.target.value:v))}/></label>)}
 <button disabled={rate.some(v=>!v.trim())} onClick={()=>run('price',{model,values:rate.map(Number)})}>保存单价</button></>}
 {tab===5&&<><h3>{brand.product}　v{x.version}</h3><p>此版本增加了监测范围、每日统计、快照、加密归档与用量管理。</p>
 <h3>本地发布目录</h3><p>{c.feed||'尚未配置发布目录'}<br/>读取 update.json 中的 version、file 和 sha256。校验只核对文件和清单是否一致，不代表来源可信。此处不会执行安装包。</p>
 <div className="row"><button onClick={()=>run('pick',{},r=>{if(r.path){U(null);act('mg_feed',{path:r.path}).then(()=>act('mg_report',{day:x.day})).then(X).catch(()=>{})}})}>选择目录</button>{c.feed&&<><button onClick={()=>{U(null);run('check',{},r=>U(r.update))}}>检查更新</button><button onClick={()=>{U(null);run('feed',{path:''})}}>清除目录</button></>}</div>
 <Releases feed={c.feed}/>{update&&<p>{update.available?'发现新版本':'没有更新的版本'} v{update.version}<br/>{update.path}<br/>校验值匹配　{update.sha256}</p>}</>}
 </fieldset></div>
}
