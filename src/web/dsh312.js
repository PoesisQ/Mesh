'use strict';
// DSH owns the conversations. The sheet keeps only view state and unsent drafts in memory.
const drafts312=new Map(),selected312=new Map();
const reasons312={DSH_RUNNING:'仍有任务、提问或文件在处理。结束后再释放。',DSH_START:'DSH 没有启动。请在这台电脑上检查 dsh web。',DSH_OFFLINE:'连不上 DSH。请检查本机服务，或 WSL 的 localhost 转发。',DSH_AUTH:'本机 DSH 未接受连接。',DSH_EVENTS:'没能接通提问和审批通道。请重试。',DSH_MISSING:'找不到 DSH。请在目标电脑安装官方客户端，或在 WSL 安装 dsh。',DSH_BUSY:'原客户端正在写入这段对话。可先读历史，等它释放后再发。',DSH_MODEL:'这个模型或思考档位暂不可用。',DSH_LOGIN:'请先在这台电脑的 DSH 登录。',DSH_GONE:'这段对话或文件已不在 DSH 中。',DSH_STALE:'这项请求已经处理或过期。',DSH_FORK:'完成一轮后就能建分支。',DSH_REFUSED:'DSH 未接受请求，请检查模型和项目权限。',DSH_FORMAT:'当前版本的 DSH 不接受这个参数。',DSH_UNSUPPORTED:'这版 DSH 不支持这个操作。',DSH_UPLOAD:'附件未传完，原消息还在。',DSH_RETRY:'上次发送结果不明，请先刷新对话核对。',DSH_FILE:'旧版 DSH 只能直接收文字和图片。请把其他文件先传到电脑。',REVOKED:'这台设备的 DSH 权限已关闭。',OFFLINE:'电脑已离线。',TIMEOUT:'没有收到回执。请刷新核对，草稿已保留。'};
const why312=e=>reasons312[e.message]||message(e);
const peers312=()=>[...(privateLocal()?[['',state.name||'本机']]:[]),...peers().filter(c=>c.peer.dsh312).map(c=>[c.id,c.name])];
function watch312(to,host){
 let active=true;
 const alive=()=>active&&host.isConnected&&(!to||peers312().some(o=>o[0]===to));
 clean.push(()=>active=false);
 if(to)refreshPanel=()=>{if(lookup(to)?.held321)return;if(active&&!alive()){
   active=false;host.replaceChildren(dim('电脑已离线或关闭了 DSH 权限。'));
   if(lookup(to)?.state==='paired'||!lookup(to)?.trusted){for(const key of drafts312.keys())if(key.startsWith(to+'|'))drafts312.delete(key)}
   else host.append(btn('离线信箱',mail313))
 }};
 return alive
}
function client312(to,source,sid){
 return async(mode,fields={})=>{
  if(!peers312().some(o=>o[0]===to))throw Error('REVOKED');
  const value=await api({op:'dsh312',to,data:{source,sid,mode,requestId:opaque(),...fields}});
  if(!peers312().some(o=>o[0]===to))throw Error('REVOKED');
  return value
 }
}
function dshShelf312(preferred=device36,fresh=false,seed=''){
 const opts=peers312(),to=opts.some(x=>x[0]===preferred)?preferred:opts[0]?.[0];
 panel('DeepSeek Harness',d=>{
  if(to===undefined){d.append(btn('离线信箱',()=>mail313(preferred)),dim('在目标电脑的 Mesh 里打开「连接」，给这台设备开启「我的设备」和 DSH 权限。'));return}
  const host=el('div','shelf311 dsh312');d.append(host);
  const alive=watch312(to,host);
  let generation=0;
  async function load(){
   const ver=++generation;
   const computer=select(opts,to),controls=el('div','dshControls312'),list=div();
   computer.onchange=()=>{current=null;dshShelf312(computer.value,fresh,seed)};
   if(opts.length>1)controls.append(computer);else controls.append(dim(opts[0][1]));
   host.replaceChildren(controls,list);list.append(dim('正在查找 DSH…'));
   try{
    const {sources}=await client312(to)('sources');
    if(!alive()||generation!==ver)return;
    if(!sources.length)throw Error('DSH_MISSING');
    const preferred=selected312.get(to);
    const key=sources.find(x=>x.key===preferred)?.key||sources.find(x=>x.pending)?.key||sources[0].key;
    const choices=select(sources.map(x=>[x.key,x.label+(x.pending?' · '+x.pending+' 待办':'')]),key);
    choices.onchange=()=>{selected312.set(to,choices.value);load()};controls.append(choices);
    const query=client312(to,key);
    list.replaceChildren(dim('正在连接 '+sources.find(x=>x.key===key).label+'…'));
    const page=await query('list');
    if(!alive()||generation!==ver)return;
    remember313(to,key,page);
    const route={to,key,modern:page.modern,seed};
    const add=()=>create312(route,page.cwd);
    list.replaceChildren();
    const search=input('搜索对话或工作目录'),items=div();
    search.type='search';
    list.append(bar(row(btn('用量',()=>usage313(to,key),'link'),btn('多轮研究',()=>studio313(to,key),'link'),btn('同发',()=>assign({selected:[key313(to)]}),'link')),btn('＋ 新对话',add,'primary')),search,items);
    const renderList=()=>{
     const rows=page.items.filter(x=>(x.title+' '+x.cwd).toLowerCase().includes(search.value.trim().toLowerCase()));
     rows.sort((a,b)=>b.pending-a.pending||Number(b.running)-Number(a.running)||b.when-a.when);
     items.replaceChildren(dim(rows.length+' 段对话'));
     for(const s of rows){
      const label=s.pending?'等你处理':s.running?'运行中':s.when?new Date(s.when).toLocaleDateString('zh-CN',{month:'short',day:'numeric'}):'';
      items.append(listItem('DSH',s.title,s.cwd||'DSH',()=>chat312(route,s),badge(label,!!s.pending)))
     }
    };
    search.oninput=renderList;renderList();
    if(!to){
     const err=dim('');
     const local=async action=>{try{await api({op:'host312',source:key,action});if(action==='release'&&alive()){back();tip('已释放，可回原客户端继续')}}catch(e){err.textContent=why312(e)}};
     list.append(row(btn('打开本机 DSH 界面',()=>local('open'),'link'),btn('释放空闲连接',()=>local('release'),'link')),err)
    }
    if(fresh){fresh=false;add()}
   }catch(e){if(alive()&&generation===ver)list.replaceChildren(dim(why312(e)),btn('重试',load))}
  }
  load()
 })
}
function create312(route,dir){
 panel('新建 DSH 对话',d=>{
  const cwd=input('项目完整路径',dir),host=el('div','shelf311 dsh312'),hint=dim('');
  d.append(host);const alive=watch312(route.to,host);
  host.append(field('工作目录',cwd),hint,btn('创建',async()=>{
   try{
    const {sessionId}=await client312(route.to,route.key)('create',{cwd:cwd.value});
    if(alive()){current=null;chat312(route,{id:sessionId,cwd:cwd.value,title:'新对话'})}
   }catch(e){if(alive())hint.textContent=why312(e)}
  },'primary'))
 })
}
function options312(route,s){
 panel('DSH 设置',d=>{
  const host=el('div','shelf311 dsh312');d.append(host);
  const alive=watch312(route.to,host),query=client312(route.to,route.key,s.id);
  const title=input('对话标题',s.title),modelBox=div(dim('读取模型…')),err=dim('');
  host.append(dim(s.cwd),modelBox,field('标题',title),row(btn('保存标题',async()=>{
   try{await query('rename',{title:title.value});if(alive()){s.title=title.value;back()}}catch(e){err.textContent=why312(e)}
  }),btn('创建分支',async()=>{
   try{
    const r=await query('fork');if(alive()){current=null;chat312(route,{id:r.sessionId,cwd:s.cwd,title:s.title+' · 分支'})}
   }catch(e){err.textContent=why312(e)}
  })),err);
  query('models').then(v=>{
   if(!alive())return;
   if(!v.models.length){modelBox.replaceChildren(dim('没有可用模型，请先在目标电脑登录 DSH 或配置模型。'));return}
   const active=v.current||{},at=v.models.findIndex(m=>m.model===active.model&&m.provider===active.provider);
   const pick=select(v.models.map((m,i)=>[String(i),m.group+' · '+m.name]),String(Math.max(0,at)));
   const effortBox=div();let effort;
   const refresh=()=>{
    const m=v.models[Number(pick.value)];effort=null;effortBox.replaceChildren();
    if(m.efforts.length){
     effort=select([['','默认'],...m.efforts.map(e=>[e.id,e.name])],at===Number(pick.value)?active.reasoningEffort||'':'');
     effortBox.append(field('思考强度',effort))
    }
   };
   pick.onchange=refresh;refresh();
   modelBox.replaceChildren(field('模型',pick),effortBox,btn('应用模型',async()=>{
    try{const m=v.models[Number(pick.value)];await query('select',{model:m.model,provider:m.provider,effort:effort?.value||''});if(alive()){tip('已更新');back()}}
    catch(e){err.textContent=why312(e)}
   },'primary'))
  }).catch(e=>modelBox.replaceChildren(dim(why312(e))))
 })
}
function renderQ312(q,submit){
 const card=el('div','ask312');
 if(q.kind==='approve'){
  card.append(el('b','',q.tool||'操作审批'),el('pre','plain311',typeof q.detail==='string'?q.detail:JSON.stringify(q.detail||'请核对本次操作')),row(btn('拒绝',()=>submit({id:q.id,allow:false})),btn('仅允许这次',()=>submit({id:q.id,allow:true}),'primary')));
  return card
 }
 const answers=[];
 for(const item of q.questions){
  const checks=[];
  card.append(el('b','',item.question||item.header||'选择一项'));
  if(item.detail)card.append(text3102(item.detail));
  for(const o of item.options||[]){
   const [box,label]=check(o.label,false);checks.push([box,o.label]);card.append(label);
   if(o.description)card.append(dim(o.description));
   box.onchange=()=>{if(!item.multiSelect&&box.checked){for(const [x]of checks)if(x!==box)x.checked=false;other.value=''}}
  }
  const other=input('补充回答');
  other.oninput=()=>{if(!item.multiSelect&&other.value)for(const [x]of checks)x.checked=false};
  if(item.allowCustom!==false&&item.intent?.kind!=='approval')card.append(other);
  answers.push(()=>({id:item.id,selected:checks.filter(x=>x[0].checked).map(x=>x[1]),...(other.value.trim()?{custom:other.value.trim()}:{})}))
 }
 card.append(btn('提交回答',async()=>{
  const values=answers.map(fn=>fn());
  if(!values.length||values.some(v=>!v.custom&&!v.selected.length))return tip('请回答每一项');
  await submit({id:q.id,answers:values})
 },'primary'));
 return card
}

