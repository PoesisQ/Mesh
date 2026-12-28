'use strict';
let book={runs:[],packs:[],clips:[],notices:[],web:[],links:[],cases:[],stars:[]},threadKey=null,filterDevice='*',filterQ='',filterType='全部',lastView='home',drafts=new Map(),loadingParts=0,bookQueue=Promise.resolve();
const webSites=[{id:'gpt',site:'ChatGPT',name:'ChatGPT 新对话',url:'https://chatgpt.com/',existing:false},{id:'gem',site:'Gemini',name:'Gemini 新对话',url:'https://gemini.google.com/app',existing:false}];
const statuses={ready:'待送到网页',waiting:'等网页回复',returned:'待交回助手',sending:'正在投递',done:'已回到对话',problem:'需要核对',unknown:'等待确认'};
let baseBook={};
async function loadBook(){
 errors.BOOK_STALE='另一页刚改了同一条记录。请刷新后再改。';
 Object.assign(errors,{NO_TARGET:'这段对话暂时不可用。检查设备和共享权限。',WEB_URL:'请粘贴 ChatGPT 或 Gemini 官网的对话网址。',DUPLICATE:'这批材料已交过，请查看原对话。',DUPLICATE_NAME:'有两个同名文件，请保留一份或先改名。',ZIP_LIMIT:'无法预览这个压缩包。',ZIP_INVALID:'压缩包损坏或包含不安全的路径。',PRIVATE_FILE:'这批材料含密钥或凭证文件。请移除后再发。',NEED_UPGRADE:'请在接收电脑上打开新版 Mesh 工作台。',BATCH_LIMIT:'这批材料未能交付，请核对文件和接收端设置。',TIMEOUT:'等待时间过长，先在动态里查收件状态。',NO_CONTENT:'没有可用的原文，请重新选择。',NAME:'请缩短文件名，避开特殊字符。',NO_ROUTE:'还没有可用的接收方。',IN_PROGRESS:'这一步仍在处理中。',WEB_LINK:'请先保存对应官网对话的链接。',TOO_LONG:'内容超过 8000 字，可以把长文另存成附件。',WRONG_WEB:'网页对话与交接单不一致，先核对链接。'});
 let data=await api({op:'book'});if(data)book=Object.assign(book,data);baseBook=structuredClone(book);
 for(let c of book.cases)if(c.phase==='sending')c.phase='unknown';
 for(const j of book.runs)for(const t of j.targets)if(['sending','accepted'].includes(t.phase))t.phase='unknown'
}
function saveBook(){
 let v=structuredClone(book);
 bookQueue=bookQueue.catch(()=>{}).then(async()=>{
    const result=await api({op:'book',value:v,...(state?.pocket?{}:{base:baseBook})});
    baseBook=v;return result
 });return bookQueue
}
const cache3=(id,value)=>api({op:'cache',id,value});
const forgetCache=id=>api({op:'cache',id,forget:true});
const roomOf=id=>id?lookup(id)?.peer:state.me;
const place=id=>id?lookup(id)?.name||'未连接的电脑':state.name;
const identity3=(id,cid)=>(id||'self')+'/'+cid;
function allThreads(){
 let out=[];
 function add(id,chat){let agent=label[chat.provider]||chat.provider;out.push({id,cid:chat.id,key:identity3(id,chat.id),title:chat.title,device:place(id),agent,chat,at:chat.updated||0})}
 for(const c of state.me.chats)add('',c);
 for(const v of peers())for(const c of v.peer.chats||[])add(v.id,c);
 return out.sort((a,b)=>Number(book.stars.includes(b.key))-Number(book.stars.includes(a.key))||b.at-a.at)
}
function getThread(id,cid){return allThreads().find(t=>t.cid===cid&&t.id===id)}
const allSites=()=>[...book.web,...webSites];
const resolveLink=key=>directory313('*').find(t=>t.key===key)||allThreads().find(t=>t.key===key)||allSites().find(t=>t.id===key);
const titleOf=t=>t?.site?t.name:t?.title||'原对话已离线';
function displayPath(t){
 if(t.site)return t.site+' 网页 · '+(t.account||'当前浏览器');
 return t.device+'  /  '+t.agent
}
function subpath(t){return displayPath(t)+'  /  '+titleOf(t)}
function snap(t){return t.site?{...t}:{id:t.id,cid:t.cid,key:t.key,title:t.title,device:t.device,agent:t.agent,rev:t.chat?.rev}}
function canWrite(t){return !!(t?.chat&&!t.chat.readonly&&(!t.id||(t.chat.access==='write'&&lookup(t.id)?.peer?.turns>0))&&roomOf(t.id)?.engines?.[t.chat.provider]?.length)}
const statusTime=t=>t?new Date(t*1000).toLocaleString('zh-CN',{month:'numeric',day:'numeric',hour:'2-digit',minute:'2-digit'}):'';
function recentAnswer(t){return t?.chat?.rows?.findLast(r=>r.role==='agent')?.text||''}
function outputList(t){let r=(t?.chat?.outputs||[]).map(f=>({...f,asset:f.id,origin:t}));let answer=recentAnswer(t);if(answer)r.push({name:'最近答复.md',size:te3.encode(answer).length,summary:true,origin:t,at:t.at});return r}
function nextPart(t){return outputList(t)[0]}
function reviewIcon(type){
 const icons={DSH:'M3 10q4-5 10 0 3 2 4-2 1-3 5-3l-2 4 2 3q-3 1-5-1-1 7-8 7-5 0-7-6l5 2M8 10h.1',Codex:'M8 5 3 12l5 7M16 5l5 7-5 7M14 7l-4 10',Antigravity:'M3 18c6-1 5-12 9-12s3 11 9 12M8 17l4-5 4 5',ChatGPT:'M5 5h14v11H11l-5 4v-4H4V7zM8 9h7M8 12h5',Gemini:'M12 2q1 9 10 10-9 1-10 10Q11 13 2 12 11 11 12 2Z',file:'M5 3h9l5 5v13H5zM14 3v6h5M9 13h6M9 16h5',search:'M17 10a7 7 0 1 0-14 0 7 7 0 1 0 14 0M15 15l6 6',link:'M10 8l3-3a5 5 0 1 1 7 7l-3 3M14 16l-3 3a5 5 0 1 1-7-7l3-3M8 16l8-8',out:'M5 19 19 5M7 5h12v12',spark:'M12 4v16M4 12h16'};
 let icon=el('i','symbol '+(Object.hasOwn(icons,type)?type:'Codex'));
 let svg=document.createElementNS('http://www.w3.org/2000/svg','svg');svg.setAttribute('viewBox','0 0 24 24');svg.setAttribute('aria-hidden','true');
 let path=document.createElementNS(svg.namespaceURI,'path');path.setAttribute('d',icons[type]||icons.Codex);svg.append(path);icon.append(svg);return icon
}
function listItem(symbol,title,text,fn,end){
 const button=btn('',fn,'item3');button.append(reviewIcon(symbol),el('div','grow',el('b','',title),el('div','subline',text)),end||el('span','chev','›'));return button
}
function meta394(t){
 if(!t.chat)return t;
 if(!t.id)return store36.rows.find(v=>v.cid===t.cid);
 const peer=lookup(t.id),first=peer?.peer?.index392?.rows?.find(v=>v.cid===t.cid);
 if(first||!peer?.peer?.index392)return first;
 const extra=extra392.get(t.id);
 return extra?.stamp===stamp392(peer)?extra.rows.find(v=>v.cid===t.cid):null
}
function project394(r){
 const name=r?.project||'',folder=r?.work394||r?.path?.split(/[\\/]/).filter(Boolean).pop()||'';
 return name&&folder&&name.toLowerCase()!==folder.toLowerCase()?name+' / '+folder:name||folder
}
function item3(t){
 if(!t?.site&&!t?.chat)return listItem('link',t?.name||'旧书签','缺少官网地址，点此补全',()=>editSite(t));
 if(t.site)return listItem(t.site,t.name,displayPath(t)+(t.model?' · '+t.model:''),()=>sitePage(t),el('span','endTag',t.existing?'网页':'新建'));
 let c=t.chat;const item=listItem(t.agent,t.title,displayPath(t)+(c.model?' · '+c.model:'')+(c.outputs?.length?' · '+c.outputs.length+' 份成果':''),()=>enterThread(t.id,t.cid),el('span','endTag',c.running?phase394(c):c.execution?.external?'原客户端运行中':c.readonly||t.id&&c.access!=='write'?'只读':book.stars.includes(t.key)?'已置顶':date36(c.updated)))
 const meta=meta394(t),place=project394(meta);
 const desc=item.querySelector('.subline'),progress=activity316(c),detail=progress||desc.textContent;
 if(progress)desc.textContent=progress;
 else if(place)desc.textContent=[place,t.agent,t.device].filter(Boolean).join(' · ');
 return columns392(item,place||c.execution?.cwd?.split(/[\\/]/).filter(Boolean).pop(),detail)
}
function updateCases(){
 let modified=false;
 for(const c of book.cases){
   if(c.replyEvent&&c.phase==='returned'){
     const event=state.history.find(e=>e.id===c.replyEvent);
     if(event?.state==='done'){c.phase='forwarded';modified=true}
     if(event&&['refused','stopped','interrupted'].includes(event.state)){c.replyEvent=null;modified=true}
   }
   if(!['sending','unknown'].includes(c.phase))continue;
   const e=state.history.find(e=>e.delivery===c.txid&&e.way!=='in');
   if(!e)continue;
   if(e.id!==c.event){c.event=e.id;modified=true}
   const next=e.state==='done'?'done':['interrupted','stopped','refused'].includes(e.state)?'problem':'sending';
   if(next!==c.phase){
     c.phase=next;c.reason=e.reason||'';c.receipt=e.materials||[];c.at=now3();modified=true;
     if(c.phase==='done'&&e.chat)c.actual={id:c.dest?.id||'',cid:e.chat}
   }
 }
 if(modified)saveBook().catch(e=>tip(message(e)))
}
function renderWorkspace(){
 prune392();sync395();
 if(view==='home'&&delayMap3152()){updateCases();reconcile31();tick313();return}
 if(view==='files'&&document.activeElement?.id==='files315')return;
 if(view==='work'&&main.querySelector('.tools315')?.open)return;
 if(view==='work'&&privateLocal()&&Date.now()-time36>3200&&!load36)index36().then(()=>{if(view==='work'&&!modal.open&&!main.querySelector('.tools315')?.open){main.replaceChildren();workPage()}}).catch(()=>{});
 if(view==='home'&&document.activeElement?.matches('.query36 input')&&main.contains(document.activeElement))return;
 header36();main.querySelector('.map36')?.clean36?.();
 updateCases();reconcile31();tick313();
 document.querySelectorAll('nav button').forEach(b=>b.classList.toggle('active',b.dataset.view===(view==='thread'?'chat':view)));
 if(view==='thread'){const entering=main.dataset.mode!=='thread';threadScreen();if(entering)reveal37(main.querySelector('.messages3'));return}
 main.dataset.mode=view;
 if(view==='chat'&&main.querySelector('#directory')){fillDirectory();return}
 main.replaceChildren();
 if(view==='chat')return directory();
 if(view==='files')return library();
 if(view==='net')return networkPage();
 if(view==='work')return workPage();
 return home36()
}
function directoryFor(id='*',type='全部',q=''){pageLimit392=60;filterDevice=id;filterType=type;filterQ=q;if(modal.open)close();main.replaceChildren();viewTo('chat')}
function directory(){
 const q=input('搜索标题、已读消息、项目或文件',filterQ);q.id='finderQuery';q.type='search';q.oninput=()=>{filterQ=q.value;pageLimit392=60;fillDirectory()};
 const fill=el('div','',el('div','bar title3',el('h1','','对话'),btn('＋ 新对话',()=>newThread(),'primary')),q,el('div','row filters'),el('section','results'));fill.id='directory';
 main.append(fill);fillDirectory();if(privateLocal())index36().then(()=>{if(fill.isConnected)fillDirectory()}).catch(()=>{});q.setAttribute('aria-label','搜索对话')
}
function fillDirectory(){
 const box=main.querySelector('#directory');if(!box||menu38&&box.contains(menu38.anchor))return;
 const filters=box.querySelector('.filters'),results=box.querySelector('.results');
 filters.replaceChildren();results.replaceChildren();
 let where=select([['*','所有设备'],...(!state.pocket?[['self',state.name]]:[]),...state.contacts.filter(c=>c.trusted||c.state==='paired').map(c=>[c.id,c.name+(c.online?'':' · 离线')]),['web','仅官网']],filterDevice||'self');
 if(where.value!==filterDevice)filterDevice=where.value;
 where.onchange=()=>{pageLimit392=60;filterDevice=where.value;filterType='全部';fillDirectory()};
 let what=select(['全部','Codex','Antigravity','DSH','ChatGPT','Gemini','运行中','已置顶','已归档'].map(k=>[k,k==='全部'?'所有类型':k]),filterType==='网页'?'全部':filterType);
 what.onchange=()=>{pageLimit392=60;filterType=what.value;fillDirectory()};
 if(filterType==='网页'){filterType='全部';filterDevice='web';where.value='web'}
 where.setAttribute('aria-label','位置');what.setAttribute('aria-label','类型');filters.append(where,what);
 let query=filterQ.trim().toLowerCase().split(/\s+/),match=v=>query.every(s=>v.toLowerCase().includes(s)),items=[];
 if(filterDevice!=='web'){
   let native=remoteRows392();
   if(privateLocal()&&['*','self'].includes(filterDevice))native.push(...store36.rows.filter(r=>!r.cid));
   if(['全部','DSH','运行中'].includes(filterType))discover313(filterDevice);
   let tasks=[...allThreads(),...native,...directory313(filterDevice)].sort((a,b)=>Number(book.stars.includes(b.key))-Number(book.stars.includes(a.key))||Number(live315(b))-Number(live315(a))||(b.at||0)-(a.at||0));
   for(const t of tasks){
     const owner=t.peer392||t.id||'self';
     if(filterDevice!=='*'&&filterDevice!==owner)continue;
     const agent=t.agent||label[t.p]||'';
     if(filterType==='运行中'&&!live315(t))continue;
     if(t.ds313){
       if(['全部','DSH','运行中'].includes(filterType)&&match([t.title,t.device,t.s.cwd,'DSH DeepSeek'].join(' ')))items.push(()=>line313(t));
       continue
     }
     const loc=meta394(t);
     if(Boolean(loc?.archived)!==(filterType==='已归档'))continue;
     if(!['全部','已置顶','运行中','已归档'].includes(filterType)&&!agent.startsWith(filterType)||filterType==='已置顶'&&!book.stars.includes(t.key))continue;
     if(!t.chat){
       if(filterType!=='成果'&&match([t.title,t.device,t.path,t.original395,project394(t),agent,t.origin].join(' ')))items.push(()=>t.peer392?remoteItem392(t):item36(t));
       continue
     }
     const project=[project394(loc),loc?.original395,t.chat.execution?.cwd].join(' ');
     if(filterType!=='成果'&&match([t.title,t.device,project,agent,t.chat.model,...t.chat.rows.map(r=>r.text)].join(' ')))items.push(()=>item3(t));
     if(filterQ&&filterType==='全部')for(let f of outputList(t))if(match([f.name,t.title,t.device,t.agent].join(' ')))items.push(()=>listItem('file',f.name,subpath(t),()=>previewParts(t,f)))
   }
 }
 const scopes=searchWeb315(),seen=new Set(),href=parsed3151(filterQ);
 for(const x of scopes)for(const r of x.items){
   if(href?address3151(href.url)!==address3151(r.url):!match([x.name,x.site,r.title,r.url].join(' ')))continue;
   for(const id of r.aliases3151||[])seen.add(x.to+'/'+id);
   seen.add(x.to+'/'+r.id);
   const open=()=>readChat311(r,x.to);
   items.push(()=>listItem(r.site,r.title||r.site,[r.site,x.name,r.online?'官网':'上次读取'].join(' · '),open))
 }
 if(['全部','网页','ChatGPT','Gemini'].includes(filterType))for(const g of groups3102()){
   if(seen.has(g.to+'/'+g.r.id)||!g.r.id&&scopes.some(x=>x.to===g.to&&x.items.some(r=>r.url===g.r.url&&seen.has(x.to+'/'+r.id))))continue;
   if(!['web','*',g.to||'self'].includes(filterDevice)||!['全部','网页',g.r.site].includes(filterType)||!match(g.search))continue;
   const add=()=>listItem(g.r.site,g.r.title||g.r.site,[g.r.site,place(g.to),g.top?status3102(g.top):'已保存'].join(' · '),()=>openWeb315(g));
   if(filterType!=='全部'||filterQ||filterDevice==='web')items.push(add);else items.splice(items.findIndex(v=>!v.web3102)<0?items.length:items.findIndex(v=>!v.web3102),0,Object.assign(add,{web3102:true}))
 }
 if(filterQ&&['*','web'].includes(filterDevice))for(const c of book.cases){
   if(!['全部','网页',c.site.site].includes(filterType))continue;
   if(match([c.title,c.prompt,c.response,c.site.name,...(c.itemsOut||[]).map(x=>x.name)].join(' ')))items.push(caseItem(c))
 }
 if(filterType==='全部'&&filterQ&&filterDevice==='*')for(let f of state.files)if(match(f.name)&&!f.chat)items.push(listItem('file',f.name,'本机文件',()=>fileView(f.id)));
 if(filterQ&&['web','*'].includes(filterDevice))for(const c of book.clips)if(['全部','网页',c.site.site].includes(filterType)&&match([c.text,c.title,c.site.name,...c.items.map(f=>f.name)].join(' ')))items.push(()=>clipItem31(c));
 if(filterQ)for(const a of book.runs.filter(a=>match(a.title+' '+a.prompt+' '+a.targets.map(t=>t.name+' '+(t.answer||'')).join(' '))))if(filterDevice==='*'&&filterType==='全部')items.push(()=>runItem(a));
 const summary=el('div','bar section3',dim(items.length+' 项'));
 if(['ChatGPT','Gemini'].includes(filterType)||filterDevice==='web')summary.append(btn('用链接打开',()=>shelf311(filterType==='ChatGPT'?'ChatGPT':'Gemini',filterDevice),'link'));
 else if(filterType==='DSH')summary.append(btn('管理 DSH',()=>dshShelf312(filterDevice),'link'));
 else if(privateLocal()&&['*','self'].includes(filterDevice))summary.append(btn('按项目浏览',()=>library36(''),'link'));
 results.append(summary);sourceNote315(results,scopes);
 if(href&&!seen.size&&scopes.some(x=>x.site===href.site)){
   const slot=scopes.filter(x=>x.site===href.site);
   for(const {to,name} of slot)results.append(btn('在 '+name+' 读取这段 '+href.site+' 对话',async()=>{
     try{
       const r=await query311(to,{mode:'lookup',url:href.url});
       if(filterQ&&parsed3151(filterQ)?.url===href.url&&box.isConnected){rememberSite3151(r,to);readChat311(r,to)}
     }catch(e){tip(why311(e))}
   },'link'))
 }
 if(!items.length){
   const busy=scopes.some(x=>x.promise)||store36.loading&&privateLocal()||pending313.size&&filterType==='DSH';
   results.append(busy?dim('正在读取对话…'):filterQ?empty('已加载的内容中没有匹配项。试试对话标题或切换设备。'):['Gemini','ChatGPT'].includes(filterType)||filterDevice==='web'?empty('在电脑浏览器打开对话后，点「刷新官网」。'):directoryEmpty392())
 }
 const visible=items.slice(0,pageLimit392);
 for(const item of visible)results.append(typeof item==='function'?item():item);
 if(visible.length<items.length)results.append(btn('再看 '+Math.min(60,items.length-visible.length)+' 段',()=>{pageLimit392+=60;fillDirectory()},'link more392'));

}
function sources3(){
 let list=[];for(let target of [{name:state.name,id:'',peer:state.me},...peers()]){
  if(target.id&&!target.peer.turns)continue;
  for(let [p,ms]of Object.entries(target.peer.engines))if(ms.length)list.push({id:target.id,name:target.name,p,models:ms})
 }
 return list
}
function newThread(id=null,provider=''){
   let choices=sources3().filter(s=>id===null||id===s.id);
   if(provider&&choices.some(s=>s.p===provider))return writeTurn({id:id||'',p:provider},true);
 panel('新对话',d=>{
   d.append(listItem('link','多选设备与对话','新建、续写或发给官网',()=>assign({hint:id??undefined})));
   for(const [to,name] of devices313(id??'*'))d.append(listItem('DSH','DSH',name+' · DeepSeek Harness',()=>dshShelf312(to,true)));
   addRecovery396(d);
   if(choices.length){
     for(let s of choices)d.append(listItem(label[s.p],label[s.p],s.name+' · '+s.models.length+' 个模型',()=>writeTurn({id:s.id,p:s.p},true)))
   }else d.append(dim(state.me.loading?'正在检测助手，稍后重新打开。':'暂无可用助手。请在目标电脑上开放模型和回合。'));
   const destinations=direct396().filter(x=>id===null||id===x.id);
   if(destinations.some(t=>!t.r.newOnly397))d.append(head('已连接的网页'));
   for(const t of destinations)if(!t.r.newOnly397)d.append(listItem(t.icon,t.name,t.detail,()=>sendRoute34(t.r,t.id)));
   if(id===null||freshTargets397('',id).length){
      d.append(head('在官网新建'));
      for(let w of webSites)if(id===null||freshTargets397(w.site,id).length)
         d.append(listItem(w.site,w.name,freshTargets397(w.site,id).length?'发送后自动连接':'在浏览器打开',()=>startFresh397(w,id)))
   }
   d.append(btn('设备和权限',()=>viewTo('net'),'link'))
 })
}
function networkPage(){
 main.append(el('div','bar title3',el('h1','','设备'),!state.pocket&&btn('添加设备',connection38,'primary')),scene());
 const status=status33();status.classList.add('status38');if(state.kind||state.pocket)main.append(status);
 if(state.fault)main.append(dim(message(state.fault)));
 main.append(head('设备与权限'));
 if(!state.pocket)main.append(listItem('Codex',state.name,'本机 · '+Object.keys(state.me.engines).length+' 个助手',localMenu));
 for(let c of state.contacts)main.append(listItem('link',c.name,states[c.state]+(c.peer?.chats?' · '+c.peer.chats.length+' 段对话':''),()=>device(c.id),badge(states[c.state],c.state==='confirm')));
 if(privateLocal())main.append(listItem('link','官网发送权限','管理浏览器和可发送的对话',routes34));
 if(!state.kind&&!state.pocket)main.append(row(btn('固定地址',()=>setupRoom('web')),btn('附近电脑',()=>setupRoom('host')),btn('安卓数据线',()=>setupRoom('local')),btn('我有邀请',()=>setupRoom('join'))))
}
function activity(){
 panel('最近动态',d=>{
  let draw=()=>{d.replaceChildren();for(let e of [...state.history].reverse())d.append(entry(e.kind==='file'?'▤':e.way==='in'?'↙':'↗',e.title+(e.device?' · '+e.device:''),when(e.at)+'  '+(e.answer||e.note||e.model||''),()=>detail(e.id),badge(states[e.state]||e.state)))};
  draw();refreshPanel=draw
 })
}

