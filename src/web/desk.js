'use strict';
const $=s=>document.querySelector(s),main=$('#main'),modal=$('#layer'),body=$('#inside'),toast=$('#toast');
let view='home',state,api,refreshPanel,signature='',stack=[],current,timer,polling=false,clean=[],slot=0,toastT,blocked=false;
const label={codex:'Codex',agy:'Antigravity',route:'Codex · 中转 API'};
const states={confirm:'核对身份',paired:'已连接',pending:'等对方确认',blocked:'已移除',offline:'已离线',done:'已完成',refused:'未接受',stopped:'已停止',interrupted:'已中断',running:'处理中',accepted:'对方处理中',waiting:'等回执',queued:'待上线'};
const errors={MESH_FULL:'这个网格已满（20 台）。请先移除不用的设备。',CODE_EXPIRED:'连接码已失效或网络不通。请检查网络，在电脑上换一个码再扫。',INVITE_FAILED:'没能生成连接码。请让邀请方先确认这台电脑。',PAIR_REMOVED:'这台设备已移除。请用电脑上的新邀请重新连接。',DUPLICATE316:'此设备已在另一个页面连接。',COMMUNITY_BUSY:'公共服务繁忙，稍后会自动重试。本机工作不受影响。',REVOKE_PENDING:'已在本机移除，联网后会继续通知服务。',NO_REPLY:'助手结束了本轮，没有返回文字。',PERMISSION_DECLINED:'已拒绝。助手已结束本轮。',OWNER_OFFLINE:'这轮任务所在的 Codex 服务未提供控制接口。可改用原客户端队列。',NOT_ACTIVE:'该回合已经结束',QUEUE_FAILED:'原生队列没有接收消息',PLATFORM_POLICY:'原生服务未接受完整执行设置',DESKTOP_ONLY:'大文件需要两台电脑都使用新版 Mesh，并开放收件。',NOT_RELAY:'服务地址或网格编号不匹配，原连接已保留。',STARTER:'请把启动器和 Mesh 放在同一个目录',ALREADY:'已经在用这个地址了',DISK_BUDGET:'工作台空间不足，请先清理旧文件。',STOPPED:'任务已停止',TARGETS:'选一到四个评审助手，每台设备选一个',NO_REPLIES:'没有收到可用的评审意见',RESTART:'进程已重启，请先核对原对话',CODE_MISMATCH:'核对码不一致',NOT_PRIVATE:'没有可用的专用网络。可改用同步文件夹或自建服务。',LOGIN:'先在本机登录这个助手',NO_AGENT:'本机未找到官方客户端',BUDGET:'请让对方开放助手并分配回合',MODEL_UNKNOWN:'这台设备没开放该模型',MODEL_MISMATCH:'客户端未切到所选模型',WAIT_LINK:'连接断了，正在重试',USB:'请用数据线接一部安卓手机，在手机上允许 USB 调试。已接好就检查端口是否被占用。',NO_ADB:'未找到 Android 平台工具',NO_ROUTE:'请先在本机的 Codex 配好 API',CHOOSE_ROUTE:'在设置里登记中转模型',USB_MODE:'请在开网格的电脑上连接手机',PIN_FAILED:'服务证书已变化，重新核对邀请',NOT_SYNCED:'正在同步，稍后再试',ADDRESS:'请填写服务根地址，例如 https://mesh.example.org',STALE:'对话已更新，请打开最新内容重试',BUSY:'还有任务在进行，稍后再试',READ_ONLY:'这段对话目前只能看',EXPIRED:'已过期，请让对方重新开放',REVOKED:'对方已更改权限',OFFLINE:'设备离线，重连后再发',CAPACITY:'等待中的任务太多，稍后再试',FILE_LIMIT:'请检查文件大小和对方接收设置',DISK_BUDGET:'存储空间或接收额度不足',NO_HOOK:'原客户端尚未接入这个项目',AMBIGUOUS_OWNER:'多个客户端正在操作同一段对话，请先保留一个',HOOK_CONFLICT:'项目已有同名回调，请检查 hooks.json',BAD_FILE:'文件校验失败',NO_RECEIVE:'对方暂停了接收文件',INVITE:'邀请无效，请从开网格的电脑复制完整内容',NO_PAIR:'还没有选择设备',BUSY_PORT:'本机的连接端口正在使用',PACKET:'收到无法识别的数据，正在重试',TEXT:'请输入 1 到 8000 个字',FOLDER:'请选择已有的同步文件夹',SCAN:'请用相机扫电脑上的邀请二维码',HTTPS:'请在安全浏览器中打开邀请链接',STORAGE:'请用普通浏览窗口打开',CHAT_LIMIT:'本机已满 60 段对话，先移除不用的副本',SHARE_LIMIT:'每台设备最多共享 12 段对话',TIMEOUT:'助手超时了',NO_MESSAGES:'这段对话还没有可读内容',TOOL_REQUEST:'这次请求需要在原客户端处理',NO_MODELS:'没有可用的模型',UNSUPPORTED:'此浏览器还不支持设备加密',NETWORK:'工作台已关闭，重新启动 Mesh 即可',INVALID:'请检查输入内容'};
function message(e){return errors[e.message||e]||'没有完成 · '+String(e.message||e).slice(0,55)}
function tip(s){(modal.open?modal:document.body).append(toast);toast.textContent=s;clearTimeout(toastT);toastT=setTimeout(()=>toast.textContent='',3800)}
function el(tag,cls,...children){let x=document.createElement(tag);if(cls)x.className=cls;for(let c of children)if(c!==undefined&&c!==null&&c!==false)x.append(c);return x}
const div=(...c)=>el('div','',...c),dim=s=>el('p','dim',s),mono=s=>el('div','mono',s),row=(...c)=>el('div','row',...c),bar=(...c)=>el('div','bar',...c),empty=s=>el('div','empty',s),head=s=>el('h3','sectionHead',s),badge=(s,w=false)=>el('span','badge'+(w?' warn':''),s);
function btn(s,fn,cls=''){let x=el('button',cls,s);x.type='button';if(s==='×'||s==='✕')glyph38(x,'close','移除');else if(typeof s==='string'&&s.endsWith(' ×')){x.replaceChildren(s.slice(0,-2),svg38('close'));x.setAttribute('aria-label','移除 '+s.slice(0,-2))}x.onclick=async()=>{if(x.disabled)return;x.disabled=true;try{await fn()}catch(e){tip(message(e))}finally{x.disabled=false}};return x}
function field(title,x){if(x.type==='number')return stepper38(title,x);return el('label','',title,x)}
function input(p='',v='',multi=false){let i=el(multi?'textarea':'input');i.placeholder=p;i.value=v;i.autocomplete='off';return i}
function select(items,val){let x=el('select');if(items.some(o=>/^(?:选择|请选择).{0,9}对话|(?:Codex|DSH|Antigravity|Gemini|ChatGPT)\s*[·/]/.test(o[1])))x.dataset.find315='';for(let [k,v] of items)x.add(new Option(v,k));if(items.some(o=>o[0]===val))x.value=val;return x}
function check(label,on){let x=el('input');x.type='checkbox';x.checked=on;return [x,el('label','row choice38',x,el('span','',label))]}
function when(t){return t?new Date(t*1000).toLocaleTimeString('zh-CN',{hour:'2-digit',minute:'2-digit'}):'—'}
function messageTime316(value){
 if(!value)return null;
 const n=Number(value),d=new Date(Number.isFinite(n)?(n<1e12?n*1000:n):value);
 if(!Number.isFinite(d.getTime())||d.getFullYear()<2000)return null;
 const today=new Date(),yesterday=new Date(today);yesterday.setDate(today.getDate()-1);
 const pad=x=>String(x).padStart(2,'0'),hm=pad(d.getHours())+':'+pad(d.getMinutes());
 const md=pad(d.getMonth()+1)+'/'+pad(d.getDate()),date=d.getFullYear()+'/'+md;
 const prefix=d.toDateString()===today.toDateString()?'':d.toDateString()===yesterday.toDateString()?'昨天 ':d.getFullYear()===today.getFullYear()?md+' ':date+' ';
 const out=el('time','time316',prefix+hm);
 out.dateTime=d.toISOString();out.title=date+' '+hm+':'+pad(d.getSeconds());
 out.setAttribute('aria-label',out.title);return out
}
function size(n){return n<1024?n+' B':n<1048576?(n/1024).toFixed(1)+' KiB':(n/1048576).toFixed(1)+' MiB'}
function stamp(s){return el('span','stamp'+(s==='↗'||s==='+'?' orange':''),s)}
function entry(icon,title,desc,fn,end){let x=btn('',fn,'entry');x.append(stamp(icon),el('div','grow',el('b','',title),el('small','preview',desc)),end||el('small','','›'));return x}
function clearPanel(){dismiss38();modal.classList.remove('wide31');for(let f of clean)f();clean=[];refreshPanel=null;body.replaceChildren();toast.textContent=''}
function panel(title,make,remember=true){
  if(remember&&modal.open&&current)stack.push(current);
  clearPanel();current=[title,make];$('#caption').textContent=title;$('#back').hidden=!stack.length;
  const fresh=!modal.open;if(fresh)modal.showModal();body.scrollTop=0;make(body);if(fresh)expand38(modal);else reveal37(body)
}
function close(){if(modal.open)retract38(modal);modal.close();clearPanel();current=null;stack=[]}
function back(){if(stack.length)panel(...stack.pop(),false);else close()}
$('#back').onclick=back;$('#close').onclick=close;modal.oncancel=e=>{e.preventDefault();close()};
modal.onclick=e=>{if(e.target===modal){const b=modal.getBoundingClientRect();if(e.clientX<b.left||e.clientX>b.right||e.clientY<b.top||e.clientY>b.bottom)close()}};
function ask(title,detail,action,fn){panel(title,d=>d.append(el('p','',detail),bar(btn('返回',back),btn(action,fn,'danger'))))}
const peers=()=>state.contacts.filter(v=>v.state==='paired'&&v.peer.grant),lookup=id=>state.contacts.find(c=>c.id===id);
const privateLocal=()=>!state.pocket;
async function update(force=false){
  if(polling&&!force)return;
  polling=true;let n=++slot;
  try{
    let next=await api({op:'state',tag:force?undefined:state?.tag});if(n!==slot||next.unchanged)return;
    if(state)for(const before of state.contacts||[]){
      const after=next.contacts.find(c=>c.id===before.id);
      const grant=before.peer?.grant||before.held321;
      if(grant&&grant!==(after?.peer?.grant||after?.held321))clearReader392(before.id)
    }
    state=next;sync38(next);
    let sig=JSON.stringify([view,state.live,state.serial,state.pending312,state.fault,state.usb,prompts395().map(t=>[t.id,t.cid,t.chat.execution.inbox395.id]),state.contacts.map(c=>[c.id,c.state,c.peer.grant,c.held321,c.peer.turns,c.trusted,c.peer.official311,c.grant?.webRead311,c.peer.dsh312,c.peer.pending312,c.grant?.dsh312]),state.me.loading]);
    if(force||sig!==signature){signature=sig;render();if(refreshPanel)refreshPanel()}
  }finally{polling=false}
}
async function act(a,s='已更新',leave=true,file){
  let v=await api(a,file);if(leave)close();await update(true);if(s)tip(s);return v
}
function viewTo(v){if(view==='thread'&&v!=='thread')leave321();if(modal.open)close();dismiss38();const change=view!==v;view=v;rememberView321();render();if(change)pour38(main);window.scrollTo(0,0)}
document.querySelectorAll('nav button').forEach(b=>b.onclick=()=>viewTo(b.dataset.view));
$('#brand').onclick=e=>{e.preventDefault();viewTo('home')};$('#settings').onclick=()=>settings();
const logoPhone='<svg viewBox="0 0 32 32" fill="none" stroke="currentColor" stroke-width="2"><rect x="8" y="3" width="16" height="26" rx="4"/><path d="M13 6h6m-6 19h6"/></svg>';
const logoPc='<svg viewBox="0 0 32 32" fill="none" stroke="currentColor" stroke-width="2"><rect x="4" y="5" width="24" height="17" rx="4"/><path d="M16 22v5M10 27h12M9 13l4 3-4 3m7-1h6"/></svg>';
const logoPlus='<svg viewBox="0 0 32 32" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M5 16h22M16 5v22"/></svg>';
function scene(){
  let wrap=el('section','scene'),pe=state.contacts.filter(c=>c.state!=='blocked').sort((a,b)=>Number(b.online)-Number(a.online));
  const compact=innerWidth<=700,max=compact?3:6;
  let items=pe.slice(0,max);if(!items.length)items=[null];
  const points=items.length===1?[[29,54],[71,47]]:items.length===2?[[50,63],[23,34],[77,34]]:
    compact?[[28,34],[72,34],[28,69],[72,69]]:[[50,52],...items.map((_,i)=>[50+36*Math.cos(i*2*Math.PI/items.length-.55),51+26*Math.sin(i*2*Math.PI/items.length-.55)])];
  const ns='http://www.w3.org/2000/svg';let svg=document.createElementNS(ns,'svg');svg.classList.add('field');svg.setAttribute('viewBox','0 0 1000 400');svg.setAttribute('preserveAspectRatio','none');
  function path(d,color,width,cn){let v=document.createElementNS(ns,'path');for(let [k,val] of Object.entries({d,stroke:color,'stroke-width':width,fill:'none','vector-effect':'non-scaling-stroke'}))v.setAttribute(k,val);if(cn)v.setAttribute('class',cn);svg.append(v)}
  for(let j=0;j<24;j++){
    let a=250+j*12,b=55+j*4;
    path('M '+(500-a)+' 200 a '+a+' '+b+' '+(-14+j*.5)+' 1 0 '+(a*2)+' 0 a '+a+' '+b+' '+(-14+j*.5)+' 1 0 '+(-a*2)+' 0','#899ed425',.75)
  }
  for(let i=1;i<points.length;i++){
    let [x,y]=points[0],[u,v]=points[i],p='M '+x*10+' '+(y*4-18)+' Q '+(x+u)*5+' '+(Math.min(y,v)*4-78)+' '+u*10+' '+(v*4-18);
    path(p,'#839ce6',1.4);if(items[i-1]?.online)path(p,'#4059be',2.7,'moving')
  }
  wrap.append(svg);
  let tag=el('div','tag',state.room?'网格 '+state.room:'本机');
  let status=el('div','row',el('span','dot '+(state.live?'on':'')),tag);
  wrap.append(bar(status,el('span','tag',state.pocket?'手机':'')));
  points.forEach(([x,y],i)=>{
    let c=items[i-1],isMe=i===0,add=!isMe&&!c;
    let b=btn('',()=>isMe?(state.pocket?settings():localMenu()):c?device(c.id):connection38(),'node '+(isMe?'own':add||c?.state==='confirm'?'new':''));
    b.style.left=x+'%';b.style.top=y+'%';
    let icon=el('i');icon.innerHTML=isMe?'<img src="/icon192.png" alt="">':add?logoPlus:((isMe&&state.pocket)||c?.form==='mobile')?logoPhone:logoPc;
    b.append(icon,el('b','',isMe?state.name:c?c.name:state.live?'添加设备':'连接设备'),el('em','',isMe?(state.pocket?'本机':'本机 · '+Object.keys(state.me.engines).length+' 个助手'):c?states[c.state]:state.live?'扫码或邀请':'创建或加入网格'));
    b.dataset.addr=isMe?'self':c?.id||'';wrap.append(b)
  });
  wrap.append(el('div','foot',el('span','',state.live?({local:'本机直连',host:'专用网络',folder:'同步文件夹',join:'网格直连',web:'自建服务'})[state.kind]:state.kind?'正在重连':'本机工作台'),el('span','mono',pe.length?peers().length+' / '+pe.length+' 已连接':'')));
  enableLinks(wrap);
  return wrap
}
function intro(tag,title,button){return el('div','bar intro',div(el('span','tag',tag),el('h1','',title)),button)}
function render(){if(state)renderWorkspace()}
function detail(key){panel('任务详情',d=>{
 function paint(){const e=state.history.find(x=>x.id===key);if(!e)return;
 d.replaceChildren(bar(el('h3','',e.title),badge(states[e.state])),dim([e.device,e.model,e.effective&&e.effective!==e.model?'实际 '+e.effective:'',when(e.at)].filter(Boolean).join(' · ')));
 if(e.total)d.append(dim('已核对 '+size(e.progress||0)+' / '+size(e.total)));
 if(e.note)d.append(el('div','msg user',e.note));
 if(e.answer)d.append(el('div','msg',e.answer));if(e.materials?.length)d.append(receiptView(e.materials));
 if(e.reason)d.append(dim(message(e.reason)));
 if(e.reviewNote)d.append(dim(e.reviewNote));
 if(['accepted','waiting'].includes(e.state)&&['ask','dispatch'].includes(e.kind))d.append(btn('请对方停止本轮',()=>act({op:'interrupt',to:e.peerId,id:e.id},'已请求停止'),'danger'));
 if(!state.pocket&&e.state==='queued'&&['ask','dispatch','model','pull'].includes(e.kind))d.append(btn('取消排队',()=>act({op:'discard',to:e.peerId,id:e.id},'已取消排队'),'link'));
 if(!state.pocket&&['queued','waiting'].includes(e.state)&&['file','note'].includes(e.kind))d.append(btn('停止重发',()=>act({op:'discard',to:e.peerId,id:e.id},'已取消重发'),'link'));
 if(e.kind==='panel'){
   d.append(bar(head(e.phase),badge((e.parts||[]).filter(x=>x.state==='done').length+' / '+e.members.length)));
   for(let item of e.parts||[]){
     const lines=el('details','',el('summary','',item.name+' · '+item.model+' · '+states[item.state]));
     if(item.answer)lines.append(el('div','msg',item.answer));if(item.event&&state.history.some(x=>x.id===item.event))lines.append(btn('查看原答复',()=>detail(item.event),'link'));if(item.reason)lines.append(dim(message(item.reason)));d.append(lines)
   }
 }
 if(e.materials?.length)d.append(receiptView(e.materials));
 if(e.state==='running'&&['panel','agent'].includes(e.kind)&&!state.pocket)d.append(btn('停止本轮',()=>act({op:'cancel',id:key},'已请求停止'),'danger'));
 if(e.chat){let remote=e.way==='out',c=(remote?lookup(e.peerId)?.peer?.chats:state.me.chats)?.find(t=>t.id===e.chat);
 if(c)d.append(btn('打开对话',()=>chat(c.id,remote?e.peerId:''),'primary'))}
 if(e.asset&&state.files.some(f=>f.id===e.asset))d.append(btn('打开文件',()=>fileView(e.asset),'primary'));
 if(e.way==='in'&&lookup(e.peerId)?.state==='paired')d.append(btn('回复',()=>note(e.peerId)))}
 refreshPanel=paint;paint()
})}

