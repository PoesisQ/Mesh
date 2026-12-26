'use strict';
let store36={rows:[],projects:[],loading:true,errors:{}},routes36=[],time36=0,load36=null,tab36='最近',device36='',timer36,query36='',page36=10;
const companion36=()=>connection38();
const ico36={
 home:'M3 10 12 3l9 7v10H15v-7H9v7H3Z',chat:'M4 4h16v13H9l-5 4ZM8 9h8m-8 4h5',files:'M3 5h7l2 3h9v12H3Z',work:'M6 8a3 3 0 1 0 0-6 3 3 0 0 0 0 6Zm12 14a3 3 0 1 0 0-6 3 3 0 0 0 0 6ZM6 8v6q0 5 5 5h4M10 5h4q4 0 4 5v2m-3-3 3 3 3-3',net:'M9 6a3 3 0 1 1 6 0 3 3 0 0 1-6 0ZM2 18a3 3 0 1 1 6 0 3 3 0 0 1-6 0Zm14 0a3 3 0 1 1 6 0 3 3 0 0 1-6 0ZM8 18h8M7 15l4-6m2 0 4 6',
 settings:'M3 6h3m4 0h11M3 12h11m4 0h3M3 18h5m4 0h9M6 6a2 2 0 1 1 4 0 2 2 0 1 1-4 0Zm8 6a2 2 0 1 1 4 0 2 2 0 1 1-4 0Zm-6 6a2 2 0 1 1 4 0 2 2 0 1 1-4 0Z',
 pc:'M3 4h18v12H3ZM12 16v4M7 20h10',plus:'M12 4v16M4 12h16',arrow:'M5 12h14m-5-5 5 5-5 5',refresh:'M4 10a8 8 0 0 1 14-4l2 3m0-5v5h-5M20 14A8 8 0 0 1 6 18l-2-3m0 5v-5h5'
};
function icon36(k){
 const x=reviewIcon(ico36[k]?'link':k);x.className='icon36';
 if(ico36[k])x.querySelector('path').setAttribute('d',ico36[k]);return x
}
function action36(k,s,fn,cls='soft36'){
 const x=btn('',fn,cls);x.append(icon36(k),el('span','',s));return x
}
function header36(){
 if($('#tabs .icon36'))return;
 for(const b of document.querySelectorAll('#tabs button'))b.prepend(icon36(b.dataset.view));
 $('#settings').replaceChildren(icon36('settings'));
 Object.assign(errors,{PROVIDER_OFFLINE:'原生助手没有返回消息，请重新打开这段对话。',FOLDER_MOVED:'原文件夹已移走，打开对话选择新位置。',ACTIVE_ELSEWHERE:'原客户端仍在处理，可以选择结束后接手。',WINDOW_COMPOSE:'原窗口未发送。请核对草稿，或直接在工作台继续。',WINDOW_DRAFT:'原窗口已有草稿，未改动。',WINDOW_STALE:'原窗口已切换，请打开正在运行的对话。',UNCONFIRMED:'没有收到停止回执。请核对原对话。',INSTALL_ONLY:'请从已安装的 Mesh 工作台打开。'})
}
async function index36(force=false){
 if(!privateLocal())return store36;
 if(load36)return load36;
 if(!force&&Date.now()-time36<1800)return store36;
 load36=Promise.all([api({op:'catalog36',refresh:force}),api({op:'automation',cmd:'list'}).catch(()=>({routes:[]})),index3102().catch(()=>{})]).then(([v,w])=>{
    store36=v;routes36=w.routes;time36=Date.now();return v
 }).finally(()=>{load36=null});
 return load36
}
function item36(r){
 const name=project394(r)||r.path.split(/[\\/]/).filter(Boolean).pop()||'未记录目录';
 const item=listItem(label[r.p],r.title||name,name+' · '+label[r.p]+(r.origin==='cli'?' CLI':r.origin==='desktop'?' 桌面':''),async()=>{
    const source=item.querySelector('.subline'),old=source.textContent,from=view,layer=current;
    item.setAttribute('aria-busy','true');source.textContent='正在读取消息…';
    try{
      const cid=await api({op:'open36',key:r.key});time36=0;await update(true);
      if(view===from&&layer===current)enterThread('',cid)
    }finally{item.removeAttribute('aria-busy');source.textContent=old}
 },el('span',r.active?'isLive36':'endTag',r.active?'运行中':r.archived?'已归档':date36(r.at)));
 item.title=r.path;return columns392(item,name,label[r.p]+(r.origin==='cli'?' CLI':r.origin==='desktop'?' 桌面':''))
}
function date36(t){
 if(!t)return '';
 const a=new Date(t*1000);return a.toDateString()===new Date().toDateString()?when(t):(a.getMonth()+1)+'月'+a.getDate()+'日'
}
function project36(v){
 panel(v.name,d=>{
    const roots=v.roots||[v.path];
    const where=roots.length>1?select(roots.map(path=>[path,path]),v.path):null;
    if(where)where.setAttribute('aria-label','新对话的工作目录');
    d.append(where||dim(v.path));
    const bar=row();
    for(const p of Object.keys(state.me.engines))if(state.me.engines[p]?.length)bar.append(btn('新建 '+label[p],()=>writeTurn({id:'',p,path:where?.value||v.path},true)));
    d.append(bar);
    const rows=store36.rows.filter(r=>!r.archived&&(v.group394?r.group394===v.group394:!r.group394&&r.path.toLowerCase()===v.path.toLowerCase()));
    for(const r of rows)d.append(item36(r));if(!rows.length)d.append(empty('这个项目还没有对话。'))
 })
}
function projects36(q){
 const norm=s=>s.toLowerCase();
 return store36.projects.filter(v=>norm([v.name,v.path,...(v.roots||[])].join(' ')).includes(norm(q))).sort((a,b)=>b.active-a.active||b.count-a.count||a.name.localeCompare(b.name)).map(v=>{
    const x=listItem('link',v.name,v.path,()=>project36(v),el('span',v.active?'isLive36':'endTag',v.active?v.active+' 个运行中':v.count+' 段对话'));
    x.firstElementChild.replaceWith(icon36('files'));return x
 })
}
async function library36(p='',folders=!p){
 await index36();
 panel(p?label[p]:'所有项目',d=>{
    const q=input(folders?'搜索项目名称或路径':'搜索项目或对话'),out=div();q.type='search';
    const tools=row(btn(folders?'按对话查看':'按项目查看',()=>library36('',!folders)),action36('refresh','重新扫描',async()=>{await index36(true);draw()}));
    if(p)tools.prepend(btn('新对话',()=>newThread('',p),'primary'));
    const draw=()=>{
       let term=q.value.trim().toLowerCase();
       const items=folders?projects36(term):store36.rows.filter(r=>!r.archived&&(!p||r.p===p)&&[r.title,r.path,r.project].join(' ').toLowerCase().includes(term)).map(item36);
       out.replaceChildren(dim(items.length+(folders?' 个项目':' 段对话')),...items);
       if(!items.length)out.append(dim(store36.loading?'正在读取原生目录…':'没有匹配的记录。'));
       const issues=Object.keys(store36.errors);
       if(issues.length)out.append(dim(issues.map(k=>({codex:'Codex',cli:'Antigravity CLI',desktop:'Antigravity 桌面',folders:'项目目录'}[k])).join('、')+' 暂时无法读取。'))
    };
    q.oninput=draw;d.append(q,tools,out);draw();
    if(store36.loading){const handle=setInterval(()=>{if(!store36.loading)return;index36().then(()=>{if(out.isConnected)draw()}).catch(()=>{})},2300);clean.push(()=>clearInterval(handle))}
 })
}
async function settings36(){
 const cfg=await api({op:'account36'});
 let probe=null;
 if(cfg.registered.includes('codex'))probe=await api({op:'trust36'}).catch(()=>null);
 panel('自动接入',d=>{
   d.append(head('这台电脑'),dim('点开对话时读取消息。在「连接」里设置共享。'));
   for(const p of ['codex','agy'])d.append(bar(el('b','',label[p]),badge(cfg.issues[p]|| (cfg.registered.includes(p)?'已登记':'未登记'))));
   if(probe)d.append(dim(probe.trusted===probe.expected?'Codex 已信任全部 '+probe.trusted+' 个运行通知。':'在 Codex 里输入 /hooks，核对 Mesh-Hook.exe（旧版为 FAM-Hook.exe） 后信任一次。'));
   d.append(dim('在工作台显示运行中的对话。'),btn(cfg.enabled?'关闭运行通知':'开启运行通知',async()=>{await api({op:'account36',enable:!cfg.enabled});close();await settings36()}));
   d.append(dim('找不到旧窗口里的任务？'),btn('查找已打开的窗口',async()=>{const count=await api({op:'windows36'});await update(true);tip(count?'找到 '+count+' 个运行中的窗口':'没有找到正在执行的任务')}));
   if(cfg.excluded.length)for(const x of cfg.excluded){
      const [p,cwd]=x.split('|');d.append(listItem('file',cwd,'已排除，点此恢复',()=>act({op:'hooks35',p,cwd,enable:true},'已恢复')))
   }
   d.append(btn('刷新项目',async()=>{await index36(true);await library36()}),btn('执行设置',()=>owner34Page()))
 })
}
function site36(name){return browse3102(name)}
// The home screen also renders on incoming jobs and catalog sync. Keep the
// pressed DOM node alive through pointerup (including before the first move).
let held3152=null;
function delayMap3152(){
 if(!held3152)return false;
 held3152.dirty=true;return true
}
function wire36(points,graph){
 const svg=graph.querySelector('svg'),ns=svg.namespaceURI;
 let start,wire,layer;
 function hit(e){
   const margin=e.pointerType==='touch'?15:9;
   let nearest,distance=margin+.001;
   for(const p of points){
     const r=p.getBoundingClientRect();
     const gap=Math.hypot(Math.max(r.left-e.clientX,0,e.clientX-r.right),Math.max(r.top-e.clientY,0,e.clientY-r.bottom));
     if(gap<distance){distance=gap;nearest=p}
   }
   return nearest
 }
 function stopClick(id){
   // A drag may synthesize a click on the source, destination or common ancestor.
   // Never consume keyboard activation or the next real press.
   const guard=new AbortController(),opt={signal:guard.signal,capture:true};
   const done=()=>guard.abort();
   window.addEventListener('pointerdown',done,opt);
   window.addEventListener('click',e=>{
     if(!e.detail||(e.pointerId>0&&e.pointerId!==id))return;
     e.preventDefault();e.stopImmediatePropagation();done()
   },opt);
   setTimeout(done,600)
 }
 function clear(flush=true,block=false){
   const s=start;if(!s)return;
   start=null;if(held3152===s)held3152=null;
   s.control.abort();
   if(block)stopClick(s.id);
   if(s.el.hasPointerCapture(s.id))s.el.releasePointerCapture(s.id);
   layer?.remove();layer=wire=null;delete graph.dataset.drag;delete graph.dataset.hold3152;
   for(const p of points)p.classList.remove('target36','source313');
   if(flush&&s.dirty)requestAnimationFrame(()=>{if(view==='home'&&graph.isConnected)render()})
 }
 const make=(tag,cls)=>{const n=document.createElementNS(ns,tag);n.setAttribute('class',cls);wire.append(n);return n};
 function move(e){
   if(!start||start.id!==e.pointerId)return;
   if(e.type==='pointermove'&&e.pointerType==='mouse'&&!(e.buttons&1)){clear();return}
   start.last=e;
   if(!wire&&Math.hypot(e.clientX-start.x,e.clientY-start.y)<8)return;
   if(!wire){
     graph.dataset.drag='1';start.el.classList.add('source313');
     // ResizeObserver and the device image redraw only the static SVG.
     layer=svg.cloneNode(false);svg.after(layer);
     wire=document.createElementNS(ns,'g');wire.setAttribute('class','wire313');layer.append(wire);
     make('path','track313');make('path','bow313');make('circle','port313');make('circle','port313')
   }
   const hover=hit(e),z=hover===start.el?null:hover;
   for(const p of points)p.classList.toggle('target36',p===z);
   const r=graph.getBoundingClientRect(),narrow=matchMedia('(max-width:700px)').matches;
   const frame=parseFloat(getComputedStyle(graph).getPropertyValue('--frame313'))||0;
   const anchor=p=>{
     const t=p.getBoundingClientRect(),upper=t.top-r.top<r.height/2;
     return [t.left-r.left+t.width/2,(upper?t.bottom+frame:t.top-frame)-r.top,upper]
   };
   const [a,b,up]=anchor(start.el);
   let [x,y,upper]=z?anchor(z):[Math.max(6,Math.min(r.width-6,e.clientX-r.left)),Math.max(6,Math.min(r.height-6,e.clientY-r.top)),e.clientY-r.top<r.height/2];
   // A short loose end at the source keeps the grab visible without a self-loop.
   if(hover===start.el){
     x=a+Math.max(-14,Math.min(14,(x-a)*.4));y=b+(up?16:-16)
   }
   const gap=Math.abs(a-x);
   let path;
   if(!z&&gap<24&&Math.abs(y-b)<28){
     path='M'+a+' '+b+' L'+x+' '+y
   }else if(!narrow||up===upper){
     const sign=up?1:-1,rise=(narrow?20:28)+Math.min(narrow?5:22,gap*.035);
     const bend=up?Math.max(b,y)+rise:Math.min(b,y)-rise;
     path='M'+a+' '+b+' C'+a+' '+bend+' '+x+' '+bend+' '+x+' '+y
   }else{
     const ax=up?a:x,ay=up?b:y,bx=up?x:a,by=up?y:b;
     const side=bx<r.width*.5?1:-1,rail=side>0?r.width*.22:r.width*.78;
     const turn=rail>ax?1:-1;
     if(Math.abs(ax-bx)<r.width*.25){
       const mid=(ay+by)/2;
       path='M'+ax+' '+ay+' C'+ax+' '+mid+' '+bx+' '+mid+' '+bx+' '+by
     }else{
       const lift=ay+13;
       path='M'+ax+' '+ay+' Q'+ax+' '+lift+' '+(ax+turn*15)+' '+lift+
        ' H'+(rail-turn*16)+' Q'+rail+' '+lift+' '+rail+' '+(lift+18)+
        ' C'+rail+' '+(by-28)+' '+bx+' '+(by-32)+' '+bx+' '+by
     }
   }
   for(const p of wire.querySelectorAll('path'))p.setAttribute('d',path);
   [[a,b],[x,y]].forEach(([cx,cy],i)=>{const p=wire.children[2+i];p.setAttribute('cx',cx);p.setAttribute('cy',cy);p.setAttribute('r',z?4.5:3.5)})
 }
 for(const el of points){
   el.addEventListener('dragstart',e=>e.preventDefault());
   el.addEventListener('contextmenu',e=>{if(start)e.preventDefault()});
   el.addEventListener('pointerdown',e=>{
     if(!e.isPrimary||e.button!==0||held3152)return;
     const control=new AbortController(),id=e.pointerId;
     start=held3152={id,x:e.clientX,y:e.clientY,el,control,dirty:false};
     graph.dataset.hold3152='1';
     const opts={capture:true,signal:control.signal};
     const cancel=()=>clear(true,true);
     // Continue tracking the same pointer after capture loss. A second finger or
     // another device's cancel event cannot terminate this gesture.
     window.addEventListener('pointermove',move,opts);
     window.addEventListener('pointerup',ev=>{
       if(ev.pointerId!==id)return;
       move(ev); // A quick flick can have no intermediate move events.
       const dest=wire&&hit(ev);
       // WebView can omit the compatibility click after a previous swipe.
       // Resolve a tap once on release and ignore just its delayed native click.
       const tap=!wire&&ev.pointerType==='touch'&&!start.multi;
       clear(true,!!wire||ev.pointerType==='touch');
       if(dest&&dest!==el)linkEditor(null,dest.dataset.app,el.dataset.app);
       else if(tap)el.click()
     },opts);
     window.addEventListener('pointercancel',ev=>{if(ev.pointerId===id)cancel()},opts);
     window.addEventListener('pointerdown',ev=>{if(ev.isPrimary&&ev.pointerType===e.pointerType)clear();else if(start)start.multi=true},opts);
     window.addEventListener('blur',cancel,{signal:control.signal});
     window.addEventListener('pagehide',cancel,opts);
     window.addEventListener('keydown',ev=>{if(ev.key==='Escape')cancel()},opts);
     document.addEventListener('visibilitychange',()=>{if(document.hidden)cancel()},opts);
     try{el.setPointerCapture(id)}catch{} // Window listeners remain active.
   });
 }
 return {dispose:()=>clear(false),layout:()=>{if(start?.last)move(start.last)}}
}
function map36(){
 const stage=el('section','map36');stage.setAttribute('aria-label','设备与服务');
 const native=privateLocal()&&!device36,available=peers().filter(d=>d.peer.index392||d.peer.browse34||d.peer.chats.length);
 const peer=device36?lookup(device36):!privateLocal()&&available.length===1?available[0]:null;
 const mid=btn('',()=>peer?device(peer.id):viewTo('net'),'hub36'),img=el('img');img.src='/icon192.png';img.alt='';
 const title=peer?.name||state.name||'我的设备';mid.append(img,el('b','',title),el('small','',peer?states[peer.state]:state.live?'已联网':'本机'));mid.title=title;
 const graph=el('div','canvas36');graph.append(mid);
 const lines=document.createElementNS('http://www.w3.org/2000/svg','svg');
 lines.setAttribute('aria-hidden','true');lines.setAttribute('preserveAspectRatio','none');
 graph.prepend(lines);
 const points=[];
 const tasks312=peer?.peer?.pending312||(!peer?state.pending312:0)||0;
 const host313=peer?.id||device36||'';
 const endpoints=[['codex','Codex'],['agy','Antigravity'],['web','ChatGPT'],['web','Gemini'],['dsh','DSH']];
 for(const [i,[p,label36]] of endpoints.entries()){
   const web=p==='web',rs=direct396().filter(t=>t.r.site===label36&&(!device36||device36===t.id)).map(t=>({...t.r,enabled:true}));
   const rows=native?[...store36.rows.filter(r=>!r.archived&&r.p===p),...allThreads().filter(t=>!t.id&&t.chat.provider===p&&!store36.rows.some(r=>t.cid===r.cid))]:allThreads().filter(t=>!meta394(t)?.archived&&t.id===(device36||t.id)&&t.chat.provider===p);
   if(!native)rows.push(...remoteRows392().filter(r=>(!device36||r.peer392===device36)&&(r.p===p||r.p==='route'&&p==='codex')));
   let busy=rows.filter(live315).length;
   const ds=p==='dsh',available313=devices313(host313),known=available313.flatMap(([id])=>entries313(id));
   const online=ds?known.length>0||available313.some(([id])=>cache313.get(id)?.hosts.length):web?rs.some(r=>r.online&&r.enabled):rows.length>0||!!roomOf(device36||'')?.engines?.[p]?.length;
   let sub=web?(online?'已连接':rs.length?'未在线':book.web.some(x=>x.site===label36)?'已收藏':'查看对话'):busy?busy+' 个运行中':rows.length?rows.length+' 段对话':online?'新对话':store36.loading&&native?'正在查找':'查看对话';
   if(ds)sub=tasks312?tasks312+' 个待办':known.some(t=>t.s.running)?'运行中':known.length?known.length+' 段对话':available313.length?'查看对话':'未连接';
   const x=btn('',()=>directoryFor(host313||(privateLocal()?'self':'*'),label36),'point36 p'+i+(online?' online36':''));
   x.dataset.app=label36;x.title='点开对话，或拖到另一端连线';x.append(icon36(label36),el('span','',el('b','',label36),el('small','',sub)));graph.append(x);points.push(x);
 }
 function layout(){
    const rect=graph.getBoundingClientRect();if(!rect.width)return;
    const center=x=>{let a=x.getBoundingClientRect();return [a.left-rect.left+a.width/2,a.top-rect.top+a.height/2]};
    lines.replaceChildren();
    function mark(tag,attr){const el=document.createElementNS(lines.namespaceURI,tag);for(let k in attr)el.setAttribute(k,attr[k]);lines.append(el);return el}
    points.forEach((point,i)=>{
      const el=point.getBoundingClientRect(),hub=mid.getBoundingClientRect();
      const [a,b]=center(point),[cx,cy]=center(mid);
      const top=b<cy,small=matchMedia('(max-width:700px)').matches;
      const start=b+(top?1:-1)*el.height/2;
      const end=small?(top?center(img)[1]-img.clientHeight*.39:center(img)[1]+8):cy-hub.height*.43;
      const finish=small&&!top?cx+Math.sign(a-cx)*25:cx+(a-cx)*(small ? .14 : .042);
      const hinge=start+(end-start)*(small&&!top ? .78 : .5);
      const d=small&&!top?'M'+a+' '+start+' C'+a+' '+end+' '+(cx+(a-cx)*.85)+' '+end+' '+finish+' '+end:'M'+a+' '+start+' C'+a+' '+hinge+' '+finish+' '+hinge+' '+finish+' '+end;
      const path=mark('path',{d,class:point.classList.contains('online36')?'full36':'free36'});
      const pos=path.getPointAtLength(path.getTotalLength()*.41);mark('circle',{cx:pos.x,cy:pos.y,r:3,class:'pin36'})
    });
    gesture.layout()
 }
 const gesture=wire36(points,graph);
 const observer=new ResizeObserver(layout);observer.observe(graph);img.onload=layout;
 points.forEach((x,i)=>{
    const light=on=>{lines.querySelectorAll('path')[i]?.classList.toggle('lit37',on);lines.querySelectorAll('circle')[i]?.classList.toggle('lit37',on)};
    for(const event of ['pointerenter','focus'])x.addEventListener(event,()=>light(true));
    for(const event of ['pointerleave','blur'])x.addEventListener(event,()=>light(false))
 });
 const foot=el('div','foot36');
 const devices=state.contacts.filter(c=>c.state!=='blocked');
 if(devices.length){
    let pick=select([['',state.name],...devices.map(c=>[c.id,c.name])],device36);pick.onchange=()=>{device36=pick.value;home36()};foot.append(pick)
 }else foot.append(action36('pc',native?'添加设备':'我的设备',()=>native?connection38():viewTo('net'),'plain36'));
 if(devices313(host313).length)foot.append(btn('用量',()=>usage313(host313),'plain36'));
 foot.append(action36('link','连接对话',()=>linkEditor(),'plain36'));
 stage.append(graph,foot);stage.clean36=()=>{observer.disconnect();img.onload=null;gesture.dispose()};return stage
}
function reveal37(node){
 if(node?.animate&&!matchMedia('(prefers-reduced-motion: reduce)').matches)node.animate([{opacity:.48,transform:'translateY(5px)'},{opacity:1,transform:'none'}],{duration:200,easing:'cubic-bezier(.2,.72,.2,1)'})
}
function home36(){
 if(delayMap3152())return;
 main.querySelector('.map36')?.clean36?.();
 header36();clearTimeout(timer36);
 if(device36&&!lookup(device36))device36='';
 const q=input(matchMedia('(max-width:370px)').matches?'搜索对话、文件':'搜索项目、对话和文件',query36);q.type='search';
 const ask=btn('问 Mesh',()=>pilot317.open(),'ask317');
 const search=el('div','query36',icon36('search'),q,el('kbd','','Ctrl K'),ask);
 const top=el('div','top36',el('div','mast37',el('h1','','Workspace')),search,action36('plus','新对话',()=>newThread(),'primary'));
 let area=div(),alerts=el('div','homeAlerts395'),display=div(),tabs=el('div','tabs36');
 const content=el('section','content36',tabs,display);
 const extra=el('div','extra36');
 if(state.history.length)extra.append(btn('最近动态',activity,'link'));
 const stopped=div();alerts.append(stopped);pilot317.resume(alerts);
 main.replaceChildren(top,area,alerts,content,extra);alerts3102(stopped);
 for(const r of newReplies31().slice(0,3))alerts.append(replyItem31(r));
 for(const j of book.runs.filter(x=>!x.archived&&finished31(x)<x.targets.length).slice(0,2))alerts.append(runItem(j));
 function fill(){
   const query=q.value.toLowerCase().trim();query36=q.value;
   tabs.replaceChildren();
   const threads=allThreads(),mapped=new Set(threads.filter(x=>!x.id).map(t=>t.cid));
   const native=[...(privateLocal()?store36.rows.filter(r=>!mapped.has(r.cid)):[]),...remoteRows392()];
   const remoteProjects=new Map(peers().flatMap(c=>(c.peer.index392?.rows||[]).map(r=>[identity3(c.id,r.cid),r.project])));
   const trial=t=>/\\F(?:3\d{2}|[23]\d*)\\\.runtime\\/i.test((t.path||t.chat?.execution?.cwd||'').replaceAll('/','\\'));
   const candidates=[...native,...threads].filter(t=>!meta394(t)?.archived).sort((a,b)=>((!query&&tab36==='最近')?Number(trial(a))-Number(trial(b)):0)||(b.at||0)-(a.at||0));
   const active=t=>t.active||t.chat?.running||t.chat?.execution?.external;
   const names=privateLocal()?['最近','项目','运行中']:['最近','运行中'];
   if(!names.includes(tab36))tab36='最近';
   for(const name of names){
      let count=name==='运行中'?candidates.filter(active).length:0;
      let x=btn(name+(count?' '+count:''),()=>{if(tab36===name)return;tab36=name;page36=10;tabs.classList.add('transition37');fill();setTimeout(()=>tabs.classList.remove('transition37'),245);reveal37(display);tabs.querySelector('.active36')?.focus({preventScroll:true})},tab36===name?'active36':'');
      x.setAttribute('aria-pressed',String(tab36===name));tabs.append(x)
   }
   tabs.append(btn('查看全部',()=>tab36==='项目'?library36():directoryFor(device36||'*',tab36==='运行中'?'运行中':'全部',q.value),'all36'));
   const matches=t=>[t.title,t.agent,t.device,t.path,project394(meta394(t)),t.chat?.execution?.cwd,remoteProjects.get(t.key),t.chat?.model,t.p&&label[t.p]].join(' ').toLowerCase().includes(query);
   let list=[];
   if(tab36==='项目')list=projects36(query);
   else{
      const visible=candidates.filter(t=>(tab36!=='运行中'||active(t))&&matches(t)&&(!device36||(t.peer392||t.id)===device36));
      list=visible.slice(0,page36).map(t=>t.chat?item3(t):t.peer392?remoteItem392(t):item36(t));
      if(visible.length>page36)list.push(btn('更多对话',()=>{page36+=15;fill()},'link'));
      if(query&&tab36==='最近'){
        for(const f of state.files.filter(f=>f.name.toLowerCase().includes(query)).slice(0,6))list.push(listItem('file',f.name,size(f.size),()=>fileView(f.id)));
        list.push(btn('搜索正文和网页',()=>directoryFor('*','全部',q.value),'link'))
      }
   }
   display.replaceChildren(...list);
   if(!list.length&&state.pocket&&tab36==='最近')display.append(directoryEmpty392(device36||'*',query,'全部'));
   else if(!list.length)display.append(dim(query?'没有匹配的结果。':tab36==='运行中'?'现在没有运行中的对话。':store36.loading&&privateLocal()?'正在读取项目…':'点上方的助手，或新建一段对话。'))
 }
 function redraw(){
   if(delayMap3152()||display.querySelector('[aria-busy]'))return;
   let remembered=tabs.contains(document.activeElement);
   area.firstElementChild?.clean36?.();area.replaceChildren(map36());alerts3102(stopped);fill();
   if(remembered)tabs.querySelector('.active36')?.focus({preventScroll:true})
 }
 openSearch315(q);
 const open=book.cases.filter(c=>activeCase3151(c)&&!c.parent&&!c.run);
 if(open.length)alerts.append(listItem('link',open[0].title,statuses[open[0].phase],()=>ticket(open[0].id)));
 if(state.fault)alerts.append(dim(message(state.fault)));
 for(const c of state.contacts.filter(c=>['confirm','pending'].includes(c.state)))alerts.append(listItem('link',c.name,states[c.state],()=>device(c.id)));
 for(const f of state.files.filter(f=>isCaseFile(f)&&f.direction==='in').filter(x=>!book.cases.some(c=>c.parcel===x.sha)).slice(0,3))alerts.append(listItem('link','接着交给网页',f.name+' · '+size(f.size),()=>readCaseFile(f)));
 if(chainJob)alerts.append(entry('→',chainJob.title,chainJob.phase,progressView));
 redraw();
 async function sync(){
   if(!top.isConnected||!privateLocal())return;
   try{await index36();if(top.isConnected&&!document.hidden&&!area.contains(document.activeElement))redraw()}catch{}
   if(top.isConnected)timer36=setTimeout(sync,store36.loading?2100:5500)
 }
 sync()
}
