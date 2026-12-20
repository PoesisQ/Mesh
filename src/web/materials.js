'use strict';
const MB=1048576,LIMIT3=Number.MAX_SAFE_INTEGER,te3=new TextEncoder(),td3=new TextDecoder();
function ensure3(v,name='INVALID'){if(!v)throw Error(name)}
function opaque(){return crypto.randomUUID().replaceAll('-','')}
const now3=()=>Math.floor(Date.now()/1000);
function base64Of(bytes){let out='';for(let j=0;j<bytes.length;j+=24576)out+=btoa(String.fromCharCode(...bytes.subarray(j,j+24576)));return out}
function from64(b){const s=atob(b),v=new Uint8Array(s.length);for(let i=0;i<s.length;i++)v[i]=s.charCodeAt(i);return v}
async function digest3(bytes){return [...new Uint8Array(await crypto.subtle.digest('SHA-256',bytes))].map(x=>x.toString(16).padStart(2,'0')).join('')}
function sensitive3(name){return /(^|[\\/])(?:\.env($|\.)|id_rsa\b|id_ed25519\b|credentials\.json$|auth\.json$|[^/]*\.(?:pem|key|p12|pfx|kdbx)$)/i.test(name)}
function checkName(name){
 ensure3(typeof name==='string'&&name.length<=150&&name.trim()===name&&name&& !/[<>:"/\\|?*\x00-\x1f\u202a-\u202e\u2066-\u2069]/.test(name)&&!name.endsWith('.'),'NAME');
 ensure3(!sensitive3(name),'PRIVATE_FILE')
}
function checkSet(items,requireOne=true){
 ensure3(Array.isArray(items)&&(!requireOne||items.length)&&items.reduce((n,f)=>n+f.size,0)<=LIMIT3,'BATCH_LIMIT');
 const names=new Set();for(const f of items){checkName(f.name);ensure3(Number.isSafeInteger(f.size)&&f.size>=0,'BATCH_LIMIT');let k=f.name.normalize().toLowerCase();ensure3(!names.has(k),'DUPLICATE_NAME');names.add(k)}
}
function zipIndex(raw){
 const buf=new DataView(raw.buffer,raw.byteOffset,raw.byteLength),u16=i=>buf.getUint16(i,true),u32=i=>buf.getUint32(i,true);
 let i=raw.length-22,start=Math.max(0,i-65535);
 for(;i>=start&&u32(i)!==0x06054b50;i--){}
 ensure3(i>=start&&u16(i+20)+i+22===raw.length&&u16(i+4)===0&&u16(i+6)===0,'ZIP_INVALID');
 const count=u16(i+10);let q=u32(i+16),total=0,names=[],seen=new Set();
 if(q===0xffffffff||count===0xffff)return [];
 for(let k=0;k<count;k++){
    ensure3(q+46<=i&&u32(q)===0x02014b50,'ZIP_INVALID');
    const len=u16(q+28),name=td3.decode(raw.slice(q+46,q+46+len)).replaceAll('\\','/');
    ensure3(name&&!name.startsWith('/')&&!name.includes(':')&&!name.split('/').includes('..')&&!/[\0-\x1f]/.test(name)&&!seen.has(name.toLowerCase())&&(u32(q+38)>>>28)!==10,'ZIP_INVALID');
    ensure3(!sensitive3(name),'PRIVATE_FILE');
    seen.add(name.toLowerCase());total+=u32(q+24);
    if(!name.endsWith('/'))names.push(name.slice(0,180));q+=46+len+u16(q+30)+u16(q+32)
 }
 ensure3(q===i,'ZIP_INVALID');return names
}
async function part3(name,data,expected=''){
 let raw=typeof data==='string'?te3.encode(data):new Uint8Array(data);
 checkName(name);ensure3(raw.length<=LIMIT3,'BATCH_LIMIT');
 const sha=await digest3(raw);
 if(expected)ensure3(sha===expected,'BAD_FILE');
 let entries=[];if(/\.zip$/i.test(name))entries=zipIndex(raw);
 return {name,size:raw.length,sha,body:base64Of(raw),entries}
}
async function fileParts(files){
 const list=Array.from(files);checkSet(list);
 let results=[];for(const f of list)results.push(await part3(f.name,await f.arrayBuffer()));return results
}
function describe3(f){
 let ext=f.name.toLowerCase().split('.').pop();
 return [size(f.size),f.entries?.length?f.entries.length+' 个条目':/^(txt|md|csv|tsv|jsonl?|xml|html|css|js|py|ya?ml|log|toml|rst|tex|r|sql|ini|ts|java|rs|c|cpp|h|go|srt|docx|pptx|xlsx)$/.test(ext)?'可提取文字':'保存原件',f.sha.slice(0,8)].join(' · ')
}
function mime3(name){return ({md:'text/markdown',csv:'text/csv',txt:'text/plain',zip:'application/zip',png:'image/png',jpg:'image/jpeg',pdf:'application/pdf',json:'application/json',docx:'application/vnd.openxmlformats-officedocument.wordprocessingml.document'})[name.split('.').pop().toLowerCase()]||'application/octet-stream'}
function localFile3(f){return new File([from64(f.body)],f.name,{type:mime3(f.name)})}
function downloadPart(f){
 const url=URL.createObjectURL(localFile3(f)),a=document.createElement('a');a.href=url;
 a.download=f.name+(/\.(exe|com|lnk|url|hta|html?|reg|bat|cmd|msi|vbs|ps1|js|scr|jar|py|sh|wsf|cpl)$/i.test(f.name)?'.txt':'');
 if(window.kiwiAndroid39)window.kiwiAndroid39.save(localFile3(f),a.download);else a.click();setTimeout(()=>URL.revokeObjectURL(url),30000)
}
function zipBytes(items){
 checkSet(items);
 const table=Array.from({length:256},(_,z)=>{let v=z;for(let i=0;i<8;i++)v=v&1?0xedb88320^(v>>>1):v>>>1;return v>>>0});
 let head=[],central=[],offset=0,sz=0;
 const u16=n=>new Uint8Array([n&255,n>>>8&255]),u32=n=>new Uint8Array([n&255,n>>>8&255,n>>>16&255,n>>>24&255]);
 function join(...segments){let out=new Uint8Array(segments.reduce((sum,s)=>sum+s.length,0)),i=0;for(const x of segments){out.set(x,i);i+=x.length}return out}
 for(const f of items){
   let raw=from64(f.body),n=te3.encode(f.name),crc=-1;
   for(const byte of raw)crc=(crc>>>8)^table[(crc^byte)&255];crc=~crc;
   let meta=join(u16(20),u16(2048),u16(0),u16(0),u16(33),u32(crc),u32(raw.length),u32(raw.length),u16(n.length),u16(0));
   let prefix=join(u32(0x04034b50),meta,n),entry=join(u32(0x02014b50),u16(20),meta,u16(0),u16(0),u16(0),u32(0),u32(offset),n);
   head.push(prefix,raw);central.push(entry);offset+=prefix.length+raw.length;sz+=entry.length
 }
 return join(...head,...central,u32(0x06054b50),u16(0),u16(0),u16(items.length),u16(items.length),u32(sz),u32(offset),u16(0))
}
function parseWeb(url){
 let u;try{u=new URL(url.trim())}catch{throw Error('WEB_URL')}
 ensure3(u.protocol==='https:'&&!u.username&&!u.password&&!u.port,'WEB_URL');
 let path=u.pathname.replace(/\/+$/,'');
 let site=u.hostname==='chatgpt.com'?'ChatGPT':u.hostname==='gemini.google.com'?'Gemini':'';
 let existing=site==='ChatGPT'?/^\/(?:g\/g-[\w-]+\/)?c\/[a-z0-9-]{8,96}$/i.test(path):site==='Gemini'&&/^\/(?:u\/\d+\/)?app\/[a-z0-9_-]{6,96}$/i.test(path);
 ensure3(existing||(site==='ChatGPT'&&path==='')||(site==='Gemini'&&/^\/(?:u\/\d+\/)?app$/.test(path)),'WEB_URL');
 return {site,url:u.origin+(path||'/'),existing:Boolean(existing)}
}
function fileLine(f,remove){
 const x=el('div','material',el('div','grow',el('b','',f.name),dim(describe3(f))));
 if(remove)x.append(btn('移除',remove,'tiny link'));
 if(f.entries?.length){let z=el('details','',el('summary','','查看包内目录'));for(let n of f.entries)z.append(mono(n));return div(x,z)}
 return x
}
function uploader(title,apply){
 const input=el('input','pick');input.type='file';input.multiple=true;input.hidden=true;
 const b=btn(title,()=>input.click());input.onchange=async()=>{
    if(!input.files?.length)return;b.disabled=true;
    try{await apply(await fileParts(input.files))}catch(e){tip(message(e))}finally{input.value='';b.disabled=false}
 };
 return row(b,input)
}
async function validated3(parts){
 checkSet(parts,false);const out=[];
 for(const x of parts){ensure3(typeof x.body==='string'&&x.body.length<=Math.ceil(x.size/3)*4,'BAD_FILE');out.push(await part3(x.name,from64(x.body),x.sha))}
 return out
}
function receiptView(files){
 let v=el('section','receipt',el('b','','对方收到的附件'));
 for(let f of files)v.append(el('p','',f.name),dim((f.mode==='stored'?'原件已存，未读正文':(f.mode==='partial'?'部分文字':'已提取文字')+' · '+f.characters+' 字')+(f.members?' · '+f.members+' 个条目':'')+' · '+f.sha.slice(0,10)));
 return v
}