function enterThread(id,cid){
 if(modal.open)close();if(view!=='thread')lastView=view;
 leave321();threadKey={id,cid};main.replaceChildren();viewTo('thread');pilot317.mark(id,cid)
}
const thoughtNames={minimal:'很低',low:'低',medium:'中等',high:'高',xhigh:'超高',max:'最高'};
function modelName(t){
 const c=t.chat,match=c.provider==='agy'&&c.model.match(/^(.*)-(minimal|low|medium|high|xhigh|max)$/);
 return (match?match[1]:roomOf(t.id).engines[c.provider]?.find(x=>x.id===c.model)?.name||c.model||'选择模型')+' · '+(thoughtNames[match?match[2]:c.effort]||'默认强度')
}
function controls(d,id,p,c){
 const entries=roomOf(id)?.engines[p]||[];ensure3(entries.length,'BUDGET');
 const models=new Map();
 for(let m of entries){
   let parts=p==='agy'&&m.id.match(/^(.*)-(minimal|low|medium|high|xhigh|max)$/);
   let code=parts?parts[1]:m.id;if(!models.has(code))models.set(code,[]);
   models.get(code).push({...m,suffix:parts?parts[2]:''})
 }
 let initial=[...models].find(([k,v])=>v.some(m=>m.id===c?.model))?.[0];
 let m=select([...models].map(([k,v])=>[k,v[0].suffix?k:v[0].name]),initial),e=select([]);
 m.dataset.key='model';e.dataset.key='effort';
 function set(){
   let options=models.get(m.value),suffix=options.some(v=>v.suffix);
   let entries=suffix?options.map(v=>v.suffix):['',...options[0].efforts];
   const prev=suffix?options.find(x=>x.id===c?.model)?.suffix:m.value===c?.model?c?.effort:options[0].default;
   e.replaceChildren();for(let k of entries)e.add(new Option(thoughtNames[k]||k||'跟随默认',k));
   if(entries.includes(prev))e.value=prev;e.disabled=entries.length===1
 }
 set();m.onchange=set;
 d.append(el('div','controlGrid',field('模型',m),field('思考强度',e)));
 if(p==='route')d.append(dim('沿用这台电脑的中转 API，可能按量计费。'));
 return ()=>{let list=models.get(m.value),choice=list.find(t=>t.suffix&&t.suffix===e.value)||list[0];return {p,model:choice.id,effort:choice.suffix?null:e.value||null}}
}
function configureTurn(t){
 panel('模型与思考强度',d=>{
   d.append(dim(subpath(t)));let get=controls(d,t.id,t.chat.provider,t.chat);
   d.append(btn('下一轮用这组设置',async()=>{
    let key=await act({op:'model',cid:t.cid,to:t.id,rev:t.chat.rev,...get()},t.id?'正在等对方确认':'下一轮设置已保存');
    if(t.id)detail(key)
   },'primary'))
 })
}
function activity316(c){
 const p=c.progress316;
 if(!p||!live315({chat:c})||p.endedAt||wait394(c)||pending394(c)||c.execution?.inbox395||c.execution?.stopping)return '';
 const latest=p.steps?.at(-1),time=messageTime316(seen316(p))?.textContent;
 const action=p.current?'正在'+p.current:p.activityAt>=(latest?.at||0)?p.activity:'';
 return [time,action,latest?.text||(!action?'等待新输出':'')].filter(Boolean).join(' · ')
}
function seen316(p){return Math.max(p.observedAt||0,p.lastAt||0,p.startedAt||0)}
function age316(span){
 const age=Math.max(0,Math.floor(Date.now()/1000-Number(span.dataset.at)));
 const text=age<10?'刚刚':age<60?age+' 秒前':age<3600?Math.floor(age/60)+' 分钟前':Math.floor(age/3600)+' 小时前';
 const count=Number(span.dataset.count);
 const coverage=span.dataset.coverage;
 const actions=coverage==='loading'?'正在统计本轮操作':count?(coverage==='recent'?'近期记录到 ':'记录到 ')+count+' 次操作':'';
 span.textContent=[actions,span.dataset.at?('上次活动在'+text+(age>=90?'，等待新输出':'')):'正在等待首次进展'].filter(Boolean).join(' · ')
}
function progressView316(t,old){
 const c=t.chat,live=!!(c.running||c.execution?.external);
 const p=c.progress316||{};
 if(wait394(c)||pending394(c)||c.execution?.inbox395||c.execution?.stopping)return null;
 const steps=p.steps||[],last=steps.at(-1);
 if(!live&&(!p.endedAt||!last))return null;
 if(!live&&!last&&!p.activity&&!p.startedAt)return null;
 const stamp=seen316(p);
 const title=el('strong','',live?'本轮进展':'上轮进展');
 const cap=el('div','cap316',title,messageTime316(stamp));
 if(live&&p.startedAt){
   const since=el('span','since316');since.dataset.start=p.startedAt;
   duration316(since);cap.append(since)
 }
 const detail=el('div','detail316');
 if(p.startedAt)detail.append(el('div','mark316',messageTime316(p.startedAt),'开始'));
 for(const r of steps)detail.append(el('div','step316',messageTime316(r.at),el('div','',r.text)));
 if(p.recent?.length){
   for(const a of p.recent){
     const mark=el('div','mark316',messageTime316(a.at),a.label+(a.n>1?' × '+a.n:''));
     const next=steps.findIndex(s=>s.at>a.at);
     detail.insertBefore(mark,next<0?null:detail.querySelectorAll('.step316')[next])
   }
 }else if(p.activity){
   const mark=el('div','mark316',messageTime316(p.activityAt),'最近操作 · '+p.activity);
   if(p.activityAt&&p.activityAt<last?.at){
     const later=steps.findIndex(s=>s.at>p.activityAt);
     detail.insertBefore(mark,detail.querySelectorAll('.step316')[later]||null)
   }else detail.append(mark)
 }
 if(live&&p.current)detail.append(el('div','mark316',messageTime316(p.currentAt),'正在'+p.current));
 if(p.endedAt)detail.append(el('div','mark316',messageTime316(p.endedAt),'结束'));
 const label=p.activity&&p.activityAt>= (last?.at||0)?p.activity:'';
 const action=p.current?'正在'+p.current:label?'最近操作 · '+label:'';
 const preview=el('div','brief316',live?last?.text||action||'':'');
 if(live&&action&&last)preview.append(el('div','recent316',action));
 const box=el('details','progress316'+(live?' live316':''),el('summary','',cap,preview),detail);
 if(live){
   const age=el('div','age316');
   age.dataset.at=stamp||'';age.dataset.count=p.count||0;age.dataset.coverage=p.coverage||'';age316(age);box.firstChild.append(age)
 }
 box.dataset.key=t.key+'@'+(p.startedAt||c.execution?.turn37||'');
 const before=old?.querySelector('.progress316');
 if(before?.dataset.key===box.dataset.key)box.open=before.open;
 return box
}
function duration316(span){
 const minutes=Math.floor((Date.now()/1000-Number(span.dataset.start))/60);
 span.textContent=minutes>=60?'已用 '+Math.floor(minutes/60)+' 小时 '+minutes%60+' 分':minutes>0?'已用 '+minutes+' 分钟':'已用不到 1 分钟';
 span.title='本轮已用时间'
}
setInterval(()=>{
 if(document.hidden||view!=='thread')return;
 document.querySelectorAll('.since316').forEach(duration316);
 document.querySelectorAll('.age316').forEach(age316)
},5000);
// Font loading, math and inline previews can change height after first paint.
// Follow the tail only while the reader hasn't moved away from it.
function follow316(list){
 let previous=-1,watch,timer;
 const events=['wheel','touchstart','pointerdown','keydown'];
 const stop=()=>{
   watch?.disconnect();clearTimeout(timer);list.unfollow316=null;
   for(const e of events)list.removeEventListener(e,stop)
 };
 function bottom(){
   if(!list.isConnected||!list.unfollow316||list.scrollTop<previous-2){stop();return}
   list.scrollTop=list.scrollHeight;previous=list.scrollTop
 }
 list.unfollow316=stop;
 for(const e of events)list.addEventListener(e,stop,{passive:true});
 if(window.ResizeObserver){
   watch=new ResizeObserver(bottom);
   watch.observe(list);for(const row of list.children)watch.observe(row)
 }
 timer=setTimeout(stop,4500);
 bottom();requestAnimationFrame(bottom)
}
function recoverThread316(peer,key){
 const rows=peer?.peer?.index392?.rows;
 if(!rows||!key?.cid||!peer.trusted||peer.state!=='paired')return false;
 const entry=rows.find(r=>r.cid===key.cid);
 if(!entry)return false;
 const grant=peer.peer.grant;
 if(key.failed316===grant)return false;
 if(key.restoring316===grant)return true;
 key.restoring316=grant;
 fetch392({...entry,peer392:peer.id}).then(()=>{
   if(threadKey===key&&view==='thread'&&roomOf(peer.id)?.grant===grant)render()
 }).catch(()=>{
   if(threadKey===key&&roomOf(peer.id)?.grant===grant){
     key.failed316=grant;
     if(view==='thread')render()
   }
 }).finally(()=>{if(key.restoring316===grant)delete key.restoring316});
 return true
}
function threadScreen(){
 let t=threadKey&&getThread(threadKey.id,threadKey.cid);
 const reader=threadKey?.reader321;
 if(!t&&reader?.grant&&reader.frame.isConnected&&lookup(threadKey.id)?.held321===reader.grant){
   if(!main.querySelector('.reconnecting321'))main.querySelector('.threadTools')?.prepend(el('span','phase394 reconnecting321','正在重连'));
   return
 }
 let old=main.querySelector('.messages3'),oldTools=main.querySelector('.threadTools'),gap=old?old.scrollHeight-old.scrollTop-old.clientHeight:0,y=old?.scrollTop;
 old?.unfollow316?.();
 if(!t)leave321();
 const keep=threadKey?.reader321?.frame;
 if(keep?.isConnected&&t&&(!t.id||roomOf(t.id)?.grant===threadKey.reader321.grant)){
   for(const child of [...main.children])if(child!==keep)child.remove()
 }else main.replaceChildren();
 main.dataset.mode='thread';
 if(!t){
   if(modal.open){close();delete modal.dataset.thread}
   const peer=threadKey?.id&&lookup(threadKey.id);
   if(threadKey?.id&&recoverThread316(peer,threadKey)){
     main.append(empty('正在恢复这段对话…'),btn('返回对话列表',()=>directoryFor(peer.id)));return
   }
   if(peer?.peer?.grant&&threadKey?.failed316===peer.peer.grant){
     main.append(empty('暂时没能读到最新消息。'),btn('重新读取',()=>{delete threadKey.failed316;render()}),btn('返回对话列表',()=>directoryFor(peer.id)));return
   }
   const note=threadKey?.id?(!peer?.online?'电脑离线了，连接后会重新读取。':!peer.peer?.grant?'正在同步对话…':'这段对话已停止共享。'):'找不到这段对话。';
   main.append(empty(note),btn('返回对话列表',()=>directoryFor(peer?.id||'*')));return
 }
 delete threadKey.failed316;
 let c=t.chat,can=canWrite(t);
 let nav=el('div','nav39');
 let top=el('div','titleChat',el('div','tag',[displayPath(t),project394(meta394(t))].filter(Boolean).join(' · ')),el('h2','',t.title));
 let tools=el('div','row threadTools');
 const progress=progressView316(t,old);
 if(progress?.classList.contains('live316')&&!c.execution?.inbox395&&!c.execution?.stopping){
   tools.append(btn('看进展 ↓',()=>{
     if(threadKey.reader321?.showing)threadKey.reader321.showLive();
     list.unfollow316?.();
     const view=list.getBoundingClientRect(),box=progress.getBoundingClientRect();
     if(box.top>=view.top&&box.top<view.bottom)progress.open=true;
     const target=progress.getBoundingClientRect();
     list.scrollTop+=target.bottom-view.bottom+18
   },'link phase394 jump316'))
 }else if(can&&!c.running)tools.append(btn(modelName(t),()=>configureTurn(t),'model3'));
 else if(c.running||c.watching)tools.append(el('span','phase394',c.running?phase394(c):'跟踪中'));
 if(can&&!c.running&&tools.querySelector('.jump316'))tools.append(btn(modelName(t),()=>configureTurn(t),'model3'));
 head39(t,nav,top,tools,oldTools);
 let list=el('article','messages3');
 if(c.limited)list.append(dim('仅显示最近的消息。'));
 const prior=threadKey.reader321?.showing?[]:[...(old?.querySelectorAll('.utterance:not(.active3)')||[])];
 const prompt=c.running&&c.progress316?.prompt;
 const ended=progress&&!c.running&&!c.execution?.external&&c.rows.at(-1)?.role==='agent'&&!c.execution?.interrupted;
 c.rows.forEach((r,i)=>{
   if(ended&&i===c.rows.length-1)list.append(progress);
   const was=prior[i];list.append(was&&was.text39===r.text&&was.role39===r.role&&was.at316===r.at?was:message39(r,t))
 });
 if(prompt&&c.rows.at(-1)?.text!==prompt.text){
   const draft=message39({role:'user',...prompt},t);draft.classList.add('active3');list.append(draft)
 }
 if(progress&&!ended)list.append(progress);
 if(c.running&&c.execution?.consumed394)list.append(el('div','notice394','本轮由 Codex 桌面处理。如有提问或审批，请在原窗口回答。'));
 if(c.running&&!c.execution?.inbox395){
   if(wait394(c)||pending394(c))list.append(el('div','notice394',c.stream||phase394(c)));
   else if(!progress||c.stream&&!c.execution?.consumed394)list.append(el('div','utterance active3',el('small','',t.agent),el('div','bodyText',c.stream||'正在处理…')))
 }
 if(!c.rows.length&&!c.running&&!progress)list.append(empty(c.execution?.external?'正在读取原始消息…':'暂无消息。'));
 let foot=el('div','toolbar3');
 if(!c.running){
   if(can&&!c.execution?.external&&!c.execution?.needsFolder37)foot.append(btn(c.execution?.interrupted?'在原对话继续':'继续对话',()=>writeTurn(t,false,[],c.execution?.interrupted?'继续刚才中断的任务。':''),'primary'));
   if(c.execution?.external)foot.append(dim(c.execution.ownerTurn?'原服务正在执行':c.execution.window36?'原窗口正在执行':'原客户端正在执行'));
   if(nextPart(t))foot.append(btn('请网页 AI 解释',()=>review(t,[nextPart(t)]),'accent3'));
   if(!can&&!c.execution?.external)foot.append(dim(c.readonly||c.access==='read'?'只读':t.id?'需在电脑上开放写入。':'助手连接后可续写。'))
 }else{
   const e=state.history.findLast(e=>e.chat===c.id&&['accepted','running'].includes(e.state)&&(!t.id||e.peerId===t.id));
   if(e&&!tools.querySelector('button.danger'))foot.append(btn('停止本轮',()=>act({op:t.id?'interrupt':'cancel',to:t.id,id:e.id},'已请求停止'),'danger'))
 }
 if(keep?.isConnected){keep.before(nav,tools);keep.after(list,foot)}
 else main.append(nav,tools,list,foot);
 fit39();
 if(oldTools)tools.scrollLeft=oldTools.scrollLeft;
 if(mount321(t,list,tools,gap,y))return;
 if(gap>90)list.scrollTop=y;
 else follow316(list)
}
function threadTools(t){
 panel('这段对话',d=>{
  const menu=el('div','menu394'),items=[[btn('发布文件',()=>outputPage(t)),'files39']];
  if(t.chat.watching)items.push([btn('立即同步',()=>act({op:'sync',id:t.cid},'已同步')),'sync394',null,'',false],[btn('停止跟踪',()=>act({op:'freeze',id:t.cid},'快照已保留')),'stop394',null,'',false]);
  if(canWrite(t))items.push([btn('委托其他设备复核',()=>compose('delegate','',t.cid)),'send']);
  group394(menu,'',items);
  group394(menu,'',[[btn('移除本机副本',()=>ask('移除对话','原客户端里的内容会保留。','移除',()=>act({op:'erase',table:'chats',id:t.cid},'已移除')),'danger'),'close']]);
  d.append(menu)
 })
}
function addFilesTo(d,list,onChange,button='添加文件'){
 let files=el('div','materialList');
 const paint=()=>{files.replaceChildren();for(let f of list)files.append(fileLine(f,()=>{list.splice(list.indexOf(f),1);paint();onChange?.()}))};
 const upload=uploader(button,async extra=>{checkSet([...list,...extra]);list.push(...extra);paint();await onChange?.()});
 d.append(files,upload);paint();return paint
}
function writeTurn(target,fresh=false,extras=[],preset='',job=null){
 const id=target.id||'',cid=fresh?'':target.cid,t=fresh?null:getThread(id,cid),p=fresh?target.p:t?.chat.provider;
 if(!fresh&&!canWrite(t))return tip(errors.NO_TARGET);
 if(!fresh&&t.chat.running)return tip(errors.BUSY);
 let draftKey=identity3(id,cid||p)+(target.path||'')+'/'+(job?.id||'');
 const originalGrant=roomOf(id)?.grant,rev=t?.chat.rev||0;
 let savedId=target.draftId396;const items=[...extras];
 panel(job?'交回助手':fresh?'新对话':'继续对话',d=>{
   d.append(el('div','destination',el('small','','交给'),el('b','',fresh?place(id)+' / '+label[p]+' / 新对话':subpath(t))));
   if(job?.from&&job.from.key===t?.key&&job.from.rev!==rev)d.append(el('details','',el('summary','','原对话有更新，查看最新答复'),readable(recentAnswer(t))));
   let pick=controls(d,id,p,target.settings396||t?.chat),base34,scope34;
   if(fresh&&!id){
     const options=el('details','',el('summary','','项目和执行权限'));
     base34=project34(options,target.path||'');if(target.path)options.open=true;scope34=select([['','跟随本机设置'],...rights34],target.scope396||'');options.append(scope34);d.append(options)
   }
   let text=input('写下要做的事',target.draftId396?preset:drafts.get(draftKey)??preset,true);
   text.oninput=()=>drafts.set(draftKey,text.value);
   d.append(field('指示',text));
   const spec=()=>({id,cid,p,path:base34?.value||'',scope396:scope34?.value||'',settings396:pick()});
   const auto=!job&&autoDraft396(d,text,items,()=>({name:place(id)+' · '+label[p],native:spec()}),savedId);
   if(auto)savedId=auto.id;
   addFilesTo(d,items,auto?.schedule,'＋ 添加多个文件或 ZIP');
   if(auto)d.append(auto.status,btn('多选设备与对话',async()=>{
     await auto.persist();
     const key=destId31({id,cid,p}),v=spec();
     assign({draftId:auto.id,text:text.value,items,selected:[key],configs:{[key]:{...v.settings396,path:v.path,scope396:v.scope396}}})
   },'link'));
   d.append(dim('原件会送到项目里。大文件分段传输，预览只显示一部分。'));
   let lock=false;
   let send=btn(job?'确认交回':'发送',async()=>{
     if(lock)return;
     ensure3(text.value.trim(),'TEXT');ensure3(text.value.length<=8000,'TOO_LONG');
     if(!fresh)ensure3(getThread(id,cid)?.chat.rev===rev,'STALE');
     if(id)ensure3(lookup(id)?.peer?.grant===originalGrant,'REVOKED');
     const modern=!id||roomOf(id).workspace===3;
     ensure3(modern||!items.length&&!job,'NEED_UPGRADE');
     const delivery=opaque(),args={op:modern?'dispatch':'ask',to:id,cid,rev,grant:originalGrant,...pick(),text:text.value,attachments:items,delivery};
     if(fresh&&!id)args.project={cwd:base34.value,mode:scope34.value};
     if(job){
       ensure3(!['sending','unknown','done'].includes(job.phase),'IN_PROGRESS');
       job.txid=delivery;job.dest=fresh?{id,cid:'',agent:label[p],device:place(id),title:'新对话'}:snap(t);
       job.phase='sending';job.at=now3();job.response=text.value;job.items=items.map(({name,sha,size})=>({name,sha,size}));
       await cache3(job.back,items);await saveBook()
     }
     lock=true;
     try{
       const k=await api(args);
       if(job){job.event=k;await saveBook()}
       if(auto)await auto.finish();drafts.delete(draftKey);close();await update(true);
       if(!fresh)enterThread(id,cid);else followRequest(k,id);
       if(job)ticket(job.id);else tip(id?'已发给 '+place(id):'已提交')
     }catch(e){
       lock=false;
       if(job){job.phase=['NETWORK','DUPLICATE'].includes(e.message)?'unknown':'returned';await saveBook()}
       throw e
     }
   },'primary');
   send.classList.add('commit3');d.append(send)
 })
}
async function followRequest(key,id){
 let at=now3();
 while(now3()-at<12){
   const e=state.history.find(x=>x.id===key);
   if(e?.chat&&getThread(id,e.chat)){if(!modal.open)enterThread(id,e.chat);return}
   if(e&&['refused','interrupted'].includes(e.state))break;
   await new Promise(r=>setTimeout(r,350))
 }
 if(!modal.open)detail(key)
}
let fileFilter315='';
function library(){
 main.append(el('div','bar title3',el('h1','','成果'),row(btn('打开文件',pick311,'link'),btn('发给网页',()=>review(null,[]),'primary'))));
 const q=input('搜索文件名、对话或设备',fileFilter315);q.type='search';q.id='files315';
 const results=div();main.append(q,results);
 function drawFiles(){
 results.replaceChildren();const match=(...a)=>a.join(' ').toLowerCase().includes(fileFilter315.toLowerCase().trim());
 let live=allThreads().filter(x=>outputList(x).some(f=>match(f.name,x.title,x.agent,x.device)));
 if(live.length)results.append(head('来自对话'));
 for(let t of live){
   let f=outputList(t).find(f=>match(f.name,t.title,t.agent,t.device));
   results.append(listItem('file',f.summary?titleOf(t):f.name,f.summary?displayPath(t)+' · '+f.name:subpath(t)+' · '+size(f.size),()=>outputPage(t),badge(outputList(t).length+' 件')))
 }
 results.append(el('div','bar section3',el('h2','','本机文件'),btn('发给设备',()=>sendFile(),'link')));
 if(!state.files.some(f=>match(f.name,f.device)))results.append(empty(fileFilter315?'没有匹配的本机文件。':'收到的文件会出现在这里。'));
 for(let f of state.files)if(match(f.name,f.device))results.append(listItem('file',f.name,[f.device,when(f.at),size(f.size),f.version?'第 '+f.version+' 版':''].filter(Boolean).join(' · '),()=>localFileMenu(f)));
 }
 q.oninput=()=>{fileFilter315=q.value;drawFiles()};drawFiles();

}
function localFileMenu(f){
 if(isReply31(f)&&f.direction==='in')return receiveReply31(f);
 if(isCaseFile(f))return panel('网页交接文件',d=>d.append(btn('接着交给网页',()=>readCaseFile(f),'primary'),btn('文件详情',()=>fileView(f.id))));
 panel(f.name,d=>d.append(dim([size(f.size),f.sha].join(' · ')),btn('打开或保存',()=>fileView(f.id),'primary'),btn('请网页 AI 解释',async()=>review(null,[],null,[await materialFromLocal(f)])),btn('交给助手',async()=>pickReturn(null,[await materialFromLocal(f)],'请根据附件继续。'))))
}
function outputPage(t){
 t=getThread(t.id,t.cid);if(!t)return tip(errors.NO_TARGET);
 panel('对话成果',d=>{
   d.append(dim(subpath(t)));
   let parts=outputList(t),chosen=new Set();
   const links=links398(t);
   if(links.length){
     const box=el('div','prose39 refs398');
     box.append(...links);
     d.append(head('对话里的文件'),box);
     if(parts.length)d.append(head('已发布和最近答复'))
   }else if(!parts.length)d.append(dim('没有已发布的文件。'));
   parts.forEach((f,index)=>{
     let [box,l]=check(f.name,index===0);if(!index)chosen.add(f);
     box.onchange=()=>box.checked?chosen.add(f):chosen.delete(f);
     d.append(bar(l,btn('查看',()=>previewParts(t,f),'link')),dim(f.summary?'由最近一条答复导出，内容未改写':size(f.size)+' · 第 '+f.version+' 版 · '+statusTime(f.at)))
   });
   if(parts.length)d.append(btn('同发多处',async()=>assign({items:await collectParts([...chosen]),origin:snap(t)})),btn('请网页 AI 解释',()=>review(t,[...chosen]),'primary'),btn('交给另一段对话',async()=>pickReturn(null,await collectParts([...chosen]),'请复核以下成果。')));
   if(!t.id){
     d.append(head('从本机发布'),dim('共享这段对话的设备可按需下载这些原件。'),uploader('发布文件',async items=>{
        await api({op:'publish',cid:t.cid,attachments:items});close();await update(true);outputPage(t)
     }));
     d.append(btn(t.chat.intake?'打开成果文件夹':'启用成果文件夹',async()=>{
       let path=await api({op:'mailbox',cid:t.cid,enabled:true,show:true});await update(true);
       panel('成果文件夹',x=>x.append(dim('只把要共享的成果放到这里。新文件和新版本会出现在这段对话里。'),el('pre','',path),btn('复制路径',async()=>{await navigator.clipboard.writeText(path);tip('已复制')})))
     }));
     if(t.chat.intake)d.append(btn('停止收取新文件',()=>act({op:'mailbox',enabled:false,cid:t.cid},'已停止'),'link'))
   }
 })
}
async function materialFromLocal(f){return part3(f.name,await api({op:'file',id:f.id}),f.sha)}
async function collectParts(parts){
 let out=[];
 for(let f of parts){
   let t=getThread(f.origin.id,f.origin.cid);ensure3(t,'NO_TARGET');
   if(f.summary){ensure3(f.origin.chat.rev===t.chat.rev,'STALE');out.push(await part3(f.name,recentAnswer(t)));continue}
   ensure3(t.chat.outputs?.some(x=>x.id===f.asset&&x.sha===f.sha),'STALE');
   let item=state.files.find(x=>x.sha===f.sha);
   if(!item&&t.id){
      tip('正在从 '+t.device+' 取回 '+f.name);
      let key=await api({op:'pull',to:t.id,cid:t.cid,asset:f.asset,sha:f.sha}),start=Date.now();
      while(!item&&Date.now()-start<65000){
         await new Promise(r=>setTimeout(r,400));await update();
         let e=state.history.find(v=>v.id===key);if(e?.state==='refused')throw Error(e.reason);
         item=state.files.find(x=>x.sha===f.sha)
      }
   }
   ensure3(item,'TIMEOUT');
   out.push(await part3(f.name,await api({op:'file',id:item.id}),f.sha))
 }
 checkSet(out,false);return out
}
async function previewParts(t,f){
 let [v]=await collectParts([f]);
 panel(f.name,d=>{
   d.append(dim(subpath(t)),fileLine(v));
   const renderFile=published398(t,f);
   if(t&&!f.summary&&/\.(html?|md|markdown)$/i.test(v.name)&&(!t.id&&!state.pocket||direct398(t)&&lookup(t.id)?.peer?.pages310)){
     const refs=links398(t).filter(b=>relative39(b.path398).split('/').pop()===v.name);
     // The page index verifies the published hash before it will serve any sibling.
     if(refs.length===1){d.replaceChildren();return page310(d,localFile3(v),v.name,t,refs[0].path398)}
   }
   if(renderFile)renderFile(d,localFile3(v),v.name);
   else if(/\.(md|txt|csv|json|tsv|log|py|xml)$/i.test(v.name))d.append(el('div','reading',/\.md$/i.test(v.name)?readable(td3.decode(from64(v.body).slice(0,160000)),f.summary?t:null):td3.decode(from64(v.body).slice(0,160000))),v.size>160000?dim('这里只显示开头，交接会带上完整文件。'):'');
   d.append(btn('请网页 AI 解释',()=>review(t,[f]),'primary'),btn('保存到设备',()=>renderFile?save39(localFile3(v),v.name):downloadPart(v)),btn('选择更多成果',()=>outputPage(t),'link'))
 })
}