function setupRoom(initial){
 panel('连接设备',d=>{
 let name=input('方便认出的名字',state.name==='我的电脑'?'主电脑':state.name);name.maxLength=30;
 let kind=select([['web','固定地址 · 手机和电脑可跨网'],['join','加入已有网格'],['nearby','在附近找电脑'],['local','连接安卓手机 · 数据线'],['host','新建 · 专用网络'],['folder','新建 · 共享或同步文件夹']],(typeof initial==='string'?initial:'')||'web');
 let folder=input('同步文件夹路径'),inviteText=input('粘贴 FAM3- 开头的邀请','',true),ip=select([]),address=input('https://mesh.example.org'),part=el('div','form');
 const folderRow=()=>div(field('共享位置',folder),btn('选择文件夹',async()=>{let path=await pickFolder38(folder.value);if(path)folder.value=path},'link'));
 let near=select([]),pin=input('电脑上显示的入网码');
 let submit=btn('连接',async()=>{
   let data={op:'open',kind:kind.value,name:name.value,folder:folder.value,invite:inviteText.value.trim(),ip:ip.value,url:address.value,near:near.value,pin:pin.value};
   if(data.kind==='web'){
     const move=async()=>{await act({op:'moveRelay',url:address.value,name:name.value},'已连接');await invite()};
     if(state.kind)ask('换到固定地址','保留本机身份、配对和共享。其他电脑也要切换到这个地址。','检查并切换',move);else await move();return
   }
   if(data.kind==='join'&&!data.invite)throw Error('INVITE');
   let go=async()=>{await api(data);close();await update(true);if(!['join','nearby'].includes(data.kind)&&state.live)await invite();else tip('正在查找设备')};
   if(state.kind)ask('切换网格','当前设备会断开。原来的对话和文件保留在本机。','切换',go);else await go()
 },'primary');
 function folderInvite(){
   try{let x=inviteText.value.trim().slice(5).replace(/-/g,'+').replace(/_/g,'/');return JSON.parse(atob(x)).url==='folder'}catch{return false}
 }
 function draw(){
   part.replaceChildren();submit.disabled=false;
   if(kind.value==='join'){
     let place=div();let update=()=>{place.replaceChildren();if(folderInvite())place.append(folderRow())};inviteText.oninput=update;update();
     part.append(dim('在另一台电脑点「邀请设备」，把邀请粘贴到这里。'),inviteText,place)
   }else if(kind.value==='nearby'){
     submit.disabled=true;
     const find=btn('查找附近电脑',async()=>{
       let list=await api({op:'nearby'});if(!list.length){tip('没发现设备。请在主电脑点「让附近电脑发现」。');return}
       if(kind.value!=='nearby')return;
       near=select(list.map(x=>[x.id,x.name]));part.replaceChildren(field('附近的电脑',near),field('入网码',pin),find);submit.disabled=false
     });
     part.append(dim('两台电脑连同一个专用网络。在主电脑点「邀请设备」，再让附近电脑发现它。'),find)
   }else if(kind.value==='local'){
     part.append(dim('用数据线把安卓手机接到这台电脑。网格建好后，点「接通安卓」再扫码。'))
   }else if(kind.value==='folder'){
     part.append(dim('两台电脑都选同一个同步目录。换一台电脑后，路径可以不同。消息速度取决于同步软件。'),folderRow())
   }else if(kind.value==='web'){
     address33(part,address)
   }else{
     let msg=dim('正在查找专用网络…');part.append(msg);submit.disabled=true;
     api({op:'interfaces'}).then(ifs=>{
       if(kind.value!=='host')return;
       if(!ifs.length){msg.textContent=errors.NOT_PRIVATE;return}
       ip=select(ifs.map(x=>[x.ip,x.name+' · '+x.ip]));msg.textContent='两台电脑需能互相访问。整个网格由这台电脑转发。';part.append(ip);submit.disabled=false
     }).catch(()=>msg.textContent=errors.NOT_PRIVATE)
   }
 }
 kind.onchange=draw;draw();d.append(field('这台设备叫',name),field('连接方式',kind),part,submit)
 })
}
async function invite(v='all'){
 const data=await api({op:'invite'});
 if(data.until){
   return panel(v==='phone'?'连接手机':'连接另一台电脑',d=>{
     const hint=dim(''),code=div(),list=div();
     if(v==='phone'){
       const qr=el('img','qr');qr.src=data.qr;qr.alt='一次性连接码';
       code.append(dim('打开手机 Mesh，点「扫描连接码」。也可以用系统相机打开网页版。'),qr)
     }else{
       code.append(dim('在另一台电脑点「添加设备 → 我有邀请」，粘贴这次邀请。'),
         btn('复制邀请',async()=>{await navigator.clipboard.writeText(data.join);tip('已复制')},'primary'))
     }
     const controls=row(btn('换一个码',()=>invite(v),'link'),btn('取消邀请',async()=>{await api({op:'cancel316',claim:data.claim});close();tip('邀请已取消')},'link'));
     const initial=new Set(state.contacts.filter(c=>c.online&&!c.trusted).map(c=>c.id));
     let shown='';
     function draw(){
       const left=Math.max(0,data.until-Math.floor(Date.now()/1000));
       const fresh=state.contacts.filter(c=>c.online&&!c.trusted&&c.state==='confirm'&&c.code);
       if(!left||fresh.some(c=>!initial.has(c.id)))code.replaceChildren();
       hint.textContent=fresh.length?'点开设备，核对两边的短码。':!code.childElementCount?'需要再连一台？请换一个码。':'仅用一次，'+Math.floor(left/60)+' 分 '+left%60+' 秒后失效。';
       const ids=fresh.map(c=>c.id).join(',');if(ids===shown)return;shown=ids;
       list.replaceChildren(...fresh.map(c=>entry('↗',c.name,states[c.state],()=>device(c.id))))
     }
     d.append(code,hint,list,controls);draw();
     const clock=setInterval(()=>{if(hint.isConnected)draw()},1000);clean.push(()=>clearInterval(clock));
     refreshPanel=draw
   },false)
 }
 panel('邀请设备',d=>{
   if(state.kind==='host'){
      const area=div();
      d.append(btn('让附近电脑发现',async()=>{
        const pin=await api({op:'broadcast'});
        area.replaceChildren(dim('5 分钟内，在另一台电脑选「在附近找电脑」，输入下面的入网码。'),el('div','key',pin),btn('停止附近发现',async()=>{await api({op:'silence'});area.replaceChildren()},'link'))
      },'primary'),area)
   }
   if((v!=='phone'||!data.phone)&&state.kind!=='local'){
     let t=input('',data.join,true);t.readOnly=true;t.className='mono';
     d.append(head('另一台电脑'),dim('另一台电脑打开 Mesh，选「我有邀请」，粘贴这段内容。'),t,btn('复制邀请',async()=>{await navigator.clipboard.writeText(data.join);tip('已复制')},'primary'))
   }
   if(data.phone&&v!=='computer'){
     let qr=el('img','qr');qr.src=data.qr;qr.alt='用系统相机扫码加入';
     d.append(head('手机和平板'));
     if(['host','local'].includes(state.kind)){
       let usb=btn(state.usb?'断开 USB':'接通安卓',async()=>{let on=await act({op:'usb'},'',false);usb.textContent=on?'断开 USB':'接通安卓';tip(on?'已接通，现在扫码':'已断开')},'primary');
       d.append(dim('用数据线接好安卓手机，允许 USB 调试。点「接通安卓」后再扫码。'),usb)
     }else d.append(dim('打开 Mesh 安卓版点「扫描连接码」，或用系统相机扫码打开网页版。'));
     d.append(qr,dim('两边点开设备名，核对显示的数字和字母。'))
   }
   const arr=div();function tick(){arr.replaceChildren();for(let c of state.contacts.filter(c=>c.state==='confirm'||c.state==='pending'))arr.append(entry('◈',c.name,states[c.state],()=>device(c.id)))}
   tick();refreshPanel=tick;d.append(arr,btn('回到连接',close))
 })
}
function device(id){
 panel('设备',d=>{
   let own=privateLocal();
   function draw(){
     const c=lookup(id);d.replaceChildren();
     if(!c){d.append(empty('设备已离开'));return}
     let p=c.peer,me=c.grant;
     d.append(bar(el('h2','',c.name),badge(states[c.state])));
     if(c.trusted&&privateLocal()){
       const role=me.library392;
       d.append(listItem('link','对话权限',c.mine316?'我的设备 · '+(me.webRead311&&me.dsh312&&!me.hidden392?.length?'默认全开':'已自定义'):role==='control'?'原生助手与对话':role==='read'?'只读全部对话':'逐段分享',()=>librarySettings392(c)))
     }
     if(c.state==='offline'){d.append(dim('连接恢复后会自动重连。'),btn('离线信箱',()=>mail313(id)));if(c.trusted&&privateLocal()){d.append(dim('留言和文件最多等 7 天。'+(c.queued?'已排队 '+c.queued+' 项。':'')),row(btn('留言',()=>note(id)),btn('传文件',()=>sendFile(id))));if(c.offline?.turns&&Object.values(c.offline.engines).some(a=>a.length))d.append(btn('上线后交给助手',()=>later33(c),'primary'))}}
     if(!c.trusted&&c.code&&c.online){
       d.append(dim('确认两台设备的核对码完全一致。'),el('div','key',c.code));
       if(privateLocal()){
         const [flag,line]=check('我的设备 · 默认全开',own);
         const note=dim('');
         flag.onchange=()=>{own=flag.checked;note.textContent=own?'可长期读写对话、操作助手和官网、处理审批、收发文件。付费模型会消耗本机额度。':'只收发留言和文件。之后可以单独开放对话。'};
         flag.onchange();d.append(line,note)
       }
       d.append(btn('核对码一致，连接',()=>act({op:'trust',to:id,code:c.code,mine316:own},'已确认'),'primary'))
     }
     if(c.state==='pending')d.append(dim('在对方设备上点开本机名字，确认核对码。'));
     if(c.state==='paired'&&p.grant){
       if(p.browse34&&!p.index392)d.append(btn('找这台电脑的原生对话',()=>directory34(id),'primary'));
       for(const r of p.webRoutes||[])d.append(btn('发给 '+r.title,()=>sendRoute34(r,id)));
       d.append(btn('查看这台设备的对话',()=>directoryFor(c.id),'primary'));
       if(p.turns&&Object.keys(p.engines).length)d.append(btn('交给这台电脑',()=>assign({hint:c.id})));
       d.append(row(btn('给设备留言',()=>note(id)),btn('传文件',()=>sendFile(id))),head('对方的助手'));
       if(Object.keys(p.engines).length){
         d.append(dim(Object.keys(p.engines).map(k=>label[k]).join(' · ')+(p.turns===unlimited34?' · 不限回合':'，还可用 '+p.turns+' 回合')));
         if(p.turns)d.append(row(btn('新对话',()=>newThread(id),'primary'),privateLocal()&&btn('委托并复核',()=>compose('delegate',id))))
       }else d.append(dim('对方还没开放助手。'));
       for(let t of p.chats)d.append(chatEntry(t,id));
       if(privateLocal()){
         d.append(head('我的共享'),dim(me.services.length?'已开放 '+me.services.map(x=>label[x]).join('、')+(me.turns===unlimited34?' · 不限回合':' · 还可用 '+me.turns+' 回合'):'对方暂时不能调用本机助手。'),row(btn('分配权限',()=>grants(c),'primary'),btn('分享对话',()=>chooseChat(id))))
       }
     }
     if(c.trusted&&privateLocal())rights33(d,c);
     if(c.trusted)d.append(btn('移除设备',()=>ask('移除 '+c.name,'停止这台设备的任务和共享。已经收到的副本会保留。','移除',()=>act({op:'block',to:id},'已移除')),'link'))
   }
   draw();refreshPanel=draw
 })
}
function grants(c){
 panel(c.name+'的权限',d=>{
   const choices={};let g=c.grant;
   if(g.library392)d.append(dim('保存自定义权限后，将改为逐段分享。'));
   d.append(dim('选择这台设备能用的模型。'));
   for(let [p,models]of Object.entries(state.me.engines)){
     const group=el('details'),list=el('div','choices');group.open=p==='codex'||Object.keys(state.me.engines).length===1;
     const summary=el('summary');let set=choices[p]=new Set(g.models[p]||[]);
     const updateLabel=()=>summary.textContent=label[p]+' · '+set.size+' / '+models.length;updateLabel();
     group.append(summary);
     if(p==='route')group.append(dim('按本机 API 计费。密钥留在这台电脑上。'));
     for(let m of models){
       let [box,l]=check(m.name,set.has(m.id));box.value=m.id;box.onchange=()=>{if(box.checked)set.add(m.id);else set.delete(m.id);updateLabel()};list.append(l)
     }
     group.append(list);d.append(group)
   }
   if(!Object.keys(choices).length)d.append(dim('暂时没有可用的助手。去设置里重新检测。'));
   const mode34=select([['','跟随本机设置'],...rights34],g.scope34?.mode||'');
   const [browse,viewNative]=check('允许查找并接入原生对话',g.browse34);
   d.append(viewNative,dim('可读写所选项目的对话。留空可查找已开放助手的所有项目。'),field('新建和首次接入时的权限',mode34));
   const project=project34(d,g.scope34?.cwd||'');
   const turns=input('',c.daily||g.turns||6);turns.type='number';turns.min=1;turns.max=unlimited34;const [unlimited,forever]=check('不限回合',g.turns===unlimited34);if(unlimited.checked)turns.value=6;turns.disabled=unlimited.checked;unlimited.onchange=()=>turns.disabled=unlimited.checked;
   let hours=select([['1','1 小时'],['8','8 小时'],['24','1 天'],['168','7 天'],['720','30 天'],['8760','一年'],['0','直到我撤销']],c.permanent?'0':'24');
   let [daily,dailyLabel]=check('每天重置回合数',!!c.daily);
   let [recv,lab]=check('允许发文件到本机',g.receive);
   const chats=state.me.chats,extra=select([['','不添加对话'],...chats.map(t=>[t.id,(label[t.provider]||t.provider)+' · '+t.title])]),step=select([['read','只允许查看'],['write','允许续写和换模型']]);
   const options=el('div','form');if(chats.length){options.append(field('同时分享一段对话',extra));extra.onchange=()=>{options.replaceChildren(field('同时分享一段对话',extra));if(extra.value){let q=chats.find(t=>t.id===extra.value);step.value='read';step.disabled=!!q.readonly;options.append(field('对方可以',step),dim('共享这段对话里的消息和已发布的成果。'))}}}
   d.append(forever,field('可用回合',turns),dailyLabel,field('有效期',hours),lab,options,dim('修改权限会停止这台设备正在提交的任务。'),
     btn('保存权限',()=>{let models={};for(let k in choices)if(choices[k].size)models[k]=[...choices[k]];
       return act({op:'grant',to:c.id,models,browse:browse.checked,project:{cwd:project.value,mode:mode34.value},turns:Object.keys(models).length?(unlimited.checked?unlimited34:Number(turns.value)):0,hours:Number(hours.value),daily:!unlimited.checked&&daily.checked,receive:recv.checked,includeChat:extra.value,level:step.value,chatRev:chats.find(t=>t.id===extra.value)?.rev},'权限已更新')},'primary'),
     btn('暂停助手和收件',()=>act({op:'grant',to:c.id,models:{},turns:0,receive:false},'已暂停'),'link'))
 })
}
function localMenu(){
 panel('本机助手',d=>{
   function draw(){d.replaceChildren(dim('在这台电脑上发起，随时分享给其他设备。'));
   for(let k of Object.keys(label)){
     let count=state.me.engines[k]?.length;
     if(k==='route'&&!count)continue;
     d.append(entry('✳',label[k],count?count+' 个模型':state.me.loading?'检测中…':message(state.me.errors[k]||'NO_AGENT'),()=>count?newThread('',k):settings()))
   }
   d.append(btn('读取已有对话',()=>oldList()),btn('设置中转 API',routeSettings,'link'))}
   draw();refreshPanel=draw
 })
}
function routeSettings(){
 panel('Codex 中转 API',d=>{
  let models=input('一个模型名占一行',(state.route||[]).join('\n'),true);
  d.append(dim('沿用这台电脑的 Codex 配置。填入服务支持的模型名，密钥留在 Codex 里。'),models,dim('中转服务可能按量收费。修改后需要重新分配权限。'),
    btn('保存模型',()=>act({op:'route',models:models.value.split(/[\s,，]+/).filter(Boolean)},'已更新本机模型'),'primary'))
 })
}
function settings(){panel('设置',preferences38)}

