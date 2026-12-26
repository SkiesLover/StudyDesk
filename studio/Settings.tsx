import React, {useState} from 'react'

export default function Settings({d,act,page}:any) {
  const {settings,cleanup}=d
  const [model,setModel]=useState(settings.model)
  const [key,setKey]=useState('')
  const [share,setShare]=useState(settings.share)
  const [confirm,setConfirm]=useState(false)
  const [busy,setBusy]=useState('')
  const changed=!!key.trim() || model!==settings.model || share!==settings.share
  async function run(op:string,data:any={},after?:()=>void) {
    if(busy)return
    setBusy(op)
    try { await act(op,data); after?.() }
    catch { /* Parent displays action errors. */ }
    finally {setBusy('')}
  }
  function save(clear:boolean){
    run('settings',{key:clear?'':key.trim(),model,share:!clear && share,clear},()=>{
      setKey('')
      if(clear)setShare(false)
      setConfirm(false)
    })
  }
  function toggle(title:string,on:boolean,update:(on:boolean)=>void){
    return <label key={title} style={{display:'inline-flex',alignItems:'center',gap:7,cursor:'pointer'}}>
      <input type="checkbox" checked={!!on} disabled={!!busy} onChange={e=>update(e.target.checked)}
        style={{width:16,height:16,margin:0,accentColor:'#438aca'}}/>{title}
    </label>
  }
  const row:React.CSSProperties={gap:18,flexWrap:'wrap',alignItems:'center',margin:'12px 0'}
  return <div>
    {page===6&&<>
    <h3>归档后清理原稿</h3>
    <p>仅对勾选来源的新文件生效。归档至少 60 秒后，系统会再次校验副本，确认一致后将原稿移入回收站。微信原件移除后，聊天里的文件可能无法打开。</p>
    <div className="row" style={row}>
      {['桌面','微信','ChatGPT'].map(source=>toggle(source,cleanup.enabled.includes(source),enabled=>run('cleanup',{source,enabled})))}
    </div>
    <details>
      <summary style={{cursor:'pointer'}}>清理记录　{cleanup.waiting} 份等待中</summary>
      <div style={{maxHeight:210,overflowY:'auto',marginTop:8}}>
        {!cleanup.last.length && <p>暂无清理记录</p>}
        {cleanup.last.map((item:any,i:number)=><div key={i} style={{padding:'8px 0',borderTop:'1px solid #ffffff15',overflowWrap:'anywhere'}}>
          <small style={{opacity:.7}}>{item.at}　{item.source}　{item.note}</small>
          <div>{item.name}</div>
        </div>)}
      </div>
    </details>

    </>}
    {page===5&&<>
    <h3>模型与连接</h3>
    <div className="row" style={{...row,gap:8}}>
      <select aria-label="模型" value={model} disabled={!!busy} onChange={e=>setModel(e.target.value)}>
        <option>deepseek-flash</option><option>deepseek-v4-pro</option>
      </select>
      <input type="password" aria-label="API 密钥" autoComplete="off" style={{flex:'1 1 220px'}} maxLength={256}
        placeholder={settings.configured?'密钥已保存，留空不更换':'输入 API 密钥'}
        disabled={!!busy} value={key} onChange={e=>setKey(e.target.value)}/>
    </div>
    {toggle('允许 DeepSeek 处理检索与命名片段',share,setShare)}
    <p>开启后，问题、近期追问、脱敏标题和正文片段会发送给 DeepSeek，可能产生费用。店铺和个人资料仅在本机检索。</p>
    <div className="row" style={{...row,gap:8}}>
      <button className="primary" disabled={!!busy} onClick={()=>save(false)}>保存 API 设置</button>
      <button disabled={!!busy || changed || !settings.configured} title="使用已保存的密钥和模型测试" onClick={()=>run('test')}>{busy==='test'?'连接中…':'测试连接'}</button>
      {settings.configured && !confirm && <button disabled={!!busy} onClick={()=>setConfirm(true)}>移除密钥</button>}
    </div>
    {changed && <p>请先保存设置，再测试连接。</p>}
    {confirm && <div className="row" style={row}>
      确认从本机移除密钥并关闭共享？
      <button disabled={!!busy} onClick={()=>setConfirm(false)}>取消</button>
      <button disabled={!!busy} style={{color:'#f88e86'}} onClick={()=>save(true)}>确认移除</button>
    </div>}
    </>}
  </div>
}
