// Public Mesh service. A separate Worker, bindings and assets from the private relay.
// Each Durable Object can only enumerate its own sockets. No account directory.
import { DurableObject } from 'cloudflare:workers';
import { officialUpdate } from '../channel.mjs';
const ID=/^[a-f0-9]{64}$/;
const api=/^\/v1\/([a-f0-9]{64})\/(attach|invite|confirm|remove|cancel)\/([a-f0-9]{64})$/;
const encoder=new TextEncoder();
const headers={'Cache-Control':'no-store','X-Content-Type-Options':'nosniff','Referrer-Policy':'no-referrer'};
const reject=(status=403)=>new Response('Unavailable',{status,headers});
const ok=data=>Response.json(data,{headers});
const day=()=>Math.floor(Date.now()/86400000);
const time=()=>Math.floor(Date.now()/1000);
const TTL=300, MAX=20, BLOCK=512;
async function sha(text){
 const digest=new Uint8Array(await crypto.subtle.digest('SHA-256',encoder.encode(text)));
 return Array.from(digest,b=>b.toString(16).padStart(2,'0')).join('');
}
async function requestBody(req){
 const reader=req.body?.getReader();if(!reader)return {};
 let bytes=0,body='',d=new TextDecoder();
 try{for(;;){
   const {done,value}=await reader.read();if(done)break;
   if((bytes+=value.byteLength)>2048){await reader.cancel();return {}}
   body+=d.decode(value,{stream:true});
 }return JSON.parse(body+d.decode())||{}}catch{return {}}
}
export default {
 async fetch(req,env){
   const url=new URL(req.url), path=url.pathname;
   if(url.search)return reject(404);
   if(req.method==='GET'&&path==='/ready')return ok({service:'Mesh',protocol:316});
   if(req.method==='GET'||req.method==='HEAD'){
     if(path==='/viewer398'||path==='/viewer398.html'){
       const file=await env.ASSETS.fetch(new Request(url.origin+'/viewer398',req));
       return new Response(file.body,{status:file.status,headers:{...headers,'content-type':'text/html; charset=UTF-8',
         'content-security-policy':"default-src 'none'; sandbox allow-scripts; frame-ancestors 'self'; base-uri 'none'; form-action 'none'; connect-src 'none'; frame-src 'none'; object-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data: blob:; media-src data: blob:; font-src data:"}});
     }
     // Update packages are public and identical for everyone. Never look up a tenant here.
     const update=/^\/install\/[a-f0-9]{64}\/(stable314\.bin|win314-[0-7]\.bin|Mesh-[0-9]+\.[0-9]+\.[0-9]+\.apk)$/.exec(path);
     if(update){
       return officialUpdate(env,update[1],req.method,async()=>{
       const apk=update[1].endsWith('.apk');
       const file=await env.ASSETS.fetch(new Request(url.origin+'/'+(apk?'android39.bin':update[1]),{method:req.method}));
       if(!file.ok)return reject(404);
       const h=new Headers(headers);
       h.set('Content-Type',apk?'application/vnd.android.package-archive':'application/octet-stream');
       if(apk)h.set('Content-Disposition','attachment; filename="Mesh-3.16.2.apk"');
       if(file.headers.has('Content-Length'))h.set('Content-Length',file.headers.get('Content-Length'));
       return new Response(file.body,{headers:h});
       });
     }
   }
   const m=api.exec(path);if(!m)return reject(404);
   const [,space,op,client]=m;
   const origin=req.headers.get('Origin');
   if(op==='attach'){
     if(req.method!=='GET'||req.headers.get('Upgrade')?.toLowerCase()!=='websocket')return reject(426);
     if(origin&&origin!==url.origin&&origin!=='https://appassets.androidplatform.net')return reject();
     if(!/^mesh316,\s*d[a-f0-9]{64}(?:,\s*j[a-f0-9]{64})?$/.test(req.headers.get('Sec-WebSocket-Protocol')||''))return reject();
   }else if(origin||req.method!=='POST'||!/^Bearer [0-9a-f]{64}$/.test(req.headers.get('Authorization')||''))return reject();
   if(env.OPENINGS&&!(await env.OPENINGS.limit({key:req.headers.get('cf-connecting-ip')||'local'})).success)return reject(429);
   const target=env.SPACES.idFromName(space);
   return env.SPACES.get(target).fetch(req);
 }
};

