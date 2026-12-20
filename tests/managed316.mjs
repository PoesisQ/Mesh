// Real workerd, synthetic isolated identities. No connection to the public service.
import {mkdtempSync, rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import { createRequire } from 'node:module';
import { join, resolve } from 'node:path';
import { createHash, randomBytes } from 'node:crypto';
import { fileURLToPath } from 'node:url';
import assert from 'node:assert/strict';
import { setTimeout as sleep } from 'node:timers/promises';
const home=process.env.FAM_DEPLOY_TOOLS||join(process.env.LOCALAPPDATA,'FAM','cloud-cli');
const {unstable_dev}=createRequire(import.meta.url)(join(resolve(home),'node_modules/wrangler'));
process.chdir(fileURLToPath(new URL('../cloud/shared',import.meta.url)));
const scratch=mkdtempSync(join(tmpdir(),'mesh-isolation-'));
const app=await unstable_dev('service.mjs',{persistTo:scratch,ip:'127.0.0.1',port:0,config:'wrangler.toml',local:true,
 experimental:{disableExperimentalWarning:true},logLevel:'error',vars:{DAILY_UNITS:'350',SPACE_UNITS:'200',MAX_SPACES_PER_DAY:'2'}});
const base='http://127.0.0.1:'+app.port;
const sha=s=>createHash('sha256').update(s).digest('hex');
const id=()=>randomBytes(32).toString('hex');
const user=(space,key=id())=>{const token=id();return {space:space||sha('mesh316:'+token),key,token}};
const path=(u,op)=>base+'/v1/'+u.space+'/'+op+'/'+u.key;
async function command(u,op,params,expected=200){
 const response=await fetch(path(u,op),{method:'POST',headers:{Authorization:'Bearer '+u.token},body:JSON.stringify(params)});
 assert.equal(response.status,expected,op);
 if(response.ok)return response.json();
}
const open=[];
async function attach(u,claim='',should=true){
 const ws=new WebSocket(path(u,'attach').replace(/^http/,'ws'),['mesh316','d'+u.token,...(claim?['j'+claim]:[])]);
 ws.messages=[];open.push(ws);ws.onclose=e=>ws.closeCode=e.code;
 const first=await new Promise((resolve,reject)=>{
  const timer=setTimeout(()=>reject(Error('Handshake timeout')),5000);
  ws.onerror=()=>{clearTimeout(timer);resolve(false)};
  ws.onmessage=({data})=>{clearTimeout(timer);if(data.startsWith('@{'))resolve(JSON.parse(data.slice(1)));else if(!data.startsWith('@'))ws.messages.push(data)}
 });
 if(should===null)return !!first?.ready;
 assert.equal(!!first?.ready,should,'unexpected admission result');
 ws.hello=first;return ws;
}
const invitation=t=>({claim:sha('ticket:'+t),box:Buffer.alloc(75).toString('base64')});
try{
 assert.equal((await(await fetch(base+'/ready')).json()).protocol,316);
 const a=user(),b=user(null,a.key),c=user(a.space),d=user(a.space);
 const one=await attach(a),two=await attach(b);
 assert(one.hello.alone&&two.hello.alone);
 await attach(user(),'',false); // two fresh spaces per test
 await attach({...a,token:b.token},'',false);
 await command({...a,token:b.token},'invite',invitation(id()),403);
 await command(user(a.space),'remove',{other:a.key},403);
 const old=id(),ticket=id();
 await command(a,'invite',invitation(old));
 await command(a,'invite',invitation(ticket));
 await attach(d,old,false);
 await attach({...c,space:b.space},ticket,false);
 const guest=await attach(c,ticket);
 assert.equal(guest.hello.box,invitation(ticket).box);
 await attach(d,ticket,false);
 await command(c,'invite',invitation(id()),403);
 await command(c,'remove',{other:a.key},403);
 await command(a,'confirm',{other:c.key});
 const next=id();
 await command(a,'invite',invitation(next));
 const sibling=await attach(d,next);
 await command(c,'confirm',{other:d.key},403);
 sibling.send('*|private');guest.send(d.key+'|hidden');
 one.send('*|owner');
 await sleep(170);
 assert.deepEqual(sibling.messages,[a.key+'|owner']);
 assert.deepEqual(guest.messages,[a.key+'|owner']);
 assert.deepEqual(one.messages,[d.key+'|private']);
 await command(a,'confirm',{other:d.key});
 for(let i=0;i<65;i++)guest.send(d.key+'|'+i);
 await sleep(350);
 assert.deepEqual(sibling.messages.slice(1),Array.from({length:65},(_,i)=>c.key+'|'+i));
 assert.deepEqual(two.messages,[]);
 assert((await command(c,'remove',{other:a.key})).local);
 await command(a,'remove',{other:c.key});
 await sleep(120);
 assert.equal(guest.readyState,3);assert.equal(guest.closeCode,4003);
 await attach(c,'',false);
 const cancel=id();await command(a,'invite',invitation(cancel));
 await command(a,'cancel',invitation(cancel));
 await attach(c,cancel,false);
 const race=id();await command(a,'invite',invitation(race));
 const competing=await Promise.all([attach(c,race,null),attach(user(a.space),race,null)]);
 assert.equal(competing.filter(Boolean).length,1);
 assert.equal(one.readyState,1);assert.equal(two.readyState,1);
 let exhausted=false;
 for(let i=0;i<45;i++){
   const result=await fetch(path(a,'invite'),{method:'POST',headers:{Authorization:'Bearer '+a.token},body:JSON.stringify(invitation(id()))});
   if(result.status===429){exhausted=true;break}
   assert.equal(result.status,200);
 }
 assert(exhausted);
 await command(b,'invite',invitation(id()));
 await command(a,'remove',{other:d.key});
 console.log('Managed relay passed: independent spaces, same public key, auth, quota, single-use, pending scope, ordering, cancellation, concurrent claim, removal.');
}finally{
 for(const s of open)if(s.readyState===1)s.close();
 await app.stop();
 rmSync(scratch,{recursive:true,force:true,maxRetries:2});
}