function chat312(route,s){
 const {to,key}=route,sid=s.id;
 const id=to+'|'+key+'|'+sid,ask=client312(to,key,sid);
 panel(s.title,d=>{
  modal.classList.add('wide31');
  const host=el('section','reader311 webChat3102 dsh312 live312');d.append(host);
  const alive=watch312(to,host);
  const status=badge('读取中'),model=btn('模型与设置',()=>options312(route,s),'link'),error=el('div','err312'),notice=dim('');
  const feed=el('div','feed312'),wait=div(),queue=div(),stats=dim(''),tools=el('div','tools312');
  const draft=drafts312.get(id)||{text:'',files:[]};
  if(route.seed){draft.text=[draft.text,route.seed].filter(Boolean).join('\n\n');drafts312.set(id,draft);route.seed=''} 
  const area=input('给 DSH 发消息',draft.text,true),files=el('input'),chips=el('div','chips312');
  files.type='file';files.multiple=true;files.hidden=true;
  area.rows=2;
  function save(){draft.text=area.value;drafts312.set(id,draft)}
  function picks(){
   chips.replaceChildren(...draft.files.map((f,i)=>btn(f.name+' ×',()=>{draft.files.splice(i,1);save();picks()})));
  }
  picks();files.onchange=()=>{draft.files.push(...files.files);files.value='';save();picks()};
  let when,cursor,before,epoch=0,busy=false,actions=0,mode='',stamp='',qstamp='',offset=[],last=[],timer312;
  const schedule=(ms=3000)=>{clearTimeout(timer312);if(alive())timer312=setTimeout(()=>load(),ms)};
  clean.push(()=>clearTimeout(timer312));
  function display(rows){
   const out=document.createDocumentFragment();
   for(const m of rows){
    if(m.role==='tool'||m.role==='result'){
      const label=m.role==='tool'?m.text.split('\n')[0]:'工具结果';
      const tool=el('details','tool312',el('summary','',label,messageTime316(m.time)),el('pre','plain311',m.text));
      tool.record321=m;out.append(tool);continue
    }
    const who=m.role==='user'?'你':m.role==='assistant'?'DSH':'状态';
    const item=el('article','turn311 '+m.role,bar(el('b','',who,messageTime316(m.time)),action39('copy','复制消息',()=>copy39(m.text))),m.role==='user'?userMath3111(m.text):text3102(m.text));
    item.record321=m;
    if(m.role==='assistant')item.append(btn('转交',()=>assign({text:m.text}),'link'));
    out.append(item)
   }
   return out
  }
  const readPage=opts=>join321(part=>ask('read',{...opts,...part}),'rows');
  const reader=paged321('dsh/'+id,feed,alive,()=>before,previous);
  if(to)rememberLayer321({row:'dsh',id:to,key,modern:route.modern,sid,title:s.title});
  const earlier=btn('读取更早',previous,'link');
  async function previous(){
   if(!before)return;
   const pos=before;
   try{
    const p=await readPage({before:pos});
    if(!alive()||before!==pos)return;
    const top=feed.scrollTop,h=feed.scrollHeight;
    offset=[...p.rows,...offset];before=p.more;earlier.hidden=!before;
    feed.insertBefore(display(p.rows),earlier.nextSibling);feed.scrollTop=top+feed.scrollHeight-h;
    await reader.update()
   }catch(e){error.textContent=why312(e)}
  }
  earlier.hidden=true;feed.append(earlier);
  function detail(p){
    const opt=p.current||p.model?.next||p.model?.lastUsed;
    if(opt?.model)model.textContent=[opt.model,opt.reasoningEffort].filter(Boolean).join(' · ')+'  ›'
  }
  function refresh(p){
   status.textContent=p.pending.length?'等你处理':p.running?'执行中':p.queue.length?'已排队':p.blocked?'原客户端占用':p.active===false?'历史记录':'空闲';
   if(!p.running&&!p.queue.length&&!p.pending.length)notice.textContent='';
   cancel.hidden=!p.running;steer.hidden=!p.running;
   send.textContent=p.running?'排到下一轮':'发送';
   let k=JSON.stringify(p.pending);
   if(k!==stamp){
    stamp=k;wait.replaceChildren(...p.pending.map(q=>renderQ312(q,a=>act312('answer',a))))
   }
   const qt=JSON.stringify([p.queue,p.jobs]);
   if(qstamp!==qt){
    qstamp=qt;queue.replaceChildren();
    for(const v of p.queue){
      const text=(v.content||v.message?.content||[]).map(x=>x.text||x.name||'附件').join(' '),item=v.id||v.itemId;
      queue.append(bar(dim(text||'已排队'),row(btn('现在介入',()=>act312('queue',{item,action:'steer'}),'link'),btn('移除',()=>act312('queue',{item,action:'remove'}),'link'))))
    }
    if(p.jobs?.length)queue.append(dim('后台任务 '+p.jobs.length));
   }
   if(p.unchanged)return;
   detail(p);
   if(p.title&&p.title!==s.title){s.title=p.title;$('#caption').textContent=s.title}
   const u=p.usage||{},tot=Number(u.uncachedInputTokens||0)+Number(u.outputTokens||0)+Number(u.cacheReadTokens||0);
   stats.textContent=[p.permissions?.currentValue,tot?tot.toLocaleString()+' tokens':'',p.estimate?'按当前模型约 ¥'+p.estimate.low.toFixed(3)+' – '+p.estimate.high.toFixed(3):''].filter(Boolean).join(' · ');
   if(before===undefined||!offset.length)before=p.more;
   const bottom=cursor===undefined||feed.scrollHeight-feed.scrollTop-feed.clientHeight<85;
   cursor=p.cursor;when=p.when;
   if(JSON.stringify(last)!==JSON.stringify(p.rows)||!feed.querySelector('article,details,.empty')){
    const oldTop=feed.scrollTop;
    last=p.rows;
    const first=p.rows[0]?.seq;
    if(first!==undefined&&offset.length)offset=offset.filter(m=>m.seq<first);
    earlier.hidden=!before;feed.replaceChildren(earlier,last.length||offset.length?display([...offset,...last]):empty(p.running?'等待第一条回复…':'从下方发出第一条消息'));
    feed.scrollTop=bottom?feed.scrollHeight:oldTop;
    reader.update()
   }
  }
  async function load(force=false){
    if(to&&lookup(to)?.held321){schedule();return}
    if(!alive())return;
    if((busy||actions||document.hidden)&&!force){schedule();return}
    const seq=++epoch;busy=true;
    try{
      const p=await readPage(!force&&mode==='idle'&&cursor!==undefined?{cursor,when,estimate:true}:{estimate:force||mode!=='running'});
      if(!alive()||seq!==epoch)return;
      refresh(p);mode=(p.running||p.pending.length||p.queue.length)?'running':'idle';
      if(error.dataset.fetch){error.textContent='';delete error.dataset.fetch}
    }catch(e){
      if(alive()&&seq===epoch){error.dataset.fetch='1';error.textContent=why312(e);status.textContent='未同步';mode='error'}
    }finally{
      if(seq===epoch){busy=false;schedule(mode==='running'?(to?2200:1350):mode==='idle'?7900:15000)}
    }
  }
  async function act312(action,args={}){
   error.textContent='';delete error.dataset.fetch;
   actions++;++epoch;busy=false;
   try{await ask(action,args)}
   catch(e){if(alive())error.textContent=why312(e)}
   finally{actions--;if(alive())await load(true)}
  }
  const cancel=btn('停止',()=>act312('cancel'),'stop312');
  const send=btn('发送',()=>submit('queue'),'primary'),steer=btn('现在介入',()=>submit('steer'));
  steer.hidden=cancel.hidden=true;
  area.oninput=()=>{save();delete draft.retry};
  area.onkeydown=e=>{if(e.key==='Enter'&&!e.isComposing&&(e.ctrlKey||e.metaKey)){e.preventDefault();send.click()}};
  async function submit(delivery){
   if(draft.sending||!area.value.trim()){if(!draft.sending)area.focus();return}
   save();draft.sending=true;
   const text=area.value,attached=draft.files.slice(),requestId=draft.retry||opaque();
   error.textContent='';delete error.dataset.fetch;
   area.readOnly=true;actions++;
   try{
    const refs=[];
    for(const f of attached){
     if(!f.size)throw Error('DSH_UPLOAD');
     const file=opaque();
     for(let start=0;start<f.size;start+=393216){
       const end=Math.min(f.size,start+393216);
       notice.textContent=f.name+' · '+Math.round(end/f.size*100)+'%';
       await ask('chunk',{file,start,total:f.size,name:f.name,body:base64Of(new Uint8Array(await f.slice(start,end).arrayBuffer()))})
     }
     refs.push(file)
    }
    notice.textContent='提交中…';
    const receipt=await ask('prompt',{requestId,text,delivery,refs});
    if(receipt?.command?.text&&alive())host.querySelector('.cmd312').replaceChildren(text3102(receipt.command.text));
    draft.text='';draft.files=[];delete draft.retry;drafts312.delete(id);
    area.value='';picks();notice.textContent='DSH 已接收';
    if(alive())await load(true)
   }catch(e){
    notice.textContent='';
    if(['NETWORK','TIMEOUT','DSH_OFFLINE'].includes(e.message)){
     if(!attached.length)draft.retry=requestId;
     error.textContent=reasons312.DSH_RETRY
    }else error.textContent=why312(e)
   }finally{area.readOnly=false;draft.sending=false;actions--;if(alive())schedule(1200)}
  }
  tools.append(status,model,btn('用量',()=>usage313(to,key),'link'),btn('一起研究',()=>studio313(to,key,sid),'link'),btn('刷新',()=>load(true),'link'),cancel);
  host.append(tools,reader.wrap,wait,queue,el('div','cmd312'),error,notice,chips,area,files,bar(btn('附件',()=>files.click(),'link'),stats,row(steer,send)));
  ask('models').then(opt=>{if(alive()){detail(opt);if(!opt.configured&&!opt.models.length)error.textContent='没有可用模型，请在目标电脑登录 DSH。'}}).catch(()=>{});
  load(true)
 })
}