// Only aggregate counters are shared. No user identifiers, traffic or per-room data.
export class Allowance extends DurableObject {
 async take(units,newSpace){
   const today=day(), saved=await this.ctx.storage.get('counter');
   const counter=saved?.day===today?saved:{day:today,used:0,spaces:0};
   if(counter.used+units>Number(this.env.DAILY_UNITS)||newSpace&&counter.spaces>=Number(this.env.MAX_SPACES_PER_DAY))return false;
   counter.used+=units;if(newSpace)counter.spaces++;
   await this.ctx.storage.put('counter',counter);return true;
 }
}
export class Space extends DurableObject {
 constructor(ctx,env){
   super(ctx,env);
   ctx.setWebSocketAutoResponse(new WebSocketRequestResponsePair('@ping','@pong'));
 }
 async permit(cost,fresh=false){
   const gate=this.env.BUDGET;
   const today=day(), current=await this.ctx.storage.get('meter');
   const used=current?.day===today?current.used:0;
   if(used+cost>Number(this.env.SPACE_UNITS))return false;
   if(!await gate.get(gate.idFromName('mesh316')).take(cost,fresh))return false;
   await this.ctx.storage.put('meter',{day:today,used:used+cost});
   return true;
 }
 clean(book){
   for(const [id,r]of Object.entries(book.members)){
     if(r.until&&r.until<=time()){
       delete book.members[id];this.disconnect(id,4003,'Expired');continue;
     }
     if(r.ticket?.until<=time())delete r.ticket;
     if(r.receipt?.until<=time())delete r.receipt;
   }
 }
 async save(book){
   const next=Object.values(book.members).flatMap(r=>[r.until,r.ticket?.until,r.receipt?.until]).filter(Boolean);
   await this.ctx.storage.put('book',book);
   if(next.length)await this.ctx.storage.setAlarm(Math.min(...next)*1000);
 }
 async alarm(){
   await this.ctx.blockConcurrencyWhile(async()=>{
     const book=await this.ctx.storage.get('book');if(!book)return;
     this.clean(book);await this.save(book);
   });
 }
 disconnect(id,code=4003,reason='Removed'){
   for(const s of this.ctx.getWebSockets(id))try{s.close(code,reason)}catch{}
 }
 async fetch(req){
   const path=api.exec(new URL(req.url).pathname);
   if(!path)return reject();
   const [,space,op,client]=path;
   if(!this.ctx.id.equals(this.env.SPACES.idFromName(space)))return reject();
   const fields=(req.headers.get('Sec-WebSocket-Protocol')||'').split(',').map(s=>s.trim());
   const device=op==='attach'?fields[1]?.slice(1):req.headers.get('Authorization')?.slice(7);
   const ticket=op==='attach'?fields[2]?.slice(1):null;
   if(!ID.test(device))return reject();
   const [digest,owner,claim]=await Promise.all([sha('device:'+device),sha('mesh316:'+device),ticket?sha('ticket:'+ticket):null]);
   const data=op==='attach'?{}:await requestBody(req);
   // Serialize redemption, replacement and revocation even across awaited IO.
   return this.ctx.blockConcurrencyWhile(async()=>{
     let book=await this.ctx.storage.get('book');
     const creating=!book;
     if(creating){
       if(op!=='attach'||owner!==space||ticket)return reject();
       book={owner:client,members:{[client]:{digest}}};
     }
     this.clean(book);
     let member=book.members[client],box,changed=creating;
     if(op==='attach'&&ticket){
       if(member){
         if(member.digest!==digest||member.receipt?.claim!==claim)return reject();
         box=member.receipt.box;
       }else{
         const issuer=Object.keys(book.members).find(id=>book.members[id].ticket?.claim===claim);
         if(!issuer||Object.keys(book.members).length>=MAX)return reject();
         const issued=book.members[issuer].ticket;delete book.members[issuer].ticket;
         box=issued.box;changed=true;
         member=book.members[client]={digest,issuer,until:time()+600,receipt:issued};
       }
     }
     if(!member||member.digest!==digest)return reject();
     if(op==='attach'){
       if(!await this.permit(6,creating))return reject(429);
       if(changed)await this.save(book);
       // Authenticate the specific device before touching an existing connection.
       this.disconnect(client,4001,'Reconnected');
       const [a,b]=Object.values(new WebSocketPair());
       b.serializeAttachment({client,since:Date.now(),count:0,size:0,day:day(),left:40});
       this.ctx.acceptWebSocket(b,[client]);
       const sockets=this.ctx.getWebSockets().filter(w=>w.readyState===1);
       b.send('@'+JSON.stringify({ready:true,box,alone:sockets.length===1}));
       for(const s of sockets)if(s!==b)try{s.send('@wake')}catch{}
       return new Response(null,{status:101,webSocket:a,headers:{'Sec-WebSocket-Protocol':'mesh316'}});
     }
     if(member.until)return reject();
     if(op==='invite'){
       if(!ID.test(data.claim)||typeof data.box!=='string'||!/^[a-zA-Z0-9+/=]{60,512}$/.test(data.box))return reject();
       if(Object.keys(book.members).length>=MAX)return reject(409);
       if(!await this.permit(4))return reject(429);
       member.ticket={claim:data.claim,box:data.box,until:time()+TTL};
       await this.save(book);return ok({until:member.ticket.until});
     }
     if(op==='confirm'&&!await this.permit(3))return reject(429);
     if(op==='cancel'){
       if(member.ticket&&member.ticket.claim===data.claim){delete member.ticket;await this.save(book)}
       return ok({done:true});
     }
     if(!ID.test(data.other)||data.other===client)return reject();
     const other=book.members[data.other];
     if(!other)return op==='remove'?ok({done:true}):reject();
     if(op==='confirm'){
       if(other.issuer!==client&&book.owner!==client&&other.until)return reject();
       if(!other.until)return ok({done:true});
       delete other.until;delete other.receipt;await this.save(book);return ok({done:true});
     }
     if(op==='remove'){
       if(data.other===book.owner||book.owner!==client&&other.issuer!==client)return ok({local:true});
       delete book.members[data.other];
       await this.save(book);this.disconnect(data.other);return ok({done:true});
     }
     return reject();
   });
 }
 async webSocketMessage(ws,msg){
   const x=ws.deserializeAttachment();
   if(!x||typeof msg!=='string'||msg.length>32*1024*1024){ws.close(1009);return}
   if(Date.now()-x.since>60000){x.since=Date.now();x.size=x.count=0}
   x.count++;x.size+=msg.length;
   if(x.count>1800||x.size>640*1024*1024){ws.close(1008);return}
   const i=msg.indexOf('|'),dest=msg.slice(0,i);
   if(i<1){ws.close(1008);return}
   if(i!==64&&dest!=='*'||dest==='*'&&msg.length>1800||dest!=='*'&&!ID.test(dest)){ws.close(1008);return}
   // Credits live in the socket attachment and survive DO hibernation.
   if(x.day!==day()||x.left<1){
     const accepted=await this.ctx.blockConcurrencyWhile(async()=>{
       if(!await this.permit(Math.ceil(BLOCK/20)+2))return false;
       x.day=day();x.left=BLOCK-1;ws.serializeAttachment(x);return true;
     });
     if(!accepted){ws.close(4029,'Daily limit');return}
   }else{x.left--;ws.serializeAttachment(x)}
   const book=await this.ctx.storage.get('book'),me=book?.members[x.client];
   if(!me||me.until&&me.until<=time()||ws.readyState!==1){ws.close(4003);return}
   for(const target of dest==='*'?this.ctx.getWebSockets():this.ctx.getWebSockets(dest)){
     if(target===ws||target.readyState!==1)continue;
     const to=target.deserializeAttachment()?.client,other=book.members[to];
     if(!other||other.until&&other.until<=time()||me.until&&me.issuer!==to||other.until&&other.issuer!==x.client)continue;
     try{target.send(x.client+'|'+msg.slice(i+1))}catch{target.close(1011)}
   }
 }
 webSocketClose(ws,code){
   try{ws.close(code===1000?1000:1001)}catch{}
   const active=this.ctx.getWebSockets().filter(s=>s!==ws&&s.readyState===1);
   if(active.length===1)try{active[0].send('@alone')}catch{}
 }
 webSocketError(ws){try{ws.close(1011)}catch{}}
}
