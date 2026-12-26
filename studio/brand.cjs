const fs=require('fs'),path=require('path'),{nativeImage,shell}=require('electron')
const defs=require('../brand-defaults.json')
const clean=(x={})=>{
 const b={...defs}
 for(const k of Object.keys(b)){
 const v=x[k]
 if(typeof b[k]==='number'){
 const [min,max]={radius:[0,20],sidebar:[202,290],scale:[85,120],logoSize:[20,38],splashSize:[50,200]}[k]
 if(Number.isInteger(v))b[k]=Math.min(max,Math.max(min,v))
 }else if(typeof v==='string'){
 if(['logo','symbol'].includes(k)){
 if(v&&v.length<=500000&&/^data:image\/png;base64,[A-Za-z0-9+/=]+$/.test(v)){
 const buf=Buffer.from(v.split(',')[1],'base64')
 if(buf.length<24||buf.readUInt32BE(16)!==256||buf.readUInt32BE(20)!==256)throw Error('请选择 256 像素图标或重新上传图片')
 const image=nativeImage.createFromBuffer(buf)
 if(image.isEmpty())throw Error('无法识别图片')
 b[k]=image.toDataURL()}
 }else if(['accent','paper','menu','ink'].includes(k)){if(/^#[a-f0-9]{6}$/i.test(v))b[k]=v}
 else if(k==='fontFamily'){if(['Microsoft YaHei UI','SimSun','KaiTi','DengXian','Microsoft JhengHei UI'].includes(v))b[k]=v}
 else if(v.trim())b[k]=v.replace(/[\x00-\x1f\u202a-\u202e\u2066-\u2069]/g,'').trim().slice(0,k==='notice'?8:k==='product'?30:50)
 }}
 if(/[<>:"/\\|?*]|[. ]$|^(con|aux|prn|nul|com\d|lpt\d)(\.|$)/i.test(b.product))throw Error('应用名称不可用作 Windows 快捷方式名')
 return b
}
function ico(img){
 const sizes=[16,20,24,32,40,48,64,128,256],head=Buffer.alloc(6+16*sizes.length),parts=[head]
 head.writeUInt16LE(1,2);head.writeUInt16LE(sizes.length,4)
 let off=head.length
 sizes.forEach((n,i)=>{const p=img.resize({width:n,height:n,quality:'best'}).toPNG(),j=i*16+6
 head[j]=head[j+1]=n%256;head.writeUInt16LE(1,j+4);head.writeUInt16LE(32,j+6);head.writeUInt32LE(p.length,j+8);head.writeUInt32LE(off,j+12);off+=p.length;parts.push(p)})
 return Buffer.concat(parts)
}
function setup(base,test){
 const dir=path.join(base,test?'check-brand':'branding'),file=path.join(dir,'brand.json')
 let current=clean(defs),icon=path.join(base,'YC-Library.ico')
 const route=b=>b.symbol||b.logo?path.join(dir,'icon-'+require('crypto').createHash('sha256').update(b.symbol||b.logo).digest('hex').slice(0,16)+'.ico'):path.join(base,'YC-Library.ico')
 try{current=clean(JSON.parse(fs.readFileSync(file,'utf8')));if(fs.existsSync(route(current)))icon=route(current)}catch{}
 if(current.symbol||current.logo){
 fs.mkdirSync(dir,{recursive:true});icon=route(current)
 if(!fs.existsSync(icon))fs.writeFileSync(icon,ico(nativeImage.createFromDataURL(current.symbol||current.logo)))
 }
 const get=()=>({current,defaults:defs,icon})
 function save(x,app,appId){
 const b=clean(x),next=route(b)
 fs.mkdirSync(dir,{recursive:true})
 if(b.symbol||b.logo)fs.writeFileSync(next,ico(nativeImage.createFromDataURL(b.symbol||b.logo)))
 let skipped=false
 if(!test)for(const folder of [app.getPath('desktop'),path.join(app.getPath('appData'),'Microsoft/Windows/Start Menu/Programs')]){
 const old=path.join(folder,current.product+'.lnk'),dest=path.join(folder,b.product+'.lnk')
 try{
 if(!fs.existsSync(old))continue
 const info=shell.readShortcutLink(old)
 if(info.target.toLowerCase()!==process.execPath.toLowerCase())continue
 if(old.toLowerCase()!==dest.toLowerCase()&&fs.existsSync(dest)){skipped=true;continue}
 if(!shell.writeShortcutLink(old,'update',{icon:next,iconIndex:0,description:b.product,appUserModelId:appId})){skipped=true;continue}
 if(old!==dest)fs.renameSync(old,dest)
 }catch{skipped=true}
 }
 fs.writeFileSync(file+'.tmp',JSON.stringify(b));fs.renameSync(file+'.tmp',file)
 current=b;icon=next
 return {...get(),skipped}
 }
 return {get,save,clean}
}
module.exports={setup}