function picker(id,filter=()=>true){
 const opts=peers().filter(filter);
 return select(opts.map(c=>[c.id,c.name]),id)
}
function recipient(id){
 return select(state.contacts.filter(c=>c.state==='paired'&&c.peer.grant||privateLocal()&&c.trusted&&c.state==='offline').map(c=>[c.id,c.name+(c.online?'':' · 上线后送达')]),id)
}
function noLink(d){d.append(empty('先连接一台设备。'),btn('回到连接',()=>{close();viewTo('net')},'primary'))}
function note(id=''){
 panel('设备留言',d=>{
   let to=recipient(id),t=input('写给另一台设备的消息','',true);if(!to.value)return noLink(d);
   d.append(dim('留言只在对方工作台显示，不调用助手。'),field('发到',to),t,btn('发送',()=>act({op:'note',to:to.value,text:t.value},'已发出'),'primary'))
 })
}
function modelPicker(d,engines,initial,chat){
 let box=el('div','form'),names=chat?[chat.provider]:Object.keys(engines);
 names=names.filter(k=>engines[k]?.length);if(!names.length)return null;
 let p=select(names.map(k=>[k,label[k]]),initial),sel,eff;
 function update(){
   box.replaceChildren();let models=engines[p.value];sel=select(models.map(m=>[m.id,m.name]),chat?.model);
   let effortBox=div();
   function think(){
    let m=models.find(x=>x.id===sel.value);effortBox.replaceChildren();eff=null;
    if(m.efforts?.length){
      let translate={minimal:'很低',low:'低',medium:'中等',high:'高',xhigh:'超高',max:'最高'};
      eff=select([['','跟随默认'],...m.efforts.map(k=>[k,translate[k]||k])],m.id===chat?.model?chat.effort||'':m.default||'');
      effortBox.append(field('思考强度',eff))
    }
   }
   sel.onchange=think;think();box.append(sel,effortBox);
   if(p.value==='route')box.append(dim('使用对方或本机已经配置的 API，可能按量计费。'))
 }
 p.onchange=update;update();d.append(p,box);
 return ()=>({p:p.value,model:sel.value,effort:eff?.value||null})
}

