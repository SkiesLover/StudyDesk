// Locally signed application-layer updates. No downloads, no installation commands.
const fs=require('fs'),path=require('path'),crypto=require('crypto')
const allow=new Set('studio/bundle.js studio/theme.css studio/preferences.css studio/workspace.css api.py jobs.py reader.py library.py cleanup.py lite.py management.py intelligence.py organize.py shelves.py notice.py sections.py brain.py bridge.py'.split(' '))
const version=v=>{if(!/^\d{1,5}\.\d{1,5}\.\d{1,5}$/.test(v))throw Error('版本格式不正确');return v.split('.').reduce((a,x)=>a*100000+Number(x),0)}
function setup(base){
 const config=path.join(base,'release-options.json'),status=path.join(base,'release-status.json')
 const read=(f,def)=>fs.existsSync(f)?JSON.parse(fs.readFileSync(f,'utf8')):def
 const write=(f,obj)=>{fs.writeFileSync(f+'.tmp',JSON.stringify(obj));fs.renameSync(f+'.tmp',f)}
 const get=()=>({...read(config,{enabled:false,folder:'',key:''}),...read(status,{version:'2.0.0',message:''})})
 function save({enabled,folder,key}){
 if(enabled){
 if(!path.isAbsolute(folder)||folder.startsWith('\\\\')||!fs.statSync(folder).isDirectory())throw Error('请先选择本地发布目录')
 if(!/^[0-9a-f]{64}$/i.test(key))throw Error('需要 64 位十六进制 Ed25519 发布公钥')
 }
 write(config,{enabled:!!enabled,folder,key});return get()
 }
 function apply(){
 const opt=get()
 if(!opt.enabled)return
 const input=path.join(opt.folder,'YCStudyDesk.ycup')
 if(!fs.existsSync(input))return
 if(fs.statSync(input).size>16*1024*1024)throw Error('发布包超出上限')
 const {body,signature}=read(input)
 const key=crypto.createPublicKey({format:'der',type:'spki',key:Buffer.from('302a300506032b6570032100'+opt.key,'hex')})
 if(!crypto.verify(null,Buffer.from(body),key,Buffer.from(signature,'base64')))throw Error('签名校验未通过')
 const pkg=JSON.parse(body)
 if(pkg.app!=='YCStudyDesk'||version(pkg.version)<=version(opt.version))return
 const files=Object.entries(pkg.files)
 if(!files.length||files.some(([k,v])=>!allow.has(k)||typeof v!=='string'||!v.length))throw Error('发布包内容无效')
 const dir=path.join(base,'release-backup',String(Date.now()))
 fs.mkdirSync(dir,{recursive:true})
 const staged=files.map(([k,v])=>{
 const dest=path.join(base,k),backup=path.join(dir,path.basename(k)),temp=backup+'.next'
 fs.copyFileSync(dest,backup);fs.writeFileSync(temp,Buffer.from(v,'base64'))
 return {dest,temp,backup}})
 const done=[]
 try{
 for(const x of staged){fs.renameSync(x.temp,x.dest);done.push(x)}
 write(status,{version:pkg.version,message:'已安装签名更新 '+pkg.version})
 }catch(err){for(const x of done)fs.copyFileSync(x.backup,x.dest);throw err}
 }
 return {get,save,run:()=>{try{apply()}catch(e){try{write(status,{version:get().version,message:'更新未完成，已保留原版本。'+e.message})}catch{}}}}
}
module.exports={setup,allow}

