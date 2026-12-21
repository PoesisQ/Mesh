// No user-controlled repository, URL, tag, authentication or request headers.
import { inflateRawSync } from 'node:zlib';
import { createHash, verify } from 'node:crypto';
import { Buffer } from 'node:buffer';

const root='https://github.com/PoesisQ/Mesh/releases';
const MiB=1024*1024;
export const BLOCK=MiB, PART=20*MiB;
const allowed=new Set(['release-assets.githubusercontent.com','objects.githubusercontent.com']);
const versionRE=/^(0|[1-9]\d{0,3})\.(0|[1-9]\d{0,3})\.(0|[1-9]\d{0,3})$/;
export function requireOK(ok,code){if(!ok)throw new Error(code)}
export function compare(a,b){
  requireOK(versionRE.test(a)&&versionRE.test(b),'tag');
  const aa=a.split('.').map(Number),bb=b.split('.').map(Number);
  return aa[0]-bb[0]||aa[1]-bb[1]||aa[2]-bb[2];
}

async function redirect(url){
  const res=await fetch(url,{redirect:'manual',signal:AbortSignal.timeout(12000),
    headers:{'User-Agent':'Mesh-Release-Mirror','Cache-Control':'no-cache'}});
  await res.body?.cancel();
  requireOK([301,302,303,307,308].includes(res.status)&&res.headers.get('location'),'redirect');
  return new URL(res.headers.get('location'),url);
}
export async function latest(){
  const next=await redirect(root+'/latest');
  const tag=next.pathname.split('/').pop();
  requireOK(next.href===root+'/tag/'+tag&&tag.startsWith('v')&&versionRE.test(tag.slice(1)),'tag');
  return tag.slice(1);
}
async function downloadURL(version,name){
  requireOK(versionRE.test(version),'tag');
  const url=await redirect(root+'/download/v'+version+'/'+name);
  requireOK(url.protocol==='https:'&&!url.port&&!url.username&&!url.password&&allowed.has(url.hostname),'host');
  return url.href;
}
async function getRange(url,start,end){
  const r=await fetch(url,{redirect:'manual',headers:{Range:'bytes='+start+'-'+end,'Accept-Encoding':'identity'},
    signal:AbortSignal.timeout(18000)});
  const match=/^bytes (\d+)-(\d+)\/(\d+)$/.exec(r.headers.get('content-range')||'');
  requireOK(r.status===206&&match&&+match[1]===start&&+match[2]===end&&+match[3]>end&&
    +match[3]<=256*MiB&&Number(r.headers.get('content-length'))===end-start+1,'range');
  const bytes=Buffer.from(await r.arrayBuffer());
  requireOK(bytes.length===end-start+1,'short');
  return {bytes,size:+match[3]};
}

