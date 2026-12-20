'use strict';
// A collaboration is an explicit set of individually receipted turns.
// The browser only holds the user's choices. Each receiving workstation still validates its grant and revision.
function iconButton31(icon,name,sub,fn){
 const x=btn('',fn,'short31');x.append(reviewIcon(icon),el('span','grow',el('b','',name),el('small','',sub)));return x
}
const status31={queued:'待上线',pending:'待确认',sending:'等对方接收',accepted:'正在处理',done:'已收到',problem:'未完成',unknown:'待核对',ready:'待去官网',waiting:'等网页回复',returned:'回复已收',forwarded:'已传回'};
const resolved31=t=>t.phase==='done'||t.phase==='returned';
const finished31=a=>a.targets.filter(resolved31).length;
const findRun=id=>book.runs.find(a=>a.id===id);
const destId31=s=>s.ds313?['dsh',s.id||'self',s.source||'auto',s.sid||'new'].join('/'):s.route396?'route/'+(s.id||'self')+'/'+s.route396:s.catalog396?'index/'+(s.id||'self')+'/'+s.catalog396.key:s.web?'w/'+s.web.id:(s.id||'self')+'/'+(s.cid||'new-'+s.p);
function sourceItem(s){return listItem(label[s.p],s.name+' · '+label[s.p],s.models.length+' 个可用模型'+(s.id?'，还剩 '+roomOf(s.id).turns+' 回合':''),()=>panel(s.name,d=>{
   d.append(btn('在这里新建对话',()=>newThread(s.id,s.p),'primary'),btn('发任务和文件',()=>assign({selected:[destId31(s)]})));
   for(const t of allThreads().filter(t=>t.id===s.id&&t.chat.provider===s.p))d.append(item3(t))
 }))}
