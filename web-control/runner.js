'use strict';
importScripts('site.js','history311.js');
let port=null,seq=0,checking=false;
const busy=new Map(),calls=new Map(),sleep=ms=>new Promise(r=>setTimeout(r,ms));
const identity=(async()=>{
  const old=(await chrome.storage.local.get('identity')).identity;
  if(old)return old;
  const id=crypto.randomUUID().replaceAll('-','');
  await chrome.storage.local.set({identity:id});return id
})();
function connect(){
 if(port)return;
 const p=port=chrome.runtime.connectNative('org.fam.kiwi');
 p.onMessage.addListener(msg=>{
   const t=calls.get(msg.serial);if(!t)return;
   t.data.push(msg.part);
   if(!msg.more){
     calls.delete(msg.serial);
     try{
       const raw=atob(t.data.join('')),bytes=new Uint8Array(raw.length);
       for(let i=0;i<raw.length;i++)bytes[i]=raw.charCodeAt(i);
       const out=JSON.parse(new TextDecoder().decode(bytes));
       if(out.ok)t.resolve(out.value);else t.reject(Error(out.error))
     }catch(e){t.reject(e)}
   }
 });
 p.onDisconnect.addListener(()=>{
    const reason=chrome.runtime.lastError?.message||'请先打开电脑工作台';
    if(port===p){port=null;for(const t of calls.values())t.reject(Error(reason));calls.clear()}
 })
}
async function rpc(cmd,args={}){
 const profile=await identity;connect();
 return new Promise((resolve,reject)=>{
   const serial=++seq;calls.set(serial,{resolve,reject,data:[]});
   try{port.postMessage({serial,packet:{cmd,profile,...args}})}
   catch(e){calls.delete(serial);reject(e)}
 })
}
async function page(tabId,op,job){
 await chrome.scripting.executeScript({target:{tabId},files:['site.js']});
 const res=await chrome.scripting.executeScript({target:{tabId},func:(operation,task)=>globalThis.kiwiSite34(operation,task),args:[op,job]});
 const result=res[0]?.result;
 if(!result?.ok)throw Object.assign(Error(result?.error||'官网没有响应'),{outcome:result?.outcome});
 return result
}
async function openTarget(url){
 const origin=new URL(url).origin;
 if(!await chrome.permissions.contains({origins:[origin+'/*']}))throw Error('在扩展里连接这段对话');
 const opened=(await chrome.tabs.query({url:origin+'/*'})).filter(x=>x.url?.replace(/\/+$/,'')===url);
 const tab=opened.find(x=>x.active)||opened[0]||await chrome.tabs.create({active:false,url});
 return tab.id
}
const stored=async key=>(await chrome.storage.local.get(key))[key];
async function collectFile(tab,job,name,guard){
 const key='file.'+job.id+'.'+name,prior=await stored(key);
 const state=prior||{at:new Date(Date.now()-200).toISOString()};
 if(!prior){
   await guard('下载 '+name);
   await chrome.storage.local.set({[key]:state});
   await page(tab,'download34',{...job,name});
 }
 const options=[name];
 const suffix=name.match(/\.[a-z0-9]{1,12}$/i)?.[0];
 if(job.site==='Gemini'&&suffix&&/^[\x20-\x7e]+$/.test(name)){
   options.push(name.toLowerCase().replace(/[^a-z0-9]+/g,'_').replace(/^_+|_+$/g,'')+suffix.toLowerCase())
 }
 const pattern='(?:'+options.map(name=>{
   const escaped=name.replace(/[.*+?^$\{\}()|[\]\\]/g,'\\$&');
   return escaped.replace(/\\?\.([a-zA-Z0-9]{1,12})$/, '(?: \\(\\d+\\))?\\.$1')
 }).join('|')+')';
 for(let i=0;i<600;i++){
   if(i%8===0)await guard(i>=24&&state.id==null?'等待下载 '+name+'。若浏览器询问，请允许此站点下载多个文件。':'保存 '+name);
   const list=state.id!=null?await chrome.downloads.search({id:state.id}):await chrome.downloads.search({startedAfter:state.at,filenameRegex:'[\\\\/]'+pattern+'$'});
   const matches=list.filter(d=>{
     const ref=d.referrer||'';
     return d.startTime>=state.at&&(!ref||ref.startsWith(new URL(job.url).origin+'/'))&&!d.byExtensionId
   });
   if(matches.length>1)throw Error('有多份同名下载，未自动选取');
   const d=matches[0];
   if(d){
     if(state.id==null){state.id=d.id;await chrome.storage.local.set({[key]:state})}
     if(d.state==='complete'&&d.exists)return {path:d.filename,name};
     if(d.state==='interrupted')throw Error('浏览器中断了下载')
   }
   await sleep(650)
 }
 throw Error('下载还没有完成')
}
// The homepage is not a route. Only a fresh, empty tab may be used for the first send.
// After a click, recover solely by observation of the same tab and its first prompt.
const newTabKey=id=>'fresh397.'+id;
async function freshTab397(job){
 const url=job.url,anchor=new URL(url);
 if(!await chrome.permissions.contains({origins:[anchor.origin+'/*']}))throw Error('请先在这个浏览器连接官网');
 const saved=await stored(newTabKey(job.id));
 if(saved&&saved.url===url){
   const t=await chrome.tabs.get(saved.tab).catch(()=>null);
   if(t&&new URL(t.url||url).origin===anchor.origin)return t.id
 }
 if(job.phase!=='ready')throw Error('新标签已关闭。请核对首条消息，系统不会重发。');
 const tab=await chrome.tabs.create({active:false,url});
 await chrome.storage.local.set({[newTabKey(job.id)]:{tab:tab.id,url}});
 return tab.id
}
async function separate397(tab,job){
 const result=await page(tab,'draft397',job);
 if(!result.digest)return;
 const owner=await stored(newTabKey(job.id));
 if(!owner||owner.tab!==tab)return;
 for(const old of await chrome.tabs.query({url:'https://gemini.google.com/*'})){
   if(!old.url||old.id===tab||old.discarded)continue;
   const u=new URL(old.url),key=u.origin+u.pathname.replace(/\/+$/,'');
   if(key!==job.url&&!(job.url.endsWith('/u/0/app')&&key==='https://gemini.google.com/app'))continue;
   const proof=await page(old.id,'draft397',{site:job.site,new397:true,url:key}).catch(()=>null);
   if(proof?.digest===result.digest){
     await page(tab,'isolate397',{...job,match397:result.digest});
     return
   }
 }
}
async function adopt397(tab,job,send,base,guard){
 let reason='',transient=0;
 const origin=new URL(job.url).origin;
 for(let i=0;i<100;i++){
   if(i%8===0)await guard('确认新对话地址');
   const current=await chrome.tabs.get(tab),u=new URL(current.url||job.url);
   const candidate=u.origin+u.pathname.replace(/\/+$/,'');
   if(candidate!==job.url){
     const suffix=candidate.slice(job.url.length);
     if(u.origin!==origin)
       throw Error('当前页面与新建对话的账号不一致，没有再次发送。');
     // A click can first produce an intermediate path. Do not inject into
     // it. Wait for the canonical URL on this tab and this account only.
     if(current.pendingUrl||!candidate.startsWith(job.url)||!(job.site==='Gemini'?/^\/[a-zA-Z0-9_-]{6,96}$/:/^\/c\/[a-zA-Z0-9-]{8,96}$/).test(suffix)){
       if(++transient>=30)throw Error('新对话地址尚未稳定，稍后只核对原标签。');
       await sleep(450);continue
     }
     let proof;
     try{proof=await page(tab,'identify397',{...job,url:candidate})}catch(e){reason=e.message}
     if(proof?.matched){
       const latest=await chrome.tabs.get(tab);
       if(latest.pendingUrl||latest.url!==current.url){await sleep(450);continue}
       const saved=await send('adopt397',{createdUrl:candidate,baseline:job.baseline});
       job.url=base.url=saved.url;job.rev=saved.rev;job.phase=saved.phase;job.new397=false;
       await chrome.storage.local.remove([newTabKey(job.id),'prepared.'+job.id]);
       return
     }
   }
   await sleep(450)
 }
 throw Error(reason||'还不能确认新对话里的首条消息。继续处理只会核对，不会重发。')
}
async function run(job,token){
 let mirror315=null,probe315=false,observed3152='',since3152=0,again3152=0,missingUntil3152=0,recovered3152=false;
 async function discard3152(){
   const id=mirror315;if(id==null)return;
   const t=await chrome.tabs.get(id).catch(()=>null);
   if(id!==mirror315)return;
   mirror315=null;
   if(t&&!t.active&&!t.pinned&&t.url===job.url&&!t.pendingUrl)await chrome.tabs.remove(id).catch(()=>{})
 }
 const used315=event=>{if(event.tabId===mirror315)mirror315=null};
 const base={id:job.id,url:job.url};
 const send=(cmd,params={})=>rpc(cmd,{...base,rev:job.rev,...params});
 const guard=async step=>{
   if(token.stop)throw Error('STOPPED');
   await send('tick',{step});
   if(token.stop)throw Error('STOPPED')
 };
 try{
   await guard('打开对话');
   let tab=token.tab=await (job.new397?freshTab397(job):openTarget(job.url));
   if(job.new397&&job.phase!=='ready')await adopt397(tab,job,send,base,guard);
   let snapshot;
   for(let i=0;i<35;i++){
     try{snapshot=await page(tab,'baseline',job);break}
     catch(e){if(i===34)throw e;await sleep(800)}
   }
   if(job.phase==='ready'){
     while(snapshot.busy){await guard(snapshot.queued315?'官网已有待发消息':'等上一轮结束');await sleep(1400);snapshot=await page(tab,'baseline',job)}
     await guard('选择模型，上传附件');
     let files=[];
     const stageKey='prepared.'+job.id;
     const attempted=job.items.length&&await stored(stageKey);
     if(job.items.length&&job.site==='Gemini'&&!job.proof319){
       const current=await chrome.tabs.get(tab);
       if(!current.active)await chrome.tabs.update(tab,{active:true});
       if((await page(tab,'visibility35',job)).hidden){
         const win=await chrome.windows.get(current.windowId);
         if(win.state==='minimized')await chrome.windows.update(win.id,{state:'normal'});
         await chrome.windows.update(win.id,{focused:true});
         for(let i=0;i<20&&(await page(tab,'visibility35',job)).hidden;i++)await sleep(200)
       }
     }
     if(job.new397&&job.site==='Gemini'&&!attempted)await separate397(tab,job);
     if(!attempted&&job.items.length){
       if(job.items.reduce((s,x)=>s+x.size,0)>5*1024**2){
         for(const [index,item] of job.items.entries()){
           let n=Math.ceil(4*Math.ceil(item.size/3)/2097152);
           for(let slice=0;slice<n;slice++){
             if(token.stop)throw Error('STOPPED');
             const body=await send('piece35',{index,slice});
             await page(tab,'stage35',{url:job.url,id:job.id,index,slice,body});
           }
           files.push({name:item.name,staged35:true})
         }
       }else files=await send('out')
     }
     for(let i=0;;i++){
       try{
         await page(tab,i||attempted?'verify':'prepare',{...job,files:i||attempted?[]:files,stageKey});break
       }
       catch(e){
         if(i>270||!/上传未完成|等官网就绪|上传还没结束|没有识别到本轮附件/.test(e.message)||i>=35&&/没有识别到本轮附件/.test(e.message))throw e;
         await sleep(1000);if(i%6===0)await guard(job.proof319?'核对本轮文件':'等附件上传')
       }
     }
     await guard('核对原对话');
     job.baseline=(await page(tab,'baseline',job)).baseline;
     const lease=await send('lease',{baseline:job.baseline});
     job.rev=lease.rev;
     let result;
     try{await guard('发送');result=await page(tab,'send',job)}
     catch(e){result={outcome:e.outcome||'unknown',error:e.message}}
     if(job.new397&&result.outcome!=='no-click'){
       // Persist the attempted click before navigating. Restart never replays it.
       const pending=await send('receipt',{lease:lease.lease,outcome:'unknown'});
       job.rev=pending.rev;job.phase='unknown';
       await adopt397(tab,job,send,base,guard);
     }else{
     const receipt=await send('receipt',{lease:lease.lease,outcome:result.outcome});
     job.rev=receipt.rev;
     if(result.outcome==='no-click')throw Error(result.error||'未发出');
     if(receipt.phase==='waiting')await chrome.storage.local.remove(stageKey);
     if(receipt.phase==='unknown'){await guard('核对发送记录')}
     }
   }
   // Text can finish before the download card. Keep the send lease read-only.
   let last='',answer,stableAt=0,missingSince=0;
   let note315='',idle315=0;
   for(;;){
     await guard(missingSince?'回答已出现，等官网生成原件':note315||'等官网回答');
     const next=await page(tab,'collect34',recovered3152?{...job,probe3152:true}:job);
     if(next.waiting){
       last='';missingSince=0;
       const label=next.reason315||'网页未显示完整回复';
       const idle=!!next.idle315&&Date.now()>=missingUntil3152;
       if(note315!==label){idle315=0;note315=label}
       idle315=idle?(idle315||Date.now()):0;
       // A stale tab may show an empty reply *or* a spinning stop button long
       // after another view has the complete answer. Never press send on a probe.
       const stamp=next.progress3152||label;
       if(stamp!==observed3152){observed3152=stamp;since3152=Date.now()}
       const silent=!next.reason315||next.hollow3152;
       const stagnant=job.site==='Gemini'&&label==='官网正在生成'&&next.progress3152;
       const time=Date.now();
       const due=idle?time-idle315>=40000:(silent||stagnant)&&time-since3152>=(silent?40000:105000);
       if(due&&mirror315==null&&time>=again3152&&(!idle||!probe315)){
         probe315=idle;
         again3152=time+90000;
         const old=tab;
         try{
           await guard('重新读取官网回执');
           const fresh=await chrome.tabs.create({active:false,url:job.url});
           mirror315=fresh.id;chrome.tabs.onActivated.addListener(used315);
           let accepted=false;
           for(let i=0;i<24;i++){
             if(token.stop)throw Error('STOPPED');
             await sleep(650);
             if(mirror315!==fresh.id)break;
             const sample=await page(fresh.id,'collect34',{...job,probe3152:true}).catch(()=>null);
             if(!sample)continue;
             if(!sample.waiting&&sample.digest&&sample.digest!==job.baseline){
               // The usual stability and filename checks below still apply.
               recovered3152=true;tab=token.tab=fresh.id;last='';idle315=0;accepted=true;break
             }
             if(sample.reason315==='官网正在生成'||sample.reason315==='官网排队中'){
               idle315=0;probe315=false;since3152=Date.now();missingUntil3152=Date.now()+90000;break
             }
           }
           if(!accepted&&old===tab)await discard3152();
         }catch(e){await discard3152();if(token.stop)throw e}
       }
       if(idle315&&Date.now()-idle315>=120000)throw Error(label+'。原稿已保留，继续收件不会重发。')
     }else{
       // Inline TeX can finish hydrating after the visible text stabilizes.
       const stamp=JSON.stringify([next.digest,next.files,next.text]);
       if(last!==stamp){last=stamp;stableAt=Date.now()}
       const missing=job.names.filter(name=>!next.files.includes(name));
       if(missing.length){
         missingSince=missingSince||Date.now();
         if(Date.now()-missingSince>90000&&Date.now()-stableAt>=4000)
           throw Error('回答里还没找到原件 '+missing.join('、')+'。稍后继续处理只会重新收件。')
       }else{
         missingSince=0;
         // When no names are specified, allow the document controls to catch up.
         if(Date.now()-stableAt>=(job.fetch&&!job.names.length?6300:2000)){answer=next;break}
       }
     }
     await sleep(2300)
   }
   const downloads=[];
   for(const name of job.names.length?job.names:job.fetch?answer.files:[]){
     if(!answer.files.includes(name))throw Error('回答里缺少原件 '+name);
     downloads.push(await collectFile(tab,job,name,guard))
   }
   await guard('送回工作台');
   await send('complete',{text:answer.text,baseline:job.baseline,downloads});
   await chrome.storage.local.remove(['prepared.'+job.id,...downloads.map(x=>'file.'+job.id+'.'+x.name)])
 }catch(e){
   if(!token.stop)await send('error',{error:e.message}).catch(()=>{})
 }finally{
   busy.delete(job.id);
   chrome.tabs.onActivated.removeListener(used315);
   await discard3152()
 }
}
const reading311=new Set(),permitted311={at:0,sites:[]};
async function sites311(){
 if(Date.now()-permitted311.at>12000){
   const sites=[];
   for(const [s,h] of [['ChatGPT','chatgpt.com'],['Gemini','gemini.google.com']]){
     if(await chrome.permissions.contains({origins:['https://'+h+'/*']}))sites.push(s);
   }
   permitted311.at=Date.now();permitted311.sites=sites
 }
 return permitted311.sites
}
function extend311(older,latest){
 if(!latest.length)return older;
 if(!older.length)return latest;
 const eq=(a,b)=>a.role===b.role&&a.text===b.text;
 // Do not invent a sequence when the virtualized viewport no longer overlaps.
 for(let k=Math.min(older.length,latest.length);k>0;k--){
   if(eq(older[older.length-k],latest[0])&&older.slice(-k).every((v,i)=>eq(v,latest[i])))
     return [...older.slice(0,-k),...latest]
 }
 return null
}
async function inspect311(job){
 const {site,id,url,deep}=job,origin=site==='ChatGPT'?'https://chatgpt.com':'https://gemini.google.com';
 let created=null;
 try{
   if(!await chrome.permissions.contains({origins:[origin+'/*']}))return {problem:'PERMISSION311'};
   const tabs=(await chrome.tabs.query({url:origin+'/*'})).filter(x=>!x.incognito);
   async function scan(tab,mode,walk=false){
     const target={tabId:tab.id},request={target,func:readWeb311,args:[mode,site,url||'',walk]};
     let res=await chrome.scripting.executeScript(request);
     // The history reader is serialized without closures. Install the common
     // formatter once per document, only after the reader matched the site and URL.
     if(res[0]?.result?.needMarkup319){
       await chrome.scripting.executeScript({target,files:['site.js']});
       res=await chrome.scripting.executeScript(request)
     }
     return res[0]?.result||{problem:'EMPTY311'}
   }
   if(job.kind==='index'){
     const out=new Map();
     for(const t of tabs){
       try{
         if(t.discarded)continue;
         const cur=await scan(t,'index');
         for(const x of cur.rows||[])if(x.opened||!out.has(x.url))out.set(x.url,x)
       }catch{}
     }
     return {rows:[...out.values()].slice(0,2500),problem:out.size?'':'EMPTY_INDEX311'}
   }
   if(new URL(url).origin!==origin)throw Error('SITE311');
   let tab=!deep&&tabs.find(t=>!t.discarded&&t.url?.split(/[?#]/)[0].replace(/\/+$/,'')===url);
   if(!tab)tab=created=await chrome.tabs.create({active:false,url});
   let first,last='',same=0;
   for(let i=0;i<38;i++){
     try{first=await scan(tab,'read')}catch{}
     if(first?.messages?.length){
       const key=JSON.stringify([first.messages.length,first.messages[0].text.slice(0,30),first.messages.at(-1).text.length]);
       if(key===last&&++same>=2)break;
       if(key!==last){last=key;same=0}
     }
     await sleep(430)
   }
   if(!first?.messages?.length)return {problem:first?.problem||'EMPTY311'};
   const samples=[first.meta];let combined=first.messages,partial=first.more;
   if(created&&deep&&!job.fresh319&&!first.busy){
     let stalled=0,at=-1;
     for(let i=0;i<84;i++){
       const check=await chrome.tabs.get(created.id);
       if(check.active||check.url?.split(/[?#]/)[0].replace(/\/+$/,'')!==url)break;
       const v=await scan(created,'read',true);
       if(v.meta)samples.push(v.meta);
       if(v.problem||v.busy)break;
       const merged=extend311(v.messages,combined);
       if(!merged)break;
       combined=merged;
       if(v.position===at)stalled++;else stalled=0;
       at=v.position;partial=v.more;
       if(stalled>=(site==='Gemini'&&!v.more?7:4))break;
       if(i%8===0)await rpc('readPulse311',{id});
       await sleep(v.more?180:560)
     }
   }
   let total=0,rows=[];
   for(let i=combined.length-1;i>=0;i--){
     let m=combined[i];total+=m.text.length;
     if(total>2500000||rows.length>=6000){partial=true;break}
     rows.push(m)
   }
   if(!rows.length)return {problem:'LIMIT311'};
   return {url:first.url,title:first.title,busy:first.busy,partial:partial||first.incomplete,messages:rows.reverse(),samples}
 }finally{
   if(created){
     try{
       const t=await chrome.tabs.get(created.id);
       if(!t.active&&!t.pinned&&t.url?.split(/[?#]/)[0].replace(/\/+$/,'')===url)await chrome.tabs.remove(t.id)
     }catch{}
   }
 }
}
async function performRead311(job){
 reading311.add(job.id);
 try{
   let result;
   try{result=await inspect311(job)}catch{result={problem:'SITE311'}}
   await rpc('readResult311',{id:job.id,result})
 }catch{}finally{reading311.delete(job.id)}
}
async function pump(){
 if(checking)return;checking=true;
 try{
   const job=await rpc('poll',{build:32000,sites311:await sites311(),reading311:[...reading311],busy:[...busy.keys()]});
   if(job?.op==='read311')void performRead311(job);
   else if(job?.op==='options396'){
     let value;
     try{
       const tab=await openTarget(job.url);
       for(let i=0;i<12;i++){
         try{value=await page(tab,'options396',job);break}
         catch(e){if(i===11||!/输入区|未定位/.test(e.message))throw e;await sleep(360)}
       }
     }catch(e){value={error:String(e.message).slice(0,140)}}
     await rpc('options396',{id:job.id,url:job.url,value})
   }else if(job?.op==='stop'){
     const t=busy.get(job.id);
     if(t){t.stop=true;if(t.tab)await page(t.tab,'stop34',t.job).catch(()=>{})}
   }else if(job?.op==='auto'&&!busy.has(job.id)){
     const token={stop:false,job};busy.set(job.id,token);void run(job,token)
   }
 }catch{}finally{checking=false}
}
chrome.runtime.onMessage.addListener((msg,sender,respond)=>{
 if(sender.id!==chrome.runtime.id)return;
 if(msg.op==='ui-delay'&&sender.tab&&/^https:\/\/(chatgpt\.com|gemini\.google\.com)\//.test(sender.url||'')&&Number.isInteger(msg.ms)&&msg.ms>=20&&msg.ms<=1500){
   setTimeout(()=>respond(true),msg.ms);return true
 }
 if(sender.url!==chrome.runtime.getURL('connect.html'))return;
 const p=msg.op==='bind'?rpc('bind',{url:msg.url,title:msg.title}):rpc('status');
 p.then(value=>respond({ok:true,value}),e=>respond({ok:false,error:e.message}));return true
});
chrome.alarms.onAlarm.addListener(pump);
chrome.runtime.onStartup.addListener(pump);
chrome.runtime.onInstalled.addListener(pump);
chrome.alarms.create('online',{periodInMinutes:.5});
setInterval(pump,1800);void pump()