// DSH uses a session key (runtime + native session ID). Keep that identity in
// the same directory, graph, assignment, receipt and comparison flows.
const cache313=new Map(),pending313=new Map(),labels313={queued:'排队中',sending:'正在交接',thinking:'DSH 研究中',review:'正在评审',ready:'正在继续',question:'等你处理',stopping:'正在停止',done:'已完成',check:'请核对原对话',problem:'未完成',stopped:'已停止'};
const devices313=(who='*')=>peers312().filter(([id])=>who==='*'||(who==='self'?'':who)===id||who===''&&!privateLocal());
const key313=id=>['dsh',id||'self','auto','new'].join('/');
const entries313=id=>cache313.get(id)?.rows||[];
const directory313=id=>devices313(id).flatMap(([to])=>entries313(to));
function remember313(id,key,page){
 const c=cache313.get(id)||{rows:[],hosts:[]};
 if(!c.hosts.some(h=>h.key===key))c.hosts.push({key,label:key==='windows'?'Windows':key});
 c.rows=c.rows.filter(x=>x.source!==key).concat(page.items.map(s=>({ds313:true,s,source:key,sid:s.id,id,key:[id,key,s.id].join('|'),title:s.title,agent:'DSH',device:place(id),active:s.running,at:s.when>1e11?s.when/1000:s.when,modern:page.modern})));
 cache313.set(id,c);rememberPeers313()
}
async function index313(id,force=false){
 if(pending313.has(id))return pending313.get(id);
 if(!force&&Date.now()-(cache313.get(id)?.stamp||0)<45000)return;
 const work=async()=>{
   const grant=roomOf(id)?.grant;
   try{
     const {sources}=await client312(id)('sources');
     const hosts=[];
     for(const x of sources){
       try{
         const p=await client312(id,x.key)('list');
         if(id&&(!roomOf(id)?.dsh312||grant!==roomOf(id)?.grant))return;
         hosts.push({...x,cwd:p.cwd,modern:p.modern});remember313(id,x.key,p)
       }catch{}
     }
     if(id&&(!roomOf(id)?.dsh312||grant!==roomOf(id)?.grant))return;
     cache313.set(id,{stamp:Date.now(),hosts,rows:entries313(id).filter(r=>hosts.some(x=>x.key===r.source))});
   }catch(e){
     if(!id||roomOf(id)?.dsh312)cache313.set(id,{stamp:Date.now(),hosts:[],rows:[],error:why312(e)});
     throw e
   }finally{pending313.delete(id)}
 };
 const job=work();pending313.set(id,job);return job
}
const inventory313=(who='*',force=false)=>Promise.allSettled(devices313(who).map(([id])=>index313(id,force)));
function discover313(id){
 if(devices313(id).some(([to])=>!pending313.has(to)&&Date.now()-(cache313.get(to)?.stamp||0)>45000))
   inventory313(id).then(()=>{if(main.querySelector('#directory')&&devices313(id).every(([to])=>cache313.has(to)))fillDirectory()})
}
function line313(r){return listItem('DSH',r.title,[r.device,'DSH',r.s.cwd].join(' · '),()=>chat312({to:r.id,key:r.source,modern:r.modern},r.s),r.s.pending?badge('待处理',true):r.active?badge('运行中'):null)}
function targets313(){
 return devices313().flatMap(([id,name])=>[
  {id,ds313:true,group:'新对话',icon:'DSH',name:name+' · DSH',brief:'DSH',detail:'新对话'},
  ...entries313(id).map(r=>({id,ds313:true,group:'已有对话',icon:'DSH',source:r.source,sid:r.sid,name:r.title,brief:'DSH',detail:name+' · DSH · '+r.s.cwd}))
 ])
}
function destination313(block,t){
 let runtime,ready=false;
 const hint=dim('正在查找 DSH…');block.append(hint);
 index313(t.id).then(()=>{
   const hosts=(cache313.get(t.id)?.hosts||[]).filter(x=>!t.source||x.key===t.source);
   if(!hosts.length)throw Error('DSH_MISSING');
   runtime=select(hosts.map(x=>[x.key,x.label]),t.source||selected312.get(t.id));
   block.append(runtime);hint.textContent=t.sid?'沿用这段对话的模型和项目':'沿用 DSH 默认模型和工作目录';ready=true
 }).catch(e=>hint.textContent=why312(e));
 return ()=>{ensure3(ready,'DSH_MISSING');return {...t,source:runtime.value}}
}
async function dispatch313(t,text,items){
 const ask=client312(t.id,t.source);
 if(items.length&&!t.sid)t.sid=(await ask('create',{requestId:t.delivery+'c'})).sessionId;
 const refs=[];
 for(const item of items){
   const file=opaque();
   for(let i=0;i<item.body.length;i+=524288)await ask('chunk',{file,sid:t.sid,name:item.name,start:i/4*3,total:item.size,body:item.body.slice(i,i+524288)});
   refs.push(file)
 }
 const r=await ask('run313',{sid:t.sid||'',text,requestId:t.delivery,refs});
 t.sid=r.sid;t.phase='accepted';t.event=t.delivery;
 if(cache313.has(t.id))cache313.get(t.id).stamp=0
}
let busy313=false;
const live313=s=>!['problem','done','stopped','check'].includes(s);
async function sync313(){
 if(busy313||!state||!baseBook.runs)return;
 busy313=true;
 try{
  await flush313();
  let changed=false;
  for(const a of book.runs)for(const t of a.targets){
    if(t.mail313&&t.phase==='queued')continue;
    if(t.mail313&&!t.ds313&&t.event&&t.phase==='accepted'){
      const e=state.history.find(e=>e.id===t.event);
      if(e&&['done','stopped','interrupted','refused'].includes(e.state)){t.phase=e.state==='done'?'done':'problem';t.answer=e.answer||'';t.reason=e.reason;changed=true}
    }
    if(!t.ds313||!['sending','accepted','unknown'].includes(t.phase)||!devices313(t.id).length)continue;
    if(t.id&&t.grant313&&roomOf(t.id)?.grant!==t.grant313)continue;
    try{
     const r=await client312(t.id)('status313',{run:t.delivery});
     const phase=r.state==='done'?'done':live313(r.state)?'accepted':'problem';
     if(t.phase!==phase||t.sid!==r.sid){
      Object.assign(t,{phase,sid:r.sid,reason:r.reason,answer:r.answer?.slice(0,24000)});
      changed=true
     }
    }catch{}
  }
  if(changed){await saveBook();if(view==='work')render();refreshPanel?.()}
 }finally{busy313=false}
}
function tick313(){
 for(const id of cache313.keys())if(id&&!roomOf(id)?.dsh312)cache313.delete(id);
 rememberPeers313();
 if(!tick313.t)tick313.t=setInterval(()=>sync313().catch(()=>{}),4200)
}
function usage313(preferred='',source=''){
 panel('用量与余额',d=>{
   const opts=devices313();
   if(!opts.length){d.append(dim('请先连接一台已授权的电脑。'));return}
   const host=select(opts,preferred),page=el('section','usage313'),err=dim('');
   let ver=0,history=false;
   const show=quotaPane321(host,page);
   const tabs=el('div','switch321');
   const choose=value=>{
    history=value;ver++;show.cancel();
    for(const b of tabs.children)b.setAttribute('aria-pressed',b===tabs.children[Number(value)]);
    err.textContent='';
    return value?show():load(false)
   };
   tabs.append(btn('当前用量',()=>choose(false),'link'),btn('额度变化',()=>choose(true),'link'));
   const load=async refresh=>{
    const to=host.value,i=++ver;
    page.replaceChildren(dim('正在向三家助手查询…'));err.textContent='';
    try{
     const v=await client312(to)('usage313',{source:to===preferred?source:'',refresh});
     if(i!==ver||!page.isConnected)return;
     if(history)return show();
     page.replaceChildren();
     for(const [p,title] of [['dsh','DSH'],['codex','Codex'],['agy','Antigravity']]){
       const o=v[p],box=el('section','metric313',row(reviewIcon(title),el('b','',title),dim(o.at?(o.unavailable?'上次 ':'')+when(o.at):'暂不可用')));
       page.append(box);
       if(p==='dsh'){
         for(const x of o.balances||[o])if(x.balance!=null)box.append(el('strong','',x.currency+' '+x.balance+' 可用'));
         if(o.estimate!=null)box.append(dim('上次活跃会话 · '+Number(o.tokens).toLocaleString()+' tokens · 估算 '+o.unit+' '+o.estimate));
         if(!o.balances&&o.balance==null)box.append(dim('当前来源未提供账户余额。研究详情会按支持的模型估算费用。'));
         box.append(dim(o.scope==='api'?'本机 DeepSeek API 账户':v.source||'本机'))
       }else{
         for(const r of o.rows||[]){
           let w=r.window||r.minutes;
           w=w===10080||w==='weekly'?'每周':w===300||w==='5h'?'5 小时':typeof w==='number'?w+' 分钟':w||'';
           const meter=el('progress');meter.max=100;meter.value=r.left;meter.setAttribute('aria-label',r.label+' 剩余');
           box.append(bar(el('span','',[r.label,w].filter(Boolean).join(' · ')),el('b','',r.left+'% 剩余')),meter);
           if(r.reset)box.append(dim(new Date(typeof r.reset==='number'?r.reset*1000:r.reset).toLocaleString('zh-CN')+' 重置'))
         }
         if(o.credits!=null)box.append(dim('可用点数 '+o.credits));
         if(!o.rows?.length)box.append(dim('客户端没有返回可用额度。'))
       }
     }
     page.append(dim('使用目标电脑上的 CLI 账号。模型分组与重置时间以各家返回值为准。'))
    }catch(e){if(ver===i){page.replaceChildren();err.textContent=why312(e)}}
   };
   host.onchange=()=>choose(history);const top=bar(host,btn('刷新',()=>load(true),'link'));top.classList.add('quotaTop321');d.append(top,tabs,page,err);choose(false);
   refreshPanel=()=>{if(host.value&&!devices313().some(([id])=>id===host.value)){ver++;show.cancel();page.replaceChildren(dim('电脑离线或权限已变化。'))}}
 })
}

