'use strict';
// Bookmarks contain a message fingerprint and geometry only. The encrypted
// device store follows the desktop across changes of its local HTTP port.
const markers321=new Map(),writes321=new Map();
async function markerId321(key){
 return (await digest3(new TextEncoder().encode('mesh/reading321/'+key))).slice(0,32)
}
async function recall321(key){
 if(markers321.has(key))return markers321.get(key);
 try{
  const value=await cache3(await markerId321(key));
  return markers321.has(key)?markers321.get(key):value?.row?value:null
 }catch{return null}
}
function mark321(key,value,now=false){
 const prev=writes321.get(key)||{};
 markers321.set(key,value);
 clearTimeout(prev.timer);
 const write=()=>{
  prev.timer=0;
  prev.promise=Promise.resolve(prev.promise).catch(()=>{}).then(async()=>{
   const id=await markerId321(key);
   if(value)await cache3(id,value);else await forgetCache(id)
  }).catch(()=>{}).finally(()=>{if(!prev.timer&&prev===writes321.get(key)&&value===markers321.get(key))writes321.delete(key)})
 };
 writes321.set(key,prev);
 if(now)write();else prev.timer=setTimeout(write,340)
}
// Cold Android/WebView restarts lose the DOM. Keep only a device-local
// route in the same encrypted store as the position. Never replay an action.
const route321='@last-view';
let moved321=false;
function rememberView321(layer){
 if(!state?.pocket)return;
 moved321=true;
 const page=layer|| (view==='thread'&&threadKey?{row:view,id:threadKey.id,cid:threadKey.cid,from:lastView}:view==='home'?null:{row:view});
 mark321(route321,page,true)
}
function rememberLayer321(route){
 if(!state?.pocket)return;
 rememberView321(route);
 clean.push(()=>rememberView321())
}
async function restoreView321(){
 if(!state.pocket||view!=='home'||modal.open)return;
 const untouched=()=>{moved321=true};
 const guard=new AbortController();
 for(const type of ['pointerdown','keydown','wheel'])document.addEventListener(type,untouched,{capture:true,signal:guard.signal});
 const valid=()=>!moved321&&view==='home'&&!modal.open;
 try{
  const page=await recall321(route321);
  if(!page||!valid())return;
  const tabs=['home','chat','net','work','files'];
  if(tabs.includes(page.row)){viewTo(page.row);return}
  // Wait for the actual peer, including paginated directory entries. A tap
  // during reconnect cancels restoration so it can never displace the user.
  for(let tries=0;valid()&&tries<100;tries++){
   const peer=lookup(page.id)?.peer;
   if(peer?.grant){
    if(page.row==='thread'){
     let t=getThread(page.id,page.cid);
     if(!t){
      const entry=remoteRows392().find(r=>r.peer392===page.id&&r.cid===page.cid);
      if(entry)t=await fetch392(entry)
     }
     if(t&&valid()){
      enterThread(page.id,t.cid);
      if(tabs.includes(page.from))lastView=page.from;
      return
     }
    }else if(page.row==='web'&&peer.official311){
     // Open the authorized reader copy only. Don't start a browser job.
     readChat311({...page.info,online:false},page.id,null,true);return
    }else if(page.row==='dsh'&&peer.dsh312){
     chat312({to:page.id,key:page.key,modern:page.modern},{id:page.sid,title:page.title});return
    }else return
   }
   await new Promise(resolve=>setTimeout(resolve,280))
  }
 }catch{/* An obsolete route must not block a normal launch. */}
 finally{guard.abort()}
}
const clip321=(x,n)=>Math.max(0,Math.min(n,x));
function ruler321(get,go){
 const ticks=el('div','ticks321'),tip=el('div','hint321'),rail=el('div','rail321',ticks,tip);
 rail.tabIndex=0;rail.role='slider';rail.setAttribute('aria-label','按提问跳转');rail.setAttribute('aria-orientation','vertical');rail.setAttribute('aria-valuemin','1');
 let drag=null,focus=0,current=0,frame=0,stamp='',hover=false;
 function paint(i,preview=false,position){
  const items=get(),last=items.length-1;
  rail.hidden=last<=0;
  if(last<=0)return;
  if(!preview)current=i;
  if(!preview&&(drag!=null||hover))return;
  focus=clip321(i,last);
  // Density follows the available height, never the number of questions.
  const pos=position??focus/last,y=pos*100;
  const step=rail.clientWidth<=34?8:11;
  const count=Math.max(2,Math.round((rail.clientHeight-26)/step));
  const tick=Math.round(pos*count),key=[tick,count].join('/');
  if(key!==stamp){
   stamp=key;
   if(ticks.childElementCount!==count+1)ticks.replaceChildren(...Array.from({length:count+1},()=>el('i')));
   for(let j=0;j<=count;j++){
    const span=ticks.children[j],d=Math.abs(tick-j);
    span.className=d===0?'here321':'';
    span.style.setProperty('--reach',String([1,.72,.49,.33][d]||.22))
   }
  }
  const item=items[focus];
  rail.setAttribute('aria-valuemax',last+1);
  rail.setAttribute('aria-valuenow',focus+1);
  rail.setAttribute('aria-valuetext',(focus+1)+' / '+items.length+' '+item.title);
  tip.hidden=!preview;
  if(preview){
   tip.replaceChildren(el('small','',(focus+1)+' / '+items.length+date321(item.at)),el('b','',item.title));
   tip.style.top='clamp(40px, '+y+'%, calc(100% - 40px))'
  }
 }
 function point(e){
  const rect=ticks.getBoundingClientRect();
  const y=clip321((e.clientY-rect.top)/Math.max(1,rect.height),1);
  hover=true;paint(Math.round(y*(get().length-1)),true,y)
 }
 function cancel(){
  hover=false;drag=null;rail.classList.remove('grab321');tip.hidden=true;paint(current)
 }
 rail.onpointerdown=e=>{
  if(!e.isPrimary||e.button||drag!=null)return;
  e.preventDefault();drag=e.pointerId;rail.setPointerCapture(drag);rail.classList.add('grab321');point(e)
 };
 rail.onpointermove=e=>{if(drag===e.pointerId||drag==null&&e.pointerType==='mouse')point(e)};
 rail.onpointerup=e=>{
  if(drag!==e.pointerId)return;
  point(e);const i=focus;cancel();go(i)
 };
 rail.onpointerleave=()=>{if(drag==null)cancel()};
 rail.onlostpointercapture=rail.onpointercancel=()=>{if(drag!=null)cancel()};
 rail.onkeydown=e=>{
  const n=get().length-1;
  const i={Home:0,End:n,ArrowUp:current-1,ArrowDown:current+1,PageDown:current+5,PageUp:current-5}[e.key];
  if(i!=null){e.preventDefault();go(clip321(i,n))}
 };
 rail.paint=i=>{cancelAnimationFrame(frame);frame=requestAnimationFrame(()=>paint(i))};
 if(window.ResizeObserver)new ResizeObserver(()=>{if(rail.isConnected)rail.paint(current)}).observe(rail);
 rail.hidden=tip.hidden=true;
 return rail
}
function date321(at){
 return at?' · '+new Date(at*1000).toLocaleString('zh-CN',{month:'numeric',day:'numeric',hour:'2-digit',minute:'2-digit'}):''
}
function toc321(items,active,go,total){
 panel('对话目录',d=>{
  const q=el('input','filter321'),list=el('div','items321');
  q.type='search';q.placeholder='搜索提问或回复标题';q.setAttribute('aria-label',q.placeholder);
  const info=dim(items.length+' 轮 · '+total+' 条消息');
  function draw(){
   let term=q.value.trim().toLowerCase(),limit=120,shown=0;
   list.replaceChildren();
   const matches=items.map((r,i)=>i).filter(i=>[items[i].title,items[i].query,i+1].join(' ').toLowerCase().includes(term));
   function more(){
    const start=shown;
    for(const i of matches.slice(start,start+limit)){
     const r=items[i],b=btn('',()=>{close();go(i)},'toc321');
     b.append(el('span','',String(i+1).padStart(2,'0')),el('div','',el('b','',r.title),el('small','',(r.size?r.size.toLocaleString()+' 字':'')+date321(r.at))));
     if(i===active)b.setAttribute('aria-current','true');
     list.append(b);shown++
    }
    if(matches.length>shown){const b=btn('继续显示',()=>{b.remove();more()},'link');list.append(b)}
   }
   more();
   if(!matches.length)list.append(dim('没有匹配的标题。'));
  }
  q.oninput=draw;
  d.append(bar(btn('最早',()=>{close();go(0)},'link'),info,btn('最新',()=>{close();go(items.length-1,true)},'link')),q,list);
  draw()
 })
}
// Navigation snaps to the question, even for multiple final answers.
function groups321(rows){
 const groups=[];
 rows.forEach(([key,role,title,at,size,heading],i)=>{
  if(role==='user'||!groups.length)groups.push({start:i,title,query:title,at,size:0});
  const g=groups.at(-1);
  if(heading&&role!=='user'&&!g.heading){g.title=title;g.heading=true}
  g.size+=size;g.end=i+1
 });
 return groups
}
function cursor321(list){
 const top=list.getBoundingClientRect().top+2,rows=[...list.querySelectorAll('[data-line321]')];
 const node=rows.find(r=>r.getBoundingClientRect().bottom>top)||rows.at(-1);
 if(!node)return null;
 const rect=node.getBoundingClientRect();
 return {row:node.dataset.line321,offset:top-rect.top,height:rect.height,width:list.clientWidth,expanded:!!node.querySelector('.fold39')&&!node.classList.contains('clamp39')}
}
function place321(list,mark){
 const node=[...list.querySelectorAll('[data-line321]')].find(r=>r.dataset.line321===mark?.row);
 if(!node)return false;
 if(mark.expanded&&node.classList.contains('clamp39')){node.classList.remove('clamp39');node.querySelector('.fold39').textContent='收起'}
 const rect=node.getBoundingClientRect();
 const y=mark.offset<=0||Math.abs(mark.width-list.clientWidth)<4?mark.offset:mark.offset*rect.height/Math.max(1,mark.height);
 list.scrollTop+=rect.top-list.getBoundingClientRect().top-2+y;
 return true
}
function leave321(){
 const reader=threadKey?.reader321;
 if(!reader)return;
 reader.save(true);reader.closed=true;reader.seq++;delete threadKey.reader321
}
addEventListener('pagehide',()=>threadKey?.reader321?.save(true));
document.addEventListener('visibilitychange',()=>{if(document.hidden)threadKey?.reader321?.save(true)});
function mount321(t,live,tools,gap,y){
 const remote=t.id&&roomOf(t.id);
 const eligible=!t.id||remote?.reading321;
 const c=t.chat,grant=remote?.grant;
 const stamp=[c.rev,c.updated,c.rows.length,c.rows.at(-1)?.text.length,!!c.running,!!c.execution?.external].join('/');
 let r=threadKey.reader321;
 if(r&&(!eligible||r.grant!==grant||r.key!==t.key)){leave321();r=null}
 if(!eligible||!r&&!(c.rows.length||c.limited||c.execution?.linked))return false;
 if(!r)r=threadKey.reader321=new Reader321(t,grant);
 r.attach(t,live,tools,stamp,gap,y);
 return true
}
class Reader321{
 constructor(t,grant){
  this.key=t.key;this.grant=grant;this.seq=0;this.groups=[];this.index=[];
  this.list=el('article','messages3 transcript321');
  this.list.tabIndex=0;this.list.setAttribute('aria-label','对话正文');
  this.rail=ruler321(()=>this.groups,i=>this.jump(i));
  this.directory=btn('读历史',()=>this.groups.length?toc321(this.groups,this.active,(i,end)=>this.jump(i,end),this.index.length):this.open(true),'link contents321');
  this.latest=btn('最新 ↓',()=>this.end(),'link latest321');
  this.latest.hidden=true;
  this.note=el('div','note321');this.note.hidden=true;this.note.role='status';
  this.frame=el('div','frame321',this.rail,this.note);
  this.list.onscroll=()=>this.scroll();
  let touch=0;
  this.list.addEventListener('touchstart',e=>{touch=e.touches[0].clientY},{passive:true});
  this.list.addEventListener('touchmove',e=>{
   if(touch&&this.list.scrollTop<=1&&e.touches[0].clientY>touch+24){touch=0;this.neighbor(-1)}
  },{passive:true});
  this.list.addEventListener('wheel',e=>{if(!this.busy&&e.deltaY<0&&this.list.scrollTop<2)this.neighbor(-1)},{passive:true});
  this.list.addEventListener('keydown',e=>{
   if(e.ctrlKey&&['Home','End'].includes(e.key)){
    e.preventDefault();e.key==='Home'?this.jump(0):this.end()
   }
  });
 }
 valid(seq=this.seq){return !this.closed&&this.seq===seq&&this.frame.isConnected&&view==='thread'&&threadKey?.reader321===this&&(!this.t.id||roomOf(this.t.id)?.grant===this.grant)}
 attach(t,live,tools,stamp,gap,y){
  this.t=t;this.live=live;
  const changed=this.stamp&&this.stamp!==stamp,first=!this.stamp;
  this.stamp=stamp;
  const restore=this.showing?y:null;
  if(this.frame.isConnected)live.remove();else live.replaceWith(this.frame);
  for(const node of this.frame.querySelectorAll(':scope > article'))if(node!==this.list)node.remove();
  if(!this.showing)this.frame.append(live);
  else if(!this.list.isConnected)this.frame.append(this.list);
  tools.prepend(this.directory,this.latest);
  if(this.showing){
   this.list.scrollTop=restore??this.lastY??0;
   this.rail.paint(this.active);
   this.latest.hidden=this.bottom()&&!changed&&!this.dirty;
  }else if(gap>90)live.scrollTop=y;
  else follow316(live);
  if(first)this.open();
  else if(changed){
   this.dirty=true;
   if(this.running()&&this.bottom()&&!this.busy)this.showLive();
   else if(!this.running()&&(!this.showing||this.bottom())&&!this.busy)this.open(true,true);
   else this.latest.hidden=false
  }
 }
 running(){return this.t.chat.running||this.t.chat.execution?.external}
 ask(data){return api({op:'reading321',to:this.t.id,data:{cid:this.t.cid,...data}})}
 busyState(on){
  this.busy=on;
  this.frame.setAttribute('aria-busy',String(on));
  if(!this.groups.length){
   this.directory.textContent=on?'读取目录…':'重试读取';this.directory.disabled=on
  }
  this.note.hidden=true
 }
 problem(e,again){
  this.busyState(false);
  if(['REVOKED','NOT_FOUND'].includes(e.message)&&this.t.id){
   this.list.replaceChildren();this.groups=[];this.rail.hidden=true;
   if(modal.open)close()
  }
  this.note.replaceChildren(el('span','',e.message==='STALE'?'记录有变化':e.message==='REVOKED'?'已停止共享':'没读到完整历史'),btn('重试',again,'link'));
  this.note.hidden=false
 }
 async open(refresh=false,end=false){
  const seq=++this.seq,stamp=this.stamp;
  this.busyState(true);
  try{
   const [v,mark]=await Promise.all([this.ask({refresh}),end?null:recall321(this.key)]);
   if(!this.valid(seq))return;
   const rows=v.index;
   while(rows.length<v.total){
    const page=await this.ask({version:v.version,start:rows.length});
    if(!this.valid(seq))return;
    if(!page.index?.length)throw Error('STALE');
    rows.push(...page.index)
   }
   if(!rows.length){
    this.groups=[];this.index=[];this.rail.hidden=true;this.latest.hidden=true;
    if(this.showing){this.showing=false;this.list.remove();this.frame.append(this.live)}
    this.busyState(false);this.directory.textContent='暂无历史';return
   }
   this.version=v.version;this.index=rows;this.groups=groups321(rows);
   this.dirty=stamp!==this.stamp;
   const row=mark?rows.findIndex(r=>r[0]===mark.row):-1;
   const i=row<0?this.groups.length-1:this.groups.findIndex(g=>g.end>row);
   this.busyState(false);this.select(i);
   this.rail.hidden=this.groups.length<=1;
   if((!this.running()||row>=0)&&(!this.showing||refresh))await this.jump(i,row<0,row<0?null:mark);
   if(mark&&row<0&&this.valid())this.notice('原位置已变，已定位到最新消息');
  }catch(e){if(this.valid(seq))this.problem(e,()=>this.open(true,end))}
 }
 select(i){
  this.active=i;this.rail.paint(i);this.directory.disabled=false;
  this.directory.textContent='目录 '+(i+1)+' / '+this.groups.length;
  this.directory.setAttribute('aria-label','对话目录，第 '+(i+1)+' 轮，共 '+this.groups.length+' 轮')
 }
 notice(text){
  this.note.replaceChildren(el('span','',text));this.note.hidden=false;
  setTimeout(()=>{if(this.note.textContent===text)this.note.hidden=true},2600)
 }
 async blocks(lo,hi,seq){
  const first=this.groups[lo].start,limit=this.groups[hi].end;
  const nodes=[];
  let i=first;
  while(i<limit){
   let end=i+1,size=this.index[i][4];
   while(end<limit&&end-i<24&&size+this.index[end][4]<=68000)size+=this.index[end++][4];
   const rows=[];
   let pos=0,refPage,start=i;
   while(i<end){
    const part=await this.ask({version:this.version,i,pos,end,first:start});
    if(!this.valid(seq))return [];
    if(!part.rows?.length||part.next<i||part.next===i&&part.pos<=pos)throw Error('STALE');
    if(pos)rows.at(-1).text+=part.rows.shift().text;
    rows.push(...part.rows);i=part.next;pos=part.pos;refPage=part.refPage
   }
   if(rows.length!==end-start)throw Error('STALE');
   const source={...this.t,refPage};
   for(const r of rows){
    const same=this.t.chat.rows.some(item=>item.role===r.role&&item.text===r.text);
    const node=message39(r,same?this.t:source);
    node.dataset.line321=this.index[start][0];
    node.line321=start++;
    nodes.push(node)
   }
  }
  return nodes
 }
 range(i,direction){
  let lo=i,hi=i,size=this.groups[i].size;
  while(hi-lo<6&&size<14000){
   const j=direction<0?lo-1:hi+1;
   if(!this.groups[j]||size+this.groups[j].size>56000)break;
   size+=this.groups[j].size;
   if(direction<0)lo=j;else hi=j
  }
  return [lo,hi]
 }
 async jump(i,end=false,mark=null){
  if(!this.groups[i])return;
  if(end&&this.running())return this.showLive();
  const seq=++this.seq,[lo,hi]=this.range(i,end?-1:1);
  this.busyState(true);
  try{
   const nodes=await this.blocks(lo,hi,seq);
   if(!this.valid(seq))return;
   this.live.unfollow316?.();this.live.remove();
   this.showing=true;
   this.frame.append(this.list);
   this.list.replaceChildren(...nodes);this.lo=lo;this.hi=hi;
   this.edges();
   this.select(i);
   if(mark)place321(this.list,mark);
   else this.list.scrollTop=end?this.list.scrollHeight:0;
   this.busyState(false);this.scroll(false);
   const restoredY=this.list.scrollTop;
   if(mark)document.fonts.ready.then(()=>{if(this.valid(seq)&&!this.busy&&restoredY===this.list.scrollTop)place321(this.list,mark)});
   this.save(true);
   if(!this.list.scrollTop&&this.list.clientHeight>=this.list.scrollHeight-2&&!this.busy)this.neighbor(end?-1:1)
  }catch(e){
   if(!this.valid(seq))return;
   if(e.message==='STALE'&&!this.reloading){
    this.reloading=true;try{await this.open(true,end)}finally{this.reloading=false}
   }else this.problem(e,()=>this.jump(i,end,mark))
  }
 }
 edges(){
  const a=this.list;
  const tail=a.querySelector('[data-line321]:last-of-type');
  const progress=this.live.querySelector('.progress316:not(.live316)');
  if(progress&&tail?.text39===this.t.chat.rows.at(-1)?.text&&tail.role39==='agent'&&!a.querySelector('.progress316'))tail.before(progress);
  a.querySelectorAll('.edge321').forEach(x=>x.remove());
  if(this.lo)a.prepend(btn('↑ 前面的消息',()=>this.neighbor(-1),'link edge321'));
  if(this.hi<this.groups.length-1)a.append(btn('后面的消息 ↓',()=>this.neighbor(1),'link edge321'))
 }
 async neighbor(dir){
  const i=dir<0?this.lo-1:this.hi+1;
  if(this.busy||!this.valid()||!this.groups[i])return;
  const seq=++this.seq,[lo,hi]=this.range(i,dir);
  this.busyState(true);
  try{
   const nodes=await this.blocks(lo,hi,seq);
   if(!this.valid(seq))return;
   const a=this.list,mark=cursor321(a);
   if(dir<0){this.lo=lo;a.prepend(...nodes)}else{this.hi=hi;a.append(...nodes)}
   // Evict only pages well outside the viewport, then restore the visible row.
   const visible=[...a.querySelectorAll('[data-line321]')].find(x=>x.dataset.line321===mark?.row)?.line321;
   let size=this.groups.slice(this.lo,this.hi+1).reduce((s,g)=>s+g.size,0);
   while(this.hi-this.lo>=3&&(size>125000||this.hi-this.lo>20)){
    const g=this.groups[dir<0?this.hi:this.lo];
    if(dir<0?g.start<=visible:g.end>visible)break;
    const doomed=[...a.querySelectorAll('[data-line321]')].filter(x=>x.line321>=g.start&&x.line321<g.end);
    const rect=a.getBoundingClientRect();
    if(doomed.some(x=>x.getBoundingClientRect().bottom>=rect.top&&x.getBoundingClientRect().top<=rect.bottom))break;
    if(g.end===this.index.length)a.querySelector('.progress316')?.remove();
    doomed.forEach(x=>x.remove());size-=g.size;
    if(dir<0)this.hi--;else this.lo++
   }
   this.edges();place321(a,mark);this.busyState(false);this.scroll(false)
  }catch(e){if(this.valid(seq))this.problem(e,()=>e.message==='STALE'?this.open(true):this.neighbor(dir))}
 }
 bottom(){return this.showing&&this.hi===this.groups.length-1&&this.list.scrollHeight-this.list.clientHeight-this.list.scrollTop<36}
 scroll(auto=true){
  if(!this.showing||!this.valid())return;
  const a=this.list,prev=this.lastY??a.scrollTop;
  this.lastY=a.scrollTop;
  const top=a.getBoundingClientRect().top+a.clientHeight*.24;
  const node=[...a.querySelectorAll('[data-line321]')].find(n=>n.getBoundingClientRect().bottom>top);
  const active=this.bottom()?this.groups.length-1:node?this.groups.findIndex(g=>g.end>node.line321):this.hi;
  if(active>=0&&active!==this.active)this.select(active);
  this.latest.hidden=this.bottom()&&!this.dirty&&!this.running();
  if(!auto||this.busy)return;
  this.save();
  if(a.scrollTop<420&&a.scrollTop<prev)this.neighbor(-1);
  else if(a.scrollHeight-a.scrollTop-a.clientHeight<420&&a.scrollTop>prev)this.neighbor(1)
 }
 save(now=false){
  if(!this.showing||!this.list.isConnected||!this.valid())return;
  const mark=this.bottom()?null:cursor321(this.list);
  if(mark||this.bottom())mark321(this.key,mark,now)
 }
 showLive(){
  ++this.seq;this.busyState(false);this.showing=false;this.list.remove();this.frame.append(this.live);
  mark321(this.key,null,true);this.latest.hidden=true;
  this.select(this.groups.length-1);follow316(this.live)
 }
 end(){
  if(this.running())return this.showLive();
  if(this.dirty||!this.groups.length)return this.open(true,true);
  this.jump(this.groups.length-1,true)
 }
}