// tools/package.py produces a small, single-disk ZIP without a comment or ZIP64.
// Read just its directory and the signed envelope, never unpack files to disk.
export async function readEnvelope(range){
  const {size}=await range(0,0);
  requireOK(size>=22&&size<=256*MiB,'zip-size');
  const start=Math.max(0,size-65536),tail=(await range(start,size-1)).bytes;
  const e=tail.length-22;
  requireOK(tail.readUInt32LE(e)===0x06054b50&&tail.readUInt32LE(e+4)===0&&tail.readUInt16LE(e+20)===0,'zip-end');
  const count=tail.readUInt16LE(e+10),offset=tail.readUInt32LE(e+16);
  requireOK(count===tail.readUInt16LE(e+8)&&offset>=start&&offset+tail.readUInt32LE(e+12)===size-22,'zip-directory');
  let pos=offset-start,member;
  for(let i=0;i<count;i++){
    requireOK(pos+46<=e&&tail.readUInt32LE(pos)===0x02014b50,'zip-item');
    const len=tail.readUInt16LE(pos+28),next=pos+46+len+tail.readUInt16LE(pos+30)+tail.readUInt16LE(pos+32);
    requireOK(next<=e,'zip-bounds');
    if(tail.toString('utf8',pos+46,pos+46+len)==='web/stable314.bin'){
      requireOK(!member&&tail.readUInt16LE(pos+8)===0,'zip-entry');
      member={at:tail.readUInt32LE(pos+42),method:tail.readUInt16LE(pos+10),
        packed:tail.readUInt32LE(pos+20),length:tail.readUInt32LE(pos+24),len};
    }
    pos=next;
  }
  requireOK(pos===e&&member,'zip-missing');
  const {at,method,packed,length,len}=member;
  requireOK([0,8].includes(method)&&packed>0&&packed<=16384&&length>0&&length<=16384&&at+30+len+packed<=offset,'zip-format');
  const local=(await range(at,at+30+len+packed-1)).bytes;
  requireOK(local.readUInt32LE(0)===0x04034b50&&local.readUInt16LE(6)===0&&local.readUInt16LE(8)===method&&
    local.readUInt16LE(26)===len&&local.readUInt16LE(28)===0&&local.toString('utf8',30,30+len)==='web/stable314.bin','zip-local');
  const body=local.subarray(30+len);
  const raw=method===0?body:inflateRawSync(body,{maxOutputLength:16384});
  requireOK(raw.length===length,'zip-inflate');
  return raw.toString('utf8');
}

export function authenticate(raw,version,pub){
  requireOK(raw.length<=16384&&versionRE.test(version),'metadata');
  const envelope=JSON.parse(raw),payload=Buffer.from(envelope.payload,'base64');
  requireOK(verify('RSA-SHA256',payload,{key:Buffer.from(pub.trim(),'base64'),format:'der',type:'spki'},
    Buffer.from(envelope.signature,'base64')),'signature');
  const info=JSON.parse(payload.toString('utf8'));
  requireOK(info.version===version&&info.format===1,'version');
  for(const [p,max] of [[info.windows,8*PART],[info.android,24*MiB]]){
    requireOK(p&&Number.isSafeInteger(p.size)&&p.size>0&&p.size<=max&&/^[a-f0-9]{64}$/.test(p.sha256),'package');
  }
  requireOK(Number.isSafeInteger(info.android.code)&&info.android.code>0,'android');
  return info;
}

export async function manifest(version,step=()=>{}){
  const url=await downloadURL(version,'Mesh-Relay.zip');
  let seq=0;
  return readEnvelope(async(start,end)=>{
    step('range'+(++seq));
    const part=await getRange(url,start,end);
    step('read'+seq);
    return part;
  });
}

export async function saveVerified(response,spec,put){
  requireOK(response.status===200&&Number(response.headers.get('content-length'))===spec.size,'asset-size');
  const hash=createHash('sha256');
  let total=0,index=0,buf=new Uint8Array(BLOCK),used=0;
  for await(const data of response.body){
    total+=data.byteLength;
    requireOK(total<=spec.size,'overflow');
    hash.update(data);
    for(let off=0;off<data.length;){
      const n=Math.min(buf.length-used,data.length-off);
      buf.set(data.subarray(off,off+n),used);
      used+=n;off+=n;
      if(used===BLOCK){put(index++,buf.buffer);used=0;buf=new Uint8Array(BLOCK)}
    }
  }
  requireOK(total===spec.size&&hash.digest('hex')===spec.sha256,'digest');
  if(used)put(index,buf.buffer.slice(0,used));
}
export async function mirror(version,info,write){
  for(const [platform,name] of [['android','Mesh-Android.apk'],['windows','Mesh-Windows-x64.exe']]){
    const url=await downloadURL(version,name);
    const response=await fetch(url,{redirect:'manual',headers:{'Accept-Encoding':'identity'},signal:AbortSignal.timeout(90000)});
    await saveVerified(response,info[platform],(i,data)=>write(platform,i,data));
  }
}
