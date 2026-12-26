import React,{useState,useEffect} from 'react'
import {SlidersHorizontal,Palette,Bell,Sparkles,Database,BrainCircuit,Files,Keyboard,Search,ShieldCheck,Check,ChevronRight} from 'lucide-react'
import Brand,{brand} from './Brand'
import Controls from './Settings'
export const initial={home:'all',sort:'time',compact:false,fold:false,counts:true,pageSize:30,refresh:8,theme:'dark',accent:'#287bd1',font:14,contrast:false,motion:true,intro:true,colors:true,examples:true,local:false,context:true,custom:false,instructions:'',enter:true,limit:20,date:'relative',confirmOpen:false}
export function readPrefs(){
 try{return {...initial,...JSON.parse(localStorage.getItem('library.v2')||'{}')}}catch{return initial}}
const groups=[
 ['常规',SlidersHorizontal,'启动 开机 自启 首页 后台 自动刷新 默认'],
 ['外观',Palette,'主题 深色 浅色 系统 颜色 强调色 字体 字号 动效 对比度 动画 彩色'],
 ['文件与视图',Files,'排序 默认 每页 分页 列表 侧栏 数量 日期 标签 表格 紧凑'],
 ['通知',Bell,'弹窗 位置 持续时间 停留时间 文件名 隐私 提醒 动画 导入 隐藏'],
 ['个性化',Sparkles,'自定义指令 记忆 上下文 对话 搜索 示例 发送 结果'],
 ['DeepSeek',BrainCircuit,'模型 API 密钥 共享 云端 本地 连接 授权'],
 ['整理与清理',Database,'实时 监测 整理间隔 扫描频率 周期 微信 桌面 回收站 ChatGPT 原稿 清理记录 扫描 检查 健康'],
 ['数据与隐私',ShieldCheck,'导出 清空 对话 重置 文件安全 确认'],
 ['快捷键与帮助',Keyboard,'快捷键 使用说明 关于 帮助 快速查找'],
 ['品牌定制',Palette,'Logo 图标 品牌 标志 名称 文字 文案 布局 字体 导入 导出']
] as const
export default function Prefs({onSave,d,act,p,update,clear,chat,exportData}:any){
 const [tab,S]=useState(0),[q,Q]=useState(''),[busy,W]=useState(false)
 const filtered=groups.map(([name,,keywords],i)=>({i,key:name+keywords})).filter(a=>a.key.toLowerCase().includes(q.trim().toLowerCase()))
 const page=filtered.some(x=>x.i===tab)?tab:filtered[0]?.i??-1
 const n=d.noticePrefs||{duration:4.4,position:'br',privacy:false,motion:true}
 async function run(op:string,data:any={}){if(busy)return;W(true);try{await act(op,data)}catch{}finally{W(false)}}
 function setting(k:string,title:string,help='',opts?:any[],external?:any){
 const value=external?external.value:p[k],change=external?external.change:(x:any)=>update({[k]:x})
 return <div className="setting" key={k}><div>{title}{help&&<p>{help}</p>}</div>
 {opts?<select aria-label={title} value={String(value)} onChange={e=>change(opts[e.target.selectedIndex][0])} disabled={busy}>{opts.map(([x,t])=><option key={String(x)} value={String(x)}>{t}</option>)}</select>:
 <button type="button" aria-label={title} role="switch" aria-checked={!!value} disabled={busy} onClick={()=>change(!value)}><i/></button>}</div>}
 function notice(k:string,title:string,help='',opts?:any[]){return setting(k,title,help,opts,{value:n[k],change:(x:any)=>run('noticePrefs',{...n,[k]:x})})}
 function online(k:string,title:string,value:boolean,help:string){return setting(k,title,help,undefined,{value,change:(enabled:boolean)=>run(k,{enabled})})}
 return <div className="preferences">
 <div className="prefnav"><h2>设置</h2><label><Search/><input placeholder="搜索设置" aria-label="搜索设置" value={q} onChange={e=>{Q(e.target.value);S(-1)}}/></label>
 {filtered.map(({i})=>{const [name,Icon]=groups[i];return <button key={i} data-page={i} className={page===i?'active':''} onClick={()=>S(i)}><Icon/>{name}</button>})}
 {!filtered.length&&<p>没有匹配的设置</p>}</div>
 <div className="prefbody" ref={el=>{if(el&&el.dataset.page!==String(page)){el.scrollTop=0;el.dataset.page=String(page)}}}>
 <h2>{groups[page]?.[0]||'试试其他关键词'}</h2>
 {page===0&&<>
 {online('autostart','开机自启',d.autostart,'登录 Windows 后在后台启动资料库。')}
 {setting('home','启动时打开','下次启动时生效。',[['home','工作台'],['favorite','收藏'],['recent','最近打开'],['all','全部资料'],['today','今日整理'],['pending','待分类'],['health','文件健康'],...d.subjects.map((s:string)=>[s,s])])}
 {setting('refresh','自动刷新列表','仅影响打开窗口时的列表更新频率。',[[5,'5 秒'],[8,'8 秒'],[15,'15 秒'],[30,'30 秒'],[60,'1 分钟']])}
 {setting('fold','启动时折叠侧栏','可随时通过左上角的侧栏按钮展开。')}
 <h3>后台运行</h3><p>关闭窗口后，资料库会继续在后台运行。要完全退出，请点击侧栏底部的电源按钮。</p>
 <button onClick={()=>{Q('');S(6)}}>管理实时整理和原稿清理 <ChevronRight/></button></>}
 {page===1&&<>
 {setting('theme','主题','',[['dark','深色'],['light','浅色'],['system','跟随系统']])}
 <div className="setting">强调色<div className="swatches">{['#287bd1','#7354be','#158368','#be5937','#b14176','#666666'].map((x,i)=><button aria-label={['蓝色','紫色','绿色','橙色','玫红','石墨'][i]} key={x} style={{background:x}} onClick={()=>update({accent:x})}>{p.accent===x&&<Check/>}</button>)}</div></div>
 {setting('font','文件名和对话字号','',[[13,'小'],[14,'标准'],[16,'大'],[18,'特大']])}
 {setting('contrast','增强文字对比度')}
 {setting('motion','界面动效','关闭后停用界面过渡和启动动画。')}
 {setting('intro','启动时显示图书馆标志','随界面动效一起生效。')}
 {setting('colors','彩色文件标签')}</>}
 {page===2&&<>
 {setting('compact','默认视图','',[[false,'表格'],[true,'紧凑列表']])}
 {setting('sort','默认排序','',[['time','最新整理'],['name','按名称'],['size','按大小']])}
 {setting('pageSize','每页文件数','',[15,30,50,100].map(x=>[x,x+' 份']))}
 {setting('date','整理日期','',[['relative','今天显示时间'],['date','完整日期']])}
 {setting('counts','侧栏显示文件数量')}</>}
 {page===3&&<>
 {online('notice','导入时弹窗提醒',d.notice,'仅成功导入新文件时提醒，连续导入会合并。')}
 {notice('position','显示位置','',[['br','右下角'],['bl','左下角'],['tr','右上角'],['tl','左上角']])}
 {notice('duration','停留时间','鼠标悬停时暂停倒计时。',[3,4.4,7,10].map(x=>[x,x+' 秒']))}
 {notice('privacy','隐藏文件名和栏目','适合投屏或共享屏幕时使用。')}
 {notice('motion','通知动画')}</>}
 {page===4&&<>
 {setting('context','参考本次对话','查找时参考近期提问。不会跨会话建立长期记忆。')}
 {setting('examples','显示示例问题')}
 {setting('enter','发送快捷键','',[[true,'Enter'],[false,'Ctrl + Enter']])}
 {setting('limit','最多显示匹配结果','仅限制展示数量。',[3,5,10,20,50].map(x=>[x,x+' 份']))}
 {setting('custom','自定义查找指令','仅在授权云端检索时随问题发送给 DeepSeek。请勿输入密钥或个人信息。')}
 <textarea value={p.instructions} disabled={!p.custom} maxLength={300} placeholder="例如，优先匹配有详细解析的原卷，简短说明命中依据。" onChange={e=>update({instructions:e.target.value})}/><p>{p.instructions.length} / 300　仅保存在本机，关闭开关后停止使用。</p></>}
 {page===5&&setting('local','对话查找仅在本机进行','即使已允许共享，也不发送对话。命名建议仍遵循下方授权。')}
 {page===6&&<>{online('watch','实时整理',d.status.watch,'监测桌面、微信和 ChatGPT 输出目录。')}
 {setting('scanSeconds','自动整理间隔','从上次扫描完成后开始计时。暂停时仍可手动扫描。',[10,15,30,60,120,300,600,900,1800,3600].map(x=>[x,x<60?x+' 秒':x===3600?'1 小时':x/60+' 分钟']),{value:d.status.scanSeconds,change:(seconds:number)=>run('scanSeconds',{seconds})})}
 <div className="row"><button onClick={()=>run('scan')}>立即扫描</button><button onClick={()=>run('check')}>检查文件健康</button></div>
 <p>已索引 {d.status.indexed} 份，已检查 {d.status.checked} 份，异常 {d.status.errors} 份。</p></>}
 <div hidden={page!==9}><Brand onSave={onSave}/></div>
 <Controls d={d} act={act} page={page}/>
 {page===7&&<>
 {setting('confirmOpen','打开副本前确认','包括使用 Enter 打开文件。')}
 <h3>当前对话</h3><p>本次有 {chat.length} 条提问。导出文件包含问答文本，请妥善保存。清空仅删除本次会话中的记录。</p>
 <div className="row"><button disabled={!chat.length} onClick={()=>exportData('chat')}>导出对话</button><button disabled={!chat.length} onClick={()=>confirm('清空当前对话和匹配结果？')&&clear()}>清空对话</button></div>
 <h3>本机偏好</h3><p>导出不含 API 密钥、文件、对话和自定义指令。恢复默认值会清空自定义指令，不更改通知、云端授权、自启、监测或清理设置。</p>
 <div className="row"><button onClick={()=>exportData('prefs')}>导出界面偏好</button><button onClick={()=>confirm('恢复界面与查找偏好并清空自定义指令？')&&update(initial)}>恢复默认偏好</button></div>
 <button onClick={()=>{Q('');S(5)}}>管理 DeepSeek 共享权限 <ChevronRight/></button></>}
 {page===8&&<>
 {['Ctrl + ,|打开设置','Ctrl + F|定位搜索框','Ctrl + K|命令面板','空格|预览当前文件','Ctrl + A|全选当前页','Ctrl + 点击|多选文件或新开栏目标签','Esc|关闭面板','Enter|打开已聚焦的文件', (p.enter?'Enter':'Ctrl + Enter')+'|在对话框发送问题'].map(s=><div className="setting" key={s}>{s.split('|')[1]}<kbd>{s.split('|')[0]}</kbd></div>)}
 <h3>{brand.product}</h3><p>点击文件查看详情、定位副本或预览 PDF。店铺与个人资料仅在本机查找。普通资料在授权后可使用 DeepSeek 查找和建议名称。</p><p>除 API 设置和品牌定制需点击保存，其余选项更改后自动保存。</p></>}
 </div></div>}

