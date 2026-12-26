'use strict';
// The address identifies a relay. Only a device invitation includes a pairing secret.
function mode33(){
 const local=state.pocket?location.protocol==='http:':state.kind==='local';
 if(local)return state.pocket?'数据线连接 · 拔线会断开':'安卓数据线 · 需要连接这台电脑';
 if(state.managed316)return 'Mesh 私人网格 · 可以跨网';
 if(state.pocket)return '固定地址 · 可以跨网';
 if(!state.kind)return '仅本机 · 还没有连接其他设备';
 if(state.kind==='folder'||state.endpoint==='folder')return '同步文件夹 · 两台电脑都要开启同步';
 if(state.kind==='host'||state.pin)return '专用网络 · 主电脑需要在线';
 if(state.endpoint?.startsWith('wss://'))return '固定地址 · 可以跨网';
 return '附近连接 · 主电脑需要在线'
}
function status33(){
 const box=el('div','form');
 box.append(el('b','',mode33()));
 if(state.kind||state.pocket){
   const active=peers().length;
   box.append(dim((state.live?(active?'已连上 '+active+' 台设备':'已接入，等其他设备上线'):'连接中断，正在重试')+(state.endpoint?.startsWith('wss://')?' · '+state.endpoint.slice(6):'')))
 }
 if(!state.pocket&&!state.pin&&state.kind==='web')box.append(dim('执行任务的电脑要开机。发送和接收文件时，两端需要同时在线。'));
 return box
}
function address33(part,address){
 const key=btn('复制部署用的网格编号',async()=>{
   const result=await api({op:'roomKey'});await navigator.clipboard.writeText(result.room);tip('已复制。部署时粘贴这个编号。')
 });
 part.append(dim('已有邀请请选「加入已有网格」。首次自建请从 GitHub 发布页下载 Mesh-Relay.zip，解压后运行 Start-Relay.cmd。'),key,field('服务地址',address),dim('服务只转发，文件留在设备里。换地址后，其他电脑也要填新地址，手机需要重新扫码。'))
}
function login33(d){
 const box=el('div','form');d.append(box);
 async function draw(action){
   let r=await api({op:'login',action});
   if(!box.isConnected||!r.available)return;
   box.replaceChildren(head('登录后启动'),dim(r.prior?'当前自动启动的是旧版。':r.enabled?'登录后在后台运行。':''),btn(r.enabled?'取消自动启动':r.prior?'改用当前版本':'登录后自动启动',()=>draw(r.enabled?'off':'on')))
 }
 draw('status').catch(e=>{if(e.message!=='INSTALL_ONLY')box.append(dim(message(e.message)))})
}
function rights33(d,c){
 const g=c.grant;
 if(!g.library392&&!g.services.length&&!g.receive&&!Object.keys(g.access).length)return;
 const until=c.permanent?'直到我撤销':g.until?'有效期至 '+new Date(g.until*1000).toLocaleString():'已暂停';
 d.append(dim([until,c.daily?'每天 '+c.daily+' 回合':'',g.receive?'可收文件':'',g.library392?'全部对话':Object.keys(g.access).length+' 段共享对话'].filter(Boolean).join(' · ')),
   btn('撤回所有共享',()=>ask('撤回给 '+c.name+' 的共享','停止助手任务、收文件和对话共享。保留设备配对和已有副本。','撤回共享',()=>act({op:'withdraw',to:c.id},'已撤回共享')),'link'))
}
function later33(c){
 panel('等 '+c.name+' 上线',d=>{
  const q=c.offline, chats=q.chats.filter(x=>q.engines[x.provider]?.length);
  const target=select([['','新建一段对话'],...chats.map(t=>[t.id,t.title])]);
  const box=el('div','form'),text=input('交给助手的任务','',true);
  let pick,t;
  function draw(){t=chats.find(a=>a.id===target.value);box.replaceChildren();pick=modelPicker(box,q.engines,t?.provider,t)}
  target.onchange=draw;draw();
  d.append(dim('按上次可用的助手排队，最多等 24 小时。对话或权限有变就停止。'),field('发到',target),box,text,
     btn('排队',()=>{if(!pick)throw Error('MODEL_UNKNOWN');return act({op:'later',to:c.id,cid:t?.id||'',rev:t?.rev||0,...pick(),text:text.value},'已排队，在动态里可以取消')},'primary'))
 })
}