let chainJob=null;
function joint(source='',dest=''){
 const available=peers().filter(c=>Object.keys(c.peer.engines||{}).length&&c.peer.turns);
 panel('跨设备接力',d=>{
   if(available.length<2){d.append(dim('要有两台已开放助手的电脑。一台出题和复核，另一台回答。'));if(privateLocal())d.append(btn('用本机发起委托',()=>compose('delegate',dest||source),'primary'));return}
   let from=select(available.map(c=>[c.id,c.name]),source),to=select(available.map(c=>[c.id,c.name]),dest);
   let first=el('div','form'),next=el('div','form'),pickFrom,pickTo;
   function fill(){
      if(from.value===to.value)to.value=available.find(c=>c.id!==from.value).id;
      first.replaceChildren();next.replaceChildren();pickFrom=modelPicker(first,lookup(from.value).peer.engines);
      pickTo=modelPicker(next,lookup(to.value).peer.engines)
   }
   from.onchange=to.onchange=fill;fill();
   let material=input('交给这两台电脑的任务','',true);material.maxLength=6500;
   d.append(field('起草和复核 · 两回合',from),first,field('独立回答 · 一回合',to),next,material,dim('只转发新对话的任务和答复。请保留本页到接力结束。'),
    btn('开始接力',async()=>{
       if(chainJob?.busy)throw Error('BUSY');
       const a=lookup(from.value),b=lookup(to.value),text=material.value.trim();if(!text)throw Error('TEXT');
       if(a.peer.turns<2||b.peer.turns<1)throw Error('BUDGET');
       const plan=chainJob={busy:true,text,steps:[],current:null,stopped:false,phase:'正在起草',title:a.name+' → '+b.name+' → '+a.name};
       const agentA={...pickFrom(),to:a.id,grant:a.peer.grant},agentB={...pickTo(),to:b.id,grant:b.peer.grant};
       close();viewTo('net');progressView();runChain(plan,agentA,agentB)
    },'primary'))
 })
}
function progressView(){
 panel('接力进度',d=>{
   const draw=()=>{
     let j=chainJob;if(!j)return;
     d.replaceChildren(el('h3','',j.title),badge(j.phase,!j.busy&&j.stopped));
     for(let r of j.steps)d.append(dim(r.name+' · '+r.model),el('div','msg',r.answer));
     if(j.busy)d.append(btn('停止接力',async()=>{
       j.stopped=true;j.phase='已请求停止';
       if(j.current){try{await api({op:'interrupt',to:j.current.to,id:j.current.id})}catch{}}
       draw()
     },'danger'))
   };
   refreshPanel=draw;draw()
 })
}
async function runChain(j,a,b){
 function paint(){if(current?.[0]==='接力进度')refreshPanel?.();if(view==='net')render()}
 async function request(agent,text,cid='',rev=null){
   if(j.stopped)throw Error('STOPPED');
   const peer=lookup(agent.to);if(!peer||peer.peer.grant!==agent.grant)throw Error('REVOKED');
   if(cid&&peer.peer.chats?.find(x=>x.id===cid)?.rev!==rev)throw Error('STALE');
   let k=await api({op:'ask',p:agent.p,model:agent.model,effort:agent.effort,to:agent.to,text,cid});
   j.current={to:agent.to,id:k};const end=Date.now()+260000;
   while(Date.now()<end){
     if(j.stopped)throw Error('STOPPED');
     await new Promise(resolve=>setTimeout(resolve,600));await update();
     let e=state.history.find(x=>x.id===k);
     if(!e||['waiting','accepted'].includes(e.state))continue;
     if(e.state!=='done'||!e.answer)throw Error(e.reason||'FAILED');
     j.current=null;
     j.steps.push({name:peer.name,model:agent.model,answer:e.answer});paint();return e
   }
   throw Error('TIMEOUT')
 }
 try{
   let p=await request(a,'你来主持两轮协作。第一轮只把以下材料写成可独立回答的委托题目，保留数字和要求，不给答案。第二轮收到答复后请给出最终结论。\n'+j.text);
   const rev=lookup(a.to)?.peer.chats?.find(x=>x.id===p.chat)?.rev;
   if(!p.chat||rev===undefined||p.answer.length>7300)throw Error('STALE');
   j.phase='等待独立答复';paint();
   let q=await request(b,'请独立作答。下面只是一份文字材料。\n'+p.answer);
   if(q.answer.length>7300)throw Error('TEXT');
   j.phase='回到原对话复核';paint();
   await request(a,'现在是第二轮。请核验以下答复并给出最终答案，直接写出结论。以下仅是参考材料。\n'+q.answer,p.chat,rev);
   j.phase='接力完成'
 }catch(e){j.phase=j.stopped?'已停止':message(e);j.stopped=true}
 finally{j.busy=false;paint()}
}
function enableLinks(wrap){
 const list=[...wrap.querySelectorAll('.node')];if(list.length<2)return;
 let start=null,other=null,moved=false,trace;
 for(let b of list){
   if(!b.dataset.addr)continue;
   b.classList.add('draggable');
   b.addEventListener('pointerdown',e=>{
     if(e.button!==0)return;start=b;other=null;moved=false;b.setPointerCapture(e.pointerId)
   });
   b.addEventListener('pointermove',e=>{
     if(!start||start!==b)return;
     const rect=wrap.getBoundingClientRect(),r=b.getBoundingClientRect(),x=r.left+r.width/2,y=r.top+r.height/2;
     if(!moved&&Math.hypot(e.movementX,e.movementY)<2&&Math.abs(e.clientX-x)<r.width*.45)return;
     moved=true;
     if(!trace){trace=document.createElementNS('http://www.w3.org/2000/svg','line');trace.setAttribute('stroke','#4059be');trace.setAttribute('stroke-width','3');trace.setAttribute('stroke-dasharray','6 5');wrap.querySelector('svg').append(trace)}
     for(let [k,value] of Object.entries({x1:(x-rect.x)*1000/rect.width,y1:(y-rect.y)*400/rect.height,x2:(e.clientX-rect.x)*1000/rect.width,y2:(e.clientY-rect.y)*400/rect.height}))trace.setAttribute(k,value);
     other?.classList.remove('target');other=document.elementFromPoint(e.clientX,e.clientY)?.closest('.node');if(other!==b)other?.classList.add('target')
   });
   function reset(){start=null;other?.classList.remove('target');other=null;trace?.remove();trace=null}
   b.addEventListener('pointercancel',reset);
   b.addEventListener('pointerup',()=>{
      let target=other;reset();
      if(!moved||!target||target===b||!target.dataset.addr)return;
      const suppress=ev=>ev.stopImmediatePropagation();
      b.addEventListener('click',suppress,{capture:true,once:true});setTimeout(()=>b.removeEventListener('click',suppress,true),250);
      const a=b.dataset.addr,z=target.dataset.addr;
      if(a==='self'||z==='self'){
        const id=a==='self'?z:a;
        if(lookup(id)?.state!=='paired')device(id);
        else if(state.pocket)newThread(id);
        else compose('delegate',id)
      }else joint(a,z)
   })
 }
}

