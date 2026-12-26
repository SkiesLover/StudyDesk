import React,{useState,useRef} from 'react'
import {Brush,Upload,Download,RotateCcw} from 'lucide-react'
const native=(window as any).desk
export const brand={...native.brand.current},defaults=native.brand.defaults
export const visual=()=>brand.logo||brand.symbol||'../YC-Library256.png'
const sections:any={
 '身份与通知':{product:'应用名、托盘和快捷方式',brand:'侧栏与面包屑名称',title:'窗口标题',loading:'启动提示',notice:'通知前缀'},
 '导航与栏目':{home:'工作台',all:'全部资料',today:'今日整理',health:'文件健康',pending:'待分类',favorite:'收藏',pin:'置顶',recent:'最近打开',library:'资料库分组',groups:'学科分组',private:'独立空间分组',shelves:'我的栏目',settings:'设置'},
 '查找与研读':{command:'命令面板',search:'搜索框提示',ai:'对话查找',welcome:'欢迎语',prompt:'对话框提示',example1:'示例一',example2:'示例二',example3:'示例三',intel:'智能研读',similar:'相似文件',history:'操作历史',trash:'回收站',manage:'系统管理'},
 '文件与表头':{scan:'立即扫描',table:'表格',list:'列表',gallery:'画廊',file:'文件名',category:'栏目',source:'来源',time:'整理时间',size:'大小',empty:'空列表',noMatch:'无搜索结果'}
}
export function applyBrand(){
 const el=document.documentElement
 const vars:any={'--badge':brand.logoSize+'px','--splash':brand.splashSize+'px','--rail':brand.sidebar+'px','--round':brand.radius+'px','--brandFont':brand.fontFamily,'--brandLogo':'url("'+visual()+'")'}
 for(const k of ['accent','menu','paper','ink']){if(brand[k])vars['--'+k]=brand[k];else el.style.removeProperty('--'+k)}
 for(const k in vars)el.style.setProperty(k,vars[k])
 document.title=brand.title
}
applyBrand()
export default function Brand({onSave}:any){
 const [b,B]=useState({...brand}),[msg,M]=useState(''),[busy,W]=useState(false)
 const file=useRef<HTMLInputElement>(null)
 function change(k:string,v:any){B({...b,[k]:v});M('尚未保存')}
 async function upload(k:string,f?:File){
 if(!f)return
 try{
 if(f.size>8*1024*1024||!['image/png','image/jpeg','image/webp'].includes(f.type))throw Error()
 const img=await createImageBitmap(f)
 const c=document.createElement('canvas');c.width=c.height=256
 const ratio=256/Math.max(img.width,img.height),w=img.width*ratio,h=img.height*ratio
 c.getContext('2d')!.drawImage(img,(256-w)/2,(256-h)/2,w,h);img.close();change(k,c.toDataURL())
 }catch{M('请选择 8 MB 以内的 PNG、JPG 或 WebP 图片。')}}
 async function save(){
 W(true)
 try{const r=await native.call('brandSave',b)
 if(r.error){M(r.error);return}
 Object.assign(brand,r.result.current);B({...brand});applyBrand();onSave()
 M(r.result.skipped?'已保存。快捷方式冲突或不可写，已保留原快捷方式。':'已应用到本机。')}
 finally{W(false)}}
 function download(){
 const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify(b,null,2)],{type:'application/json'}));a.download='brand-defaults.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),5000)}
 async function load(f?:File){
 if(!f)return
 try{if(f.size>1200000)throw Error()
 const v=JSON.parse(await f.text()),r=await native.call('brandCheck',v)
 if(r.error)throw Error()
 B(r.result);M('已载入预览，点击保存后生效。')
 }catch{M('品牌包无法读取，请使用导出的 JSON。')}}
 return <div className="brandEditor">
 <div className="brandTools row"><button className="primary" disabled={busy} onClick={save}>保存并应用</button><button onClick={()=>file.current?.click()}><Upload/>导入</button><input type="file" hidden ref={file} accept=".json" onChange={e=>{load(e.target.files?.[0]);e.target.value=''}}/><button onClick={download}><Download/>导出</button><button onClick={()=>{B({...defaults});M('已恢复预览，保存后生效。')}}><RotateCcw/>恢复默认</button></div>
 <p role="status">{msg||'导出的是当前预览，仅包含品牌文字、外观和图片。'}</p>
 <div className="brandMock" style={{background:b.paper||'var(--paper)',color:b.ink||'var(--ink)',fontFamily:b.fontFamily,borderRadius:b.radius}}>
 <div style={{background:b.menu||'var(--menu)'}}><b><img width={b.logoSize} src={b.logo||b.symbol||'../YC-Library256.png'}/>{b.brand}</b><span style={{borderLeft:'3px solid '+(b.accent||'var(--accent)')}}>{b.all}</span>{b.favorite}</div>
 <div><b>{b.title}</b><span>{b.search}</span><b>{b.table}　{b.list}　{b.gallery}</b></div></div>
 {['logo','symbol'].map(k=><div className="setting" key={k}><div>{k==='logo'?'品牌 Logo':'独立应用图标'}<p>{k==='logo'?'侧栏、启动动画与通知':'桌面、开始菜单、窗口与托盘，默认沿用 Logo'}</p></div>
 <label className="brandFile"><img width="34" src={b[k]||b.logo||b.symbol||'../YC-Library256.png'}/>选择图片<input type="file" hidden accept="image/png,image/jpeg,image/webp" onChange={e=>{upload(k,e.target.files?.[0]);e.target.value=''}}/></label><button onClick={()=>change(k,'')}>清除</button></div>)}
 <details open><summary>配色与布局</summary>
 <div className="row">{['accent','paper','menu','ink'].map((k,i)=><label key={k}>{['强调色','背景','侧栏','文字'][i]}<input type="color" value={b[k]||['#287bd1','#191919','#202020','#eeeeee'][i]} onChange={e=>change(k,e.target.value)}/></label>)}</div>
 <button onClick={()=>B({...b,accent:'',paper:'',menu:'',ink:''})}>配色跟随外观设置</button>
 <label>界面字体<select value={b.fontFamily} onChange={e=>change('fontFamily',e.target.value)}>{['Microsoft YaHei UI','SimSun','KaiTi','DengXian','Microsoft JhengHei UI'].map((k,i)=><option key={k} value={k}>{['微软雅黑','宋体','楷体','等线','微软正黑'][i]}</option>)}</select></label>
 {Object.entries({sidebar:['侧栏宽度',202,290],radius:['按钮圆角',0,20],logoSize:['侧栏标志',20,38],splashSize:['启动标志',50,200],scale:['界面缩放 %',85,120]}).map(([k,[label,min,max]])=><label key={k}>{label}<input type="range" min={min} max={max} value={b[k]} onChange={e=>change(k,+e.target.value)}/>{b[k]}</label>)}</details>
 {Object.entries(sections).map(([section,entries]:any)=><details key={section} open={section==='身份与通知'}><summary>{section}</summary>{Object.entries(entries).map(([k,t]:any)=>t&&<label key={k}>{t}<input value={b[k]} maxLength={k==='product'?30:k==='notice'?8:50} placeholder={defaults[k]} onChange={e=>change(k,e.target.value)}/></label>)}</details>)}
 <p>名称只影响显示，资料路径和学科规则不变。留空的文字会恢复默认。品牌包可替换源码根目录的 brand-defaults.json。</p></div>
}