function period321(w){
 return w===10080||w==='weekly'?'每周':w===300||w==='5h'?'5 小时':typeof w==='number'?w+' 分钟':w||''
}
function metric321(s){
 const name=({codex:'Codex',agy:'Antigravity',dsh:'DSH'})[s.provider];
 return [name,!s.label.toLowerCase().startsWith(name.toLowerCase())?s.label:s.label.toLowerCase()===name.toLowerCase()?'':s.label.slice(name.length),period321(s.window),s.unit==='%'?'':s.unit].filter(Boolean).join(' · ')
}
function qtime321(at){
 return new Date(at*1000).toLocaleString('zh-CN',{month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',hour12:false})
}
function quotaChart321(v,s,root,fetchNext){
 const nums=n=>Number(n).toLocaleString('zh-CN',{maximumFractionDigits:6}),pct=s.unit==='%',unit=pct?' 个百分点':' '+s.unit;
 const value=n=>nums(n)+(pct?'%':unit);
 if(!v.count){
  root.append(dim('这段时间没有读数。最近一次在 '+qtime321(s.last)));
  return
 }
 const points=v.points,ns='http://www.w3.org/2000/svg';
 const svg=(name,attrs)=>{
  const tag=document.createElementNS(ns,name);
  for(const [k,v]of Object.entries(attrs))tag.setAttribute(k,v);
  return tag
 };
 const low=Math.min(...points.map(p=>p[1])),high=Math.max(...points.map(p=>p[1]));
 const area=svg('svg',{viewBox:'0 0 320 108',preserveAspectRatio:'none','aria-hidden':true});
 const start=points[0][0],last=points.at(-1)[0],span=Math.max(last-start,1);
 const x=t=>5+310*(t-start)/span,y=n=>high===low?55:96-(n-low)/(high-low)*84;
 for(const yy of [12,54,96])area.append(svg('line',{x1:4,x2:316,y1:yy,y2:yy,class:'grid321'}));
 let path='',breaks=[];
 for(const [i,p]of points.entries()){
  const prev=points[i-1];
  const fresh=prev&&prev[2]&&((p[2]&&Math.abs(prev[2]-p[2])>120)||prev[0]<prev[2]&&prev[2]<=p[0]);
  const gap=prev&&p[0]-prev[0]>Math.max(7200,span/25);
  const cut=!prev||fresh||gap;
  path+=(cut?'M':'H')+x(p[0])+(cut?' ':'V')+y(p[1]);
  if(cut||points.length<=40||i===points.length-1)breaks.push(p);
  if(cut&&prev)breaks.push(prev);
  if(fresh)area.append(svg('line',{x1:x(p[0]),x2:x(p[0]),y1:4,y2:104,class:'reset321'}))
 }
 area.append(svg('path',{d:path,class:'curve321'}));
 for(const p of breaks)area.append(svg('circle',{cx:x(p[0]),cy:y(p[1]),r:1.9,fill:'currentColor'}));
 const dot=svg('circle',{cy:0,cx:0,r:4,class:'dot321'}),line=svg('line',{x1:0,x2:0,y1:3,y2:105,class:'guide321'});
 area.append(line,dot);
 const output=el('strong'),at=el('time'),chart=el('div','plot321',area);
 chart.tabIndex=0;chart.role='slider';chart.setAttribute('aria-label','查看各次剩余额度');
 chart.setAttribute('aria-valuemin',1);chart.setAttribute('aria-valuemax',points.length);
 let selected=points.length-1;
 function show(i){
  selected=clip321(i,points.length-1);
  const p=points[selected];
  output.textContent=value(p[1]);at.textContent=qtime321(p[0])+(p[3]?' · 日志':'');
  for(const k of ['x1','x2'])line.setAttribute(k,x(p[0]));
  dot.setAttribute('cx',x(p[0]));dot.setAttribute('cy',y(p[1]));
  chart.setAttribute('aria-valuenow',selected+1);
  chart.setAttribute('aria-valuetext',at.textContent+' 剩余 '+output.textContent)
 }
 function move(e){
  const box=chart.getBoundingClientRect(),where=(e.clientX-box.left)/box.width*320;
  let best=0;
  points.forEach((p,i)=>{if(Math.abs(x(p[0])-where)<Math.abs(x(points[best][0])-where))best=i});
  show(best)
 }
 chart.onpointerdown=e=>{chart.setPointerCapture(e.pointerId);move(e)};
 chart.onpointermove=e=>{if(e.pointerType==='mouse'||chart.hasPointerCapture(e.pointerId))move(e)};
 chart.onpointerleave=e=>{if(e.pointerType==='mouse')show(points.length-1)};
 chart.onkeydown=e=>{
  const i={Home:0,End:points.length-1,ArrowLeft:selected-1,ArrowRight:selected+1}[e.key];
  if(i!=null){e.preventDefault();show(i)}
 };
 show(selected);
 const box=el('div','trend321',bar(output,at));
 root.append(box);
 if(points.length===1)box.append(dim('已记录首次读数。额度变化后，这里会显示曲线。'));
 else{
  box.append(chart,bar(el('small','',qtime321(start)),el('small','',qtime321(last))),
   el('p','', '最低 '+value(low)+'　最高 '+value(high)),
   dim('各周期内累计下降 '+nums(v.down)+unit+'，回升 '+nums(v.up)+unit+'。'));
 }
 if(v.logged)root.append(dim('包含本机近 7 天的部分 Codex 日志读数。虚线表示周期变化，缺少记录的时段留空。'));
 if(!v.events)return;
 const entries=el('div','changes321');
 root.append(el('b','',v.events+' 次变化'),entries);
 function add(page){
  for(const [time,prev,now,reset,log] of page.changes){
   const change=Number((now-prev).toFixed(6));
   entries.append(el('div','',el('time','',qtime321(time)+(log?' · 日志':'')),
    el('span','',nums(prev)+' → '+value(now)),el('b','',reset?'换周期':(change>0?'+':'')+nums(change))))
  }
  if(page.more){
   const b=btn('更早的变化',async()=>{
    const older=await fetchNext(page.more);
    if(!b.isConnected)return;
    b.remove();add(older)
   },'link');
   entries.append(b)
  }
 }
 add(v)
}
function quotaPane321(host,root){
 let days=7,metric='',ver=0,device='';
 async function show(){
  const to=host.value,seq=++ver;
  if(device!==to){metric='';device=to}
  const query=before=>client312(to)('quota321',{days,metric,before});
  root.replaceChildren(dim('正在读取用量记录…'));
  try{
   const v=await query();
   if(!root.isConnected||host.value!==to||seq!==ver)return;
   root.replaceChildren();
   if(v.issue)root.append(dim('无法保存用量记录，请检查电脑上的可用空间。'));
   if(v.series.length){
    metric=v.key;
    const selector=select(v.series.map(s=>[s.key,metric321(s)]),metric);
    selector.setAttribute('aria-label','额度项目');
    selector.onchange=()=>{metric=selector.value;show()};
    const range=el('div','ranges321');
    for(const [n,text]of [[1,'24 小时'],[7,'7 天'],[30,'30 天'],[90,'90 天']]){
     const b=btn(text,()=>{days=n;show()},'link');b.setAttribute('aria-pressed',n===days);range.append(b)
    }
    root.append(selector,range);quotaChart321(v,v.series.find(s=>s.key===metric),root,query)
   }else root.append(dim(v.enabled?'还没有读数。电脑在线时会自动记录，也可以刷新当前用量。':'记录已暂停。'));
   const info=el('details','about321',el('summary','',v.enabled?'每 15 分钟记录 · 保留 90 天':'已暂停记录'),
     dim('工作台运行时查询，不发送模型请求。刷新用量也会记录。只保存读数、时间、来源和额度周期。切换账号可能造成跳变，变化量不等于账单。'));
   if(!to){
    info.append(row(btn(v.enabled?'暂停记录':'恢复记录',async()=>{
     await api({op:'quotaSettings321',enabled:!v.enabled});await show()
    },'link'),btn('清空记录',()=>ask('清空这台电脑的用量记录？','不影响账号余额和原始对话。','清空',async()=>{
     await api({op:'quotaSettings321',clear:true});back()
    }),'link')))
   }
   root.append(info)
  }catch(e){if(seq===ver)root.replaceChildren(dim(e.message==='REVOKED'?'仅「我的设备」可查看历史记录。':'暂时读不到记录，请确认来源电脑已更新 Mesh。'))}
 }
 show.cancel=()=>{ver++};return show
}

async function join321(request,field){
 const v=await request({chunks321:true});
 for(const row of v[field]||[]){
  if(!row.part321)continue;
  let offset=Array.from(row.text).length;
  for(;;){
   const part=await request({part321:row.part321,offset});
   if(!part.text||!(part.offset>offset))throw Error('STALE');
   row.text+=part.text;offset=part.offset;
   if(!part.more)break
  }
  delete row.part321
 }
 return v
}
// Website and DSH providers expose reverse cursors rather than a complete
// index. Keep each bookmark stable across refreshes and load to it on reopen.
function paged321(key,feed,ok,more,previous){
 const wrap=el('div','paged321');
 let items=[],active=0,loading=false,started=false,restoring=false,done=false,lastY=0,rev=0;
 const rail=ruler321(()=>items,i=>{
  if(!items[i])return;
  restoring=false;
  feed.scrollTop+=items[i].node.getBoundingClientRect().top-feed.getBoundingClientRect().top-1;
  rail.paint(i)
 });
 wrap.append(rail,feed);
 const marker=recall321(key);
 function save(now){
  if(!started||restoring||!ok()||!feed.isConnected||!feed.clientHeight||!items.length)return;
  const bottom=feed.scrollHeight-feed.scrollTop-feed.clientHeight<28;
  mark321(key,bottom?null:cursor321(feed),now)
 }
 async function prev(){
  if(loading||!more()||!ok())return;
  loading=true;
  try{await previous()}finally{loading=false}
 }
 function paint(){
  const top=feed.getBoundingClientRect().top+feed.clientHeight*.23;
  active=items.findLastIndex(item=>item.node.getBoundingClientRect().top<=top);
  rail.paint(Math.max(0,active))
 }
 async function update(){
  if(!ok())return;
  const generation=++rev;
  const nodes=[...feed.querySelectorAll(':scope > article,:scope > details')];
  if(!nodes.length)return;
  const repeats=new Map();
  // Count duplicates from the end so prepending a page cannot change anchors.
  for(let i=nodes.length-1;i>=0;i--){
   const node=nodes[i],raw=node.record321;
   if(!raw)continue;
   if(!node.id321)node.id321=(await digest3(new TextEncoder().encode([raw.role,raw.seq,raw.at,raw.time,raw.text].join('/')))).slice(0,24);
   const n=(repeats.get(node.id321)||0)+1;repeats.set(node.id321,n);
   node.dataset.line321=node.id321+'.'+n
  }
  if(!ok()||rev!==generation)return;
  items=nodes.filter(n=>n.record321?.role==='user').map(node=>({node,title:node.record321.text.slice(0,70),at:node.record321.at}));
  rail.hidden=items.length<=1;paint();
  if(started)return;
  started=true;restoring=true;
  const at=await marker;
  if(at){
   while(ok()&&restoring&&!place321(feed,at)&&more()){
    const cursor=more();
    await prev();
    if(cursor===more())break
   }
  }
  if(ok()&&restoring){
   if(at)place321(feed,at);else feed.scrollTop=feed.scrollHeight;
   lastY=feed.scrollTop;paint()
  }
  restoring=false
 }
 feed.onscroll=()=>{
  if(!ok()||done)return;
  const y=feed.scrollTop;
  paint();
  if(started&&!restoring&&!loading){
   save(false);
   if(y<160&&y<lastY)prev().catch(()=>{})
  }
  lastY=y
 };
 feed.addEventListener('wheel',()=>{restoring=false},{passive:true});
 feed.addEventListener('touchstart',()=>{restoring=false},{passive:true});
 clean.unshift(()=>{save(true);done=true;restoring=false});
 return {wrap,update:()=>update().catch(()=>{restoring=false})}
}