function home31(t){
 const work=book.runs.filter(x=>!x.archived),cases=book.cases.filter(c=>!c.parent&&activeCase3151(c)&&['returned','waiting'].includes(c.phase));
 const items=el('section','jump31',
   iconButton31('link','同发多处','选助手和网页',()=>assign()),
   iconButton31('ChatGPT','网页收件','带回回复和附件',webInbox31),
   iconButton31('file','协作进度',work.length?work.length+' 个任务':'找结果和常用组合',()=>viewTo('work')));
 main.append(items);
 if(!state.pocket&&!book.runs.length&&!book.cases.length&&!t)main.append(el('div','bar learn31',dim('第一次用，跟着做一遍。'),btn('看操作视频',video31,'link')));
 for(const x of newReplies31().slice(0,3))main.append(replyItem31(x));
 for(const j of work.slice(0,2))main.append(runItem(j));
 if(book.clips[0]&&!book.clips[0].run&&!book.clips[0].archived)main.append(clipItem31(book.clips[0]))
}
function runItem(a){
 const total=a.targets.length,n=finished31(a);
 return listItem('link',a.title,a.targets.map(t=>t.brief).join(' · '),()=>showRun(a.id),el('span','meter31 '+(n===total?'ready':''),n+' / '+total))
}
function workPage(){
 workStart315();
 if(book.packs.length){
    main.append(head('常用组合'));
    for(const p of book.packs)main.append(listItem('link',p.name,p.desc,()=>panel('常用组合',d=>{
      d.append(dim(p.desc),btn('用这组助手',()=>assign({selected:p.keys}),'primary'),btn('移除组合',async()=>{book.packs=book.packs.filter(x=>x!==p);await saveBook();close();render()},'link'))
    })))
 }
 const cases=book.cases.filter(c=>!c.parent&&activeCase3151(c));
 const live=book.runs.filter(j=>!j.archived);
 main.append(el('div','bar group3',el('h2','','正在协作'),btn('全部记录',allWork31,'link')));
 const pending315=liveWork315();
 for(const f of newReplies31())main.append(replyItem31(f));
 for(const f of state.files.filter(f=>f.direction==='in'&&isCaseFile(f)&&!book.cases.some(c=>c.parcel===f.sha)))main.append(listItem('link','接着交给网页',f.device||f.name,()=>readCaseFile(f)));
 for(const it of [...live,...cases,...book.clips.filter(x=>!x.run&&!x.archived)].sort((a,b)=>b.at-a.at))main.append(it.targets?runItem(it):it.clip?clipItem31(it):caseItem(it));
 if(!pending315&&!live.length&&!cases.length&&!book.clips.length)main.append(empty('发起协作后，可以在这里对照各个助手的回复。'));

 if(book.links.length){main.append(head('已连接的对话'));for(const l of pairList313())main.append(linkItem(l))}
}
function allWork31(){
 panel('全部记录',d=>{
   const q=input('找任务、网页、回复、文件名');const list=div();d.append(q,list);
   const items=[...book.runs,...book.clips,...book.cases].sort((a,b)=>b.at-a.at);
   q.oninput=()=>{list.replaceChildren();for(let i of items){
      if(![i.title,i.prompt,i.response,i.site?.name,i.text,...(i.targets||[]).map(t=>t.answer+' '+t.name),...(i.items||[]).map(f=>f.name)].join(' ').toLowerCase().includes(q.value.trim().toLowerCase()))continue;
      list.append(i.targets?runItem(i):i.clip?clipItem31(i):caseItem(i))
   }if(!list.children.length)list.append(empty('没有匹配的记录。'))};q.oninput()
 })
}
function fromThread31(t){
 const first=nextPart(t);
 panel('转交这段对话',d=>{
    d.append(dim(subpath(t)),btn('只转最新答复',()=>assign({text:recentAnswer(t).slice(0,7800),origin:snap(t)}),'primary'));
    if(peers312().length&&recentAnswer(t))d.append(btn('把最新答复交给 DSH',()=>dshShelf312(t.id,false,recentAnswer(t))));
    if(first)d.append(btn('选成果和附件',()=>outputPage(t)));
    const rows=t.chat.rows.slice(-6).map(r=>(r.role==='user'?'我':t.agent)+'\n'+r.text).join('\n\n');
    if(rows)d.append(btn('带上最近几条消息',async()=>assign({origin:snap(t),items:[await part3('对话摘录.md',rows)],text:'请读完对话摘录，再给出下一步建议。'})));
    d.append(btn('指定接收对话',()=>pickReturn(null,[],recentAnswer(t).slice(0,7900)),'link'))
 })
}
function choices31(){
 let options=sources3().filter(s=>!s.id||roomOf(s.id)?.workspace===3).map(s=>({p:s.p,id:s.id,group:'新对话',name:s.name+' · '+label[s.p],brief:label[s.p],detail:'新对话',icon:label[s.p]}));
 options.push(...targets313().filter(t=>!t.sid));
 for(const t of allThreads().filter(t=>canWrite(t)&&!t.chat.running&&(!t.id||roomOf(t.id)?.workspace===3)))options.push({id:t.id,p:t.chat.provider,cid:t.cid,group:'已有对话',name:t.title,brief:t.agent,detail:displayPath(t),icon:t.agent,rev:t.chat.rev});
 const routes=webTargets3151();
 options.push(...routes);
 for(const w of allSites())if(!routes.some(t=>t.r.url===w.url))options.push({web:w,group:'网页',name:w.name,brief:w.site,detail:w.site+' · 仅创建草稿',icon:w.site});
 options.push(...targets313().filter(t=>t.sid));addNativeChoices396(options);
 return options
}
function dragFiles31(d,list,paint){
 const add=async files=>{try{const v=await fileParts(files);checkSet([...list,...v]);list.push(...v);paint()}catch(e){tip(message(e))}};
 const block=el('div','drop31',dim('可以拖入文件，或在这里粘贴截图。'));
 block.tabIndex=0;
 const drag=e=>{if(e.dataTransfer?.types.includes('Files')){e.preventDefault();block.classList.add('drag')}};
 const drop=e=>{e.preventDefault();block.classList.remove('drag');if(e.dataTransfer?.files.length)add(e.dataTransfer.files)};
 const paste=e=>{if(e.clipboardData?.files.length){e.preventDefault();add(e.clipboardData.files)}};
 d.addEventListener('dragover',drag);d.addEventListener('drop',drop);d.addEventListener('paste',paste);
 clean.push(()=>{d.removeEventListener('dragover',drag);d.removeEventListener('drop',drop);d.removeEventListener('paste',paste)});
 if(!state.pocket)d.append(block)
}
function assign(opts={}){
 const items=[...(opts.items||[])],selected=new Map();
 let choices=choices31(),configs={...(opts.configs||{})},draftId=opts.draftId,step=0;
 const keys=()=>[...selected.keys()];
 const initial=new Set(opts.selected||[]);
 for(const t of choices){
   const k=destId31(t);if(initial.has(k)||opts.hint===t.id&&opts.hint!==undefined&&!t.cid&&!t.web&&!t.route396&&!selected.size)selected.set(k,t)
 }
 panel('多选设备与对话',d=>{
    const task=input('一段消息，分别送到选中的对话',opts.text||'',true);task.className='prompt396';
    if(opts.site)d.append(el('div','destination',dim('来自 '+opts.site.site),el('b','',opts.site.name)));
    if(opts.origin)d.append(dim('来自 '+subpath(opts.origin)));
    d.append(field('消息',task));
    const draft=autoDraft396(d,task,items,()=>({name:'多选 · '+selected.size+' 处',selected:keys(),configs}),draftId);
    draftId=draft.id;
    const paintFiles=addFilesTo(d,items,draft.schedule,'＋ 附件或 ZIP');
    dragFiles31(d,items,()=>{paintFiles();draft.schedule()});d.append(draft.status);
    const filter=select([['全部','全部'],['新对话','新对话'],['已有对话','已有对话'],['网页','官网对话']],opts.filter||'全部');
    const q=input('搜设备、对话或粘贴官网链接'),list=el('div','choices31 targets396');
    const footer=btn('核对接收方',confirm,'primary commit3');
    const totals=el('b','','选接收方'),picked=el('div','picks31'),notice=dim('');
    const changed=()=>{step++;draft.schedule();draw()};
    const more=btn('再看 50 条',()=>{limit+=50;draw()},'link tiny');
    let limit=50;
    function draw(){
      totals.textContent=selected.size?'已选 '+selected.size+' 处':'选择接收方';list.replaceChildren();picked.replaceChildren();
      for(const [k,c] of selected)picked.append(btn((c.cid||c.catalog396||c.route396?place(c.id)+' · ':'')+c.name+' ×',()=>{selected.delete(k);changed()},'mini31'));
      let count=0;const key=address3151(q.value.trim());
      for(const c of choices){
        if(filter.value!=='全部'&&filter.value!==c.group)continue;
        if(key?key!==address3151(c.r?.url||c.web?.url):![c.name,c.brief,c.detail,c.alias3151,c.r?.url,c.web?.url].join(' ').toLowerCase().includes(q.value.trim().toLowerCase()))continue;
        if(++count>limit)continue;
        const k=destId31(c),on=selected.has(k);
        const node=listItem(c.icon,c.name,c.detail,()=>{if(on)selected.delete(k);else selected.set(k,c);changed()},el('span','tick31',on?'✓':'＋'));
        node.setAttribute('aria-pressed',String(on));node.dataset.dest=k;list.append(node)
      }
      more.hidden=count<=limit;if(!more.hidden)list.append(more);
      if(!list.children.length&&parsed3151(q.value.trim()))list.append(btn('读取这条官网链接',async()=>{
        const raw=q.value.trim();notice.textContent='正在读取官网…';
        try{
          const x=await byURL3151(raw,q);if(q.value.trim()!==raw)return;
          const t=targetFor3151(x);
          if(!t||t.reason3151)throw Error('请在对应电脑开启发送权限。');
          choices=choices31();filter.value='全部';notice.textContent='';draw()
        }catch(e){notice.textContent=readReasons311[e.message]||message(e)}
      },'link'));
      else if(!list.children.length)list.append(empty('没有符合条件的接收方。'));
      footer.textContent=selected.size?'核对 '+selected.size+' 处':'请先选接收方';footer.disabled=!selected.size
    }
    filter.onchange=q.oninput=()=>{limit=50;list.scrollTop=0;draw()};
    d.append(bar(totals,btn('刷新列表',()=>moreTargets(),'tiny link')),picked,el('div','filter31',q,filter),notice,list,footer);
    if(!sources3().length)d.append(btn('连接电脑并分配权限',()=>viewTo('net'),'link'));
    const note=()=>{notice.textContent=initial.size>selected.size&&step===0?'部分接收方离线或忙碌，请核对选择。':''};
    note();draw();
    const moreTargets=async()=>{
      await Promise.allSettled([index36(),inventory313(),...scopes315().map(x=>refreshSites315(x))]);
      if(!list.isConnected)return;
      choices=choices31();
      if(!step)for(const t of choices)if(initial.has(destId31(t)))selected.set(destId31(t),t);
      note();draw()
    };
    moreTargets().catch(()=>{});

    async function confirm(){
       ensure3(task.value.trim()||items.length,'TEXT');ensure3(selected.size,'NO_TARGET');checkSet(items,false);
       const start=step,prompt=task.value.trim()||'请读这份材料，给出下一步建议。';
       const currentKeys=keys(),locked=[];
       const original=task.value,finger=items.map(f=>f.sha).join();
       for(const t of selected.values()){
          if(!t.route396&&!t.web)ensure3(prompt.length<=8000,'TOO_LONG');
          if(t.catalog396)notice.textContent='正在打开 '+t.name+'…';
          try{locked.push(await loadSelected396(t))}
          catch(e){notice.textContent=t.name+' · '+message(e);return}
          if(start!==step||!list.isConnected)return
       }
       ensure3(original===task.value&&finger===items.map(f=>f.sha).join(),'STALE');
       notice.textContent='';
       const seen=new Set();
       for(const t of locked){const k=destId31(t);ensure3(!seen.has(k),'DUPLICATE');seen.add(k)}
       const plan={...opts,selected:currentKeys,items,text:prompt,configs,draftId:draft.id,draft};
       confirm31(plan,locked)
    }
    current=['多选设备与对话',()=>{current=null;assign({...opts,selected:keys(),items,text:task.value,configs,draftId,filter:filter.value})}]
 })
}
function confirm31(plan,locked){
 const config=[];
 for(const t of locked){
    if(t.web)continue;
    if(t.ds313){config.push({...t,grant:roomOf(t.id)?.grant});continue}
    if(t.route396){
       ensure3(!t.id||roomOf(t.id)?.webRoutes?.some(r=>r.id===t.route396),'REVOKED');
       config.push({...t,grant:roomOf(t.id)?.grant});continue
    }
    const chat=t.cid?getThread(t.id,t.cid):null;
    if(t.cid)ensure3(chat&&canWrite(chat)&&!chat.chat.running&&chat.chat.rev===t.rev,'STALE');
    const r=roomOf(t.id);
    ensure3(r?.engines?.[t.p]?.length,'NO_TARGET');
    if(t.id){ensure3(r.turns>=locked.filter(x=>x.id===t.id&&!x.route396).length,'BUDGET');ensure3(!plan.items.length||r.receive,'NO_RECEIVE')}
    config.push({...t,grant:r.grant})
 }
 panel('核对协作',d=>{
    const asks=config.filter(t=>!t.route396).length,direct=config.length-asks,webs=locked.length-config.length;
    d.append(el('div','destination',el('b','',plan.text.slice(0,180)),dim(plan.items.length?plan.items.map(f=>f.name).join('、'):'只发文字')));
    const getters=[];
    for(const t of config){
        const key=destId31(t),saved=plan.configs[key];
        const block=el('section','modelBlock31',el('b','',t.name),dim(t.detail));
        if(t.ds313){
          getters.push(destination313(block,t))
        }else if(t.route396){
          const get=webMode34(block,{...t.r,...saved},'send');
          const read=()=>{plan.configs[key]={pref396:block.querySelector('select').value,model:block.querySelector('.webFields396 input').value,effort:block.querySelector('.webFields396 select').value}};
          block.addEventListener('input',read);block.addEventListener('change',read);
          getters.push(()=>({...t,mode:get()}))
        }else{
          const get=controls(block,t.id,t.p,saved||(t.cid?getThread(t.id,t.cid)?.chat:null));
          let path,mode;
          if(!t.cid&&!t.id){
            const more=el('details','',el('summary','','项目和执行权限'));
            path=project34(more,saved?.path||'');mode=select([['','跟随本机设置'],...rights34],saved?.scope396||'');
            more.append(mode);more.open=!!path.value;block.append(more)
          }
          const read=()=>{plan.configs[key]={...get(),path:path?.value,scope396:mode?.value}};
          block.addEventListener('input',read);block.addEventListener('change',read);
          getters.push(()=>({...t,...get(),...(path?{project:{cwd:path.value,mode:mode.value}}:{})}))
        }
        d.append(block)
    }
    for(const c of locked.filter(c=>c.web))d.append(listItem(c.icon,c.name,'仅创建草稿，需在官网发送',()=>tip(c.web.url)));
    if(locked.length>1){
      const [save,l]=check('下次还用这组接收方',false);
      const name=input('组合名',locked.map(t=>t.brief).join(' + ').slice(0,40));name.maxLength=48;name.hidden=true;
      save.onchange=()=>{name.hidden=!save.checked};d.append(l,name);plan.pack=()=>save.checked?{id:opaque(),name:name.value.trim()||'常用组合',keys:locked.map(destId31),desc:locked.map(t=>t.name).join('、').slice(0,240)}:null
    }
    d.append(dim([asks?asks+' 个助手各执行一轮':'',direct?direct+' 段官网对话自动发送':'',webs?webs+' 份网页草稿':'',plan.items.length?'每处都会收到相同的附件':''].filter(Boolean).join('。')));
    let fired=false;
    d.append(btn(config.length?'确认并分发':'创建网页草稿',async()=>{
       if(fired)return;
       const targets=[...getters.map(f=>f()),...locked.filter(c=>c.web)];
       for(const t of targets)if(!t.web){
          if(t.id)ensure3(roomOf(t.id)?.grant===t.grant,'REVOKED');
          if(t.cid)ensure3(getThread(t.id,t.cid)?.chat.rev===t.rev,'STALE')
       }
       fired=true;
       try{await startRun31(plan,targets)}catch(e){if(!plan.started)fired=false;throw e}
    },'primary commit3'))
 })
}
function newCase31(site,prompt,items,extra={}){
 return {id:opaque(),back:opaque(),phase:'ready',site:{...site},title:items[0]?.name||prompt.slice(0,44),at:now3(),prompt,plain:items.length===0,itemsOut:items.map(({name,sha,size})=>({name,sha,size})),fromName:state.name,...extra}
}
async function toWeb31(site,prompt,items=[],from=null){
 if(!site)return panel('选网页对话',d=>{for(const w of allSites())d.append(listItem(w.site,w.name,w.account||w.site,()=>toWeb31(w,prompt,items,from)))});
 if(prompt.length>8000){items=[...items,await part3('助手答复.md',prompt)];prompt='请阅读附件里的答复，检查并补充。'}
 checkSet(items,false);
 const c=newCase31(site,prompt,items,{from});await cache3(c.id,items);book.cases.unshift(c);await saveBook();close();render();ticket(c.id)
}
async function startRun31(plan,targets){
 const a={id:opaque(),at:now3(),title:plan.text.slice(0,48),prompt:plan.text,items:plan.items.map(({name,size,sha})=>({name,size,sha})),origin:plan.origin,site:plan.site,clip:plan.clip,sourceCase:plan.sourceCase,targets:[]};
 for(const t of targets){
   if(t.web){
      let c=newCase31(t.web,a.prompt,plan.items,{parent:a.id,from:a.origin});
      await cache3(c.id,plan.items);book.cases.unshift(c);a.targets.push({...t,caseId:c.id,phase:'ready'})
   }else{
      const {grant,r,...spec}=t;
      a.targets.push({...spec,delivery:opaque(),phase:'sending'})
   }
 }
 if(plan.items.length)await cache3(a.id,plan.items);
 let pack=plan.pack?.();if(pack)book.packs=[pack,...book.packs.filter(p=>p.name!==pack.name)].slice(0,16);
 if(a.clip){let x=book.clips.find(v=>v.id===a.clip);if(x)x.run=a.id}
 if(a.sourceCase){let x=openBox(a.sourceCase);if(x)x.run=a.id}
 book.runs.unshift(a);
 try{await saveBook()}catch(e){book.runs.shift();book.cases=book.cases.filter(c=>c.parent!==a.id);throw e}
 plan.started=true;await plan.draft?.finish();close();viewTo('work');showRun(a.id);
 await Promise.all(a.targets.map(async(t,i)=>{
    if(t.web)return;
    try{
       if(t.ds313){
          t.grant313=targets[i].grant;
          await dispatch313(t,a.prompt,plan.items);return
       }
       if(t.route396){
          if(!t.id)t.event=t.delivery;
          t.event=await postRoute396(targets[i].r,t.id,a.prompt,plan.items,t.mode,targets[i].grant,t.delivery);
          if(t.id)t.phase='accepted';return
       }
       let k=await api({op:'dispatch',project:t.project,to:t.id,cid:t.cid||'',p:t.p,model:t.model,effort:t.effort||null,delivery:t.delivery,rev:t.rev||0,grant:targets[i].grant,text:a.prompt,attachments:plan.items});
       t.event=k
    }catch(e){if(t.route396&&!t.id&&!['NETWORK','TIMEOUT'].includes(e.message))delete t.event;t.phase=['NETWORK','DUPLICATE','TIMEOUT'].includes(e.message)?'unknown':'problem';t.reason=e.message}
 }));
 await saveBook();await update(true)
}
function reconcile31(){
 let changed=false;
 const set=(t,k,v)=>{if(t[k]!==v){t[k]=v;changed=true}};
 for(const a of book.runs)for(const t of a.targets){
   if(t.web){
      const c=openBox(t.caseId);if(!c){if(!t.answer)set(t,'phase','problem');continue}
      if(c.response){set(t,'answer',c.response);set(t,'phase','returned')}
      else set(t,'phase',c.phase);
      continue
   }
   if(t.ds313||['done','problem'].includes(t.phase))continue;
   if(t.route396&&!t.id)continue;
   const e=state.history.findLast(v=>t.route396?t.event&&v.id===t.event:v.delivery===t.delivery&&v.way!=='in'&&(!t.id||v.peerId===t.id));
   if(!e)continue;
   set(t,'event',e.id);if(e.chat)set(t,'actual',e.chat);
   if(['stopped','interrupted','refused'].includes(e.state)){set(t,'phase','problem');set(t,'reason',e.reason||'STOPPED')}
   else if(e.state==='done'){
      set(t,'phase','done');set(t,'answer',String(e.answer||'').slice(0,24000));set(t,'receipt',e.materials||[]);
      if(e.effective)set(t,'effective',e.effective)
   }else if(['running','accepted'].includes(e.state))set(t,'phase','accepted')
 }
 if(changed)saveBook().catch(e=>tip(message(e)))
}
function peerThread31(t){return !t.ds313&&!t.web&&!t.route396&&getThread(t.id,t.actual||t.cid)}
function launchExisting31(a,t){
 const v=peerThread31(t);if(v)return enterThread(v.id,v.cid);
 if(t.web&&openBox(t.caseId))return ticket(t.caseId);
 if(t.event&&state.history.some(e=>e.id===t.event))return detail(t.event);
 tip('设备离线或已停止共享。已收的答复还在协作记录里。')
}
function showRun(id){
 const a=findRun(id);if(!a)return;
 panel('协作进度',d=>{
   modal.classList.add('wide31');
   const top=el('div','runHead31'),all=el('div','runRows31'),summary=el('div','row');
   const details=el('details','',el('summary','','原始指示'+(a.items.length?' · '+a.items.length+' 个附件':'')),el('div','bodyText',a.prompt));
   for(const x of a.items)details.append(dim(x.name+' · '+size(x.size)));
   d.append(top,details,all,summary);
   let sig;
   function paint(){
     const n=finished31(a);
     const next=JSON.stringify(a.targets.map(t=>[t.phase,t.event,t.answer?.length,!!peerThread31(t),!!t.actual,t.reason]));
     if(next===sig)return;sig=next;
     top.replaceChildren(el('div','grow',el('small','',a.site?'来自 '+a.site.name:'协作任务'),el('h2','',a.title)),el('strong','',n+' / '+a.targets.length));
     all.replaceChildren();
     for(const t of a.targets){
        const info=t.web?t.web.name:(t.cid?t.detail:t.name);
        const x=el('section','runRow31',el('div','line31',reviewIcon(t.icon),el('div','grow',el('b','',info),dim(t.web?t.web.site:t.cid?t.name:t.route396?t.detail:t.effective||t.model)),el('span','status31 '+t.phase,status31[t.phase]||t.phase)));
        if(t.answer)x.append(el('div','excerpt31',t.answer.slice(0,290)));
        if(t.reason)x.append(dim(message(t.reason)));
        if(t.phase==='unknown')x.append(dim('还没确认是否送达。先查看目标对话。'));
        const actions=row();
        if(t.ds313&&t.phase!=='queued')actions.append(btn('查看进度',()=>result313(t.id,t.delivery),'tiny'));
        if(t.answer)actions.append(btn('用这份答复',()=>answerPage31(a,t),'tiny'));
        if(t.route396&&!t.id&&t.event)actions.append(btn('查看网页收发',()=>job32(t.event),'tiny'));
        if(t.web&&openBox(t.caseId))actions.append(btn(t.answer?'查看交接':'去网页处理',()=>ticket(t.caseId),'tiny'));
        if(!t.web&&peerThread31(t))actions.append(btn('打开对话',()=>launchExisting31(a,t),'tiny link'));
        if(t.event&&state.history.some(e=>e.id===t.event))actions.append(btn('看回执',()=>detail(t.event),'tiny link'));
        if(t.phase==='problem'&&(!t.route396||t.id||!t.event))actions.append(btn('只重试这一处',async()=>assign({text:a.prompt,items:await cache3(a.id),selected:[destId31(t)],site:a.site,origin:a.origin}),'tiny'));
        x.append(actions);all.append(x)
     }
     summary.replaceChildren();
     if(a.targets.filter(t=>t.answer).length>1)summary.append(btn('并排对比',()=>compare31(a),'primary'));
     if(n)summary.append(btn('导出汇总',async()=>downloadPart(await part3('协作汇总.md',runText31(a)))));
     if(a.site&&n)summary.append(btn('送回原网页',()=>toWeb31(a.site,runText31(a))));
     if(a.origin&&n&&canWrite(getThread(a.origin.id,a.origin.cid)))summary.append(btn('请原助手复核',async()=>writeTurn(getThread(a.origin.id,a.origin.cid),false,[await part3('协作汇总.md',runText31(a))],'请核对各方结论，列出分歧和你建议的下一步。')))
   }
   paint();refreshPanel=paint;
   if(a.targets.some(t=>t.route396&&!t.id)){
      let checking=false;
      const tick=async()=>{if(checking||!all.isConnected)return;checking=true;try{await directStatus396(a);if(all.isConnected)paint()}catch(e){tip(message(e))}finally{checking=false}};
      const timer=setInterval(tick,1800);clean.push(()=>clearInterval(timer));void tick()
   }
   d.append(btn('取回消息和附件',async()=>assign({text:a.prompt,items:await cache3(a.id)}),'link'));
   d.append(row(btn('再用这组接收方',()=>assign({selected:a.targets.map(destId31)}),'link'),btn(a.archived?'恢复':'归档',async()=>{a.archived=!a.archived;await saveBook();close();render()},'link'),
    btn('删除记录',()=>ask('删除协作记录','清除本设备上的协作记录和暂存附件。已收到的文件、网页交接和原对话会保留。','删除',async()=>{
       if(a.targets.some(t=>['sending','accepted'].includes(t.phase)))throw Error('BUSY');
       await forgetCache(a.id);book.runs=book.runs.filter(r=>r.id!==a.id);for(const c of book.cases)if(c.parent===a.id)delete c.parent;
       for(const c of [...book.clips,...book.cases])if(c.run===a.id)delete c.run;
       await saveBook();close();render()
    }),'link')))
 })
}
const headline31=t=>t.web?t.name:t.cid?t.detail+' · '+t.name:t.name;
function runText31(a){
 return '# 协作汇总\n\n'+a.prompt+'\n\n'+a.targets.map(t=>'## '+headline31(t)+'\n\n'+(t.answer||status31[t.phase]||'未完成')).join('\n\n')
}
function answerPage31(a,t){
 panel('这份答复',d=>{
   d.append(head(headline31(t)),readable(t.answer));
   const actions=row(btn('复制',async()=>{await navigator.clipboard.writeText(t.answer);tip('已复制')}),btn('下载 Markdown',async()=>downloadPart(await part3('助手答复.md',t.answer))));
   if(t.receipt?.length)d.append(receiptView(t.receipt));
   d.append(actions,btn(a.site?'回填原网页':'交给网页 AI',()=>toWeb31(a.site,t.answer,[],peerThread31(t)?snap(peerThread31(t)):null),'primary'),
     btn('交给其他助手',async()=>assign({text:'请检查这份答复，指出问题和下一步。',items:[await part3('待复核.md',t.answer)],site:a.site,origin:peerThread31(t)?snap(peerThread31(t)):a.origin})));
   for(const x of a.targets.filter(x=>x!==t&&canWrite(peerThread31(x))))d.append(btn('请 '+headline31(x)+' 复核',async()=>writeTurn(peerThread31(x),false,[await part3('另一份意见.md',t.answer)],'对照刚才的判断，复核另一份答复。'),'link'));
   if(t.web){const c=openBox(t.caseId);if(c)d.append(btn('带上网页附件',()=>returnPage(c)))}
 })
}
function compare31(a){
 panel('并排对比',d=>{
   modal.classList.add('wide31');
   let answers=a.targets.filter(t=>t.answer),options=answers.map((t,i)=>[String(i),headline31(t)]),left=select(options,'0'),right=select(options,'1');
   let [diff,checkLabel]=check('标出不同的句子',true);
   const grid=el('div','split31');
   function draw(){
     grid.replaceChildren();
     let norm=s=>s.replace(/\s+/g,'').toLowerCase();
     const split=v=>answers[v.value].answer.split(/(?<=[。！？\n])/).filter(Boolean);
     for(let [index,pick,other] of [[0,left,right],[1,right,left]]){
       const t=answers[pick.value],seen=new Set(split(other).map(norm));
       const paper=el('article','paper31');
       for(const s of split(pick))paper.append(el('span',diff.checked&&!seen.has(norm(s))?'different':'',s));
       grid.append(el('div','side31',field(index?'乙稿':'甲稿',pick),paper,btn('选这份答复',()=>answerPage31(a,t),'primary')))
     }
   }
   d.append(checkLabel,dim('按文字逐句比较。标色表示写法不同。'),grid);left.onchange=right.onchange=diff.onchange=draw;draw()
 })
}
function video31(){
 panel('操作视频 · 早期界面',d=>{
    d.append(dim('这段演示使用早期版本。连接和协作以当前页面为准。'));
    modal.classList.add('wide31');
    let video=el('video','demo31');video.controls=true;video.playsInline=true;video.src='/guide.mp4';
    video.onerror=()=>{d.replaceChildren(dim('把 Mesh-Guide.mp4 放回程序所在文件夹，再打开视频。'))};
    const jumps=el('div','chapters31'),chapters=[[0,'开头'],[6.8,'连接电脑'],[35.8,'分配权限'],[48.84,'网页收件'],[77.6,'一起复核'],[108.76,'回到网页'],[138.72,'手机接回']];
    for(const [at,name] of chapters){
       const mark=Math.round(at),label=Math.floor(mark/60)+':'+String(mark%60).padStart(2,'0')+' '+name;
       jumps.append(btn(label,()=>{video.currentTime=at;video.play().catch(()=>{})}))
    }
    video.ontimeupdate=()=>{const i=chapters.findLastIndex(([at])=>video.currentTime+.01>=at);[...jumps.children].forEach((button,j)=>button.setAttribute('aria-current',String(i===j)))};
    d.append(video,jumps,dim('点时间跳到这一步。演示用了网页样例和手机尺寸的浏览器。'));video.play().catch(()=>{});clean.push(()=>{video.pause();video.ontimeupdate=null;video.onerror=null})
 })
}
