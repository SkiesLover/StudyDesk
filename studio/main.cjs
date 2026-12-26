const {app,BrowserWindow,ipcMain,dialog,Tray,Menu}=require('electron'),path=require('path'),fs=require('fs')
const base=path.dirname(__dirname), test=process.argv.includes('--smoke'), bg=process.argv.includes('--background')
const branding=require('./brand.cjs').setup(base,test)
let product=branding.get().current.product
ipcMain.on('read-brand',e=>e.returnValue=branding.get())
const appId='YCStudyDesk.Source.Desktop'+(test?'.Test':'')
app.setName(product)
app.setAppUserModelId(appId)
app.setPath('userData',path.join(base,test?'check-profile':'profile'))
let hotkey="",tray,win,proc,ending=false,seq=0
const requests=new Map()
function show(){if(win){if(win.isMinimized())win.restore();win.show();win.focus()}}
if(!app.requestSingleInstanceLock()) app.quit()
else{
app.on('second-instance',(_,args)=>{if(!args.includes('--background'))show()})
app.on('before-quit',()=>{ending=true;tray?.destroy();proc?.stdin.end()})
app.whenReady().then(()=>{
 const releases=require('./release.cjs').setup(base)
 if(!test)releases.run()
 proc=require('child_process').spawn(path.join(base,'runtime/python.exe'),['-s','-u','bridge.py',...(test?['--test']:[])],{cwd:base,windowsHide:true,env:{...process.env,PYTHONUTF8:'1'}})
 proc.stderr.pipe(fs.createWriteStream(path.join(base,'bridge.log'),{flags:'a'}))
 proc.stdin.on('error',()=>{})
 proc.on('exit',()=>{if(!ending){dialog.showErrorBox('资料库','后台未能运行，请检查旧版是否已退出。');app.quit()}})
 require('readline').createInterface({input:proc.stdout}).on('line',line=>{
 let msg;try{msg=JSON.parse(line)}catch{return}
 requests.get(msg.id)?.(msg);requests.delete(msg.id)})
 ipcMain.handle('call',(e,op,data)=>new Promise(resolve=>{
 if(op==='brandCheck'||op==='brandSave'){
 try{
 if(op==='brandCheck')return resolve({result:branding.clean(data)})
 const r=branding.save(data,app,appId);product=r.current.product;app.setName(product)
 syncBrand();resolve({result:r})
 }catch(err){resolve({error:err.message})}
 return
 }
 if(op==='release_read')return resolve({result:releases.get()})
 if(op==='release_save'){
 if(test)return resolve({error:'只读测试'})
 try{
 if(data.enabled&&dialog.showMessageBoxSync(win,{type:'warning',buttons:['取消','信任该发布者'],cancelId:0,defaultId:0,message:'仅信任已独立核对的发布公钥',detail:'持有对应私钥的人将能更新本机应用代码。\n'+data.key+'\n'+data.folder})!==1)return resolve({error:'已取消'})
 return resolve({result:releases.save(data)})
 }catch(err){return resolve({error:err.message})}
 }
 if(op==='shortcut')return resolve({result:{key:hotkey}})
 if(op==='saveExport'){
 if(test||!['prefs','chat'].includes(data.kind)||typeof data.body!=='string')return resolve({error:'无法导出'})
 dialog.showSaveDialog(win,{title:'导出到本机',defaultPath:path.join(app.getPath('documents'),data.kind==='chat'?'资料库对话.json':'资料库偏好.json'),filters:[{name:'JSON',extensions:['json']}]}).then(async r=>{
 if(r.canceled)return resolve({result:false})
 if(path.extname(r.filePath).toLowerCase()!=='.json'||path.resolve(r.filePath).toLowerCase().startsWith(base.toLowerCase()+path.sep))return resolve({error:'请选择应用目录外的 JSON 文件'})
 await fs.promises.writeFile(r.filePath,data.body,{flag:'wx'});resolve({result:true})
 }).catch(()=>resolve({error:'无法写入，请选择未使用的文件名'}));return
 }
 const id=++seq;requests.set(id,resolve);proc.stdin.write(JSON.stringify({id,op,data})+'\n')
 }))
 ipcMain.on('exit',()=>app.quit())
 win=new BrowserWindow({width:1400,height:880,minWidth:940,minHeight:630,show:false,backgroundColor:'#191919',icon:branding.get().icon,titleBarStyle:'hidden',titleBarOverlay:{color:'#191919',symbolColor:'#aaa',height:42},webPreferences:{backgroundThrottling:!test,preload:path.join(__dirname,'preload.cjs'),sandbox:true,contextIsolation:true,nodeIntegration:false}})
 win.setAppDetails({appId,appIconPath:branding.get().icon,appIconIndex:0,relaunchCommand:'"'+process.execPath+'"',relaunchDisplayName:product})
 if(!test){
 for(const key of ['Alt+Space','Control+Alt+K']){
 if(require('electron').globalShortcut.register(key,()=>{show();win.webContents.send('command')})){hotkey=key;break}
 }
 tray=new Tray(branding.get().icon)
 tray.on('click',show)
 }
 function syncBrand(){
 const {current,icon}=branding.get()
 win.setIcon(icon);win.setTitle(current.title);win.webContents.setZoomFactor(current.scale/100)
 win.setAppDetails({appId,appIconPath:icon,appIconIndex:0,relaunchCommand:'"'+process.execPath+'"',relaunchDisplayName:product})
 if(!tray)return
 tray.setImage(icon);tray.setToolTip(product+(hotkey?' · '+hotkey:''))
 tray.setContextMenu(Menu.buildFromTemplate([
 {label:'打开'+product,click:show},
 {label:current.scan,click:()=>{
 const id=++seq
 requests.set(id,msg=>{if(msg.error)dialog.showErrorBox(product,msg.error);else tray.setToolTip(product+' · 已请求扫描')})
 proc.stdin.write(JSON.stringify({id,op:'scan',data:{}})+'\n')
 setTimeout(()=>{if(!ending)tray.setToolTip(product)},3000)
 }},
 {type:'separator'},{label:'退出'+product,click:()=>app.quit()}
 ]))
 }
 win.webContents.on('did-finish-load',syncBrand)
 if(!test){
 setTimeout(()=>{if(!ending)fs.writeFileSync(path.join(base,'tray-status.json'),JSON.stringify({pid:process.pid,hotkey,active:!tray.isDestroyed(),bounds:tray.getBounds()}))},2200)
 }
 win.webContents.setWindowOpenHandler(()=>({action:'deny'}))
 win.webContents.on('will-navigate',e=>e.preventDefault())
 win.on('close',e=>{if(!ending){e.preventDefault();win.hide()}})
 win.once('ready-to-show',()=>{if(!bg&&!test)show()})
 win.loadFile(path.join(__dirname,'index.html'))
})
}