function studio313(to='',key='',sid='',reviewer='',seed='',reviewCid=''){
 panel('多轮研究',d=>{
   const opts=devices313();
   if(!opts.length){d.append(dim('请连接一台可使用 DSH 的电脑。'));return}
   const pc=select(opts,to),choose=div(),review=div(),recent=div(),msg=dim(''),topic=input('研究问题、材料和完成标准',seed,true);
   const count=input('','1');count.type='number';count.min='1';count.step=1;
   const host=el('section','studio313');
   const start=btn('开始研究',async()=>{
     try{
       const [source,session]=JSON.parse(pick.value),cycles=Number(count.value),text=topic.value.trim();
       ensure3(text&&Number.isSafeInteger(cycles)&&cycles>0,'TEXT');
       const reviewer=reviewPick.value?getReview():null;
       const run={source,sid:session,text,cycles,review:reviewer};
       const fingerprint=JSON.stringify([pc.value,run]);
       if(fingerprint!==last){last=fingerprint;request=opaque()}
       const receipt=await client312(pc.value,source,session)('run313',{...run,requestId:request});
       if(host.isConnected)result313(pc.value,receipt.id,true)
     }catch(e){msg.textContent=why312(e)}
   },'primary');
   let pick,reviewPick,getReview,request,last,seq=0;
   function info(){
     const n=Number(count.value);help.textContent=n>0?'DSH 起草 1 次，再'+(reviewPick?.value?'评审并修订 ':'自查并修订 ')+n+' 轮。DSH 共调用 '+(n+1)+' 次，按账户计费。电脑保持在线，手机可以离开。':'填入修订轮数。'
   }
   const help=dim('');count.oninput=info;count.onchange=info;
   async function load(){
     const id=pc.value,k=++seq;start.disabled=true;choose.replaceChildren(dim('正在读取对话…'));review.replaceChildren();recent.replaceChildren();msg.textContent='';
     const ask=client312(id);
     ask('runs313').then(r=>{
       if(k!==seq||!r.items.length)return;
       recent.append(head('研究记录'));
       for(const a of r.items)recent.append(listItem('DSH',a.topic,labels313[a.state]+' · '+a.index+' / '+(a.cycles+1),()=>result313(id,a.id)))
     }).catch(()=>{});
     try{
       await index313(id,true);
       if(k!==seq||!host.isConnected)return;
       const hosts=cache313.get(id)?.hosts||[];ensure3(hosts.length,'DSH_MISSING');
       pick=select([...hosts.map(x=>[JSON.stringify([x.key,'']),'新对话 · '+x.label]),...entries313(id).map(r=>[JSON.stringify([r.source,r.sid]),r.title+' · '+r.source])],JSON.stringify([key,sid]));
       choose.replaceChildren(field('由 DSH 起草',pick));
       const engines=roomOf(id).engines;
       const names=['codex','agy','route'].filter(p=>engines?.[p]?.length&&(!id||roomOf(id)?.turns));
       reviewPick=select([['','DSH 自查'],...names.map(p=>[p,label[p]])],reviewer||names[0]||'');
       const detail=div();
       const draw=()=>{
         detail.replaceChildren();info();
         const p=reviewPick.value;if(!p)return;
         const chats=allThreads().filter(t=>t.id===id&&t.chat.provider===p&&canWrite(t)&&!t.chat.running);
         const which=select([['','新建评审对话'],...chats.map(t=>[t.cid,t.title])],reviewCid),box=div();
         const change=()=>{
           const t=chats.find(t=>t.cid===which.value);
           box.replaceChildren();const get=controls(box,id,p,t?.chat);
           getReview=()=>({p,...get(),cid:which.value,rev:t?.chat.rev||0})
         };
         which.onchange=change;detail.append(which,box);change()
       };
       reviewPick.onchange=draw;review.append(field('由谁评审',reviewPick),detail);draw();start.disabled=false
     }catch(e){choose.replaceChildren(dim(why312(e)))}
   }
   pc.onchange=load;host.append(field('执行电脑',pc),choose,review,field('修订轮数',count),topic,help,msg,start,recent);d.append(host);load()
 })
}
function result313(id,run,replace=false){
 if(replace)current=null;
 panel('研究进度',d=>{
   const box=el('section','studio313'),ask=client312(id);
   let timer,sig,active=true;
   clean.push(()=>{active=false;clearTimeout(timer)});
   d.append(box);box.append(dim('读取进度…'));
   async function paint(){
     try{
       const r=await ask('status313',{run});
       if(!active)return;
       const s=[r.state,r.turns.length,r.sid,r.updated].join(':');
       if(s!==sig){
         sig=s;
         const actions=row();
         box.replaceChildren(el('b','',r.topic),bar(badge(labels313[r.state]),dim('DSH 已完成 '+r.index+' / '+(r.cycles+1)+' 次')),actions);
         if(r.sid)actions.append(btn('查看 DSH 对话',()=>chat312({to:id,key:r.source},{id:r.sid,title:r.topic}),'link'));
         if(r.chat&&getThread(id,r.chat))actions.append(btn('查看评审',()=>launchExisting31({},{id,cid:r.chat}),'link'));
         if(live313(r.state))actions.append(btn('停止研究',async()=>{await ask('stop313',{run});clearTimeout(timer);await paint()},'danger'));
         if(r.reason)box.append(dim(why312(Error(r.reason))));
         if(r.estimate)box.append(dim(r.estimate.tokens.toLocaleString()+' tokens · DSH 估算 ¥'+r.estimate.low.toFixed(4)+' – '+r.estimate.high.toFixed(4)+'（低峰至高峰）'));
         for(const [i,t] of r.turns.entries())box.append(el('article','turn311',bar(el('b','',(i+1)+' · '+(label[t.agent]||'DSH')),dim(t.model||'')),text3102(t.text)));
         if(r.answer)box.append(btn('转交或同发',()=>assign({text:r.answer})));
       }
       if(live313(r.state))timer=setTimeout(paint,3000)
     }catch(e){if(active){sig=null;box.replaceChildren(dim(why312(e)),btn('重新读取',paint))}}
   }
   paint()
 },!replace)
}
// Only cache capabilities and stable device identifiers in the encrypted book.
// Never refresh the grant of an already queued message.
function rememberPeers313(){
 if(!baseBook.runs)return;
 let all=book.destinations313||[],dirty=false;
 for(const c of state.contacts){
   const last=all.find(d=>d.id===c.id);
   if(!c.trusted){if(last){all=all.filter(d=>d!==last);dirty=true}continue}
   const a=c.peer?.grant?c.peer:c.offline?.grant?c.offline:null;
   if(!a)continue;
   const record={id:c.id,name:c.name,grant:a.grant,engines:a.turns?a.engines:{},dsh:!!a.dsh312,hosts:a.dsh312?(cache313.get(c.id)?.hosts||last?.hosts||[]).map(h=>({key:h.key,label:h.label})):[]};
   if(JSON.stringify(record)!==JSON.stringify(last)){all=[...all.filter(d=>d!==last),record];dirty=true}
 }
 if(dirty){book.destinations313=all;saveBook().catch(()=>{})}
}
async function flush313(){
 for(const a of book.runs){
   const t=a.targets.find(t=>t.mail313&&t.phase==='queued');if(!t)continue;
   if(t.expires<Date.now()){t.phase='problem';t.reason='EXPIRED';await saveBook();continue}
   const c=lookup(t.id);
   if(t.event){
     const e=state.history.find(e=>e.id===t.event);
     if(e?.state==='done'){t.phase='accepted';await saveBook()}
     if(['stopped','interrupted','refused'].includes(e?.state)){t.phase='problem';t.reason=e.reason||'STOPPED';await saveBook()}
     continue
   }
   if(!c||!c.trusted||!c.peer.grant)continue;
   if(c.peer.grant!==t.grant313||(t.ds313&&!c.peer.dsh312)){t.phase='problem';t.reason='REVOKED';await saveBook();continue}
   t.phase='sending';await saveBook();
   try{
     if(t.ds313)await dispatch313(t,a.prompt,[]);
     else{t.event=await api({op:'dispatch',to:t.id,grant:t.grant313,delivery:t.delivery,text:a.prompt,p:t.p,model:t.model,effort:t.effort,rev:0,attachments:[]});t.phase='accepted'}
   }catch(e){t.phase=['TIMEOUT','NETWORK'].includes(e.message)?'unknown':'problem';t.reason=e.message}
   await saveBook()
 }
}
function mail313(preferred){
 panel('离线信箱',d=>{
   rememberPeers313();
   const devices=(book.destinations313||[]).filter(x=>lookup(x.id)?.trusted||state.pocket&&!lookup(x.id));
   const dest=select(devices.map(x=>[x.id,x.name+(lookup(x.id)?.peer.grant?' · 在线':' · 离线')]),preferred);
   const box=el('section','studio313'),compose=div(),messageBox=input('对方上线后交给助手','',true);
   d.append(box);
   const records=()=>book.runs.filter(j=>j.targets.some(t=>t.mail313));
   const repaint=()=>{
     const record=devices.find(d=>d.id===dest.value);if(!record)return;
     const to=record.id,live=lookup(to)?.peer?.grant,choices=[];
     for(const p of Object.keys(record.engines||{}))if(record.engines[p]?.length)choices.push([p,label[p]]);
     for(const h of record.hosts||[])choices.push(['dsh/'+h.key,'DSH · '+h.label]);
     const pick=select(choices),options=div(),notice=dim('');
     const savedDraft=[...drafts312].find(([k,v])=>k.startsWith(to+'|')&&v.text&&!v.files.length);
     if(savedDraft&&!messageBox.value)messageBox.value=savedDraft[1].text;
     let get;
     const draw=()=>{
       const p=pick.value;options.replaceChildren();
       if(p.startsWith('dsh/')){
         const source=p.slice(4);
         const targets=select([['','新对话'],...[...drafts312.keys()].filter(k=>k.startsWith(to+'|'+source+'|')).map(k=>[k.split('|')[2],'继续未发出的对话 · '+k.split('|')[2].slice(-6)])]);
         options.append(targets);get=()=>({ds313:true,source,sid:targets.value,p:'dsh'})
       }else if(p)get=modelPicker(options,{[p]:record.engines[p]},p)
     };
     pick.onchange=draw;draw();
     compose.replaceChildren();
     if(!record.hosts?.length&&record.dsh)compose.append(btn('读取这台电脑上的 DSH',async()=>{await index313(to,true);rememberPeers313();current=null;mail313(to)},'link'));
     if(!choices.length){compose.append(dim('请先在电脑在线时打开一次对话列表，记住可用的助手。'));return}
     compose.append(pick,options,messageBox,notice,btn(live?'现在发送':'上线后发送',async()=>{
       const prompt=messageBox.value.trim();ensure3(prompt&&prompt.length<=8000,prompt?'TOO_LONG':'TEXT');
       const t={...get(),id:to,grant313:record.grant,mail313:true,phase:'queued',delivery:opaque(),expires:Date.now()+86400000};
       t.name=record.name+' · '+(label[t.p]||'DSH');t.brief=label[t.p]||'DSH';t.icon=t.brief;
       const a={id:opaque(),at:now3(),title:prompt.slice(0,48),prompt,items:[],targets:[t]};
       if(!state.pocket&&!lookup(to)?.peer.grant){
         if(t.ds313)t.event=await api({op:'later313',to,source:t.source,sid:t.sid,grant:t.grant313,text:prompt,requestId:t.delivery});
         else t.event=await api({op:'later',to,p:t.p,model:t.model,effort:t.effort,text:prompt})
       }
       book.runs.unshift(a);await saveBook();current=null;mail313(to);sync313().catch(()=>{})
     },'primary'))
   };
   if(devices.length){dest.onchange=repaint;box.append(dest,compose);repaint()}
   else box.append(dim('还没有可投递的设备。先连接另一台电脑。'));
   box.append(dim('任务保留 24 小时。两端再次同时在线时送出。手机需打开 Mesh。权限有变会停下。'));
   if(!state.pocket)for(const c of state.contacts.filter(c=>c.trusted&&c.state==='offline'))box.append(row(btn('给 '+c.name+' 留言',()=>note(c.id),'link'),btn('传文件',()=>sendFile(c.id),'link')));
   for(const a of records()){
     const t=a.targets[0],line=el('section','metric313',runItem(a));
     if(t.phase==='queued')line.append(btn('撤回',async()=>{
       if(t.phase!=='queued')return;
       if(t.event)await api({op:'discard',to:t.id,id:t.event});
       t.phase='problem';t.reason='STOPPED';await saveBook();current=null;mail313(dest.value)
     },'link'));
     box.append(line)
   }
   for(const e of state.history.filter(e=>e.state==='queued'&&!records().some(a=>a.targets[0].event===e.id)))box.append(listItem('link',e.title,e.device||'待上线',()=>detail(e.id)))
 })
}

