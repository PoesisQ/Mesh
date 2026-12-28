import { DurableObject } from 'cloudflare:workers';
import { officialUpdate } from './channel.mjs';
const id=/^[a-f0-9]{64}$/;
const endpoint=/^\/mesh\/([0-9a-f]{64})\/([0-9a-f]{64})$/;
const headers={'X-Content-Type-Options':'nosniff','Cache-Control':'no-store','Referrer-Policy':'no-referrer',
  'Content-Security-Policy':"default-src 'self'; font-src 'self' blob: data:; base-uri 'none'; frame-ancestors 'none'; object-src 'none'; form-action 'none'; img-src 'self' data: blob:; media-src 'self' blob:; connect-src 'self' wss:; style-src 'self' 'unsafe-inline'"};
function error(code){return new Response('Unavailable',{status:code,headers})}
export default {
 async fetch(request,env){
   const u=new URL(request.url);
   if(!['GET','HEAD'].includes(request.method)||u.search)return error(404);
   const ok=id.test(env.FAM_ROOM || '');
   if(u.pathname==='/ready')return ok?Response.json({fam:298,protocol:33},{headers}):error(503);
   if(ok&&u.pathname.startsWith('/install/')){
     const bytes=await crypto.subtle.digest('SHA-256',new TextEncoder().encode('Kiwi-Android-39:'+env.FAM_ROOM));
     const id=Array.from(new Uint8Array(bytes),v=>v.toString(16).padStart(2,'0')).join('');
     const dir='/install/'+id+'/';
     const part=u.pathname.startsWith(dir)&&u.pathname.slice(dir.length);
     if(!part)return error(404);
     return officialUpdate(env,part,request.method,async()=>{
     if(part&&/^(stable314|win314-[0-7])\.bin$/.test(part)){
       const asset=await env.ASSETS.fetch(new Request(u.origin+'/'+part,{method:request.method}));
       if(!asset.ok)return error(404);
       const h=new Headers(headers);
       h.set('Content-Type','application/octet-stream');
       if(asset.headers.has('content-length'))h.set('Content-Length',asset.headers.get('content-length'));
       return new Response(asset.body,{headers:h});
     }
     if(!['FAM-Kiwi-3.9.apk','FAM-Kiwi-3.9.2.apk','FAM-Kiwi-3.9.4.apk','Mesh-3.9.5.apk','Mesh-3.9.6.apk','Mesh-3.9.7.apk','Mesh-3.9.8.apk','Mesh-3.10.0.apk','Mesh-3.11.0.apk','Mesh-3.11.1.apk','Mesh-3.11.2.apk','Mesh-3.12.0.apk','Mesh-3.13.1.apk','Mesh-3.13.2.apk','Mesh-3.14.0.apk','Mesh-3.14.1.apk','Mesh-3.14.2.apk','Mesh-3.15.0.apk','Mesh-3.15.1.apk','Mesh-3.15.2.apk','Mesh-3.15.3.apk','Mesh-3.15.4.apk','Mesh-3.16.0.apk','Mesh-3.16.1.apk','Mesh-3.16.2.apk','Mesh-3.16.3.apk','Mesh-3.17.0.apk','Mesh-3.17.1.apk','Mesh-3.18.0.apk','Mesh-3.19.0.apk','Mesh-3.20.0.apk','Mesh-3.20.1.apk','Mesh-3.21.0.apk','Mesh-3.21.1.apk'].some(name=>u.pathname==='/install/'+id+'/'+name))return error(404);
     const file=await env.ASSETS.fetch(new Request(u.origin+'/android39.bin',{method:request.method}));
     if(!file.ok)return error(404);
     const h=new Headers(headers);
     h.set('Content-Type','application/vnd.android.package-archive');
     h.set('Content-Disposition','attachment; filename="Mesh-3.21.1.apk"');
     if(file.headers.has('content-length'))h.set('Content-Length',file.headers.get('content-length'));
     return new Response(file.body,{headers:h});
     });
   }
   if(u.pathname==='/viewer398.html'){
     const file=await env.ASSETS.fetch(new Request(u.origin+'/viewer398',request));
     if(!file.ok)return error(404);
     return new Response(file.body,{headers:{...headers,'Content-Type':'text/html; charset=UTF-8','Content-Security-Policy':"default-src 'none'; sandbox allow-scripts; frame-ancestors 'self'; base-uri 'none'; form-action 'none'; connect-src 'none'; frame-src 'none'; object-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data: blob:; media-src data: blob:; font-src data:"}});
   }
   const match=endpoint.exec(u.pathname);
   if(match){
     if(!ok||env.FAM_ROOM!==match[1])return error(404);
     if(request.headers.get('Upgrade')?.toLowerCase()!=='websocket')return error(426);
     const origin=request.headers.get('Origin');if(origin&&origin!==u.origin&&origin!=='https://appassets.androidplatform.net')return error(403);
     return env.HUB.get(env.HUB.idFromName(match[1])).fetch(request);
   }
   if(!/^\/(index\.html|connect(?:\.html)?|[a-z0-9-]+\.(js|css|svg|png|woff2|txt|webmanifest))?$/.test(u.pathname))return error(404);
   let asset=await env.ASSETS.fetch(request);
   // Workers Static Assets canonicalizes the HTML path. Keep the original
   // link valid and only follow the exact same-origin guide alias.
   if(u.pathname==='/connect.html' && [301,302,307,308].includes(asset.status) &&
      new URL(asset.headers.get('Location')||'',u).href===u.origin+'/connect'){
     asset=await env.ASSETS.fetch(new Request(u.origin+'/connect',request))
   }
   const response=new Response(asset.body,asset);
   for(const [name,value]of Object.entries(headers))response.headers.set(name,value);
   return response
 }
}
export class Hub extends DurableObject {
 async fetch(request){
   const m=endpoint.exec(new URL(request.url).pathname);
   if(!m||m[1]!==this.env.FAM_ROOM)return error(404);
   const client=m[2];
   for (let ws of this.ctx.getWebSockets(client))ws.close(1000,'Reconnected');
   if(this.ctx.getWebSockets().length>=20)return error(503);
   const [a,b]=Object.values(new WebSocketPair());
   b.serializeAttachment({client,since:Date.now(),count:0,bytes:0});
   this.ctx.acceptWebSocket(b,[client]);
   return new Response(null,{status:101,webSocket:a})
 }
 webSocketMessage(ws,msg){
   const x=ws.deserializeAttachment();
   if(typeof msg!=='string'||!x||msg.length>32*1024*1024){ws.close(1009);return}
   if(Date.now()-x.since>60000){x.since=Date.now();x.bytes=x.count=0}
   x.bytes+=msg.length;x.count++;
   if(x.count>1800||x.bytes>640*1024*1024){ws.close(1008);return}
   ws.serializeAttachment(x);
   const i=msg.indexOf('|');const target=msg.slice(0,i);
   if(i<1||(target==='*'?msg.length>1800:!id.test(target))){ws.close(1008);return}
   const line=x.client+'|'+msg.slice(i+1);
   for(const dest of (target==='*'?this.ctx.getWebSockets():this.ctx.getWebSockets(target))){
     if(dest===ws||dest.readyState!==1)continue;
     try{dest.send(line)}catch{dest.close(1011)}
   }
 }
 webSocketClose(ws,code){try{ws.close(code===1000?1000:1001)}catch{}}
 webSocketError(ws){try{ws.close(1011)}catch{}}
}