function sitePage(w,manual=false){
 if(!manual&&w.existing){const g=groups3102().find(g=>!g.to&&g.r.url===w.url);if(g)return webChat3102(g)}
 if(!manual&&!w.existing&&freshTargets397(w.site).length)return startFresh397(w);
 let info=parseWeb(w.url);
 panel(w.name,d=>{
   d.append(dim(w.site+' · '+(w.account||'使用当前浏览器账号')),el('p','',info.existing?'打开这段对话，在官网选择模型和思考方式。':'先在电脑打开官网空白页，点 Mesh 扩展里的「允许 Mesh 新建对话」。'),btn(info.existing?'打开原网页':'打开官网新对话',()=>launch(w),'primary'),btn('送材料给它',()=>review(null,[],w)));
   if(w.existing)d.append(btn('把网页回复交给助手',()=>fromWebsite(w)),btn('连接一段助手对话',()=>linkEditor(w)),btn('编辑名称或账号备注',()=>editSite(w),'link'),btn('移除书签',()=>ask('移除书签','保留官网对话和已有交接记录。','移除',async()=>{book.web=book.web.filter(x=>x.id!==w.id);book.links=book.links.filter(x=>x.fromKey!==w.id&&x.toKey!==w.id);await saveBook();close();render()}),'link'));
   else d.append(btn('保存对话链接',()=>editSite(),'link'));
   for(let c of book.cases.filter(x=>x.site.url===w.url).slice(0,6))d.append(caseItem(c));for(const clip of book.clips.filter(x=>x.site.url===w.url))d.append(clipItem31(clip))
 })
}
function launch(w){const clean=parseWeb(w.url);window.open(clean.url,'_blank','noopener,noreferrer')}
function editSite(original,onSaved){
 panel('保存网页对话',d=>{
   let url=input('从官网地址栏复制对话网址',original?.url||''),name=input('例如 项目周报 · 解释版',original?.name||''),account=input('例如 个人会员账号',original?.account||''),model=input('可选，实际设置在官网修改',original?.model||'');
   name.maxLength=64;account.maxLength=60;model.maxLength=60;
   d.append(dim('打开 ChatGPT 或 Gemini 的那段对话，复制地址栏网址。只保存入口，不同步官网历史。'),field('对话网址',url),field('名称',name),field('账号备注',account),field('模型备注',model),btn('保存',async()=>{
     let w=parseWeb(url.value);ensure3(w.existing,'WEB_LINK');
     const existing=book.web.find(x=>x.url===w.url);
     if(original&&original.url!==w.url)throw Error('WRONG_WEB');
     Object.assign(w,{id:existing?.id||opaque(),name:name.value.trim()||w.site+' · '+w.url.split('/').pop().slice(-6),account:account.value.trim(),model:model.value.trim(),at:now3()});
     book.web=[w,...book.web.filter(x=>x.id!==w.id)].slice(0,150);
     await saveBook();close();render();if(onSaved)await onSaved(w);else directoryFor('web')
   },'primary'))
 })
}
const nick=t=>t.site?t.site+' · '+t.name:displayPath(t)+' · '+t.title;
const pairKey313=(a,b)=>JSON.stringify([a,b].sort());
const pairList313=()=>[...new Map(book.links.slice().reverse().map(l=>[pairKey313(l.fromKey,l.toKey),l])).values()].reverse();
const linkKey313=t=>t.key||t.id;
function bookends313(){
 const v=[...allThreads().filter(t=>!meta394(t)?.archived),...directory313('*'),...book.web.filter(w=>w.existing)];
 for(const g of groups3102()){
   if(g.saved&&!g.to)continue;
   const r=g.r;
   v.push({key:'site313/'+(g.to||'self')+'/'+(r.id||r.url),id:r.id,site:r.site,name:r.title||r.site,url:r.url,to313:g.to,group313:g})
 }
 mergeSites3151(v);
 for(const r of [...remoteRows392(),...(privateLocal()?store36.rows:[])]){
   if(r.archived||r.cid)continue;
   const id=r.peer392||'';
   const agent=r.agent||label[r.p]||'Codex';
   if(!v.some(t=>t.key===r.key))v.push({key:'catalog313/'+(id||'self')+'/'+r.key,id,title:r.title,agent,device:place(id),catalog313:r})
 }
 return v
}
const app313=t=>t.site||t.agent?.split(' · ')[0];
const title313=t=>t.site?[t.site,t.to313&&place(t.to313),t.name].filter(Boolean).join(' · '):[t.device,t.agent,t.title].filter(Boolean).join(' · ');
async function open313(t){
 if(t.official315)return t;
 if(!t.catalog313)return t;
 const r=t.catalog313;
 if(r.peer392)return fetch392(r);
 const cid=await api({op:'open36',key:r.key});await update(true);return getThread('',cid)
}
// A drag already identifies the providers. Only ask for directories that
// are needed by this pair. A slow WSL runtime must not block two other apps.
async function connectionIndex313(left,right){
 const catalog=name=>['Codex','Antigravity','ChatGPT','Gemini'].includes(name);
 const any=!left||!right, jobs=[];
 if(any||catalog(left)||catalog(right))jobs.push(index36());
 if(any||left==='DSH'||right==='DSH')jobs.push(inventory313(any?'*':device36));
 if(any||[left,right].some(x=>['ChatGPT','Gemini'].includes(x)))for(const x of scopes315())jobs.push(refreshSites315(x));
  await Promise.allSettled(jobs)
}
function linkEditor(src=null,right='',left=''){
 panel('连接两段对话',d=>{
   const box=el('section','pair313'),status=dim('正在读取对话…');d.append(box);box.append(status);
   async function load(){
     await connectionIndex313(left,right);
     if(!box.isConnected)return;
     const people=bookends313();
     if(src&&!match3151(people,linkKey313(src)))people.unshift(src);
     const idx=new Map(people.map(t=>[linkKey313(t),t]));
     const first=el('section','terminal313'),second=el('section','terminal313');
     const options=(list,title,x)=>{
       const s=select(list.map(t=>[linkKey313(t),title313(t)]),x);
       s.setAttribute('aria-label',title);return findSelect315(s,list)
     };
     function candidates(name){
       if(!name)return people;
       return people.filter(t=>app313(t)===name&&(!device36||(t.site?t.to313:t.id)===device36))
     }
     let a,b;
     function side(node,name,isA){
       const rows=candidates(name);
       const title=name||(isA?'对话一':'对话二');
       const picked=isA?src&&linkKey313(match3151(people,linkKey313(src))||src):b?.value;
       const other=isA?null:a?.value;
       const list=rows.filter(t=>linkKey313(t)!==other);
       node.replaceChildren(el('b','',title));
       if(!list.length&&['ChatGPT','Gemini'].includes(name)&&scopes315(device36||'*',name).length){
         const empty=select([['','粘贴官网对话链接']],'');
         empty.dataset.find315='';empty.options[0].hidden=true;
         empty.lookup3151=async raw=>{
           const x=await byURL3151(raw,empty,name,device36);
           return ()=>{idx.set(x.key,x);people.unshift(x);chooseSite3151(empty,x.key,title313(x),x)}
         };
         node.append(empty);return empty
       }
       if(!list.length){
         const site=['ChatGPT','Gemini'].includes(name);
         node.append(dim('没有可选的对话。'),btn(site?'保存网页对话':'新对话',()=>site?editSite(null,()=>linkEditor(src,right,left)):name==='DSH'?dshShelf312(device36,true):newThread(device36||null,name==='Codex'?'codex':name==='Antigravity'?'agy':''),'link'));
         return null
       }
       const s=options(list,title,picked);
       if(!name||['Gemini','ChatGPT'].includes(name))s.lookup3151=async raw=>{
         const x=await byURL3151(raw,s,name,device36);
         const entry=match3151(people,x.key)||x,k=linkKey313(entry);
         ensure3(isA||a?.value!==k,'DUPLICATE');
         return ()=>{
           if(!idx.has(k)){idx.set(k,entry);people.unshift(entry)}
           chooseSite3151(s,k,title313(entry),entry)
         }
       };
       if(!isA&&!picked&&!right){
         const t=list.find(t=>app313(t)!==app313(idx.get(a?.value)||{}));if(t)s.value=linkKey313(t)
       }
       node.append(s);
       return s
     }
     const save=btn('连接',async()=>{
       ensure3(a?.value&&b?.value&&a.value!==b.value,'NO_ROUTE');
       const x=await open313(idx.get(a.value)),y=await open313(idx.get(b.value));
       ensure3(x&&y&&linkKey313(x)!==linkKey313(y),'NO_ROUTE');
       const l=recordLink(x,y);await saveBook();close();viewTo('work');route313(l)
     },'primary');
     const update=()=>{b=side(second,right,false);const check=()=>{save.disabled=!a?.value||!b?.value||a.value===b.value};if(b)b.onchange=check;check()};
     box.replaceChildren(first,el('span','swap313','↕'),second,dim('连好后，任一方的答复都可以交给另一方。'),save);
     a=side(first,left,true);update();if(a)a.onchange=update;
     box.append(dim('已找到 '+people.length+' 段对话。点选择框可按助手、设备和名称筛选。'));
     sourceNote315(box,scopes315().filter(x=>!left&&!right||[left,right].includes(x.site)),()=>linkEditor(src,right,left));
     if(!left&&!right)box.append(btn('保存网页对话',()=>editSite(null,()=>linkEditor(src)),'link'));
     const other=left==='DSH'?right:right==='DSH'?left:'';
     if(['Codex','Antigravity'].includes(other))box.append(btn('多轮研究',()=>studio313(device36,'','',other==='Codex'?'codex':'agy'),'link'))
   }
   load().catch(e=>{if(box.isConnected)box.replaceChildren(dim(why312(e)),btn('重试',load))})
 })
}
function recordLink(a,b){
 const fromKey=linkKey313(a),toKey=linkKey313(b),key=pairKey313(fromKey,toKey);
 const exists=book.links.find(l=>pairKey313(l.fromKey,l.toKey)===key);
 const record={id:exists?.id||opaque(),fromKey,toKey,a:titleOf(a),b:titleOf(b),desc:displayPath(a)+'  ↔  '+displayPath(b)};
 book.links=[record,...book.links.filter(l=>pairKey313(l.fromKey,l.toKey)!==key)];return record
}
function linkItem(link){
 return listItem('link',link.a+' ↔ '+link.b,(link.desc||'').replaceAll('→','↔'),()=>route313(link))
}
function route313(link){
 panel('已连接的对话',d=>{
   const box=el('section','pair313');d.append(box);
   const detach=btn('断开连接',async()=>{
     book.links=book.links.filter(x=>pairKey313(x.fromKey,x.toKey)!==pairKey313(link.fromKey,link.toKey));
     await saveBook();close();render()
   },'link');
   async function load(){
     box.replaceChildren(dim('读取两端…'));
     const devices=new Set();
     for(const k of [link.fromKey,link.toKey]){
       const parts=String(k).split('|');
       if(parts.length===3&&(parts[1]==='windows'||parts[1].startsWith('wsl:')))devices.add(parts[0]||'self')
     }
     const loads=[...devices].map(id=>inventory313(id));
     loads.push(index36());
     if([link.fromKey,link.toKey].some(k=>/^(official315|site313)\//.test(k)||book.web.some(w=>w.id===k)))for(const x of scopes315())loads.push(refreshSites315(x));
     await Promise.allSettled(loads);
     if(!box.isConnected)return;
     const endpoints=bookends313();
     const [a,b]=await Promise.all([link.fromKey,link.toKey].map(k=>linked3151(endpoints,k)));
     if(!box.isConnected)return;
     box.replaceChildren();
     if(!a||!b){
       const label=!a?link.a:link.b,key=!a?link.fromKey:link.toKey;
       box.append(dim((label||'这段对话')+' · '+(/^(official315|site313)\//.test(key)?'未读到官网对话。检查原浏览器的账号和 Mesh 扩展。':'设备未连接，或已取消共享。')));
       if(a||b)box.append(btn('打开 '+titleOf(a||b),()=>openEndpoint3151(a||b)));
       box.append(btn('重新读取',load),btn('更换对话',()=>linkEditor(a||b||null),'link'),detach);return
     }
     function side(t,other){
       const section=el('section','terminal313');
       const open=btn('打开',()=>openEndpoint3151(t),'link');
       const target=other.site&&targetFor3151(other);
       const ready=other.site?!target?.reason3151&&(target||!other.to313&&privateLocal()):other.ds313||canWrite(other);
       const action=btn('发给 '+app313(other),()=>transfer313(t,other),'soft36');
       const local=t.site&&targetFor3151(t);
       const sub=t.site?[t.site,place(t.to313||''),local?.reason3151||(local?.r.online?'浏览器在线':local?'浏览器离线':'已保存')]:[t.device,t.agent,live315(t)?'运行中':''];
       section.append(el('small','',sub.filter(Boolean).join(' · ')),el('b','',titleOf(t)),bar(open,ready?action:dim(target?.reason3151?'对方'+target.reason3151:'对方只读')));
       return section
     }
     box.append(side(a,b),el('span','swap313','↕'),side(b,a),btn('协作时间线',()=>pilot317.timeline([a,b]),'link'));
     const r=a.ds313?a:b,t=a.ds313?b:a;
     if(r.ds313&&!t.site&&!t.ds313&&r.id===t.id&&canWrite(t))box.append(btn('继续多轮研究',()=>studio313(r.id,r.source,r.sid,t.chat.provider,'',t.cid)));
     const web=a.site?a:b.site?b:null,native=a.site?b:a;
     if(web&&native.chat&&!native.id&&privateLocal()&&native.chat.execution?.linked&&canWrite(native)&&!web.to313&&!targetFor3151(web)?.reason3151)
       box.append(btn('让 '+app313(web)+' 评审，交回 '+app313(native)+' 修改',()=>pairWeb315(true,native,web),'soft36'));
     const activity=web&&targetFor3151(web),jobs=activity&&!activity.id?ledger3102.filter(j=>j.route===activity.r.id&&alive3102(j)&&(!j.chat||j.chat===native.cid)):[]; 
     for(const j of jobs)box.append(listItem(web.site,j.title||titleOf(web),status3102(j),()=>job32(j.id)));
     box.append(dim(jobs.length?'点任务查看进度。':'连接已保存。选一个方向发送后才会开始。'),bar(btn('刷新',load,'link'),detach))
   }
   load().catch(e=>box.replaceChildren(dim(why312(e)),btn('刷新',load),detach))
 })
}
function transfer313(from,to){
 panel('传送内容',d=>{
   const box=el('section','pair313'),text=input('可以补充问题，或直接写新消息','',true),status=dim(''),files=div(),parts=[];
   d.append(box);box.append(el('b','',titleOf(from)+' → '+titleOf(to)),text,status,files);
   const paint=addFilesTo(box,parts,()=>{},'＋ 附件或 ZIP');
   if(from.chat)for(const f of outputList(from).filter(f=>!f.summary)){
     const [flag,l]=check(f.name,false);files.append(l);
     flag.onchange=async()=>{
       if(!flag.checked){const i=parts.findIndex(t=>t.sha===f.sha);if(i>=0)parts.splice(i,1);paint();return}
       flag.disabled=true;try{parts.push(...await collectParts([f]));paint()}catch(e){flag.checked=false;tip(message(e))}finally{flag.disabled=false}
     }
   }
   const latest=async()=>{
     status.textContent='正在取最新答复…';
     try{
       let result='';
       if(from.ds313){
         const h=await client312(from.id,from.source,from.sid)('read');
         result=h.rows.findLast(r=>r.role==='assistant'&&!r.draft)?.text
       }else if(from.site){
         const id=from.to313||'',g=from.group313||groups3102().find(g=>g.to===id&&g.r.url===from.url&&(!from.official315||from.official315.id===g.r.id));
         if(from.url&&devices311().some(([x])=>x===id)){
           const r=from.official315||await query311(id,{mode:'lookup',url:from.url});
           const {ticket}=await query311(id,{mode:'read',id:r.id,deep:false});
           await waitWeb311(id,ticket,()=>box.isConnected);
           if(!box.isConnected)return;
           const page=await query311(id,{mode:'page',id:r.id});
           result=page.messages.findLast(m=>m.role==='assistant')?.text
         }else{
           result=g?.data?.find(j=>j.answer)?.answer;
           if(result)status.textContent='来自 Mesh 最近一次交接'
         }
       }else result=recentAnswer(getThread(from.id,from.cid));
       ensure3(result,'NO_CONTENT');
       if(!box.isConnected)return;
       text.value=[text.value,result].filter(Boolean).join('\n\n');
       if(status.textContent==='正在取最新答复…')status.textContent=''
     }catch(e){status.textContent=from.site?'暂时读不到最新答复。可从官网对话选一条转交。':why312(e)}
   };
   box.append(row(btn('取最新答复',latest,'link'),btn('下一步',async()=>{
      const content=text.value.trim()||(parts.length?'请阅读附件，给出意见。':'');ensure3(content,'TEXT');
      if(to.site){
        const target=await destination3151(to);
        if(box.isConnected)return sendRoute34(target.r,target.id,parts,content,{source397:from.chat&&!from.id?from.cid:''});
        return
      }
      if(to.ds313)return assign({text:content,selected:[destId31(to)],items:parts});
      const t=getThread(to.id,to.cid);ensure3(canWrite(t),'READ_ONLY');
      return writeTurn(t,false,parts,content)
   },'primary')))
 })
}
function caseJob3151(c){
 return privateLocal()?ledger3102.find(j=>j.id===c.job32||j.id===c.id||j.case===c.id):null
}
function manual3151(j){return j.phase==='waiting'&&!j.route&&!j.auto&&!j.watching&&!j.problem}
function activeCase3151(c){
 if(['done','forwarded'].includes(c.phase))return false;
 if(c.phase!=='waiting')return true;
 const j=caseJob3151(c);
 return !!(c.forward||j&&!j.route&&alive3102(j)&&!manual3151(j))
}
function caseItem(c){
 const j=caseJob3151(c),waiting=c.phase==='waiting',label=waiting?(j?status3102(j):c.forward?'等设备回传':'手动记录'):statuses[c.phase];
 return listItem(c.site.site,c.title,[statusTime(c.at),c.fromName,c.site.name].filter(Boolean).join(' · '),()=>ticket(c.id),badge(label,c.phase==='problem'||!!j?.problem))
}
function caseList(){
 panel('手动交接记录',d=>{
   if(!book.cases.length)d.append(empty('从一段对话或文件发起交接。'));
   for(let c of book.cases)d.append(caseItem(c))
 })
}
const defaultQuestion='请用我能听懂的中文解释这些材料。先说做成了什么、为什么重要，再说有哪些问题，最后给出可以交回原助手的具体下一步。';
function review(t=null,selected=[],web=null,added=[],question=defaultQuestion,draftId=opaque()){
 let choice=new Set(selected.map(f=>f.asset||'summary')),origin=t,more=[...added];
 panel('交给网页 AI',d=>{
   const list=allThreads().filter(x=>nextPart(x)),src=select([['','从设备选文件'],...list.map(x=>[x.key,nick(x)])],t?.key||'');
   let targets=[...allSites()];if(web&&!targets.some(w=>w.id===web.id))targets.unshift(web);
   let dest=select(targets.map(w=>[w.id,w.name+(w.account?' · '+w.account:'')]),web?.id||targets[0].id),memo=input('想让网页 AI 做什么',question,true),files=el('div','sourceFiles'),status=dim('');
   memo.addEventListener('input',()=>{question=memo.value});
   function refresh(){
      files.replaceChildren();
      if(origin)for(const f of outputList(origin)){
         const k=f.asset||'summary';let [box,l]=check(f.name+(f.summary?' · 导出答复':' · 第 '+f.version+' 版'),choice.has(k));
         box.onchange=()=>box.checked?choice.add(k):choice.delete(k);files.append(bar(l,el('small','',size(f.size))))
      }
   }
   src.onchange=()=>{origin=allThreads().find(x=>x.key===src.value);choice.clear();if(origin)choice.add(nextPart(origin).asset||'summary');refresh()};
   if(!t&&!web&&!selected.length&&!added.length&&list.length){src.value=list[0].key;src.onchange()}
   const picks=()=>origin?outputList(origin).filter(f=>choice.has(f.asset||'summary')):[];
   const draft=autoDraft396(d,memo,more,()=>({name:'交给网页 AI',review396:{key:origin?.key,picks:[...choice],web:dest.value}}),draftId,true);
   refresh();d.append(field('从哪里取',src),files);
   findSelect315(src,[{},...list]);findSelect315(dest,targets);
   const fast=el('section','pair313'),scope=scopes315(),hint=dim('正在读取官网对话…');
   fast.append(hint);
   async function fastTargets(){
     await Promise.allSettled([index36(),...scope.map(x=>refreshSites315(x))]);
     if(!fast.isConnected)return;
     const prior=fast.querySelector('select')?.value;
     const {picker,selected}=targetPicker3151(false,web,prior,hint);
     hint.textContent='';
     const go=btn('下一步',async()=>{
       const dest=selected();if(!dest||dest.reason3151){hint.textContent='请选择官网对话。';return}
       const items=[...await collectParts(picks()),...more];checkSet(items,false);
       await draft.persist();if(!fast.isConnected)return;
       sendRoute34(dest.r,dest.id,items,memo.value,{draftId,source397:!origin?.id?origin?.cid:'',fresh397:!!dest.fresh315})
     },'primary');
     fast.replaceChildren(field('官网对话',picker),hint,go);
     sourceNote315(fast,scope,fastTargets)
   }
   void fastTargets();
   addFilesTo(d,more,draft.schedule,'＋ 选本机文件或 ZIP');d.append(draft.status);
   d.append(field('问题',memo),btn('多选设备与对话',async()=>{
     const items=[...await collectParts(picks()),...more];checkSet(items,false);
     await draft.persist();assign({draftId,items,text:memo.value,origin:origin&&snap(origin)})
   },'link'),fast,el('details','',el('summary','','手动交接'),field('保存的网页',dest),btn('＋ 粘贴已有对话链接',()=>editSite(null,w=>review(origin,picks(),w,more,memo.value,draftId)),'link'),status,btn('核对材料',async()=>{
     const w=targets.find(w=>w.id===dest.value);ensure3(w&&memo.value.trim(),'TEXT');
     status.textContent='正在核验文件…';
     try{
       let items=[...await collectParts(picks()),...more];checkSet(items,false);
       const id=opaque(),from=origin?snap(origin):null;
       let record={id,back:opaque(),plain:!items.length,title:!items.length?memo.value.slice(0,42):items.length===1?items[0].name:items[0].name+' 等 '+items.length+' 件',site:{...w},from,fromName:from?displayPath(from):state.name,phase:'ready',at:now3(),prompt:memo.value,itemsOut:items.map(({name,size,sha})=>({name,size,sha}))};
       await cache3(id,items);book.cases.unshift(record);if(origin&&w.existing)recordLink(origin,w);
       await saveBook();await draft.finish();close();viewTo('home');ticket(id)
     }finally{status.textContent=''}
   },'primary')))
 })
}
function track3(c){
 const stage=({ready:0,waiting:1,returned:2,sending:2,unknown:2,problem:2,done:3})[c.phase];
 let rail=el('div','rail3');['选材料','交给网页','带回回复','交给助手'].forEach((x,j)=>rail.append(el('span',j<=stage?'on':'',x)));return rail
}
function openBox(id){return book.cases.find(c=>c.id===id)}
function ticket(id){
 const c=openBox(id);if(!c)return;
 if(c.phase==='waiting'&&!c.forward){
   const j=caseJob3151(c);
   if(j&&!manual3151(j)&&j.phase!=='closed')return job32(j.id);
   return manualRecord3151(c)
 }
 panel('交接进度',d=>{
    const prev=c.phase;
    refreshPanel=()=>{if(c.phase!==prev){refreshPanel=null;queueMicrotask(()=>{if(current?.[0]==='交接进度'){current=null;ticket(id)}})}};
    d.append(track3(c),el('h2','',c.title),el('div','path3',el('b','',c.from?subpath(c.from):'从本机文件开始'),el('small','','↓  '+c.site.site+' 官网'),el('b','',c.site.name),c.site.account?dim('核对账号 · '+c.site.account):false));
    const area=el('div','form');d.append(area);ticketExtras31(c,d,area);
    if(['ready','waiting'].includes(c.phase)){
      if(c.phase==='waiting')area.append(btn('带回回复和文件',()=>returnPage(c),'primary'));
      Promise.resolve(cache3(c.id)).then(async parts=>{
         if(!area.isConnected)return;
         if(!parts?.length&&!c.plain){area.append(dim('原件已清理。'));return}
         await validated3(parts);
         const disclosure=el('details','',el('summary','',parts.length?parts.length+' 份材料 · '+size(parts.reduce((s,p)=>s+p.size,0)):'发给网页的文字'));
         disclosure.open=c.phase==='ready';
         for(const v of parts)disclosure.append(fileLine(v),btn('保存 '+v.name,()=>downloadPart(v),'link tiny'));
         const askText=input('',c.prompt,true);
         askText.maxLength=8000;askText.onchange=()=>{c.prompt=askText.value;saveBook()};
         disclosure.append(field('要问的问题',askText));area.append(disclosure);
         if(!state.pocket&&c.site.existing)area.append(btn(c.job32?'查看网页收发':c.phase==='waiting'?'用网页收发等下载':'用网页收发 · 选模型',()=>enter32(c,parts,askText.value),'positive'));
         const desk=btn('复制问题并打开 '+c.site.site,async()=>{
            const clipboard=navigator.clipboard.writeText(askText.value);
            launch(c.site);try{await clipboard;tip('已复制。到官网粘贴并添加文件。')}catch{tip('请从交接页手动复制问题。')}
         },c.phase==='ready'?'primary':'');
         const downloads=row();
         if(parts.length===1)downloads.append(btn('下载原件',()=>downloadPart(parts[0])));
         else if(parts.length>1)downloads.append(btn('合成 ZIP 下载',async()=>downloadPart(await part3('Mesh-材料-'+id.slice(0,6)+'.zip',zipBytes(parts)))));
         let shared=parts.map(localFile3);
         if(shared.length&&navigator.canShare?.({files:shared}))downloads.append(btn('系统分享',async()=>{try{await navigator.share({files:shared,text:askText.value})}catch(e){if(e.name!=='AbortError')throw e}}));
         area.append(downloads,desk,dim('在官网核对账号、对话和附件，再点发送。若不收 ZIP，可改传单个原件。'));
         if(peers().some(x=>x.peer.receive))area.append(btn('换台设备打开网页',()=>sendToBrowser(c,parts)));
         if(c.bridge){const e=state.history.find(v=>v.id===c.bridge);area.append(dim(c.via+' · '+(states[e?.state]||'已交接，请在另一端核对')))}
         if(!state.pocket)area.append(btn(parts.length?'用浏览器扩展填入附件':'用浏览器扩展填入文字',()=>armExtension(c,parts,askText.value),'accent3'));
         if(c.phase==='ready'){
           area.append(btn('我已在官网发送',async()=>{c.phase='waiting';c.at=now3();await saveBook();close();viewTo('home');ticket(id)}),btn('已有回复，直接带回',()=>returnPage(c),'link'))
         }
         if(!c.site.existing)area.append(btn('补上刚生成的对话链接',()=>editSite(null,async w=>{
           ensure3(w.site===c.site.site,'WRONG_WEB');c.site={...w};if(c.from)recordLink(c.from,w);await saveBook();ticket(c.id)
         }),'link'))
      }).catch(e=>area.append(dim(message(e))))
    }else if(c.phase==='returned'){
       area.append(dim('网页材料已保留。核对指示和接收方后再提交。'),btn('核对并交回',()=>returnPage(c),'primary'))
    }else{
      const e=state.history.find(x=>x.id===c.event);
      area.append(badge(statuses[c.phase],['unknown','problem'].includes(c.phase)));
      if(c.dest)area.append(dim('目标 · '+subpath(c.dest)));
      if(c.phase==='forwarded')area.append(dim('发起设备已收件。可以在那台设备上决定下一步。'));
      if(c.reason)area.append(dim(message(c.reason)));
      if(c.receipt?.length)area.append(receiptView(c.receipt));if(e?.answer)area.append(btn('把结果送回网页',()=>toWeb31(c.site,e.answer),'primary'));
      if(c.response)area.append(el('details','',el('summary','','交给助手的指示'),readable(c.response)));
      if(e?.answer)area.append(el('div','msg',e.answer));
      let a=c.actual||c.dest;
      if(a?.cid&&getThread(a.id,a.cid))area.append(btn('打开接收对话',()=>enterThread(a.id,a.cid),'primary'));
      if(e)area.append(btn('任务详情',()=>detail(e.id)));
      if(c.phase==='unknown')area.append(dim('暂时拿不到回执。先核对原对话，避免重复提交。'));
      if(c.phase==='problem')area.append(btn('核对后重新交接',()=>returnPage(c)));
    }
    d.append(btn('移除本机记录',()=>ask('移除交接记录','会清除这次交接在本机暂存的原件和副本，已交给网页或助手的材料不受影响。','移除',async()=>{
       await forgetCache(c.id);await forgetCache(c.back);book.cases=book.cases.filter(x=>x.id!==c.id);await saveBook();clearBridge();close();render()
    }),'link'))
 })
}
async function returnPage(c,newItems=[],suggestion=''){
 let parts=[...await cache3(c.back)||[],...newItems];checkSet(parts,false);
 panel('带回网页回复',d=>{
   const text=input('粘贴官网回复，或直接写下一步要做什么',suggestion||c.response||'',true);
   text.maxLength=8000;
   d.append(dim('来自 '+c.site.name+' · '+c.site.site),field('交给助手的指示',text));
   addFilesTo(d,parts,null,'＋ 添加下载的 ZIP 或多个文件');
   const destination=el('section','form');
   d.append(destination)
   async function keep(){
      ensure3(parts.length||text.value.trim(),'TEXT');
      c.response=text.value.trim()||'请检查随附文件，告诉我下一步要做什么。';c.phase='returned';c.at=now3();
      c.items=parts.map(({name,size,sha})=>({name,size,sha}));
      await cache3(c.back,parts);if(!openBox(c.id))book.cases.unshift(c);await saveBook();render()
   }
   returnExtras31(d,c,keep,parts,text);
   const choose=btn('另选助手或对话',async()=>{await keep();pickReturn(c,parts,c.response)});
   const restore=btn('交回原对话',async()=>{
     const target=getThread(c.from.id,c.from.cid);ensure3(canWrite(target),'NO_TARGET');
     await keep();writeTurn(target,false,parts,c.response,c)
   },'primary');
   let previous;
   function draw(){
     const origin=c.from&&getThread(c.from.id,c.from.cid);
     const key=[!!origin,canWrite(origin),!!origin?.chat?.running].join('-');
     if(key===previous)return;previous=key;
     destination.replaceChildren();
     if(c.from)destination.append(el('div','destination',dim('原来的对话'),el('b','',subpath(c.from)),!origin?dim('对方离线。先存起来，上线后再点继续。'):!canWrite(origin)?dim('当前只读。请在对方电脑开放续写，或另选对话。'):origin.chat.running?dim('助手还在忙，等它完成就能继续。'):false));
     if(canWrite(origin)&&!origin.chat.running)destination.append(restore);
     choose.className=restore.isConnected?'':'primary'
   }
   d.append(choose,btn('先存好，稍后继续',async()=>{await keep();close();viewTo('home')},'link'));
   draw();refreshPanel=draw
 })
}
function pickReturn(c,parts,text){
 panel('选择接收对话',d=>{
   let choices=allThreads().filter(canWrite),all=sources3();
   if(!choices.length&&!all.length)return noLink(d);
   for(let t of choices)d.append(listItem(t.agent,t.title,displayPath(t),()=>writeTurn(t,false,parts,text,c)));
   if(all.length)d.append(head('新建一段对话'));
   for(let s of all)d.append(listItem(label[s.p],label[s.p],s.name,()=>writeTurn({id:s.id,p:s.p},true,parts,text,c)))
 })
}

const incomingId=new URLSearchParams(location.search).get('incoming');
let bridgeTimeout;
function clearBridge(){
 clearTimeout(bridgeTimeout);for(const id of ['fam-outgoing','fam-incoming'])document.getElementById(id)?.remove()
}
function armExtension(c,parts,prompt){
 clearBridge();const out=el('textarea'),backField=el('textarea');
 out.hidden=backField.hidden=true;out.id='fam-outgoing';backField.id='fam-incoming';
 const expires=Date.now()+30*60*1000;
 out.value=JSON.stringify({id:c.id,site:c.site.site,url:parseWeb(c.site.url).url,existing:c.site.existing,prompt,files:parts.map(({name,body,size,sha})=>({name,body,size,sha})),expires});
 document.body.append(out,backField);
 backField.addEventListener('change',async()=>{
    try{
      const r=JSON.parse(backField.value);backField.value='';
      const current=openBox(c.id),target=parseWeb(r.url);
      ensure3(current===c&&r.id===c.id&&Date.now()<expires&&['waiting','ready'].includes(c.phase)&&target.site===c.site.site&&(!c.site.existing||target.url===c.site.url),'WRONG_WEB');
      ensure3(typeof r.text==='string'&&r.text.length<=8000&&Array.isArray(r.files),'BATCH_LIMIT');
      const verified=await validated3(r.files);
      if(!verified.length&&!r.text.trim())throw Error('TEXT');
      if(!c.site.existing&&target.existing){c.site={...target,id:opaque(),name:c.site.site+' · '+target.url.split('/').pop().slice(-6)}}
      c.response=r.text;c.phase='returned';c.at=now3();await cache3(c.back,verified);await saveBook();
      backField.dataset.delivered='yes';clearBridge();close();render();await returnPage(c)
    }catch(e){backField.dataset.delivered='no';tip(message(e))}
 });
 bridgeTimeout=setTimeout(clearBridge,expires-Date.now());
 panel('在电脑浏览器打开',d=>d.append(dim('第一次用，先在 Chrome 或 Edge 的扩展管理里打开开发者模式，加载软件包内的 extension 文件夹。'),el('p','','点工具栏里的 Mesh，选「带到 '+c.site.site+'」。在官网再点一次 Mesh 填入材料。请保留这个标签页。'),dim('只暂存选中的材料，30 分钟内可取。'),btn('取消这次准备',()=>{clearBridge();back()})))
}
async function takeIn(){
 if(!incomingId||!/^[\da-f-]{36}$/.test(incomingId))return;
 try{
   const r=await new Promise((resolve,reject)=>{
      const o=indexedDB.open('fam-incoming',1);o.onerror=()=>reject(o.error);
      o.onupgradeneeded=()=>o.result.createObjectStore('share');
      o.onsuccess=()=>{const db=o.result,t=db.transaction('share','readwrite'),s=t.objectStore('share'),x=s.get(incomingId);s.delete(incomingId);t.oncomplete=()=>{db.close();resolve(x.result)};t.onabort=()=>reject(t.error)}
   });
   ensure3(r&&Date.now()-r.at<600000,'TIMEOUT');
   const files=r.files.length?await fileParts(r.files):[];
   panel('分享给 Mesh',d=>{
     if(r.text)d.append(el('p','',r.text.slice(0,360)));d.append(btn('同发多处',()=>assign({items:files,text:r.text}),'primary'));
     const address=r.text.match(/https:\/\/(?:chatgpt\.com|gemini\.google\.com)\/[^\s]+/i)?.[0];
     if(address)try{let w=parseWeb(address);if(w.existing)d.append(btn('保存网页并继续',async()=>{const c=await storeClip31(w,'',r.text.replace(address,'').trim(),files);await openClip31(c)}))}catch{}
     for(const f of files)d.append(fileLine(f));
     for(const c of book.cases.filter(c=>['ready','waiting','returned'].includes(c.phase)))d.append(listItem(c.site.site,c.title,'带回 '+c.fromName+' · '+c.site.name,()=>returnPage(c,files,r.text)));
     d.append(btn('选一段对话',()=>pickReturn(null,files,r.text||'请读一读这些文件。')));
     if(files.length)d.append(btn('请网页 AI 解释',()=>review(null,[],null,files,r.text||defaultQuestion)))
   })
 }catch(e){tip(message(e))}
}
document.addEventListener('keydown',e=>{
 if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='k'&&state&&!modal.open){e.preventDefault();directoryFor('*');document.getElementById('finderQuery')?.focus()}
});

const isCaseFile=f=>/^(?:Mesh|FAM)-[a-f\d]{8}\.famweb$/i.test(f.name);
function sendToBrowser(c,parts){
 const next=peers().filter(x=>x.peer.receive);
 panel('换台设备打开网页',d=>{
   d.append(dim('带上这次的问题、网址和原件。在另一台设备的工作台点「接着交给网页」。'));
   const model=select([['','沿用网页设置'],...models32[c.site.site].map(x=>[x,x])],c.webModel||'');
   const level=select(Object.entries(effort32).filter(([k])=>k!=='xhigh'||c.site.site==='ChatGPT').map(([k,v])=>[k,v+' · '+k]),c.webEffort||'high');
   const power=field('思考强度',level);model.onchange=()=>power.hidden=!model.value;model.onchange();
   if(c.site.existing)d.append(field('希望对方使用的模型',model),power);
   if(!next.length)d.append(empty('还没有允许接收文件的设备。请在对方的「连接」里开放接收。'));
   for(const target of next)d.append(listItem('link',target.name,c.title,async()=>{
     const from=c.from?{pub:c.from.id||state.selfId,cid:c.from.cid,title:c.from.title,device:c.from.device,agent:c.from.agent,rev:c.from.rev}:null;
     const token=opaque();const desc={v:1,from,webModel:model.value,webEffort:model.value?level.value:'',reply:{id:c.id,token},prompt:c.prompt,url:c.site.url,name:c.site.name,account:c.site.account||'',items:parts.map(({name,size,sha})=>({name,size,sha}))};
     const head=te3.encode(JSON.stringify(desc)),len=new Uint8Array(4);new DataView(len.buffer).setUint32(0,head.length);
     const file=new File([len,head,...parts.map(p=>from64(p.body))],'Mesh-'+c.id.slice(0,8)+'.famweb');
     ensure3(file.size<=LIMIT3,'FILE_LIMIT');
     const id=await api({op:'file',to:target.id},file);
     c.bridge=id;c.via=target.name;c.forward={id:target.id,token};await saveBook();close();await update(true);detail(id)
   }))
 })
}
async function readCaseFile(f){
 let prev=book.cases.find(c=>c.parcel===f.sha);if(prev){ticket(prev.id);return}
 const bytes=await api({op:'file',id:f.id});
 ensure3(bytes.length>5&&await digest3(bytes)===f.sha,'BAD_FILE');
 let n=new DataView(bytes.buffer,bytes.byteOffset,4).getUint32(0);
 ensure3(n>0&&n<=65536&&n+4<=bytes.length,'BAD_FILE');
 const m=JSON.parse(td3.decode(bytes.subarray(4,n+4)));let offset=n+4;
 ensure3(m.v===1&&Array.isArray(m.items)&&typeof m.prompt==='string'&&m.prompt.trim()&&m.prompt.length<=8000,'BAD_FILE');
 let items=[];
 for(const x of m.items){
   ensure3(Number.isInteger(x.size)&&x.size>0&&x.size+offset<=bytes.length&&/^[\da-f]{64}$/.test(x.sha),'BAD_FILE');
   items.push(await part3(x.name,bytes.subarray(offset,offset+x.size),x.sha));offset+=x.size
 }
 ensure3(offset===bytes.length,'BAD_FILE');checkSet(items,false);
 const site={...parseWeb(m.url),id:opaque(),account:String(m.account||'').slice(0,60),name:String(m.name||'').slice(0,64)};
 let source=null;
 if(m.from){
    const id=m.from.pub===state.selfId?'':m.from.pub;
    ensure3(typeof id==='string'&&/^[a-f0-9]{32}$/.test(m.from.cid),'BAD_FILE');
    let t=getThread(id,m.from.cid);
    if(t)source={...snap(t),rev:m.from.rev}
 }
 panel('接着交给网页',d=>{
   d.append(el('b','',site.site+' · '+site.name),dim(site.url),el('p','',m.prompt));
   if(m.webModel){
     ensure3(models32[site.site].includes(m.webModel)&&Object.hasOwn(effort32,m.webEffort)&&!(site.site==='Gemini'&&m.webEffort==='xhigh'),'MODEL_UNKNOWN');
     d.append(dim('建议使用 '+m.webModel+' · '+m.webEffort))
   }
   for(const x of items)d.append(fileLine(x));
   if(source)d.append(dim('可交回 '+subpath(source)));
   else if(m.from)d.append(dim('原对话暂时不可用。带回回复后请另选对话。'));
   d.append(btn('在这里继续',async()=>{
      const c={id:opaque(),back:opaque(),parcel:f.sha,upstream:m.reply&&f.peerId?{peer:f.peerId,name:f.device||'发起设备',id:m.reply.id,token:m.reply.token}:null,plain:!items.length,webModel:m.webModel||'',webEffort:m.webEffort||'',title:(items[0]?.name||m.prompt.slice(0,46))+(items.length>1?' 等 '+items.length+' 件':''),site,from:source,fromName:source?displayPath(source):f.device||'其他设备',phase:'ready',at:now3(),prompt:m.prompt,itemsOut:items.map(({name,size,sha})=>({name,size,sha}))};
      await cache3(c.id,items);book.cases.unshift(c);await saveBook();close();render();ticket(c.id)
   },'primary'))
 })
}
function fromWebsite(w){
 const c={id:opaque(),back:opaque(),title:w.name+' · 网页回复',site:{...w},from:null,fromName:w.site,phase:'returned',at:now3(),prompt:'',itemsOut:[]};
 return returnPage(c)
}

// Native titles are searchable before the user opens a conversation.
// A page belongs to one device, one grant and one index revision.
const extra392=new Map(),loading392=new Map();
let opening392='',pageLimit392=60;
function stamp392(c){return c.peer.grant+'|'+c.peer.index392.version}
function prune392(){
 for(const [id,entry] of extra392){
   const c=lookup(id);
   if(!c?.peer?.index392||stamp392(c)!==entry.stamp)extra392.delete(id)
 }
}
async function page392(c){
 const v=c.peer.index392;
 if(!v?.more||loading392.has(c.id))return;
 let mark=stamp392(c);
 if(extra392.get(c.id)?.stamp===mark&&extra392.get(c.id).done)return;
 loading392.set(c.id,mark);
 try{
   const record={rows:[],stamp:mark,done:false};
   let start=v.more;
   while(start){
     const next=await askNative34(c.id,'index392',{start});
     const live=lookup(c.id);
     if(!live?.peer?.index392||stamp392(live)!==mark||next.version!==v.version)return;
     if(!Array.isArray(next.rows)||next.more&&next.more<=start)throw Error('STALE');
     record.rows.push(...next.rows);start=next.more
   }
   record.done=true;extra392.set(c.id,record);render()
 }catch(e){if(lookup(c.id)?.peer?.index392)tip(message(e))}
 finally{loading392.delete(c.id)}
}
function remoteRows392(){
 const out=[];
 for(const c of peers()){
   const dir=c.peer?.index392;
   if(!Array.isArray(dir?.rows))continue;
   const linked=new Set(c.peer.chats.map(t=>t.id));
   if(dir.more)page392(c);
   const extra=extra392.get(c.id);
   for(const r of [...dir.rows,...(extra?.stamp===stamp392(c)?extra.rows:[])]){
     if(!r||typeof r.title!=='string'||typeof r.key!=='string'||linked.has(r.cid)||!Object.hasOwn(label,r.p))continue;
     out.push({...r,peer392:c.id,device:c.name,agent:label[r.p],path:r.project||''})
   }
 }
 return out
}
async function fetch392(r){
 const id=r.peer392,token=lookup(id)?.peer.grant;
 if(!token)throw Error('OFFLINE');
 const linked=r.cid&&getThread(id,r.cid);
 if(linked)return linked;
 const result=await askNative34(id,'open392',{key:r.key});
 for(let j=0;j<12;j++){
   if(lookup(id)?.peer.grant!==token)throw Error('REVOKED');
   const t=getThread(id,result.cid);if(t)return t;
   await new Promise(resolve=>setTimeout(resolve,240));await update(true)
 }
 throw Error('NOT_SYNCED')
}
function remoteItem392(r){
 const project=project394(r),app=label[r.p]+(r.origin==='cli'?' CLI':r.origin==='desktop'?' 桌面':'');
 const id=r.peer392+'|'+r.key;
 const item=listItem(label[r.p],r.title||project||'未命名对话',[project,app,r.device].filter(Boolean).join(' · '),async()=>{
   if(opening392)return;
   const start=view,layer=current;
   opening392=id;item.setAttribute('aria-busy','true');item.querySelector('.subline').textContent='正在读取消息…';
   try{
     const t=await fetch392(r);
     if(view===start&&layer===current&&opening392===id)enterThread(t.id,t.cid)
   }finally{
     if(opening392===id)opening392='';
     if(view===start)render()
   }
 },el('span',r.active?'isLive36':'endTag',r.active?'运行中':r.archived?'已归档':date36(r.at)));
 if(opening392===id){item.setAttribute('aria-busy','true');item.querySelector('.subline').textContent='正在读取消息…'}
 item.dataset.remote392=r.key;return columns392(item,project,[app,r.device].join(' · '))
}
function columns392(item,project,detail){
 const sub=item.querySelector('.subline');
 if(!project||!sub)return item;
 item.classList.add('hasProject392');
 const text=sub.textContent;
 sub.replaceChildren(el('span','brief392',text),el('span','wide392',detail));
 const tag=el('span','project392',icon36('files'),el('span','',project));tag.title=project;tag.setAttribute('aria-label','项目 '+project);
 item.insertBefore(tag,item.lastElementChild);
 return item
}
function directoryEmpty392(target=filterDevice,query=filterQ,type=filterType){
 const choice=target!=='*'&&target!=='web'&&target!=='self'?lookup(target):null;
 const peersHere=choice?[choice]:peers();
 const mobile=state.pocket;
 const noIndex=peersHere.every(v=>!v.peer?.index392&&!v.peer?.chats?.length);
 const line=(s,...actions)=>el('div','empty392',dim(s),...actions);
 const net=btn('查看连接',()=>viewTo('net'),'link');
 if(target!=='web'&&(choice||mobile)){
   if(!state.live)return line('连接已断开，正在重连。',net);
   if(choice&&!choice.online||!choice&&!peersHere.length&&state.contacts.some(c=>c.trusted&&!c.online))return line((choice?.name||'电脑')+'离线了。请检查电脑上的 Mesh 是否在运行。',net);
   if(!peersHere.length)return line('先连接一台电脑。',net);
   if(choice&&(!choice.peer?.grant||choice.state!=='paired'))return line('正在同步这台电脑。',net);
   if(peersHere.some(c=>c.peer.index392?.loading))return line('正在读取电脑上的对话…');
   if(noIndex){
     const old=peersHere.find(c=>c.peer?.browse34);
     if(old)return line('已连接，可以从电脑的原生目录打开对话。',btn('查找原生对话',()=>directory34(old.id),'link'));
     return line('电脑已连接，还没有共享对话。',dim('在电脑点「连接」→「'+state.name+'」→「对话权限」。'),net)
   }
   if(peersHere.some(c=>c.peer.index392?.errors?.length))return line('部分助手没有返回目录。请在电脑上检查助手连接。',net);
 }
 if(type==='已归档'&&!query)return line('没有已归档的对话。');
 if(query||!['全部','网页'].includes(type))return line('没有匹配的对话。',btn('清除筛选',()=>directoryFor(target),'link'));
 return line(target==='web'?'还没有保存网页对话。':'还没有对话。')
}
function librarySettings392(c){
 panel('对话权限',d=>{
   const role=c.mine316?'mine':c.grant.library392||'shared';
   const items=[
     ['mine','我的设备 · 默认全开','对话、项目、助手、审批、官网和文件。包括已配置的付费模型，长期有效。'],
     ['control','原生助手与对话','可使用 Codex、Antigravity，处理提问和审批，打开对话文件。'],
     ['read','只读全部对话','可以查找和阅读，不能操作助手。'],
     ['shared','逐段分享','只保留单独分享的对话，关闭整机访问。']
   ];
   d.append(dim(c.name+' · '+(c.online?'在线':'上线后生效')));
   for(const [value,title,text] of items){
     const b=btn('',async()=>{
       if(value===role)return;
       await act({op:'library392',to:c.id,mode:value},'已更新对话权限')
     },'permission392');
     b.setAttribute('aria-pressed',String(value===role));
     b.append(el('div','grow',el('b','',title),el('span','subline',text)),el('span','radio392'));
     d.append(b)
   }
   if(role==='control'||role==='mine'){
     const [flag312,control312]=check('允许操作这台电脑上的 DSH',!!c.grant.dsh312);
     flag312.onchange=async()=>{flag312.disabled=true;try{await act({op:'grant312',to:c.id,enabled:flag312.checked},'已更新 DSH 权限')}catch(e){flag312.checked=!flag312.checked;tip(message(e))}finally{flag312.disabled=false}};
     d.append(control312);
     const [flag,control]=check('允许读取这台电脑的官网对话',!!c.grant.webRead311);
     flag.onchange=async()=>{flag.disabled=true;try{await act({op:'automation',cmd:'grant311',to:c.id,enabled:flag.checked},'已更新官网阅读权限')}catch(e){flag.checked=!flag.checked;tip(message(e))}finally{flag.disabled=false}};
     d.append(control)
   }
   d.append(dim('只读和逐段分享的设备只能取已发布的文件。'))
 })
}
function clearReader392(id){
 extra392.delete(id);
 if(opening392.startsWith(id+'|'))opening392='';
 if(threadKey?.id===id&&modal.open)close();
 if(view==='files'&&document.activeElement?.id==='files315')return;
 if(view==='work'&&main.querySelector('.tools315')?.open)return;
 if(view==='work'&&privateLocal()&&Date.now()-time36>3200&&!load36)index36().then(()=>{if(view==='work'&&!modal.open&&!main.querySelector('.tools315')?.open){main.replaceChildren();workPage()}}).catch(()=>{});
 if(view==='home'&&document.activeElement?.matches('.query36 input'))document.activeElement.blur()
}

// One query model for the home shortcut, directory and route pickers.
// Only keep titles in memory. A record belongs to its account and device.
const webCache315=new Map();
const live315=t=>!!(t?.active||t?.chat?.running||t?.chat?.execution?.external||t?.s?.running);
function findSelect315(s,items=[]){
  s.dataset.find315='';
  for(let i=0;i<s.options.length;i++){
    const it=items[i];if(!it){if(!s.options[i].value)s.options[i].hidden=true;continue;}
    const group=it.site||it.agent||it.r?.site||label[it.provider]||'';
    if(group)s.options[i].dataset.group315=group.split(' · ')[0];
    if(it.reason3151)s.options[i].disabled=true;
    const url=it.fresh315?'':it.url||it.r?.url||'';
    if(url)s.options[i].dataset.url3151=url;
    s.options[i].dataset.detail315=[it.device,it.catalog313?.path,it.chat?.execution?.cwd,it.path,it.s?.cwd,it.cwd,it.url,it.fresh315?'':it.r?.url,it.alias3151,it.r?.alias3151,it.fresh315?'':it.official315?.title].filter(Boolean).join(' ')
  }
  return s
}
function scopes315(who='*',kind='全部'){
 const out=[];
 for(const [to,name] of devices311()){
   if(!['*','web',to||'self'].includes(who))continue;
   for(const site of ['ChatGPT','Gemini']){
     if(!['全部','网页',site].includes(kind))continue;
     const k=(to||'self')+'/'+site,grant=to&&roomOf(to)?.grant;
     let slot=webCache315.get(k);
     if(!slot||slot.grant!==grant){
       slot={site,to,name,k,grant,items:[],at:0,online:false,message:'',total:0};
       webCache315.set(k,slot)
     }
     out.push(slot)
   }
 }
 return out
}
function refreshSites315(slot,force=false){
 if(slot.promise)return slot.promise;
 if(!force&&Date.now()-slot.at<45000)return Promise.resolve();
 const {site,to,k,grant}=slot;
 const valid=()=>webCache315.get(k)===slot&&(!to||lookup(to)?.peer?.official311&&roomOf(to)?.grant===grant);
 const paint=()=>{if(valid()&&view==='chat'&&!modal.open)fillDirectory()};
 async function read(mode){
    let offset=0,tickets=[],rows=[];
    do{
      const data=await query311(to,{site,mode,offset});
      if(!valid())return [];
      rows.push(...data.rows);slot.total=data.total;slot.online=!!data.online;
      tickets.push(...(data.tickets||[]));
      if(!data.rows.length)break;
      offset+=data.rows.length;mode='index'
    }while(offset<slot.total);
    slot.items=[...new Map(rows.map(x=>[x.id,x])).values()];
    return tickets
 }
 slot.message='';
 slot.promise=(async()=>{
    try{
      const tickets=await read(force?'refresh':'index');
      if(!valid())return;
      if(tickets.length){
        paint();
        const done=await Promise.allSettled(tickets.map(t=>waitWeb311(to,t,valid)));
        if(!valid())return;
        await read('index');
        if(done.every(x=>x.status==='rejected'))slot.message=why311(done[0].reason)
      }
    }catch(e){slot.message=why311(e)}
    finally{slot.at=Date.now();slot.promise=null;paint()}
 })();
 return slot.promise
}
function searchWeb315(force=false){
 const list=scopes315(filterDevice,filterType);
 for(const slot of list)void refreshSites315(slot,force||(!slot.at&&['ChatGPT','Gemini'].includes(filterType)));
 return list
}
function rows315(){
 return scopes315().flatMap(({items,to})=>items.map(r=>({key:'official315/'+(to||'self')+'/'+r.id,site:r.site,name:r.title||r.site,url:r.url,to313:to,official315:r,existing:true})))
}
function sourceNote315(node,scopes,onRefresh){
 const status=el('div','source315');
 const grouped=scopes.map(x=>[scopes.length>2?x.name:'',x.site,x.promise?'读取中':x.message||(!x.online?'离线 · 已存 '+x.items.length:x.items.length+' 段')].filter(Boolean).join(' '));
 if(grouped.length){
    const refresh=btn('刷新官网',async()=>{if(onRefresh){await Promise.allSettled(scopes.map(x=>refreshSites315(x,true)));return onRefresh()} searchWeb315(true);fillDirectory()},'link');refresh.disabled=scopes.some(x=>x.promise);
    status.append(dim(grouped.join('　')),refresh)
 }else if(['ChatGPT','Gemini'].includes(filterType)||filterDevice==='web')status.append(dim('没有可读取官网的电脑。到「设备」检查连接和阅读权限。'));
 if(!onRefresh&&filterType==='DSH'){
    const devices=devices313(filterDevice);
    status.append(dim(!devices.length?'这台设备没有连接 DSH':devices.some(([id])=>pending313.has(id))?'正在读取 DSH…':devices.map(([id,name])=>name+' · '+(cache313.get(id)?.error||entries313(id).length+' 段')).join('　')),btn('刷新 DSH',async()=>{await inventory313(filterDevice,true);fillDirectory()},'link'))
 }
 if(privateLocal()&&['*','self'].includes(filterDevice)&&store36.loading)status.append(dim('正在读取本机项目…'));
 if(status.childElementCount)node.append(status)
}
function openWeb315(g){
 const x=scopes315(g.to||'self',g.r.site)[0];
 const found=x?.items.find(t=>t.id===g.r.id||!g.r.id&&g.r.url===t.url);
 if(found)return readChat311(found,g.to);
 if(!x||!g.r.url)return webChat3102(g);
 query311(g.to,{mode:'lookup',url:g.r.url}).then(r=>readChat311(r,g.to)).catch(()=>webChat3102(g))
}
function focusSearch315(term=''){
 query36='';directoryFor('*','全部',term);
 const q=main.querySelector('#finderQuery');if(q){q.focus({preventScroll:true});q.setSelectionRange(term.length,term.length)}
}
function openSearch315(q){
 let writing=false;
 q.oncompositionstart=()=>writing=true;
 q.oncompositionend=()=>{writing=false;if(q.isConnected)focusSearch315(q.value)};
 q.oninput=e=>{if(!writing&&!e.isComposing)focusSearch315(q.value)};
 q.onkeydown=e=>{if(e.key==='Enter'&&!writing&&!e.isComposing){e.preventDefault();focusSearch315(q.value)}}
}

function reviewStart315(source=null){
 panel('来回评审',d=>{
   d.append(listItem('ChatGPT','助手写，网页评','Codex 或 Antigravity 修改，ChatGPT 或 Gemini 复审',()=>pairWeb315(true,source)),
     listItem('DSH','DSH 写，助手评','由 Codex 或 Antigravity 评审，DSH 修订',()=>studio313(source?.id||'','','',source?.chat?.provider||'','',source?.cid||'')));
   if(!state.pocket)d.append(listItem('link','多位助手各自评审','主持人汇总意见，核对分歧',team))
 })
}
function pairWeb315(loop,source=null,preferred=null){
 panel(loop?'助手写，网页评':'解释一次',d=>{
   const body=el('section','pair313'),note=dim('正在读取对话和官网连接…');d.append(body);body.append(note);
   async function start(){
     const prev=[...body.querySelectorAll('select')].map(s=>s.value);
     const scopes=scopes315().filter(x=>!loop||!x.to);
     await Promise.allSettled([index36(),...scopes.map(x=>refreshSites315(x))]);
     if(!body.isConnected)return;
     if(loop&&!privateLocal()){
       body.replaceChildren(dim('这条自动评审需要在助手和浏览器所在的电脑上发起。'),btn('改为解释一次',()=>pairWeb315(false,source)));return
     }
     const people=bookends313().filter(t=>!t.site&&!t.ds313&&(!loop||(!t.id&&!t.chat?.readonly)));
     if(source&&!people.some(t=>linkKey313(t)===linkKey313(source))&&(!loop||!source.id))people.unshift(source);
     const a=findSelect315(select([['','选择要评审的对话'],...people.map(t=>[linkKey313(t),title313(t)])],prev[0]||(source?linkKey313(source):'')),[null,...people]);
     const {picker:b,selected:destination,targets}=targetPicker3151(loop,preferred,prev[1],note);
     const open=btn(loop?'设置评审轮数和材料':'查看材料和问题',async()=>{
       const origin=people.find(x=>linkKey313(x)===a.value);
       const target=destination();
       if(!origin||!target||target.reason3151){note.textContent='请先选好两段对话。';return}
       note.textContent='正在读取原对话…';
       try{
         const t=await open313(origin);if(!body.isConnected)return;
         ensure3(t?.chat,'NO_CONTENT');
         if(loop){
           if(t.id||!t.chat.execution?.linked||t.chat.readonly)throw Error('请选一段能在本机继续的助手对话。');
           return sendRoute34(target.r,'',[],'请独立评审本轮成果。指出证据和实现中的问题，给出可验证的修改建议。',{fresh397:!!target.fresh315,source397:t.cid,review397:{chat:t.cid,includeLast:true,evidence399:true,rounds:1}})
         }
         const files=nextPart(t)?await collectParts([nextPart(t)]):[];
         const answer=files.length?'':recentAnswer(t);
         if(!files.length&&!answer){note.textContent='这段对话还没有答复或成果。';return}
         if(body.isConnected)sendRoute34(target.r,target.id,files,defaultQuestion+(answer?'\n\n'+answer:''),{fresh397:!!target.fresh315,source397:t.id?'':t.cid})
       }catch(e){note.textContent=errors[e.message]||e.message}
     },'primary');
     body.replaceChildren(field('助手对话',a),field(loop?'评审方':'交给谁解释',b),note);
     note.textContent=!targets.length?'可在选择框粘贴对话链接，或打开电脑浏览器后刷新官网。':!people.length?'还没有可用的助手对话。':loop?'下一步选择材料和轮数。每轮收到意见后交回原助手修改。':'带上最新一份成果或答复，发送前可以更换附件。';
     sourceNote315(body,scopes,start);
     if(people.length&&(targets.length||scopes.length))body.append(open);
     if(!loop)body.append(btn('自己挑文件',()=>review(source,source&&nextPart(source)?[nextPart(source)]:[]),'link'));
     if(privateLocal()&&(!targets.length||targets.some(t=>t.reason3151==='已停用')))body.append(btn('检查官网发送权限',routes34,'link'))
   }
   start().catch(e=>{note.textContent=message(e);body.append(btn('重新读取',start))})
 })
}
function workStart315(){
 main.append(el('div','bar title3',el('h1','','协作'),btn('连接两段对话',()=>linkEditor(),'primary')));
 const panel=el('section','tasks315');
 panel.append(listItem('spark','解释一次','选一段对话或文件，让网页 AI 解释',()=>pairWeb315(false)),
   listItem('out','转交或同发','把消息和附件发给一位或多位助手',()=>assign()),
   listItem('link','来回评审','选两段对话，设定修订轮数',()=>reviewStart315()),
   listItem('spark','协作组','跨设备一起评审、依次接力，查看每轮回复',()=>team320.hub()));
 panel.append(listItem('chat','协作时间线','查看各助手的进展和交接',()=>pilot317.timeline()));
 main.append(panel);
 const tools=el('details','tools315',el('summary','','记录与工具'));
 if(privateLocal())tools.append(btn('网页交接记录',jobs32,'link'));
 tools.append(btn('手动交接记录',caseList,'link'),btn('接收交接包',webInbox31,'link'),btn('离线信箱',mail313,'link'),btn('用量',()=>usage313(),'link'));
 if(peers().length>1)tools.append(btn('跨设备接力',()=>joint(),'link'));
 main.append(tools);
}
function liveWork315(){
 if(!privateLocal())return 0;
 const pending=ledger3102.filter(j=>alive3102(j)&&j.route);
 for(const j of pending){
  const info=j.queue315||{};
  main.append(listItem(j.site,j.title||j.name||j.site,[j.site,status3102(j),info.age>=60?'已等 '+Math.floor(info.age/60)+' 分钟':''].filter(Boolean).join(' · '),()=>job32(j.id),j.problem?badge('待处理',true):null))
 }
 return pending.length
}


// A saved name, a delivery route and the official reader may refer to one chat.
// Preserve all keys. A title alone is never sufficient to choose an account.
function parsed3151(s){
 try{const w=parseWeb(s);return w.existing?w:null}catch{return null}
}
function address3151(s){
 const w=parsed3151(s);if(!w)return '';
 const a=w.url.split('/');
 return [w.site,a[3]==='u'?a[4]:'0',a.at(-1)].join('/')
}
function mergeSites3151(v){
 const rows=rows315(),old=v.filter(x=>x.site);
 const byID=new Map(),byURL=new Map();
 for(const row of rows){
   const r=row.official315;
   row.keys3151=[];row.alias3151='';
   for(const id of [r.id,...r.aliases3151||[]]){
     byID.set(row.to313+'/'+id,row);
     row.keys3151.push('site313/'+(row.to313||'self')+'/'+id,'official315/'+(row.to313||'self')+'/'+id)
   }
   const u=row.to313+'/'+address3151(row.url);
   byURL.set(u,byURL.has(u)?null:row)
 }
 for(const oldRow of old){
   const to=oldRow.to313||'',id=oldRow.group313?.r.id;
   const x=id?byID.get(to+'/'+id):oldRow.url&&byURL.get(to+'/'+address3151(oldRow.url));
   if(!x)continue;
   if(oldRow.group313)x.group313=oldRow.group313;
   x.keys3151.push(linkKey313(oldRow));
   x.alias3151+=' '+[oldRow.name,oldRow.url].join(' ');
   v.splice(v.indexOf(oldRow),1)
 }
 v.push(...rows)
}
function match3151(list,k){return list.find(t=>linkKey313(t)===k||t.keys3151?.includes(k))}
async function linked3151(list,k){
 const hit=match3151(list,k)||resolveLink(k);
 if(hit)return hit;
 const m=/^(official315|site313)\/([^/]+)\/([a-f0-9]{32})$/.exec(k);
 if(!m)return;
 const to=m[2]==='self'?'':m[2];
 if(!devices311().some(([x])=>x===to))return;
 try{
   const r=await query311(to,{mode:'resolve3151',id:m[3]});
   return {key:k,site:r.site,name:r.title,url:r.url,official315:r,to313:to}
 }catch{}
}
async function openEndpoint3151(t){
 if(t.ds313)return chat312({to:t.id,key:t.source},t.s);
 if(t.site){
   if(t.official315)return readChat311(t.official315,t.to313);
   if(t.group313)return openWeb315(t.group313);
   if(t.existing&&privateLocal())return readChat311(await query311('',{mode:'lookup',url:t.url}),'');
   return sitePage(t)
 }
 const c=await open313(t);if(c)enterThread(c.id,c.cid)
}
function officialTargets3151(){
 const all=direct396().filter(x=>!x.r.newOnly397);
 const index=new Map(all.map(t=>[directKey396(t.r,t.id),t]));
 const aliases=new Map();
 for(const w of book.web.filter(w=>w.existing)){
   const key=address3151(w.url);
   aliases.set(key,[aliases.get(key),w.name].filter(Boolean).join(' '))
 }
 for(const t of all)t.alias3151=aliases.get(address3151(t.r.url));
 for(const x of rows315()){
   const r=x.official315,to=x.to313;
   const old=[r.id,...r.aliases3151||[]].map(id=>index.get(directKey396({id},to))).find(Boolean);
   if(old){
     old.alias3151=[old.alias3151,r.title,r.url].filter(Boolean).join(' ');
     old.indexID3151=r.id;
     continue
   }
   const off=!to&&routes36.some(v=>(v.id===r.id||r.aliases3151?.includes(v.id))&&!v.enabled);
   const reason=to&&!(roomOf(to)?.mine316&&roomOf(to)?.official311)?'仅可查看':off?'已停用':'';
   all.push({route396:r.id,id:to,r:{...r,adhoc3151:true,model:'',effort:'',pref396:'current'},reason3151:reason,
     alias3151:aliases.get(address3151(r.url)),group:'网页',icon:r.site,brief:r.site,name:r.title,
     detail:[place(to),r.site,reason||(!r.online?'浏览器离线':'首次发送时连接')].join(' · ')})
 }
 return all
}
function webTargets3151(){
 return [...officialTargets3151().filter(t=>!t.reason3151),...direct396().filter(t=>t.r.newOnly397)]
}
function targetFor3151(x,choices=officialTargets3151()){
 const id=x.official315?.id||x.group313?.r.id;
 const pool=choices.filter(t=>t.id===(x.to313||''));
 if(id)return pool.find(t=>t.r.id===id||t.indexID3151===id);
 const m=pool.filter(t=>t.r.url&&address3151(t.r.url)===address3151(x.url));
 if(m.length===1)return m[0]
}
async function destination3151(x){
 let t=targetFor3151(x);
 if(!t&&x.url&&!x.to313&&privateLocal()){
   const r=x.official315||await query311('',{mode:'lookup',url:x.url});
   rememberSite3151(r,'');t=targetFor3151({...x,official315:r})
 }
 if(!t||t.reason3151)throw Error(x.to313?'请在对方电脑的官网连接设置中允许这台设备发送。':'请在「官网连接」中启用这段对话。');
 return t
}
function rememberSite3151(r,to){
 const slot=scopes315(to||'self',r.site)[0];ensure3(slot,'REVOKED');
 slot.items=[r,...slot.items.filter(x=>x.id!==r.id&&!x.aliases3151?.includes(r.id)&&!r.aliases3151?.includes(x.id))];
 slot.total=slot.items.length
}
async function byURL3151(raw,anchor,kind='',device=''){
 const w=parsed3151(raw);
 ensure3(w&&(!kind||w.site===kind),'WEB_URL');
 const slots=scopes315(device|| (privateLocal()?'self':'*'),w.site);
 if(slots.length!==1)throw Error('PROFILE311');
 const {to,grant}=slots[0];
 const ok=()=>anchor.isConnected&&(!to||grant===roomOf(to)?.grant);
 let r=await query311(to,{mode:'lookup',url:w.url});
 if(!ok())throw Error('STALE');
 const {ticket}=await query311(to,{mode:'read',id:r.id,deep:false});
 await waitWeb311(to,ticket,ok);
 if(!ok())throw Error('STALE');
 const page=await query311(to,{mode:'page',id:r.id});
 if(!ok()||page.id!==r.id||address3151(page.url)!==address3151(w.url))throw Error('STALE');
 r={...r,title:page.title||r.title,online:true};
 rememberSite3151(r,to);
 return {site:w.site,key:'official315/'+(to||'self')+'/'+r.id,official315:r,to313:to,url:r.url,name:r.title,existing:true}
}
function chooseSite3151(s,key,label,entry){
 let option=Array.from(s.options).find(o=>o.value===key);
 if(!option){
   option=new Option(label,key);s.add(option);
   option.dataset.group315=entry.site;option.dataset.detail315=entry.url;option.dataset.url3151=entry.url
 }
 if(option.disabled)throw Error('REVOKED');
 s.value=key;s.dispatchEvent(new Event('input',{bubbles:true}));s.dispatchEvent(new Event('change',{bubbles:true}))
}

function manualRecord3151(c){
 panel('手动交接记录',d=>{
   const w=c.site,info=dim('这条记录没有后台任务。可查看原对话，选一条回复交给助手。');
   d.append(el('h2','',c.title),dim(w.site+' · '+statusTime(c.at)+' · 未在运行'),info);
   if(w.existing){
     if(devices311().length)d.append(btn('查看官网对话，选择回复',async()=>{
        const slots=scopes315(privateLocal()?'self':'*',w.site);
        if(slots.length!==1){info.textContent='请在原电脑上查看这段对话，或直接粘贴回复。';return}
        const to=slots[0].to;
        try{
          const r=await query311(to,{mode:'lookup',url:w.url});
          if(info.isConnected)readChat311(r,to,c)
        }catch(e){info.textContent=why311(e)}
     },'primary'));
     d.append(row(btn('打开原网址',()=>launch(w),'link'),btn('手动粘贴回复或添加文件',()=>returnPage(c),'link')))
   }else d.append(btn('粘贴回复或添加文件',()=>returnPage(c),'primary'),btn('补上对话链接',()=>editSite(null,async site=>{
      ensure3(site.site===w.site&&site.existing,'WRONG_WEB');c.site={...site};await saveBook();ticket(c.id)
   }),'link'));
   const parts=el('details','',el('summary','','原问题和材料 · '+(c.itemsOut?.length||0)+' 份'),el('p','reading',c.prompt||''));
   d.append(parts);
   parts.ontoggle=async()=>{
     if(!parts.open||parts.dataset.loaded)return;
     parts.dataset.loaded='1';
     try{
       const items=await validated3(await cache3(c.id)||[]);
       if(!items.length&&c.itemsOut?.length)parts.append(dim('未找到本机原件。'));
       for(const f of items)parts.append(fileLine(f),btn('保存 '+f.name,()=>downloadPart(f),'link tiny'));
       if(items.length>1)parts.append(btn('下载 ZIP',async()=>downloadPart(await part3('Mesh-'+c.id.slice(0,6)+'.zip',zipBytes(items)))));
       if(items.length)parts.append(btn('另选对话发送',()=>assign({text:c.prompt,items}),'link'))
     }catch(e){parts.append(dim(message(e)))}
   };
   ticketExtras31(c,d,d);
   const manage=el('details','',el('summary','','管理记录'));
   if(privateLocal()&&w.existing)manage.append(btn('文件接收设置',async()=>enter32(c,await cache3(c.id)||[],c.prompt),'link'));
   manage.append(btn('移除本机记录',()=>ask('移除交接记录','本机暂存的材料也会清除。官网对话会保留。','移除',async()=>{
     await forgetCache(c.id);await forgetCache(c.back);book.cases=book.cases.filter(x=>x.id!==c.id);await saveBook();clearBridge();close();render()
   }),'link'));d.append(manage)
 })
}

function targetPicker3151(loop,preferred,prior,note){
     const targets=officialTargets3151().filter(x=>!loop||!x.id);
     const fresh=freshTargets397().filter(x=>(!loop||!x.id)).map(x=>({...x,fresh315:true}));
     const targetKey=t=>(t.fresh315?'fresh/':'')+directKey396(t.r,t.id);
     targets.unshift(...fresh);
     const format=t=>[t.r.site,t.fresh315?'新对话':t.r.title,place(t.id),t.reason3151||(!t.r.online?'浏览器离线':'')].filter(Boolean).join(' · ');
     const preset=preferred&&targetFor3151(preferred,targets.filter(x=>!x.fresh315));
     const chosen=prior||(preset&&!preset.reason3151?targetKey(preset):'');
     const b=findSelect315(select([['','选择官网对话'],...targets.map(t=>[targetKey(t),format(t)])],chosen),[null,...targets]);
     b.lookup3151=async raw=>{
       const entry=await byURL3151(raw,b);
       const t=targetFor3151(entry);
       if(!t||t.reason3151)throw Error('请在对应电脑启用这段对话的发送权限。');
       return ()=>{
         if(!targets.some(x=>targetKey(x)===targetKey(t)))targets.push(t);
         chooseSite3151(b,targetKey(t),format(t),entry);
         note.textContent='已选中 '+t.r.title
       }
     };
     return {picker:b,selected:()=>targets.find(t=>targetKey(t)===b.value),targets}
}