// Kiwi · 3.7
const rights34=[['ask','按请求确认 · 手机或电脑都能处理'],['owner','完整执行 · 文件、终端和工具自动放行'],['native','沿用原生设置 · 需要时询问'],['project','项目模式 · 在项目里自动执行']];
const unlimited34=Number.MAX_SAFE_INTEGER;
function project34(d,v=''){
 const path=input('留空使用工作台的项目目录',v);
 d.append(field('项目文件夹',path),btn('选择文件夹',async()=>{let value=await pickFolder38(path.value);if(value)path.value=value},'tiny'));
 return path
}
async function owner34Page(t){
 const p=await api({op:'owner'});
 panel(t?'这段对话的权限':'执行设置',d=>{
   const mode=select(rights34,t?.chat.execution?.mode||p.mode);
   if(t){d.append(dim(t.chat.execution.cwd||'工作台项目'),mode,btn('应用到这段对话',()=>act({op:'mode',mode:mode.value,cid:t.cid},'已保存'),'primary'));return}
   const origin=select([['desktop','Antigravity 桌面'],['cli','Antigravity CLI']],p.agy);
   d.append(field('新对话权限',mode),dim('完整执行可运行命令，读写项目外的文件。'),field('Antigravity 对话保存位置',origin));
   const cwd=project34(d,p.cwd),sec=input('',p.seconds),parallel=input('',p.parallel);
   for(const q of [sec,parallel]){q.type='number';q.min='0'}
   const hooks={checked:p.hooks!==false};
   const manage=()=>panel('原客户端联动',async box=>{
      const root=project34(box,cwd.value);
      box.append(dim('选原客户端正在用的项目。Antigravity 在每一步结束时接收新指令。Codex 首次使用在客户端信任项目回调后生效。'));
      const probe=async folder=>{
         const s=await api({op:'hookProbe35',cwd:folder});
         const desc=s.found<s.expected?'Codex 尚未加载全部联动项。请在原客户端检查项目是否已信任。':s.enabled<s.expected?'Codex 有联动项未启用。在项目里运行 Codex，输入 /hooks 查看。':s.trusted<s.expected?'Codex 已找到联动项，仍在等你信任。在此项目运行 Codex，输入 /hooks，核对 Mesh-Hook.exe（旧版为 FAM-Hook.exe） 后信任。':'Codex 已信任项目联动。下次任务开始时可接收回调。';
         box.append(dim(desc+'（'+s.trusted+' / '+s.expected+'）'))
      };
      const change=async(p,enable,folder)=>{
         await act({op:'hooks35',p,cwd:folder,enable},enable?'已接入':'已断开这个项目',!(enable&&p==='codex'));
         if(enable&&p==='codex')await probe(folder)
      };
      box.append(row(btn('接入 Antigravity',()=>change('agy',true,root.value)),btn('接入 Codex',()=>change('codex',true,root.value))));
      for(const r of await api({op:'hooks35'}))box.append(row(dim((r.p==='agy'?'Antigravity':'Codex')+' · '+r.cwd),...(r.p==='codex'?[btn('检查联动',()=>probe(r.cwd),'tiny')]:[]),btn('断开',()=>change(r.p,false,r.cwd),'tiny')))
   });
   const advanced38=el('details','',el('summary','','项目与终端'));d.append(advanced38);advanced38.append(btn('自动接入',settings36),btn('管理单个项目',manage),btn('连接已运行的 Codex 服务',()=>panel('运行中的 Codex',async box=>{
     const url=input('ws://127.0.0.1:端口'),token=input('该服务的连接令牌');token.type='password';token.autocomplete='off';
     box.append(dim('适用于单独启动、已启用令牌的本机 Codex app-server。断开后原进程继续运行。'),field('本机地址',url),field('令牌',token),btn('连接',()=>act({op:'listeners35',url:url.value,token:token.value},'已连接'),'primary'));
     for(const a of await api({op:'listeners35'}))box.append(row(dim(a),btn('断开',()=>act({op:'listeners35',url:a,forget:true},'已断开'),'tiny')))
   })));
   advanced38.append(btn('打开共享 Codex 终端',()=>act({op:'openNative',folder:cwd.value},'已启动本机共享服务')),dim('已授权设备可接入终端任务。'));
   d.append(field('每轮时限（秒）',sec),field('同时运行的任务数',parallel),dim('填 0 就不设上限。已接入的对话保留自己的项目和权限。'),
      btn('保存',()=>act({op:'owner',mode:mode.value,cwd:cwd.value,agy:origin.value,hooks:hooks.checked,seconds:Number(sec.value),parallel:Number(parallel.value)},'已保存'),'primary'))
 })
}
async function askNative34(to,action,data){
 const id=await api({op:'native34',to,action,data});
 for(;;){
   await new Promise(r=>setTimeout(r,550));
   await update(true);
   const row=state.history.find(v=>v.id===id);
   if(row?.state==='done')return JSON.parse(row.answer);
   if(row&&!['waiting','accepted','running','queued'].includes(row.state))throw Error(row.reason||'OFFLINE');
   if(!lookup(to)?.peer?.grant)throw Error('OFFLINE')
 }
}
async function older34(query,offset=0){
 const data=query.to?await askNative34(query.to,'history',{cid:query.cid,offset}):await api({op:'history34',...query,offset});
 panel(data.partial?'原始消息':'原始消息 · 共 '+data.total+' 条',d=>{
   if(data.more)d.append(btn('查看更早的消息',()=>older34(query,data.offset)));
   const source=data.refPage?{...getThread(query.to||'',query.cid),cid:query.cid,id:query.to||'',refPage:data.refPage}:null;
   for(const x of data.rows)d.append(el('div','utterance',el('small','',x.role==='agent'?'助手':'你',messageTime316(x.at)),el('div','bodyText',rawLinks391(x.text,source))))
 })
}
function directory34(to="",first=""){
 panel('接入原生对话',d=>{
   const src=select([['codex','Codex · 含中转 API'],['desktop','Antigravity 桌面'],['cli','Antigravity CLI'],['all','Antigravity · 全部']]);
   if(to){
      const engines=lookup(to).peer.engines;
      for(const o of [...src.options])if(o.value==='codex'?!(engines.codex||engines.route):!engines.agy)o.remove()
   }
   if(first&&Array.from(src.options).some(o=>o.value===first))src.value=first;
   const term=input('按对话标题搜索'),box=div();
   let ticket=0;
   async function load(cursor){
     const tag=++ticket;
     if(!cursor)box.replaceChildren(dim('正在读取原生目录…'));
     const args={p:src.value==='codex'?'codex':'agy',origin:src.value==='codex'?'all':src.value,term:term.value.trim(),cursor};
     const list=to?await askNative34(to,'list',args):await api({op:'directory',...args});
     if(ticket!==tag)return;
     if(!cursor)box.replaceChildren();
     if(!list.rows.length)box.append(empty('没有找到对话'));
     for(const t of list.rows)box.append(entry('↗',t.title,[t.status==='inProgress'?'正在运行':'',(t.origin==='desktop'?'桌面':t.origin),t.model,t.cwd].filter(Boolean).join(' · '),async()=>{
       if(to){
           tip('正在接入原会话');
           const target=await askNative34(to,'attach',{key:t.key});await update(true);
           enterThread(to,target.cid);return
       }
       const item=await api({op:'preview',key:t.key}),prefs=await api({op:'owner'});
       panel(item.name,x=>{
         const mode=select(rights34,prefs.mode);
         x.append(dim([item.cwd,item.model,item.effort,item.total+' 条消息'].filter(Boolean).join(' · ')),mode,
           btn('在原项目继续',async()=>{
             const cid=await act({op:'import',key:item.token,attach:true,mode:mode.value},'已接入原对话');enterThread('',cid)
           },'primary'),row(btn('只跟踪更新',()=>act({op:'import',key:item.token,watch:true})),btn('保存快照',()=>act({op:'import',key:item.token}))),btn('浏览原始消息',()=>older34({key:item.token}),'link'),transcript(item.rows))
       })
     }));
     if(list.cursor){const more=btn('再看一页',async()=>{more.remove();await load(list.cursor)});box.append(more)}
   }
   const search=btn('查找',()=>load(),'primary');
   src.onchange=()=>load().catch(e=>tip(message(e)));term.onkeydown=e=>{if(e.key==='Enter')search.click()};
   d.append(src,row(term,search),box);search.click()
 })
}
function liveTools34(tools,t){
 const c=t.chat,x=c.execution;
 if(!x)return;
 const self=!t.id;
 const submit=async(cmd,text='')=>{
    let outcome=await act({op:'live',to:t.id||'',cid:t.cid,cmd,text,run:x.signal35||'',turn37:x.turn37||'',isolated37:cmd==='cancelHandoff37'?x.handoff37:x.isolated37||'',ownerTurn:x.ownerTurn||'',window36:x.window36||''},'');
    tip(outcome==='window-running'?'原窗口已开始回复':outcome==='confirmed'?'已在原客户端中断':outcome==='unconfirmed'?'原窗口尚未确认，请先核对进度':outcome==='pending-step'?'已排到本步结束时处理':cmd==='desktop'?'已交给 Codex 队列，等待原客户端执行':cmd==='queue'?'已排队':cmd==='stop'?'已请求停止':'已提交')
 };
 const say=(cmd,name)=>panel(name,d=>{
   const text=input('写下新指令','',true);
   d.append(text,btn(name,()=>submit(cmd,text.value),'primary'))
 });
 if(x.linked)tools.append(btn('原始消息',()=>older34({cid:t.cid,to:t.id}),'tiny'));
 if(self&&!c.running&&!c.readonly)tools.append(btn(x.mode==='ask'?'按请求确认':x.mode==='owner'?'完整执行':x.mode==='project'?'项目模式':'原生权限',()=>owner34Page(t),'tiny'));
 if(x.inbox395&&!document.querySelector('#pending395'))tools.append(btn(promptName395(x.inbox395),()=>answer395(t),'primary'));
 if(!c.running&&x.cancellation)tools.append(badge(x.cancellation==='confirmed'?('已中断'+(x.stopMs36?' · '+x.stopMs36+' ms':'')):x.cancellation==='accepted'?'已受理停止请求':'未收到原生停止回执',x.cancellation!=='confirmed'));

 if(x.external&&!c.running)tools.append(badge(x.ownerTurn?'已接入原服务':x.signal35?'原客户端运行中':'等待原客户端结束'));
 if(x.needsFolder37)tools.append(dim(self?'原文件夹已移走，选好新位置就能续写。':'原文件夹已移走，电脑上选好新位置就能续写。'));
 if(self&&!c.running&&x.linked&&(!x.external||x.needsFolder37)){
   if(x.moved37)tools.append(badge('已找回项目 · '+x.cwd));
   if(x.needsFolder37||x.moved37)tools.append(btn('更改位置',async()=>{const cwd=await pickFolder38();if(cwd){await act({op:'relink37',cid:t.cid,cwd},'已更新项目位置');time36=0}},'tiny'))
 }
 const marks={queued:'等本步结束',handed:'已交给原客户端',continued:'已带着补充指令继续',stopping:'正在停止',missed:'本轮已结束，补充未送达',revoked:'授权已撤销',continuation:'已请求接着处理',stopRequested:'已请求停止',stopped:'原客户端已结束本轮',applied:'原客户端已接收补充',detached:'已清除联动状态'};
 if(marks[x.stage35])tools.append(badge(marks[x.stage35]));
 if(c.readonly||!self&&c.access!=='write')return;
 if(c.provider==='agy'&&c.running)tools.append(badge('后台执行中'));
 if(!c.running&&(x.window36||x.ownerTurn))tools.append(btn('立即中断',()=>submit('stop'),'danger'));
 if(x.ownerTurn&&!c.running)tools.append(btn('立即介入',()=>say('steer','立即介入'),'primary'));
 if(x.handoff37)tools.append(btn('取消接手',()=>submit('cancelHandoff37'),'danger'));
 else if(!c.running&&!x.needsFolder37&&!x.ownerTurn&&(x.signal35||x.isolated37)){
    tools.append(btn(x.signal35?'停后接手':'结束后接手',()=>say('handoff37','接手后执行'),'primary'))
 }
 if(x.signal35&&!x.ownerTurn&&(c.provider==='agy'||!c.running)){
   tools.append(btn('本步结束时介入',()=>say('steer','补充指令'),'primary'));
   if(!c.running&&!x.window36&&!x.ownerTurn)tools.append(btn(c.provider==='agy'?'本步结束时停止':'停止后续工具调用',()=>submit('stop'),'danger'));
   if(self&&!c.running)tools.append(btn('清除联动状态',()=>act({op:'release35',cid:t.cid,run:x.signal35},'已清除等待中的指令。原客户端会自行继续。'),'tiny'))
 }
 if(c.running){
   if(c.provider!=='agy'&&x.inFlight)tools.append(btn('立即介入',()=>say('steer','立即介入'),'tiny'));
   tools.append(btn('排到下一轮',()=>say('queue','排到下一轮'),'tiny'),btn('停止并改指令',()=>say('continue','停止并改指令'),'tiny'),btn(x.stopping?'正在中断':'立即中断',()=>submit('stop'),'danger'));
   if(x.actions.length)tools.append(badge(x.actions.join(' · ')))
 }else if(x.linked&&c.provider!=='agy'){
   tools.append(btn('原客户端',()=>panel('原客户端',d=>{
      if(self)d.append(btn('在共享 Codex 终端打开',()=>act({op:'openNative',cid:t.cid},'已启动本机共享服务')));
      d.append(dim('排队会使用原客户端的模型。立即介入和停止需要那次任务所在的 Codex 服务在线，并提供控制接口。'),
        btn('交给 Codex 队列',()=>say('desktop','交给 Codex 队列'),'primary'),btn('介入原服务的回合',()=>say('steer','介入原服务的回合')),btn('停止原服务的回合',()=>submit('stop'),'danger'))
   }),'tiny'))
 }
}
function webMode34(d,r,kind='default'){
 const sending=kind==='send',gem=r.site==='Gemini',sheet=kind==='sheet';
 const mode=sending?select([['route','按已保存的规则'],['current','沿用官网当前设置'],['custom','指定模型和思考强度']],r.pref396||(r.sheetModel35||!r.model?'route':'custom')):null;
 const model=input(sheet?'沿用上面的设置':sending?'输入或选择模型':'留空沿用官网设置',r.model||'');
 const rows=gem?[['','沿用官网强度'],['low','低'],['medium','中'],['high','高']]:[['','沿用官网强度'],['minimal','很低'],['low','低'],['medium','中等'],['high','高'],['xhigh','极高'],['max','最高'],['ultra','Ultra'],['persistent','持续']];
 if(r.effort&&!rows.some(x=>x[0]===r.effort))rows.push([r.effort,r.effort+' · 请重选']);
 const effort=select(rows,r.effort||''),choices=gem&&r.detected396?.length?r.detected396.filter(x=>!/^auto$/i.test(x)):[...(models32[r.site]||[])];
 const blocked=()=>gem&&/\bcarbon\b/i.test(model.value)&&!choices.some(x=>/\bcarbon\b/i.test(x));
 const fields=el('div','webFields396',modelPicker38(sheet?'表格模型':'官网模型',model,choices),field(sheet?'表格思考强度':'思考强度',effort));
 const help=dim('');
 if(mode)d.append(field('本次发送',mode));
 d.append(fields,help);
 function paint(){
   fields.hidden=!!mode&&mode.value!=='custom';
   effort.disabled=!model.value.trim();
   if(mode?.value==='current')help.textContent='直接使用网页上的模型和强度。';
   else if(mode?.value==='route')help.textContent=mode32(r)+(r.sheetModel35?'。表格用 '+mode32({model:r.sheetModel35,effort:r.sheetEffort35}):'');
   else if(blocked())help.textContent=errors.CARBON397;
   else help.textContent=gem&&model.value.trim()&&!effort.value?'只核对模型。切换模型后，官网可能默认用低档。':'';
   help.hidden=!help.textContent
 }
 if(mode)mode.onchange=paint;
 model.oninput=paint;effort.onchange=paint;paint();
 if(gem&&r.id&&r.url&&sending&&privateLocal()&&!r.adhoc3151){
   const feedback=dim('');
   const inspect=async change=>{
     if(change&&(!model.value.trim()||mode.value!=='custom'))throw Error('PICK_MODEL396');
     feedback.textContent='正在读取这段对话的菜单…';
     try{
       const id=await api({op:'automation',cmd:'options396',id:r.id,...(change?{apply396:true,model:model.value.trim(),effort:effort.value}:{})});
       for(let i=0;i<58&&feedback.isConnected;i++){
         await new Promise(res=>setTimeout(res,750));
         const v=await api({op:'automation',cmd:'readOptions396',id});
         if(!v)continue;
         if(v.error){feedback.textContent=v.error;return}
         if(v.models?.length){choices.splice(0,choices.length,...v.models.filter(k=>!/^auto$/i.test(k)));paint()}
         feedback.textContent=['当前 '+(v.active?.[0]||v.mode||'未显示')+(v.effort?' · '+effort32[v.effort]:''),
           v.models?.length?'可用模型 '+v.models.join('、'):'',v.levels?.length?'思考强度 '+v.levels.map(k=>effort32[k]).join('、'):'当前菜单没有单独的档位'].filter(Boolean).join('。');return
       }
       feedback.textContent='浏览器没有及时回复，请稍后再试。'
     }catch(e){feedback.textContent=message(e)}
   };
   const preview=btn('在官网试选，不发送',()=>inspect(true),'link tiny');
   const toggle=()=>preview.hidden=mode.value!=='custom';
   mode.addEventListener('change',toggle);toggle();
   d.append(row(btn('查看官网可选档位',()=>inspect(false),'link tiny'),preview),feedback)
 }
 return ()=>{
   if(mode&&mode.value!=='custom')return {model:'',effort:'',current396:mode.value==='current'};
   const name=model.value.trim();
   if(blocked())throw Error('CARBON397');
   if(mode&&!name)throw Error('PICK_MODEL396');
   if(gem&&name&&effort.value&&!['low','medium','high'].includes(effort.value))throw Error('GEM_POWER396');
   return {model:name,effort:name?effort.value:''}
 }
}
async function routes34(){
 const result=await api({op:'automation',cmd:'list'});
 panel('官网直连',d=>{
   if(result.routes.some(r=>r.enabled&&r.fresh397))d.append(row(...result.routes.filter((r,i,a)=>r.enabled&&r.fresh397&&a.findIndex(x=>x.enabled&&x.profile===r.profile&&x.site===r.site)===i).map(r=>btn('新建 '+r.site,()=>sendRoute34(r,'',[],'',{fresh397:true})))));
   else d.append(dim('在官网空白页点 Mesh 扩展，选择「允许 Mesh 新建对话」。'));
   for(const r of result.routes)d.append(entry(r.online?'●':'○',r.title,r.site+' · '+(r.online?'浏览器在线':'浏览器离线')+(r.enabled?' · 自动收发':' · 未开启'),()=>r.newOnly397?editRoute34(r):webChat3102({r,to:''})));
   if(!result.routes.length)d.append(dim('首次使用请在浏览器的扩展页加载工作台目录里的 web-control 文件夹。'));
   for(const x of result.running)d.append(entry('→',x.step,x.id.slice(0,8),()=>job32(x.id)));
   d.append(row(btn('刷新',routes34),btn('收发记录',jobs32)))
 })
}
function editRoute34(r){
 panel(r.site,d=>{
   const title=input('',r.title);
   if(!r.newOnly397)d.append(row(btn('查看收发记录',()=>webChat3102({r,to:''})),btn('打开官网',()=>launch(r),'link')));
   d.append(dim(r.url),field('对话名',title));
   if(r.enabled)d.append(btn('发消息和文件',()=>sendRoute34(r),'primary'));
   const getModel=webMode34(d,r);
   const [fetch,lab]=check('自动下载回复中的文件',r.fetch);
   const [csvText,asText]=check('同时附上表格文本',!!r.csvText);
   const [inlineTables,asBody]=check('小表格只发正文',!!r.inlineTables);
   let sheet;
   if(r.site==='Gemini'){
     sheet=webMode34(d,{site:r.site,model:r.sheetModel35,effort:r.sheetEffort35},'sheet');
     d.append(dim('表格可以单独选择官网支持的模型。'),asBody,asText)
   }
   const names=input('留空收全部，或每行指定一个文件名',r.names.join('\n'),true);
   d.append(lab,field('指定文件',names));
   const cwd=project34(d,r.cwd);
   const allowed=new Set(r.peers396||[r.peer]),peerChoices=[],readChoices=[];
   const devices=state.contacts.filter(v=>v.trusted);
   if(devices.length){
     d.append(head('允许哪些设备收发'),dim('我的设备默认可用。取消勾选后，这段对话不再共享给它。'));
     for(const device of devices){
       const [on,l]=check(device.name,allowed.has(device.id));d.append(l);peerChoices.push([device.id,on]);
       if(!r.newOnly397){
         const [read,line]=check('也能查看这段对话的历史收发',(r.readers3102||[]).includes(device.id));
         const sync=()=>{line.hidden=!on.checked;read.disabled=!on.checked};
         on.addEventListener('change',sync);sync();d.append(line);readChoices.push([device.id,read])
       }
     }
   }
   const opts=state.me.chats.filter(c=>!c.readonly&&c.execution?.linked);
   const recipients=el('div','form'),readers=new Set();
   const addAgent=(agent={})=>{
      const block=el('section','modelBlock31'),box=div(),instruction=input('收到后交给助手做什么',agent.instruction||'',true);
      const chat=select([['new','在上面的项目新建对话'],...opts.map(c=>[c.id,label[c.provider]+' · '+c.title])],agent.chat||'new');
      if(agent.chat&&!opts.some(c=>c.id===agent.chat)){chat.add(new Option('原对话未连接，请重选','missing'));chat.value='missing'}
      let pick;
      const selectChat=()=>{
         box.replaceChildren();pick=null;
         if(chat.value==='missing')return;
         const c=opts.find(v=>v.id===chat.value);
         if(c&&c.execution.cwd&&readers.size===1)cwd.value=c.execution.cwd;
         const saved=agent.model&&chat.value===(agent.chat||'new')?agent:c;
         pick=modelPicker(box,c?{[c.provider]:state.me.engines[c.provider]||[]}:state.me.engines,c?.provider||agent.provider,saved);
         box.append(field('持续执行的指令',instruction))
      };
      const get=()=>{
         const result=pick?.();ensure3(result&&chat.value!=='missing','NO_AGENT');
         ensure3(instruction.value.trim()&&instruction.value.length<=8000,'TEXT');
         return {provider:result.p,model:result.model,effort:result.effort,chat:chat.value==='new'?'':chat.value,instruction:instruction.value}
      };
      readers.add(get);chat.onchange=selectChat;selectChat();
      block.append(field('官网回复后交给',chat),box,btn('移除接收方',()=>{readers.delete(get);block.remove()},'link tiny'));
      recipients.append(block)
   };
   if(!r.newOnly397)for(const agent of r.agents396||(r.agent?[r.agent]:[]))addAgent(agent);
   if(!r.newOnly397)d.append(head('自动交回助手'),recipients,btn('添加接收对话',()=>addAgent()),
     dim('未添加时只收件。每段对话各执行一次。保存会停止这条规则里未完成的交接。'));
   else d.append(dim('新对话发出后会自动保存。可在发送时选择助手复审。'));
   d.append(
     btn('保存并开启',async()=>{
       const agents396=[...readers].map(get=>get()),table=sheet?.();
       await act({op:'automation',cmd:'save',id:r.id,title:title.value,...getModel(),sheetModel35:table?.model||'',sheetEffort35:table?.effort||'',cwd:cwd.value,readers3102:readChoices.filter(([,x])=>x.checked&&!x.disabled).map(([id])=>id),peers396:peerChoices.filter(([,on])=>on.checked).map(([id])=>id),fetch:fetch.checked,csvText:csvText.checked,inlineTables:inlineTables.checked,names:names.value.split('\n').map(x=>x.trim()).filter(Boolean),
         agents396},'规则已开启');
       await routes34()
     },'primary'));
   if(r.enabled)d.append(btn('暂停并停止交接',()=>act({op:'automation',cmd:'off',id:r.id}),'danger'));
   d.append(btn('断开这段网页对话',()=>act({op:'automation',cmd:'forget',id:r.id}),'link'))
 })
}
function sendRoute34(r,to='',extras=[],prompt='',opts={}){
 return routeComposer396(r,to,extras,prompt,opts)
}
function routesFor34(d,extras=[]){
 if(privateLocal())d.append(btn('网页对话',()=>browse3102(),'tiny'));
 for(const c of peers())if(c.peer.browse34&&!c.peer.index392)d.append(btn(c.name+' · 原生对话',()=>directory34(c.id),'tiny'));
 for(const c of peers())for(const r of c.peer.webRoutes||[])d.append(btn(c.name+' · '+r.title,()=>sendRoute34(r,c.id,extras),'tiny'))
}