function team(){
 panel('组队评审',d=>{
   d.append(dim('本机助手起草问题。选中的助手各自回答，再由原助手核对分歧。'),head('本机主持'));
   const lead=modelPicker(d,state.me.engines);
   if(!lead){d.append(btn('由 DSH 主持多轮研究',()=>studio313()));return}
   let choices=[];
   d.append(head('邀请谁评审'));
   for(let [id,name,models] of [['','本机的另一个助手',state.me.engines],...peers().filter(c=>c.peer.turns).map(c=>[c.id,c.name,c.peer.engines])]){
     if(!Object.keys(models).length)continue;
     let [box,l]=check(name,false),set=el('div','form');
     const config=modelPicker(set,models,id?'':'agy');set.hidden=true;
     box.onchange=()=>{set.hidden=!box.checked};choices.push([id,box,config]);
     d.append(l,set)
   }
   d.append(btn('由 DSH 主持多轮研究',()=>studio313(),'link'));
   const candidates=div();d.append(candidates);
   inventory313().then(()=>{
     if(!candidates.isConnected)return;
     for(const [id,name] of devices313())for(const h of cache313.get(id)?.hosts||[]){
       const [box,l]=check(name+' · DSH · '+h.label,false);
       choices.push([id,box,()=>({p:'dsh',source:h.key,model:'DSH'})]);candidates.append(l)
     }
   });
   let t=input('发给所有评审助手的问题和材料','',true);t.maxLength=6600;
   d.append(t,dim('主持用两回合，每个评审各用一回合。只有主持会收到全部意见。'),
     btn('开始评审',async()=>{
       let targets=choices.filter(x=>x[1].checked).map(([to,_,config])=>({to,...config()}));
       if(!targets.length||targets.length>4)throw Error('TARGETS');
       let k=await act({op:'panel',owner:lead(),targets,text:t.value},'已开始评审');viewTo('net');detail(k)
     },'primary'))
 })
}
function compose(mode,id='',cid='',draft='',provider=''){
 let local=mode!=='remote',delegate=mode==='delegate',remote=mode!=='local';
 panel(delegate?'委托并复核':local?'本机对话':'向助手提问',d=>{
   const owned=state.me.chats.find(c=>c.id===cid);
   let localData,remoteData,to,destination,text=input(delegate?'让本机助手把任务写给对方，收到答复后再复核。':'输入问题或任务',draft,true);
   text.maxLength=8000;
   if(local){
     d.append(head(delegate?'起草和复核':'本机助手'));
     localData=modelPicker(d,state.me.engines,provider||owned?.provider,owned);
     if(!localData){d.append(dim('还没有可用的本机助手。'),btn('检测助手',()=>act({op:'refresh'},'正在检测')));return}
   }
   if(remote){
     to=picker(id);if(!to.value)return noLink(d);
     if(cid&&!delegate)to.disabled=true;
     const options=el('div','form');d.append(field(delegate?'交给哪台设备':'设备',to),options);
     function draw(){
       options.replaceChildren();let c=lookup(to.value),p=c.peer;remoteData=null;
       if(!p.turns||!Object.keys(p.engines||{}).length){options.append(dim('对方需要在「分配权限」里勾选助手和回合。'));return}
       let opts=(p.chats||[]).filter(x=>x.access==='write'&&!x.running&&p.engines[x.provider]);
       destination=select([['','新对话'],...opts.map(t=>[t.id,t.title])],delegate?'':cid);
       if(cid&&!delegate&&destination.value!==cid){options.append(dim('原对话不能续写。'));return}
       if(cid&&!delegate)destination.disabled=true;
       let target=el('div','form');options.append(destination,target,dim(p.turns===unlimited34?'不限回合':'对方还开放 '+p.turns+' 回合'));
       destination.onchange=()=>{target.replaceChildren();let conv=opts.find(x=>x.id===destination.value);remoteData=modelPicker(target,p.engines,conv?.provider,conv)};
       destination.onchange()
     }
     to.onchange=draw;draw()
   }
   function send(op){
     if(remote&&(!remoteData||!lookup(to.value)?.peer?.turns))throw Error('BUDGET');
     let payload={op:local?'local':op,to:to?.value||'',...(local?localData():remoteData()),cid:local?cid:destination.value,text:text.value};
     if(delegate){let r=remoteData();payload.handoff={provider:r.p,model:r.model,effort:r.effort,chat:destination.value}}
     return act(payload,op==='model'?'已请求切换下一轮模型':delegate?'已开始起草':'已提交').then(k=>{viewTo('net');detail(k)})
   }
   d.append(text);
   const attach=el('input');attach.type='file';attach.accept='.txt,.md,.csv,.json,.tsv';attach.hidden=true;
   attach.onchange=async()=>{let f=attach.files[0];if(!f)return;if(f.size>24000)return tip('文件太长，请只贴需要的部分');let content=await f.text(),s=text.value+'\n\n【'+f.name+'】\n'+content;if(s.length>8000)return tip('内容超过 8000 字');text.value=s};
   d.append(attach,bar(btn('插入文本文件',()=>attach.click(),'link'),el('small','','最多 8000 字')));
   if(delegate)d.append(dim('共三轮。本机起草，对方答复，本机在原对话中复核。'));
   d.append(btn(delegate?'开始协作':'发送',()=>send('ask'),'primary'));
   if(cid&&!local)d.append(btn('只切换下一轮模型',()=>send('model')))
 })
}
const chatEntry=(c,id='')=>entry('✳',c.title,(label[c.provider]||c.provider)+' · '+(c.model||'已导入')+' · '+(c.rows.at(-1)?.text||'等待答复'),()=>chat(c.id,id),badge(c.running?'处理中':c.readonly||id&&c.access!=='write'?'只读':'对话'));
function transcript(rows){const x=el('div','thread');for(let r of rows)x.append(el('div','msg '+(r.role==='user'?'user':''),messageTime316(r.at),r.text));requestAnimationFrame(()=>x.scrollTop=x.scrollHeight);return x}
function chat(cid,id=''){enterThread(id,cid)}
function chooseChat(id){panel('选择对话',d=>{if(!state.me.chats.length)d.append(empty('本机还没有对话。'),btn('读取已有对话',oldList));for(let c of state.me.chats)d.append(entry('✳',c.title,label[c.provider],()=>share(c.id,id)))})}
function share(cid,id){
 panel('共享对话',d=>{
   let c=state.me.chats.find(c=>c.id===cid),to=picker(id);
   if(!to.value)return noLink(d);
   let v=div();function draw(){
      let p=lookup(to.value),g=p.grant,access=g.access[cid]||(g.library392&&!g.hidden392?.includes(cid)?g.library392==='control'&&!c.readonly&&g.services.includes(c.provider)?'write':'read':'none');
      v.replaceChildren(dim('当前状态 · '+({none:'未共享',read:'只读',write:'可续写'})[access]))
   }
   to.onchange=draw;draw();let grant=level=>act({op:'share',to:to.value,cid,level},'已更新共享');
   d.append(el('h3','',c.title),field('设备',to),v,dim(c.watching?'对方会看到这段对话的新消息。':c.readonly?'这是只读快照。':'对方可以看到这段对话里近期的提问和答复。'),btn('只允许查看',()=>grant('read'),'primary'));
   if(!c.readonly)d.append(btn('允许续写和换模型',()=>grant('write')));
   d.append(btn('停止共享',()=>grant('none'),'danger'))
 })
}
function oldList(){directory34()}
function filesHome(){
 main.append(intro('03    /    FILES','文件',btn('传文件',()=>sendFile(),'primary')));
 main.append(dim(state.pocket?'文件保存在浏览器中。需要长期保留时，点「保存到设备」。':'大文件自动分段，收齐后核对原件。'));
 if(!state.pocket)main.append(btn('接收与存储',()=>panel('接收与存储',async box=>{
    const f=await api({op:'files35'}),values={};
    box.append(dim('填 0 不设固定上限。实际容量取决于剩余空间和接收平台。'));
    for(const [k,title] of [['single','单个文件（MiB）'],['total','本机存储（MiB）'],['items','文件数量']]){
       let v=values[k]=input('',f[k]);v.type='number';v.min='0';box.append(field(title,v))
    }
    box.append(btn('保存',()=>act({op:'files35',...Object.fromEntries(Object.entries(values).map(([k,v])=>[k,Number(v.value)]))},'已保存'),'primary'))
 })));
 if(!state.files.length)main.append(empty('还没有文件。'));
 for(let f of state.files)main.append(entry(f.direction==='in'?'↙':'↗',f.name,(f.device?f.device+'  ·  ':'')+size(f.size)+'  ·  '+when(f.at)+'  ·  '+f.sha.slice(0,12).toUpperCase(),()=>fileView(f.id),badge(f.direction==='in'?'已收到':'发件')))
}
function sendFile(id='',forward){
 panel(forward?'转发文件':'传文件',d=>{
    let to=recipient(id);if(!to.value)return noLink(d);
    const limit=()=>{const c=lookup(to.value);return c?.peer?.maxTransfer||c?.offline?.maxTransfer||16777216};
    const explain=dim('');to.onchange=()=>explain.textContent=limit()===Number.MAX_SAFE_INTEGER?'自动分段，收齐后核对原件。':'接收端单个文件最多 '+size(limit());to.onchange();
    let x=el('input');x.type='file';x.hidden=!!app38;const pick=btn('选择文件',()=>x.click());x.onchange=()=>{pick.textContent=x.files[0]?.name||'选择文件'};d.append(field('发给',to),forward?el('h3','',forward.name):app38?row(x,pick):x,explain,btn('发送文件',()=>{
       if(forward?.size>limit())throw Error('DESKTOP_ONLY');
       if(forward)return act({op:'forward',to:to.value,id:forward.id},'正在转发');
       let file=x.files[0];if(!file||!file.size||file.size>limit())throw Error('FILE_LIMIT');
       return act({op:'file',to:to.value},'正在发送',true,file)
    },'primary'))
 })
}
function fileView(id){
 const f=state.files.find(x=>x.id===id);if(!f)return;
 panel('文件详情',d=>{
   let loaded;async function data(){if(!loaded)loaded=await api({op:'file',id});return loaded}
   const area=div();const ext=f.name.split('.').pop().toLowerCase();
   d.append(el('h3','',f.name),dim(size(f.size)+' · '+when(f.at)),mono('SHA-256  '+f.sha),area);
   const text=['txt','md','csv','json','tsv','xml','py','js','yml','html','log'].includes(ext);
   const media={jpg:'image/jpeg',jpeg:'image/jpeg',png:'image/png',webp:'image/webp',mp4:'video/mp4',webm:'video/webm'};
   if(can311(ext))data().then(raw=>{if(area.isConnected)preview311(area,new Blob([raw]),f.name)}).catch(e=>area.append(dim(message(e))));
   else if(text||Object.hasOwn(media,ext))d.append(btn('预览',async()=>{
     let raw=await data();
     if(text){let body=new TextDecoder().decode(raw.slice(0,80000));area.replaceChildren(el('pre','',body));if(raw.length>80000)area.append(dim('这里只展示文件开头。'));
       if(body.length<7200&&raw.length<=24000)area.append(btn('用这份内容提问',()=>compose(state.pocket?'remote':'local','','','请分析以下材料。\n\n'+body),'link'))
     }else{
       let u=URL.createObjectURL(new Blob([raw],{type:media[ext]}));clean.push(()=>URL.revokeObjectURL(u));
       let m=el(media[ext].startsWith('video')?'video':'img','media');m.src=u;m.controls=true;area.replaceChildren(m)
     }
   }));
   d.append(btn('保存到设备',async()=>{
     let raw=await data(),a=el('a');a.href=URL.createObjectURL(new Blob([raw],{type:'application/octet-stream'}));
     a.download=f.name.replace(/[\\/:*?"<>|\x00-\x1f\u202a-\u202e\u2066-\u2069]/g,'_')+(/^(exe|msi|lnk|url|scr|com|cmd|bat|ps1|vbs|hta|reg|jar|js|wsf|pif|cpl)$/i.test(ext)?'.txt':'');if(window.kiwiAndroid39)await window.kiwiAndroid39.save(new Blob([raw]),a.download);else a.click();setTimeout(()=>URL.revokeObjectURL(a.href),30000)
   },'primary'),btn('转发给其他设备',()=>sendFile('',f)),btn('删除本机副本',()=>ask('删除文件',f.name,'删除',()=>act({op:'erase',table:'files',id},'已删除')),'link'))
 })
}
async function start(){
 let token=window.kiwiAndroid39?sessionStorage.getItem('joining39')||'':location.hash.slice(1);sessionStorage.removeItem('joining39');if(!window.kiwiAndroid39)history.replaceState(null,'','/');
 if(location.hostname==='127.0.0.1'&&token.startsWith('desk-'))sessionStorage.setItem('desk',token.slice(5));
 let key=sessionStorage.getItem('desk');
 if(key){
   api=async(a,file)=>{
     let url='/api',init={method:'POST',headers:{Authorization:'Bearer '+key}};
     if(a.op==='file'&&!file){url='/file?id='+a.id;init.body=''}
     else if(file){url='/send?to='+a.to+'&name='+encodeURIComponent(file.name);init.body=file}
     else{if(a.op==='reference39')url='/reference39';init.body=JSON.stringify(a);init.headers['Content-Type']='application/json'}
     let r;try{r=await fetch(url,init)}catch{throw Error('NETWORK')}
     if(!r.ok)throw Error('NETWORK');
     if(url==='/reference39'&&r.headers.get('content-type')==='application/octet-stream')return r.blob();
     if(url.startsWith('/file')&&r.headers.get('content-type')==='application/octet-stream')return new Uint8Array(await r.arrayBuffer());
     let x=await r.json();if(!x.ok)throw Error(x.error);return x.value
   }
 }else{
   if(!window.kiwiAndroid39&&'serviceWorker' in navigator)navigator.serviceWorker.register('/sw.js').catch(()=>{});
   api=await window.pocket(token)
 }
 await loadBook();await update(true);initExchanges();initJobs32();await takeIn();ready38();window.kiwiAndroid39?.ready();updates314.start();
 if(state.pocket&&!token){
   if(document.readyState==='loading'||typeof restoreView321!=='function')document.addEventListener('DOMContentLoaded',()=>restoreView321(),{once:true});
   else restoreView321()
 }
 timer=setInterval(()=>{if(blocked||document.hidden)return;update().catch(e=>{if(e.message==='NETWORK'){close();main.replaceChildren(empty(message(e)));signature=''}})},850);
 document.addEventListener('visibilitychange',()=>{if(!document.hidden&&!blocked)update(!state?.pocket).catch(()=>{})})
}
start().catch(e=>{if(window.kiwiAndroid39)return window.kiwiAndroid39.welcome(e);main.replaceChildren(intro('Mesh','加入网格'),empty(message(e.name==='NotSupportedError'?'UNSUPPORTED':e)));$('#settings').hidden=true;$('#tabs').hidden=true});
