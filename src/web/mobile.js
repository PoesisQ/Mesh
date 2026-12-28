'use strict';
// The browser participates as a device. It has no local agent or host administration API.
window.pocket = async function (invitation) {
 const utf=new TextEncoder(),txt=new TextDecoder(),enc=s=>utf.encode(s),cryptoAPI=crypto.subtle;
 const fail=code=>{throw Error(code)}, check=(yes,code='INVALID')=>yes||fail(code);
 if(!cryptoAPI)fail('HTTPS');
 const hex=b=>Array.from(new Uint8Array(b),v=>v.toString(16).padStart(2,'0')).join('');
 const bytes=h=>Uint8Array.from(h.match(/../g)||[],v=>parseInt(v,16));
 const rand=n=>crypto.getRandomValues(new Uint8Array(n)), id=()=>hex(rand(16)), now=()=>Math.floor(Date.now()/1000);
 const merge=(...parts)=>{let r=new Uint8Array(parts.reduce((n,x)=>n+x.length,0)),i=0;for(const p of parts){r.set(p,i);i+=p.length}return r};
 const hash=async(...args)=>new Uint8Array(await cryptoAPI.digest('SHA-256',args.length===1?args[0]:merge(...args)));
 const b64=b=>{let s='';for(let i=0;i<b.length;i+=24576)s+=btoa(String.fromCharCode(...b.subarray(i,i+24576)));return s};
 const un64=s=>{let v=atob(s),b=new Uint8Array(v.length);for(let i=0;i<v.length;i++)b[i]=v.charCodeAt(i);return b};
 const aes=k=>cryptoAPI.importKey('raw',k,'AES-GCM',false,['encrypt','decrypt']);
 async function seal(key,data,aad){let iv=rand(12);return b64(merge(iv,new Uint8Array(await cryptoAPI.encrypt({name:'AES-GCM',iv,additionalData:enc(aad)},key,enc(JSON.stringify(data))))))}
 async function open(key,raw,aad){let s=un64(raw);return JSON.parse(txt.decode(await cryptoAPI.decrypt({name:'AES-GCM',iv:s.slice(0,12),additionalData:enc(aad)},key,s.slice(12))))}
 const db=await new Promise((yes,no)=>{let r=indexedDB.open('FAMMesh',1);r.onupgradeneeded=()=>r.result.createObjectStore('identity');r.onerror=()=>no(Error('STORAGE'));r.onsuccess=()=>yes(r.result)});
 const dbop=(k,v)=>new Promise((yes,no)=>{let s=db.transaction('identity','readwrite').objectStore('identity'),r=v===undefined?s.get(k):v===null?s.delete(k):s.put(v,k);r.onerror=()=>no(Error('STORAGE'));s.transaction.onabort=()=>no(Error('STORAGE'));s.transaction.oncomplete=()=>yes(r.result)});
 let saved=await dbop('current');
 const managedURL='wss://kiwi-mesh.meshdesk.workers.dev';
 const digest316=async text=>hex(await hash(enc(text)));
 const pub316=async keys=>hex(await cryptoAPI.exportKey('raw',keys.publicKey));
 function open316(device,pub,claim){
   const m=device.managed;
   check(device.url===managedURL&&/^[0-9a-f]{64}$/.test(m.space)&&/^[0-9a-f]{64}$/.test(m.device),'INVITE');
   return new WebSocket(managedURL+'/v1/'+m.space+'/attach/'+pub,['mesh316','d'+m.device,...(claim?['j'+claim]:[])])
 }
 async function join316(cfg){
   check(cfg.url===managedURL&&/^[a-f0-9]{64}$/.test(cfg.space)&&Number.isSafeInteger(cfg.until),'INVITE');
   check(cfg.until>=now()-30,'CODE_EXPIRED');
   const keys=await cryptoAPI.generateKey({name:'X25519'},false,['deriveBits']);
   const next={keys,name:'随身设备',trust:{},url:managedURL,managed:{space:cfg.space,device:hex(rand(32))}};
   const pub=await pub316(keys),claim=await digest316('join:'+cfg.key);
   for(let turn=0;turn<2;turn++){
     const s=open316(next,pub,claim);
     try{
       const msg=await new Promise((resolve,reject)=>{
         const timer=setTimeout(()=>reject(Error('WAIT_LINK')),14000);
         s.onmessage=e=>{clearTimeout(timer);resolve(e.data)};
         s.onclose=()=>{clearTimeout(timer);reject(Error('CODE_EXPIRED'))}
       });
       check(s.protocol==='mesh316'&&msg.startsWith('@{'),'INVITE');
       const ack=JSON.parse(msg.slice(1));check(ack.ready&&ack.box,'CODE_EXPIRED');
       next.key=await open(await aes(bytes(cfg.key)),ack.box,'Mesh316:'+cfg.space);
       check(/^[a-f0-9]{64}$/.test(next.key),'INVITE');
       return next
     }catch(e){if(turn)throw e;await new Promise(r=>setTimeout(r,650))}finally{s.close()}
   }
 }
 async function allowSwitch316(){
   return new Promise(resolve=>{
     const title=el('h2','','使用这次扫码的邀请？');
     main.replaceChildren(title,dim('当前连接会保留到新邀请验证成功。切换后要重新核对设备。'),
       row(btn('保留当前连接',()=>resolve(false)),btn('使用新邀请',()=>resolve(true),'primary')))
   })
 }
 if(invitation && invitation.startsWith('FAM3-')){
   let cfg=JSON.parse(txt.decode(un64(invitation.slice(5).replace(/-/g,'+').replace(/_/g,'/'))));
   check((window.kiwiAndroid39?window.kiwiAndroid39.address(cfg.url):cfg.url===location.origin.replace(/^http/,'ws'))&&!cfg.pin&&/^[a-f0-9]{64}$/.test(cfg.key),'INVITE');
   if(cfg.v===316){
     if(!saved||window.kiwiAndroid39||await allowSwitch316()){
       const next=await join316(cfg);
       await dbop('current',next);saved=next
     }
   }else if(cfg.url===managedURL){fail('INVITE')}
   else if(!saved||saved.key!==cfg.key){
     if(saved&&!window.kiwiAndroid39&&!await allowSwitch316())return window.pocket('');
     let keys=await cryptoAPI.generateKey({name:'X25519'},false,['deriveBits']);
     saved={key:cfg.key,keys,name:'随身设备',trust:{},url:cfg.url};await dbop('current',saved)
   }else if(!saved.managed&&saved.url!==cfg.url){saved.url=cfg.url;await dbop('current',saved)}
 }
 check(saved,'SCAN');
 const seed=bytes(saved.key),room=hex(await hash(seed,enc('room'))),pub=hex(await cryptoAPI.exportKey('raw',saved.keys.publicKey));
 if(window.kiwiAndroid39&&/^wss:\/\//.test(saved.url)&&window.kiwiAndroid39.updates){
   const scope=hex(await hash(enc('Kiwi-Android-39:'+room)));
   window.kiwiAndroid39.updates('channel',saved.url.replace(/^wss:/,'https:')+'/install/'+scope)
 }
 const intro=await aes(await hash(seed,enc('welcome'))),boot=id(),peers=new Map(),files=new Map(),history=[];
 const block35=2097152,threshold35=16777216;
 const journal='flow31-'+pub;
 const intakeKey='reply31-'+pub,proofKey='receipt33-'+pub;
 const restore=await dbop(journal),recent=await dbop(intakeKey),proof=await dbop(proofKey);
 const ledger=proof?await open(intro,proof,proofKey):{};
 const keep=r=>r.delivery||['file','note','ask','pull','model','dispatch','automation','live'].includes(r.kind);
 if(restore)history.push(...(await open(intro,restore,journal)).filter(keep).slice(-120));
 const committed=new Set();
 if(recent)for(const f of await open(intro,recent,intakeKey)){
    const k=intakeKey+'-'+f.id;
    if(f.parts35){
      const data=new Uint8Array(f.size);
      for(let i=0;i<f.parts35;i++){const key=k+'-'+i;data.set(un64(await open(intro,await dbop(key),key)),i*block35)}
      check(hex(await hash(data))===f.sha,'BAD_FILE');
      committed.add(f.id);files.set(f.id,{...f,data})
    }else{
      if(!f.data){f.data=await open(intro,await dbop(k),k);committed.add(f.id)}
      files.set(f.id,{...f,data:un64(f.data)})
    }
 }
 let jobs31=Promise.resolve();
 function persist31(inbox=false){
    jobs31=jobs31.catch(()=>{}).then(async()=>{
      const writes=[], next=new Set(committed);
      const rows=history.filter(keep).slice(-120);
      writes.push([journal,await seal(intro,rows,journal)]);
      for(let c of peers.values())if(trusted(c)){
        ledger[c.pub]={seen:[...c.seen].slice(-4096),receipts:[...c.receipts],acks:[...c.acks].slice(-512)}
      }else delete ledger[c.pub];
      writes.push([proofKey,await seal(intro,ledger,proofKey)]);
      if(inbox){
        const incoming=[...files.values()].filter(f=>f.direction==='in');
        for(let f of incoming)if(!committed.has(f.id)){
           const k=intakeKey+'-'+f.id;
           if(f.size>threshold35){
             f.parts35=Math.ceil(f.size/block35);
             for(let i=0;i<f.parts35;i++){
               const key=k+'-'+i;writes.push([key,await seal(intro,b64(f.data.subarray(i*block35,(i+1)*block35)),key)])
             }
           }else writes.push([k,await seal(intro,b64(f.data),k)]);
           next.add(f.id)
        }
        for(let k of committed)if(!incoming.some(f=>f.id===k)){writes.push([intakeKey+'-'+k,null]);next.delete(k)}
        writes.push([intakeKey,await seal(intro,incoming.map(({data,...meta})=>meta),intakeKey)])
      }
      await new Promise((yes,no)=>{
        const tx=db.transaction('identity','readwrite'),store=tx.objectStore('identity');
        tx.onabort=()=>no(Error('STORAGE'));tx.oncomplete=()=>yes();
        try{for(const [key,val] of writes)val===null?store.delete(key):store.put(val,key)}
        catch{tx.abort()}
      });
      committed.clear();for(let k of next)committed.add(k)
    });return jobs31
 }
 let ws,live=false,stop=false,lastAnn=0,serial=0,retry=350,fault='',chain=Promise.resolve(),seq=0;
 const trusted=c=>saved.trust[c.pub]===true, online=c=>live&&now()-c.last<18, ready=c=>online(c)&&trusted(c)&&c.other;
 const add=(c,o)=>{let e={id:id(),at:now(),device:c.name,peerId:c.pub,state:'done',...o};history.push(e);if(history.length>150)history.shift();serial++;return e};
 const reading310=new Map();
 function forget(c){for(const op of reading310.values())if(op.c===c)op.finish(null,'REVOKED');c.assembling?.clear();c.peer={};c.grant=id();c.pending.clear();c.acks.clear();c.receipts.clear();for(let e of history)if(e.peerId===c.pub&&['waiting','accepted'].includes(e.state))e.state='stopped'}
 async function discover(src,d){
   check(Math.abs(now()-d.t)<120&&/^[0-9a-f]{32}$/.test(d.boot));
   let c=peers.get(src);
   if(!c){
     check(peers.size<20);
     let other=await cryptoAPI.importKey('raw',bytes(src),{name:'X25519'},false,[]);
     let shared=new Uint8Array(await cryptoAPI.deriveBits({name:'X25519',public:other},saved.keys.privateKey,256));
     let key=await hash(shared,seed),code=hex(await hash(key,enc('check'))).toUpperCase().slice(0,12).match(/..../g).join(' ');
     c={pub:src,name:String(d.name).slice(0,30),boot:d.boot,code,tx:await aes(await hash(key,bytes(pub))),rx:await aes(await hash(key,bytes(src))),
      grant:id(),other:false,peer:{},last:0,high:0,pending:new Map(),seen:new Set(),receipts:new Map(),acks:new Set()};
     if(trusted(c)&&ledger[src]){const v=ledger[src];c.seen=new Set(v.seen);c.receipts=new Map(v.receipts);c.acks=new Set(v.acks)}
     peers.set(src,c);lastAnn=0
   }
   if(c.boot!==d.boot){if(d.t<c.last)return;for(const op of reading310.values())if(op.c===c)op.finish(null,'OFFLINE');c.boot=d.boot;c.high=0;c.last=0;c.other=false;c.peer={}}
   c.seenAt=now();if(!online(c))await transmit(c)
 }
 async function outgoing35(c,q){
   if(!q.body35)return q;
   const {body35,...rest}=q,off=q.offset||0,part=body35.subarray(off*block35,(off+1)*block35);
   delete rest.attachments;
   return {...rest,op:q.op==='file'?'part33':'slice35',offset:off,partHash:hex(await hash(part)),body:b64(part)}
 }
 async function transmit(c,kind='sync'){
   if(!live||ws.readyState!==1)return;
   let h=[pub,c.pub,boot,c.boot,++seq].join(':'),d={t:now(),trusted:trusted(c),type:kind};
   if(ready(c)&&kind==='sync'){
     let asks=[];
     for(let q of c.pending.values()){if(q.accepted)continue;if((q.body35||q.op==='file'||q.attachments?.length)&&asks.length)break;asks.push(await outgoing35(c,q));if(q.body35||q.op==='file'||q.attachments?.length||asks.length===10)break}
     d.data={catalog:{clientVersion311:window.kiwiAndroid39?"Android 3.21.0":"Web 3.21.0",supportsIndex392:true,supportsPulse316:true,block398:524288,grant:c.grant,engines:{},receive:true,turns:0,chats:[],maxTransfer:Number.MAX_SAFE_INTEGER},asks,receipts:[...c.receipts.values()].slice(0,24),acks:[...c.acks].slice(-512)}
   }
   if(c.resync316)d.resync316=true;
   const frame=await seal(c.tx,d,h);
   if(ws.readyState===1)ws.send(c.pub+'|'+h+'|'+frame)
 }
 async function consume(sender,raw){
   if(!/^[a-f0-9]{64}$/.test(sender)||sender===pub)return;
   if(raw.startsWith('!')){if(raw.length<1500)await discover(sender,await open(intro,raw.slice(1),sender));return}
   let c=peers.get(sender);if(!c)return;
   let [h,b]=raw.split('|'),[from,to,s,t,n]=h.split(':');
   if(from!==sender||to!==pub||s!==c.boot||t!==boot||!Number.isSafeInteger(+n)||+n<=c.high)return;
   let d=await open(c.rx,b,h);if(Math.abs(now()-d.t)>120)return;
   c.high=+n;
   if(d.type==='bye'){c.last=0;c.peer={};return}
   let dirty=!online(c)||c.other!==d.trusted;
   if(c.other&&!d.trusted)forget(c);
   c.last=now();c.other=d.trusted===true;
   if(ready(c)&&d.pulse316){
     if(!c.base316||c.base316!==d.base316||!c.peer.grant||d.grant316!==c.peer.grant){
       c.resync316=true;await transmit(c);return
     }
     check(Array.isArray(d.pulse316)&&d.pulse316.length===c.peer.chats.length);
     const chats=c.peer.chats.map((row,i)=>{
       const p=d.pulse316[i];
       check(Array.isArray(p)&&p.length===4&&p[0]===row.id&&p[1]===row.rev&&typeof p[3]==='string');
       return {...row,progress316:p[2],stream:p[3]}
     });
     if(chats.some((r,i)=>r.stream!==c.peer.chats[i].stream||JSON.stringify(r.progress316)!==JSON.stringify(c.peer.chats[i].progress316))){
       c.peer={...c.peer,chats};serial++
     }
   }
   if(ready(c)&&d.data){
     let x=d.data;
     check(x.catalog&&Array.isArray(x.catalog.chats)&&x.asks.length<=10);
     if(c.peer?.grant&&x.catalog.grant!==c.peer.grant){
       for(const op of reading310.values())if(op.c===c)op.finish(null,'REVOKED');
       for(const ev of history)if(ev.peerId===c.pub&&ev.kind==='native34')delete ev.answer;
     }
     if(x.asks.length||x.receipts.length||JSON.stringify(x.catalog)!==JSON.stringify(c.peer))serial++;
     c.peer=x.catalog;c.base316=d.base316;c.resync316=false;
     let changed=false;
     for(let k of x.acks)if(c.receipts.delete(k))changed=true;
     for(let r of x.receipts){
       let ev=history.find(e=>e.id===r.id&&e.way==='out'&&e.peerId===c.pub);
       let req=c.pending.get(r.id);
       const read=reading310.get(r.id);
       if(read&&read.c===c&&req){
          if(r.state==='running'){req.accepted=true;continue}
          read.finish(r,req.grant!==c.peer.grant?'REVOKED':'');dirty=true;continue
       }
       if(!req&&ev?.checkOnly&&['waiting','accepted'].includes(ev.state))req=ev.checkOnly;
       if(!req){if(ev?.checkOnly&&!c.acks.has(r.id)){c.acks.add(r.id);dirty=true}continue}
       if(r.state==='more'||r.state==='slicing'){
          if(req.body35&&Number.isSafeInteger(r.offset)&&r.offset>=0&&r.offset*block35<req.size&&r.offset<=(req.offset||0)+1){
             if(req.offset!==r.offset){req.offset=r.offset;dirty=true}
          }
          continue
       }
       if(r.state==='running'){if(ev&&ev.state!=='accepted'){req.accepted=true;ev.state='accepted';ev.chat=r.chat;changed=true}continue}
       if(req.op==='file'&&r.state==='done')check(r.hash===req.sha,'BAD_FILE');
       if(req.op==='dispatch'&&r.state==='done')check(req.delivery===r.delivery&&req.attachments.length===(r.materials||[]).length&&req.attachments.every((f,i)=>f.sha===r.materials[i].sha),'BAD_FILE');
       if(ev)Object.assign(ev,{state:r.state,materials:r.materials||[],answer:String(r.reply||'').slice(0,req.op==='native34'?2000000:24000),reason:r.reason,model:r.model,chat:r.chat});
       c.pending.delete(r.id);c.acks.add(r.id);dirty=true;changed=true;
     }
     if(changed)await persist31();
     c.assembling??=new Map();
     for(const [k,item] of c.assembling)if(item.until<=now()||x.acks.includes(k)){c.assembling.delete(k);c.receipts.delete(k)}
     for(let r of x.asks){
       if(!/^[0-9a-f]{32}$/.test(r.id)||c.seen.has(r.id))continue;
       if(r.grant!==c.grant&&r.until>now()){dirty=true;continue}
       if(c.receipts.size>=256)break;
       if(c.seen.size>=4096)c.seen.delete(c.seen.values().next().value);
       let fid,added;
       c.seen.add(r.id);dirty=true;let reply={id:r.id,state:'done'};
       try{
         check(r.grant===c.grant&&r.until>now(),'EXPIRED');
         if(r.op==='note')added=add(c,{way:'in',kind:'note',title:'收到消息',note:String(r.text).slice(0,8000)});
         else if(r.op==='file'||r.op==='part33'){
           check(Number.isSafeInteger(r.size)&&r.size>0,'FILE_LIMIT');
           let data;
           if(r.op==='part33'){
             const unit=r.unit398===524288?524288:block35;
             check(!r.statusOnly&&r.size>(r.unit398===unit?unit:threshold35)&&Number.isSafeInteger(r.offset)&&r.offset>=0&&r.offset*unit<r.size,'BAD_FILE');
             let item=c.assembling.get(r.id);
             if(!item){
               check(c.assembling.size<4,'CAPACITY');
               item={size:r.size,sha:r.sha,name:r.name,until:r.until,pieces:[],unit};
               c.assembling.set(r.id,item)
             }
             check(item.size===r.size&&item.sha===r.sha&&item.name===r.name&&item.unit===unit,'BAD_FILE');
             if(r.offset===item.pieces.length){
               const part=un64(r.body);
               check(part.length===Math.min(unit,r.size-r.offset*unit)&&hex(await hash(part))===r.partHash,'BAD_FILE');
               item.pieces.push(part)
             }
             if(item.pieces.length*unit<item.size){
               c.seen.delete(r.id);
               c.receipts.set(r.id,{id:r.id,state:'more',offset:item.pieces.length});continue
             }
             data=merge(...item.pieces);c.assembling.delete(r.id)
           }else data=un64(r.body);
           check(data.length===r.size&&hex(await hash(data))===r.sha,'BAD_FILE');
           fid=id();files.set(fid,{id:fid,name:String(r.name).slice(0,150),sha:r.sha,size:data.length,direction:'in',at:now(),device:c.name,peerId:c.pub,data});
           added=add(c,{kind:'file',way:'in',title:'已收到 '+r.name,asset:fid});reply.hash=r.sha
         }else fail('READ_ONLY')
       }catch(e){c.assembling.delete(r.id);reply.state='refused';reply.reason=e.message}
       c.receipts.set(r.id,reply);
       try{await persist31(!!fid)}catch{
         if(fid)files.delete(fid);
         if(added&&history.includes(added))history.splice(history.indexOf(added),1);
         c.receipts.set(r.id,{id:r.id,state:'refused',reason:'STORAGE'});fault='STORAGE';serial++
       }
     }
   }
   if(dirty)await transmit(c)
 }
 const push=fn=>{chain=chain.then(fn).catch(()=>{fault='PACKET'})};
 let alone316=false,lastRx321=0,probe321=0;
 async function tick(){
   if(saved.managed&&alone316){
     if(live&&!stop&&ws.readyState===1&&now()-lastAnn>=25){lastAnn=now();ws.send('@ping')}
     return
   }
   if(!live||stop||ws.readyState!==1||now()-lastAnn<5)return;
   lastAnn=now();let body=await seal(intro,{name:saved.name,form:'mobile',boot,t:now()},pub);
   if(ws.readyState!==1)return;
   ws.send('*|!'+body);
   for(let c of peers.values())if(now()-c.seenAt<120)await transmit(c)
 }
 function connect(){
   if(stop||ws&&ws.readyState<2)return;
   const s=ws=saved.managed?open316(saved,pub):new WebSocket(saved.url+'/mesh/'+room+'/'+pub);
   const timer39=setTimeout(()=>{if(s.readyState===0)s.close()},8500);
   const opened=()=>{if(ws!==s)return;live=true;lastAnn=0;retry=350;fault='';for(const c of peers.values())c.resync316=true;push(tick)};
   s.onopen=()=>{if(!saved.managed)opened()};
   s.onmessage=e=>{
     if(ws!==s||stop)return;
     lastRx321=now();clearTimeout(probe321);probe321=0;
     if(saved.managed&&e.data.startsWith('@')){
       if(e.data.startsWith('@{')){const info=JSON.parse(e.data.slice(1));if(info.ready){alone316=!!info.alone;opened()}}
       if(e.data==='@alone')alone316=true;
       if(e.data==='@wake'){alone316=false;lastAnn=0;push(tick)}
       return
     }
     let i=e.data.indexOf('|');push(()=>consume(e.data.slice(0,i),e.data.slice(i+1)))
   };
   s.onclose=e=>{
     clearTimeout(timer39);if(ws!==s)return;live=false;clearTimeout(probe321);probe321=0;
     if(saved.managed&&e.code===4003){fault='PAIR_REMOVED';stop=true;return}
     if(saved.managed&&e.code===4001){fault='DUPLICATE316';stop=true;return}
     fault=e.code===4029?'COMMUNITY_BUSY':'WAIT_LINK';
     if(!stop)setTimeout(connect,e.code===4029?120000:retry);
     retry=Math.min(saved.managed?120000:12000,retry*2)
   };
 }
 connect();setInterval(()=>push(tick),750);
 function resume33(){
   if(stop||document.hidden)return;
   if(ws.readyState>1){if(fault!=='COMMUNITY_BUSY')connect();return}
   if(ws.readyState!==1||!live||probe321)return;
   // All peers use one socket. A sleeping secondary computer is not
   // evidence that the current connection is dead. Probe the channel.
   if(lastRx321&&now()-lastRx321>12&&(saved.managed||[...peers.values()].some(c=>c.last))){
     const socket=ws;
     if(saved.managed)socket.send('@ping');
     probe321=setTimeout(()=>{
       probe321=0;
       if(ws===socket&&!stop&&!document.hidden&&socket.readyState===1)socket.close()
     },5200)
   }
   if(now()-lastAnn>=2){lastAnn=0;push(tick)}
 }
 document.addEventListener('visibilitychange',resume33);
 window.addEventListener('online',resume33);window.addEventListener('pageshow',resume33);
 function state(){
   return {pocket:true,managed316:!!saved.managed,live,name:saved.name,selfId:pub,room:room.slice(0,8).toUpperCase(),kind:location.hostname==='127.0.0.1'?'local':'web',fault,serial,now:now(),
      files:[...files.values()].reverse().map(({data,...e})=>e),me:{engines:{},chats:[],services:[],errors:{}},history,
      contacts:[...peers.values()].map(c=>({id:c.pub,name:c.name,last:c.last,online:online(c),trusted:trusted(c),code:trusted(c)?'':c.code,
      // Only identifies an already rendered personal view. No stale catalog
      // or permission is returned, and every action still checks ready(c).
      held321:!stop&&!online(c)&&trusted(c)&&c.other&&c.peer?.mine316?c.peer.grant:null,
      state:!online(c)?'offline':saved.trust[c.pub]===false?'blocked':!trusted(c)?'confirm':ready(c)?'paired':'pending',peer:ready(c)?c.peer:{},progress398:ready(c)?Object.fromEntries([...(c.assembling||[])].map(([id,v])=>[id,v.unit*v.pieces.length])):{},grant:{access:{},models:{}}}))}
 }
 async function api(a,file){
   if(a.op==='state')return state();
   if(a.op==='book'||a.op==='cache'){
     const k='workspace-'+pub+'-'+(a.op==='book'?'book':a.id);
     if(a.forget){await dbop(k,null);return true}
     if(a.value!==undefined){await dbop(k,await seal(intro,a.value,k));return true}
     let box=await dbop(k);return box?await open(intro,box,k):a.op==='book'?null:[]
   }
   if(a.op==='file'&&!file){check(files.has(a.id),'NOT_FOUND');return files.get(a.id).data}
   if(a.op==='erase'){
     serial++;const old=files.get(a.id),deleted=files.delete(a.id);await persist31(true);
     for(let i=0;i<(old?.parts35||0);i++)await dbop(intakeKey+'-'+a.id+'-'+i,null);
     return deleted
   }
   if(a.op==='rename'){saved.name=a.name.slice(0,30);await dbop('current',saved);lastAnn=0;return}
   if(a.op==='leave'){stop=true;for(let c of peers.values())if(ws.readyState===1)await transmit(c,'bye');ws.close();await dbop('current',null);location.reload();return}
   let c=peers.get(a.to);check(c,'NO_PAIR');
   if(a.op==='trust'||a.op==='block'){
     if(a.op==='trust')check(online(c)&&a.code===c.code,'CODE_MISMATCH');
     saved.trust[c.pub]=a.op==='trust';if(!trusted(c))forget(c);await dbop('current',saved);await persist31();await transmit(c);return
   }
   check(ready(c)&&c.peer.grant,'NOT_SYNCED');check(c.pending.size<24,'CAPACITY');
   if(a.op==='reading321'||a.op==='resource310'||a.op==='dsh312'||a.op==='operator317'){
     const reading=a.op==='reading321',dsh=a.op==='dsh312',pilot=a.op==='operator317';
     if(reading)check(c.peer.reading321,'OLD_VERSION');else if(pilot)check(c.peer.mine316&&c.peer.operator317&&['plan','brief','mark','timeline','dispatch318','team320'].includes(a.data.cmd),'REVOKED');
     else if(dsh)check(c.peer.dsh312,'REVOKED');else check(c.peer.pages310&&a.data.bundle310,'REF_OLD');
     const key=id(),grant=c.peer.grant;
     return new Promise((resolve,reject)=>{
       const timer=setTimeout(()=>finish(null,'TIMEOUT'),180000);
       function finish(r,error){
         clearTimeout(timer);reading310.delete(key);c.pending.delete(key);c.acks.add(key);
         if(error||r?.state!=='done'||grant!==c.peer.grant||(dsh&&!c.peer.dsh312)||(pilot&&!c.peer.mine316))return reject(Error(error||r?.reason||'REVOKED'));
         try{resolve(JSON.parse(r.reply))}catch{reject(Error('BAD_FILE'))}
       }
       reading310.set(key,{c,finish});
       c.pending.set(key,{id:key,op:'native34',action:reading?'reading321':pilot?'operator317':dsh?'dsh312':'reference398',grant,until:now()+(pilot?85:dsh?100:180),data:a.data});
       transmit(c).catch(()=>finish(null,'NETWORK'))
     })
   }
   let op=a.op,req={op,grant:c.peer.grant,until:now()+1800};
   if(op==='forward'){let f=files.get(a.id);file=new File([f.data],f.name);op=req.op='file'}
   if(op==='file'){
     check(c.peer.receive&&file.size>0&&file.size<=(c.peer.maxTransfer||threshold35),'FILE_LIMIT');
     let data=new Uint8Array(await file.arrayBuffer());
     Object.assign(req,{size:file.size,name:file.name,sha:hex(await hash(data))});
     if(file.size>threshold35)Object.assign(req,{body35:data,offset:0});else req.body=b64(data)
    }else if(op==='native34')Object.assign(req,{action:a.action,data:a.data});
   else if(op==='live')Object.assign(req,{cid:a.cid,cmd:a.cmd,text:a.text,run:a.run||'',turn37:a.turn37||'',isolated37:a.isolated37||'',ownerTurn:a.ownerTurn||'',window36:a.window36||''});
   else if(op==='automation'&&a.cmd==='remote'){
     check(!a.grant||c.peer.grant===a.grant,'REVOKED');
     const route=c.peer.webRoutes?.find(r=>r.id===a.route);check(route,'REVOKED');
     check(!a.current396||route.current396,'NEED_UPGRADE');
     Object.assign(req,{op:'web34',route:a.route,new397:!!a.new397,unpack310:!!a.unpack310,text:a.text,current396:a.current396===true,model:a.model,effort:a.effort,attachments:a.files})
   }
   else if(op==='note')req.text=a.text;
   else if(op==='interrupt'){check(c.pending.get(a.id)?.op==='ask'||c.pending.get(a.id)?.op==='dispatch','NOT_FOUND');req.op='cancel';req.target=a.id}
   else if(op==='pull'){Object.assign(req,{asset:a.asset,sha:a.sha,chat:a.cid})}
   else if(['ask','model','dispatch'].includes(op)){
     if(op==='dispatch'){
       check(c.peer.workspace===3,'NEED_UPGRADE');check(!a.grant||a.grant===c.peer.grant,'REVOKED');
       Object.assign(req,{attachments:a.attachments||[],delivery:a.delivery})
     }
     const existing=c.peer.chats.find(x=>x.id===a.cid);
     check(a.rev===undefined||a.rev===(existing?.rev||0),'STALE');
     check(!a.cid||existing&&existing.access==='write'&&!existing.running,'READ_ONLY');
     Object.assign(req,{text:a.text||'',provider:a.p,chat:a.cid||'',rev:existing?existing.rev:0,model:a.model,effort:a.effort||null})
   }else fail('UNKNOWN');
   const sliced=req.attachments?.reduce((sum,f)=>sum+f.size,0)>14*1024**2;
   if(sliced)check(c.peer.slices35,'NEED_UPGRADE');
   let e=add(c,{state:'waiting',way:'out',kind:op,delivery:a.delivery,title:({native34:'原生对话',automation:'官网直连',live:'会话控制',dispatch:'交给助手',pull:'获取成果',note:'已发消息',ask:'请对方处理',model:'选择模型',interrupt:'请求停止',file:req.name})[op],note:a.text||''});
   req.id=e.id;if(keep(e)){
      e.checkOnly={op,delivery:req.delivery,sha:req.sha,attachments:(req.attachments||[]).map(f=>({sha:f.sha}))};await persist31()
   }
   if(sliced){
     const body35=enc(JSON.stringify(req));
     req={id:e.id,op:req.op,until:req.until,grant:req.grant,sha:hex(await hash(body35)),size:body35.length,offset:0,body35,delivery:req.delivery,attachments:req.attachments.map(f=>({sha:f.sha}))}
   }
   c.pending.set(req.id,req);await transmit(c);return req.id
 }
 return api
}
