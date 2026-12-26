'use strict';
// Persist on the device which owns the editor. Text goes to the encrypted workbook.
// Binary attachments get a separate pack, written before the new draft references it.
function drafts396(){return book.drafts396??=[]}
const draftQueue396=new Map();
function serialize396(id,change){
 const task=(draftQueue396.get(id)||Promise.resolve()).catch(()=>{}).then(change);
 draftQueue396.set(id,task);
 const clean=()=>{if(draftQueue396.get(id)===task)draftQueue396.delete(id)};
 task.then(clean,clean);return task
}
async function discard396(id){
 return serialize396(id,async()=>{
   const prior=drafts396().find(x=>x.id===id);if(!prior)return;
   book.drafts396=drafts396().filter(x=>x.id!==id);
   try{await saveBook()}catch(e){drafts396().unshift(prior);throw e}
   if(prior.pack)await forgetCache(prior.pack)
 })
}
function autoDraft396(d,text,files,info,id=opaque(),omitDefault=false){
 const status=el('small','draft396');status.setAttribute('role','status');
 let timer,done=false,sig='',seq=0;
 const persist=()=>{
    clearTimeout(timer);if(done||omitDefault&&text.value===defaultQuestion&&!files.length&&!drafts396().some(x=>x.id===id))return Promise.resolve();
    const present=files.slice(),finger=JSON.stringify(present.map(f=>[f.name,f.sha]));
    const data={id,...info(),text:text.value,count:present.length,finger};
    const now=JSON.stringify(data);if(sig===now)return draftQueue396.get(id)||Promise.resolve();
    const stamp=++seq;sig=now;
    const write=!present.length&&!data.text?discard396(id):serialize396(id,async()=>{
       const old=drafts396().find(x=>x.id===id);
       const pack=present.length?(old?.finger===finger&&old.pack?old.pack:opaque()):'';
       if(pack&&old?.pack!==pack)await cache3(pack,present);
       book.drafts396=[{...data,at:now3(),pack},...drafts396().filter(x=>x.id!==id)];
       try{await saveBook()}catch(e){
         book.drafts396=drafts396().filter(x=>x.id!==id);if(old)drafts396().unshift(old);
         if(pack&&old?.pack!==pack)await forgetCache(pack).catch(()=>{});throw e
       }
       if(old?.pack&&old.pack!==pack)await forgetCache(old.pack).catch(()=>{})
    });
    write.then(()=>{if(stamp===seq&&!done)status.textContent=data.text||present.length?'草稿已存到本机':''},e=>{
      if(stamp===seq){sig='';status.textContent='未保存 · '+message(e)}
    });return write
 };
 const save=()=>{if(!done)persist().catch(()=>{})};
 const schedule=()=>{if(done)return;clearTimeout(timer);timer=setTimeout(save,280)};
 const hidden=()=>{if(document.hidden)save()};
 d.addEventListener('input',schedule);d.addEventListener('change',schedule);
 window.addEventListener('pagehide',save);document.addEventListener('visibilitychange',hidden);
 clean.push(()=>{d.removeEventListener('input',schedule);d.removeEventListener('change',schedule);
   window.removeEventListener('pagehide',save);document.removeEventListener('visibilitychange',hidden);
   clearTimeout(timer);save()});
 if(text.value||files.length)schedule();
 return {id,status,schedule,persist,finish:async()=>{done=true;clearTimeout(timer);try{await discard396(id)}catch{tip('已提交，旧草稿未能移除。')}}}
}
const recoverable396=j=>!j.replacedBy396&&(j.phase==='closed'&&j.problem==='STOPPED'||j.phase==='ready'&&!!j.problem&&!j.from34);
async function restoreJob396(j){
 const data=await web32('out',{id:j.id}),files=await validated3(data.files.slice(0,data.originalCount396));
 ensure3(recoverable396(data),'STALE');
 const r=(await api({op:'automation',cmd:'list'})).routes.find(t=>t.enabled&&t.id===data.auto&&(t.url===data.url||data.new397));
 const prompt=data.original397||data.original396||data.prompt;
 if(!r)return assign({items:files,text:prompt});
 sendRoute34(r,'',files,prompt,{fresh397:data.new397,nm397:data.title,review397:data.review397?{...data.review397,includeLast:false}:null,mode:{model:j.model,effort:j.effort,pref396:j.model?'custom':'current'},old:{id:j.id,rev:data.rev,phase:data.phase,warning:data.phase==='closed'&&data.phaseAtStop396!=='ready'}})
}
function addRecovery396(d){
 const box=el('section','resume396');d.append(box);
 if(drafts396().length)box.append(btn('草稿 · '+drafts396().length,openDrafts396,'link'));
 if(!state.pocket)web32('list').then(list=>{
   const j=list.find(recoverable396);
   if(j&&box.isConnected)box.append(btn('取回 '+j.site+' 原文 · '+statusTime(j.created),()=>restoreJob396(j),'link'))
 }).catch(()=>{})
}
function openDrafts396(){
 panel('草稿',d=>{
   if(!drafts396().length)d.append(empty('没有未发出的草稿。'));
   for(const draft of drafts396()){
     const open=async()=>{
       const items=draft.pack?await validated3(await cache3(draft.pack)):[];
       ensure3(items.length===draft.count,'BAD_FILE');
       if(draft.review396){
         const origin=resolveLink(draft.review396.key);
         const selected=origin?.chat?outputList(origin).filter(f=>draft.review396.picks.includes(f.asset||'summary')):[];
         const web=allSites().find(w=>w.id===draft.review396.web);
         review(origin?.chat?origin:null,selected,web,items,draft.text,draft.id);
         if(selected.length!==draft.review396.picks.length)tip('部分原对话成果已变化，请重新核对附件。');
         return
       }
       if(draft.route){
         await Promise.allSettled(scopes315().map(x=>refreshSites315(x)));
         const t=webTargets3151().find(x=>x.route396===draft.route&&x.id===draft.to);
         if(t)return sendRoute34(t.r,t.id,items,draft.text,{draftId:draft.id,mode:draft.mode,old:draft.old,...draft.opts397})
       }
       if(draft.native){
         const a=draft.native,chat=a.cid&&getThread(a.id,a.cid);
         if(a.cid?canWrite(chat)&&!chat.chat.running:roomOf(a.id)?.engines?.[a.p]?.length)
            return writeTurn({...a,draftId396:draft.id},!a.cid,items,draft.text)
       }
       assign({items,text:draft.text,selected:draft.selected||[],draftId:draft.id,configs:draft.configs})
     };
     d.append(bar(listItem('file',draft.text.trim().slice(0,52)||'仅附件',draft.name+' · '+statusTime(draft.at)+(draft.count?' · '+draft.count+' 个附件':''),open),
       btn('删除',()=>ask('删除这份草稿？','只移除本机未发送的副本。','删除',async()=>{await discard396(draft.id);close();openDrafts396()}),'tiny link')))
   }
 })
}
function direct396(){
 const list=[];
 const add=(r,id)=>list.push({route396:r.id,id,r,group:'网页',icon:r.site,brief:r.site,name:r.title,detail:[place(id),r.site,r.online?'官网直连':'浏览器离线，等待上线'].join(' · ')});
 if(privateLocal())for(const r of routes36)if(r.enabled)add(r,'');
 for(const c of peers())for(const r of c.peer.webRoutes||[])add(r,c.id);
 return list
}
const directKey396=(r,to)=>'route/'+(to||'self')+'/'+r.id;
async function postRoute396(r,to,text,files,mode,grant,key,old){
 ensure3(text.trim(),'TEXT');ensure3(text.trim().length<=128000,'TOO_LONG396');checkSet(files,false);
 if(to){
   ensure3(grant&&roomOf(to)?.grant===grant,'REVOKED');
   if(r.adhoc3151){
     ensure3(roomOf(to)?.mine316&&roomOf(to)?.official311,'REVOKED');
     const bound=await askNative34(to,'connect316',{id:r.id,url:r.url});
     ensure3(bound.id===r.id,'WRONG_WEB');
     for(let j=0;j<10&&!roomOf(to)?.webRoutes?.some(v=>v.id===r.id);j++){
       await new Promise(resolve=>setTimeout(resolve,220));await update(true)
     }
     ensure3(roomOf(to)?.grant===grant&&roomOf(to).webRoutes?.some(v=>v.id===r.id),'REVOKED')
   }
   return await api({op:'automation',cmd:'remote',route:r.id,to,grant,files,text,...mode,new397:!!(r.newOnly397||mode.new397)})
 }
 if(r.adhoc3151){
   ensure3(privateLocal(),'REVOKED');
   try{r=await api({op:'automation',cmd:'connect3151',id:r.id,url:r.url})}
   catch(e){if(readReasons311[e.message]&&e.message!=='REVOKED')throw Error(why311(e));throw e}
   routes36=[r,...routes36.filter(x=>x.id!==r.id)]
 }
 const result=await web32('submit',{id:key,route396:r.id,epoch396:r.epoch,url:r.url,files,prompt:text,...mode,new397:!!(r.newOnly397||mode.new397),
   ...(old?.phase==='ready'?{replace396:old.id,replaceRev396:old.rev}:{})});
 return result.id
}
// A website profile can create a fresh thread without borrowing the current thread's recipients.
function freshTargets397(site='',device=null){
 const seen=new Set();
 return direct396().filter(t=>{
   if(site&&t.r.site!==site||device!==null&&t.id!==device||!t.r.fresh397)return false;
   const key=[t.r.site,t.id,t.r.profile||'',t.r.site==='Gemini'?t.r.url?.split('/app')[0]||'':''].join('|');
   if(seen.has(key))return false;
   seen.add(key);return true
 })
}
function startFresh397(w,device=null){
 const choices=freshTargets397(w.site,device);
 const go=t=>sendRoute34(t.r,t.id,[],'',{fresh397:true});
 if(!choices.length)return sitePage(w,true);
 if(choices.length===1)return go(choices[0]);
 panel(w.name,d=>{for(const t of choices)d.append(listItem(t.icon,place(t.id),t.r.title,()=>go(t)))})
}
function reviewControls397(d,r,to,opts){
 const preset=opts.review397||{},fresh=!!(opts.fresh397||r.newOnly397);
 const [newChat,newLine]=check('在官网新建对话',fresh);
 if(r.newOnly397)newChat.disabled=true;else if(r.fresh397)d.append(newLine);
 if(fresh&&!r.fresh397){newChat.disabled=true;d.append(dim('重新加载电脑浏览器的 Mesh 扩展后可以新建对话。'))}
 const startName=input('用首条消息命名',opts.nm397||'');
 startName.maxLength=96;
 const name=field('对话名',startName);d.append(name);
 const manual=state.me.chats.filter(c=>c.execution?.linked&&!c.readonly);
 const [loop,loopLine]=check('让助手修改后自动交回复审',!!opts.review397);
 const box=el('div','form');
 const chats=select([['','选择助手对话'],...manual.map(c=>[c.id,label[c.provider]+' · '+c.title])],preset.chat||opts.source397||'');
 findSelect315(chats,[null,...manual]);
 const [last,lastLine]=check('附上助手本轮答复，运行中就等它完成',preset.includeLast??!opts.source397);
 const [evidence,fileLine]=check('每轮附上报告、数据和图，核对后再继续',preset.evidence399??true);
 const task=input('告诉助手每轮做什么',preset.instruction||'针对评审意见改进当前任务，核验结果。用完整答复说明改动、证据和遗留问题。',true);
 const n=input('0',String(preset.rounds??0));n.type='number';n.min='0';n.step='1';
 box.append(field('交给',chats),lastLine,fileLine,field('每轮要求',task),field('最多修改几轮',n),dim('0 表示评审完成时停。助手按本轮清单交文件，大表会分批发送。关闭附件选项后，修订只发答复。'));
 if(!to&&privateLocal())d.append(loopLine,box);
 const draw=()=>{box.hidden=!loop.checked;name.hidden=!newChat.checked};
 newChat.onchange=loop.onchange=draw;draw();
 const settings=()=>({fresh397:newChat.checked,nm397:startName.value.trim(),review397:loop.checked?{chat:chats.value,instruction:task.value,includeLast:last.checked,evidence399:evidence.checked,rounds:Number(n.value)}:null});
 const get=()=>{
   if(newChat.checked)ensure3(r.fresh397,'EXTENSION397');
   const plan=settings().review397;
   if(plan){
     const c=manual.find(v=>v.id===plan.chat);ensure3(c&&!to,'NO_AGENT');
     ensure3(plan.instruction.trim()&&Number.isSafeInteger(plan.rounds)&&plan.rounds>=0,'TEXT');
     if(!c.running)plan.rev=c.rev
   }
   return {new397:newChat.checked,review397:plan,...(newChat.checked&&startName.value.trim()?{title:startName.value.trim()}: {})}
 };
 return {get,settings}
}

