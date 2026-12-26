const {contextBridge,ipcRenderer}=require('electron')
contextBridge.exposeInMainWorld('desk',{brand:ipcRenderer.sendSync('read-brand'),onCommand:fn=>{const handler=()=>fn();ipcRenderer.on('command',handler);return ()=>ipcRenderer.removeListener('command',handler)},call:(op,data)=>ipcRenderer.invoke('call',op,data),exit:()=>ipcRenderer.send('exit')})
