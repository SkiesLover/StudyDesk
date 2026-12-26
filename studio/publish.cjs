// Usage: node publish.cjs <version> <Ed25519-private-PEM> <output-directory>
const fs=require('fs'),path=require('path'),crypto=require('crypto'),{allow}=require('./release.cjs')
const [, ,version,pem,output]=process.argv
const key=crypto.createPrivateKey(fs.readFileSync(pem))
if(key.asymmetricKeyType!=='ed25519')throw Error('Expected Ed25519')
const files=Object.fromEntries([...allow].map(k=>[k,fs.readFileSync(path.join(__dirname,'..',k),'base64')]))
const body=JSON.stringify({app:'YCStudyDesk',version,files})
const signature=crypto.sign(null,Buffer.from(body),key).toString('base64')
fs.writeFileSync(path.join(output,'YCStudyDesk.ycup'),JSON.stringify({body,signature}),{flag:'wx'})
console.log(crypto.createPublicKey(key).export({type:'spki',format:'der'}).subarray(-32).toString('hex'))