function routeComposer396(r,to,extras,prompt,opts){
 const files=[...extras],grant=roomOf(to)?.grant,key=opaque();
 let model={...r,...opts.mode},draftId=opts.draftId,started=false;
 panel(opts.fresh397?r.site+' 新对话':'发给 '+r.title,d=>{
   const text=input('写下要做的事',prompt,true);
   text.className='prompt396';
   const currentMode=()=>({model:d.querySelector('.webFields396 input').value,effort:d.querySelector('.webFields396 select').value,pref396:d.querySelector('select').value});
   if(opts.old)d.append(dim(opts.old.warning?'已取回原文。发送前请先核对官网里有没有这条消息。':'已取回原文和附件。修改后再发。'));
   if(r.adhoc3151)d.append(dim('首次发送会连接此对话，回复收在本机。'));
   d.append(field('消息',text));
   const choose=webMode34(d,model,'send');
   const controls=reviewControls397(d,r,to,opts);
   const draft=autoDraft396(d,text,files,()=>({name:r.title,route:r.id,to,mode:currentMode(),old:opts.old,opts397:controls.settings()}),draftId);
   draftId=draft.id;
   const unpack=el('input');unpack.type='checkbox';unpack.checked=true;
   const zipLine=el('label','zip310');zipLine.append(unpack,'展开 ZIP，把可读正文和图版发给网页 AI');
   const zipState=()=>{zipLine.hidden=!files.some(f=>/\.zip$/i.test(f.name))};
   addFilesTo(d,files,()=>{draft.schedule();zipState()},'添加文件或 ZIP');
   zipState();d.append(zipLine);
   d.append(draft.status);
   const send=btn('发送',async()=>{
      if(started)return;const mode={...choose(),...controls.get(),unpack310:unpack.checked&&!zipLine.hidden};ensure3(text.value.trim(),'TEXT');
      started=true;let result;
      if(to){
        const plan={text:text.value,items:files,draft};
        try{
          const target=direct396().find(x=>x.route396===r.id&&x.id===to);
          ensure3(target&&grant&&grant===roomOf(to)?.grant,'REVOKED');
          return await startRun31(plan,[{...target,mode,grant}])
        }catch(e){if(!plan.started)started=false;throw e}
      }
      try{result=await postRoute396(r,to,text.value,files,mode,grant,key,opts.old)}
      catch(e){started=false;throw e}
      await draft.finish();close();
      await job32(result)
   },'primary');
   const actions=row(send);
   if(opts.old?.phase!=='ready')actions.prepend(btn('多选设备与对话',async()=>{
      if(controls.settings().review397||controls.settings().fresh397){tip('新建和连续复审请用当前发送按钮。');return}
      await draft.persist();prompt=text.value;model={...r,...currentMode()};
      assign({draftId,selected:[directKey396(r,to)],text:prompt,items:files,configs:{[directKey396(r,to)]:currentMode()}})
   },'link'));
   d.append(actions);
   clean.push(()=>{prompt=text.value;model={...r,...currentMode()}})
 })
}
function addNativeChoices396(choices){
 const add=(r,id)=>{
   if(r.archived||r.active||r.cid&&getThread(id,r.cid)||!roomOf(id)?.engines?.[r.p]?.length)return;
   const title=r.title||project394(r)||'未命名对话',agent=label[r.p];
   choices.push({id,p:r.p,catalog396:r,group:'已有对话',name:title,brief:agent,icon:agent,detail:[place(id),agent,project394(r)].filter(Boolean).join(' · ')})
 };
 if(privateLocal())for(const r of store36.rows||[])add(r,'');
 for(const r of remoteRows392())add(r,r.peer392)
}
async function loadSelected396(t){
 if(!t.catalog396)return t;
 let live;
 if(t.id)live=await fetch392(t.catalog396);
 else{
   const cid=await api({op:'open36',key:t.catalog396.key});
   time36=0;await update(true);live=getThread('',cid)
 }
 ensure3(live&&canWrite(live)&&!live.chat.running,'NO_TARGET');
 const {catalog396,...base}=t;return {...base,cid:live.cid,rev:live.chat.rev}
}
async function directStatus396(run){
 if(!privateLocal())return;
 const targets=run.targets.filter(t=>t.route396&&!t.id&&t.event&&!resolved31(t));
 if(!targets.length)return;
 let changed=false;
 for(const t of targets){
   const j=await web32('status',{id:t.event}).catch(()=>null);
   if(!j||j.rev===t.webRev396)continue;
   t.webRev396=j.rev;changed=true;t.reason=j.problem||'';
   if(j.phase==='closed'||j.problem)t.phase=j.phase==='unknown'?'unknown':'problem';
   else if(j.phase==='received'){t.phase='returned';t.answer=j.text||'回复已取回，查看网页收件。'}
   else t.phase=j.phase==='unknown'?'unknown':j.phase==='waiting'?'waiting':'sending'
 }
 if(changed)await saveBook()
}
