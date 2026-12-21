// Node 24. Test failures and rollover entirely offline. --release also reads
// the actual published-format ZIP. --github downloads the three public assets.
import assert from 'node:assert/strict';
import {createHash,generateKeyPairSync,sign,randomBytes} from 'node:crypto';
import {DatabaseSync} from 'node:sqlite';
import {readFileSync} from 'node:fs';
import * as github from '../cloud/updates/github.mjs';
import {Store} from '../cloud/updates/store.mjs';
import {officialUpdate} from '../cloud/channel.mjs';

function storage(){
  const db=new DatabaseSync(':memory:');
  return {
    sql:{exec(query,...params){
      const stmt=db.prepare(query);
      const args=params.map(x=>x instanceof ArrayBuffer?new Uint8Array(x):x);
      if(!query.startsWith('SELECT'))return stmt.run(...args);
      const records=stmt.all(...args);
      return Object.assign(records,{one(){assert.equal(records.length,1);return records[0]},toArray(){return records}});
    }},
    transactionSync(fn){
      db.exec('BEGIN');
      try{fn();db.exec('COMMIT')}catch(e){db.exec('ROLLBACK');throw e}
    }
  };
}
const digest=data=>createHash('sha256').update(data).digest('hex');
const {privateKey,publicKey}=generateKeyPairSync('rsa',{modulusLength:2048});
const key=publicKey.export({type:'spki',format:'der'}).toString('base64');
function fixture(version,code){
  const files={windows:randomBytes(github.BLOCK+150),android:randomBytes(500)};
  const spec=data=>({size:data.length,sha256:digest(data)});
  const payload=Buffer.from(JSON.stringify({version,format:1,note:'更新测试',
    windows:spec(files.windows),android:{code,...spec(files.android)}}));
  const raw=JSON.stringify({payload:payload.toString('base64'),signature:sign('sha256',payload,privateKey).toString('base64')});
  return {
    latest:async()=>version,manifest:async()=>raw,raw,files,
    async mirror(v,info,save){
      for(const p of ['android','windows']){
        const data=files[p];
        await github.saveVerified(new Response(data,{headers:{'Content-Length':String(data.length)}}),info[p],
          (i,block)=>save(p,i,block));
      }
    }
  };
}
const before=fixture('3.16.0',316),after=fixture('3.16.1',317);
const store=new Store(storage());
const read=name=>store.serve(name,'GET',{result:'current'});
assert.equal(read('stable314.bin').status,503);
assert.equal(await store.refresh(before,key),'updated');
assert.equal(await store.refresh({...before,manifest:()=>assert.fail('re-fetch')},key),'current');
assert.equal(await read('stable314.bin').text(),before.raw);
assert.equal((await read('win314-0.bin').arrayBuffer()).byteLength,before.files.windows.length);
assert.equal(read('win314-1.bin').status,404);
assert.equal(read('android39.bin').headers.get('Content-Type'),'application/vnd.android.package-archive');
assert.equal(store.serve('android39.bin','HEAD').body,null);
assert.equal(read('../private').status,404);
for(const [candidate,pattern] of [
  [fixture('3.15.9',318),/too-old/],
  [fixture('3.16.1-beta',318),/tag/],
  [fixture('3.16.1',315),/android-code/],
  [{...after,manifest:async()=>before.raw},/version/],
  [{...after,manifest:async()=>JSON.stringify({...JSON.parse(after.raw),signature:'AAAA'})},/signature/],
  [{...after,mirror:async()=>{}},/incomplete/],
  [{...after,mirror:async(v,info,put)=>{
    put('android',0,after.files.android.buffer);
    assert.equal(await read('stable314.bin').text(),before.raw);
    throw new Error('offline');
  }},/offline/],
  [{...after,mirror:async(v,info,put)=>after.mirror(v,{...info,windows:{...info.windows,sha256:'f'.repeat(64)}},put)},/digest/]
]){
  await assert.rejects(store.refresh(candidate,key),pattern);
  assert.equal(await read('stable314.bin').text(),before.raw);
  assert.equal(digest(new Uint8Array(await read('android39.bin').arrayBuffer())),digest(before.files.android));
}
const opened=read('win314-0.bin');
assert.equal(await store.refresh(after,key),'updated');
assert.equal(digest(new Uint8Array(await opened.arrayBuffer())),digest(before.files.windows));
await assert.rejects(store.refresh(before,key),/older/);
assert.equal(await read('stable314.bin').text(),after.raw);
assert.equal(await store.refresh(fixture('3.16.2',318),key),'updated');
assert.equal(store.sql.exec('SELECT COUNT(*) AS n FROM chunks WHERE version=?','3.16.0').one().n,0);
const bundle=()=>new Response('bundled');
assert.equal(await(await officialUpdate({},'stable314.bin','GET',bundle)).text(),'bundled');
const endpoint=fetch=>({MESH_RELEASES:{idFromName:x=>x,get(id){assert.equal(id,'stable');return {fetch}}}});
const remote=endpoint((url,params)=>{
  assert.equal(url,'https://updates.internal/android39.bin');
  assert.deepEqual(params,{method:'GET'});
  return new Response(after.files.android);
});
const apk=await officialUpdate(remote,'Mesh-3.16.1.apk','GET',bundle);
assert.equal(digest(new Uint8Array(await apk.arrayBuffer())),digest(after.files.android));
assert.equal(await(await officialUpdate(endpoint(()=>{throw Error('offline')}),'stable314.bin','GET',bundle)).text(),'bundled');
assert.equal((await officialUpdate(endpoint(()=>new Response(null,{status:404})),'win314-7.bin','GET',bundle)).status,404);
console.log('PASS signed rollover, old version, Android code, signature, hash, missing files, atomicity, fallback, request scope');

const pub=readFileSync(new URL('../src/mesh-release.pub',import.meta.url),'utf8');
if(process.argv.includes('--release')){
  const file=name=>readFileSync(new URL('../dist/github/'+name,import.meta.url));
  const zip=file('Mesh-Relay.zip');
  const raw=await github.readEnvelope(async(a,b)=>({size:zip.length,bytes:zip.subarray(a,b+1)}));
  const version=JSON.parse(Buffer.from(JSON.parse(raw).payload,'base64')).version;
  const info=github.authenticate(raw,version,pub);
  assert.equal(info.windows.sha256,digest(file('Mesh-Windows-x64.exe')));
  assert.equal(info.android.sha256,digest(file('Mesh-Android.apk')));
  console.log('PASS dist/github',version);
}
if(process.argv.includes('--github')){
  const online=new Store(storage());
  await online.refresh(github,pub);
  const head=online.active();
  const info=github.authenticate(head.envelope,head.version,pub);
  const hash=createHash('sha256');
  for(let i=0;i<Math.ceil(info.windows.size/github.PART);i++){
    hash.update(new Uint8Array(await online.serve('win314-'+i+'.bin','GET').arrayBuffer()));
  }
  assert.equal(hash.digest('hex'),info.windows.sha256);
  assert.equal(digest(new Uint8Array(await online.serve('android39.bin','GET').arrayBuffer())),info.android.sha256);
  console.log('PASS latest stable GitHub release',head.version);
}
