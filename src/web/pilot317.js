'use strict';
// The executing computer resolves automatic reviews against its own grants.
// Suggestions from the model never supply device handles or API paths.
const pilot317=(()=>{
 const request=(to,data)=>api({op:'operator317',to,data});
 const short=(v,n=120)=>{const s=String(v||'').trim();return s.length>n?s.slice(0,n)+'…':s};
 const fold=s=>String(s||'').normalize('NFKC').toLowerCase().replace(/[\s·，。、《》「」“”"'_-]/g,'');
 const owner=t=>t.site?t.to313||'':t.id||'';
 const app=t=>app313(t)||'Codex';
 const name=t=>short(titleOf(t),140);
 const where=t=>place(owner(t))+' · '+app(t);
 const plain=(text,cls='')=>el('div','plain317 '+cls,text);
 function answer317(text){
   const out=readable(text);
   out.classList.add('summary317');
   // The assistant can explain an action. Only the local controls can offer it.
   for(const link of out.querySelectorAll('a,.file39'))link.replaceWith(link.textContent);
   return out
 }
 const reason=e=>({
    GPT_KEY:'密钥无效。请在电脑的「设置 → Mesh 助手」里更换。',
    GPT_SECRET:'这条指令里可能有密钥，请先删掉敏感部分。',
    GPT_MISSING:'这台电脑还没有配置 OpenAI API。',
    GPT_ACCESS:'该项目未获准调用这个模型。请换模型或检查项目权限。',
    GPT_MODEL:'模型不可用，请在电脑上换一个。',
    GPT_BALANCE:'OpenAI API 余额不足或已达限额。',
    GPT_INCOMPLETE:'GPT 未返回完整结果，请缩短问题或换模型。',
    GPT_RATE:'调用太频繁，请稍后再试。',GPT_BUSY:'上一条指令还在处理。',
    GPT_NETWORK:'没有收到 GPT 回复。请检查电脑上的网络连接。',
    GPT_FORMAT:'无法识别 GPT 的返回格式。请换个说法或换模型。'
 }[e.message]||message(e));
 const sources=()=>[...(privateLocal()&&(state.operator317||state.team320)?[['',state.name,state.operator317]]:[]),
   ...peers().filter(c=>c.peer.mine316&&(c.peer.operator317?.ready||c.peer.operator317?.team320))
      .map(c=>[c.id,c.name,c.peer.operator317.ready])].sort((a,b)=>Number(!!b[2])-Number(!!a[2]));
 const teamReady=to=>to?roomOf(to)?.operator317?.team320:privateLocal()&&state.team320;
 function settings(){
   panel('Mesh 助手',d=>{
     const host=el('section','pilot317',dim('正在读取设置…'));d.append(host);
     async function paint(info){
       if(!host.isConnected)return;
       const key=input(info.ready?'已保存，留空可沿用':'粘贴 OpenAI API 密钥');
       key.type='password';key.autocomplete='new-password';key.spellcheck=false;
       const model=select(info.models.map(v=>[v,v]),info.model);
       const [share,line]=check('允许我的其他设备使用',info.share);
       const note=dim(info.broken?'本机没有读到原来的密钥，请重新填写。':'');
       const save=btn('保存',async()=>{
         try{
           const next=await request('',{cmd:'save',key:key.value.trim(),share:share.checked,model:model.value});
           key.value='';await update(true);await paint(next);tip('已保存')
         }catch(e){note.textContent=reason(e)}
       },'primary');
       host.replaceChildren(field('模型',model),field('API 密钥',key),line,
         dim('密钥加密保存在这台电脑上。只有你向 Mesh 助手提问或请它总结时才调用 OpenAI，费用计入这个 API 项目。'),
         note,bar(info.ready?btn('移除密钥',()=>ask('移除密钥？','这台电脑和借用它的设备将停止调用 GPT。','移除',async()=>{
           await request('',{cmd:'remove'});close();await update(true);tip('已移除')
         }),'link'):div(),save));
       if(info.ready)host.append(dim('本机已记录 '+info.calls+' 次调用 · '+info.tokens.toLocaleString()+' tokens'));
       if(privateLocal())host.append(btn('自动评审权限',permissions318,'link'));
       if(teamReady(''))host.append(btn('协作组与权限',()=>team320.open(''),'link'));
       if(info.ready)host.append(btn('问 Mesh',()=>open(),'link'))
     }
     request('',{cmd:'status'}).then(paint).catch(e=>host.replaceChildren(dim(reason(e))))
   })
 }
 const dispatch318=(to,action,data={})=>request(to,{cmd:'dispatch318',action,...data});
 function permissions318(){
   if(!privateLocal())return;
   panel('自动评审权限',d=>{
     const host=el('section','pilot317 grants318',dim('正在读取本机对话…'));d.append(host);
     function paint({rules=[],chats=[],routes=[]}){
       if(!host.isConnected)return;
       host.replaceChildren(dim('每条授权只连接下面选定的两段对话。默认评审一轮，持续评审需单独开启。'));
       for(const r of rules){
         const revoke=btn('撤销',async()=>{
           const next=await dispatch318('','remove',{id:r.id});
           if(host.isConnected){paint(next);tip('已撤销授权')}
         },'link');
         const grant=el('article','grant318',
           bar(el('b','',r.alias+' → '+r.site),revoke),
           dim('Codex · '+(r.source||'对话未接入')),dim(r.site+' · '+(r.title||'网页未连接')),
           dim([r.remote?'本机和我的其他设备':'仅本机',r.live?'运行中也可交接':'仅在空闲时交接'].join(' · ')));
         if(r.available===false)grant.append(dim('连接或对话有变化，已停用。请核对后重新添加。'));
         else{
           const [toggle,line]=check('允许持续评审，直到我叫停',!!r.continuous);
           toggle.onchange=async()=>{
             toggle.disabled=true;
             try{
               const next=await dispatch318('','continuous',{id:r.id,enabled:toggle.checked});
               if(host.isConnected){paint(next);tip(toggle.checked?'已允许，发出指令后才开始':'已关闭持续评审')}
             }catch(e){toggle.checked=!toggle.checked;tip(reason(e))}
             finally{toggle.disabled=false}
           };
           grant.append(line,dim(r.continuous?'可以说「让'+r.alias+'和'+r.site+'持续来回评审，直到我叫停」':'可以说「把'+r.alias+'这轮成果交给'+r.site+'审，审完交回Codex继续做」'));
         }
         if(r.focus)grant.append(plain(r.focus));
         host.append(grant)
       }
       host.append(head('添加授权'));
       if(!chats.length)host.append(dim('先在「对话」里接入一段本机 Codex 对话。'));
       if(!routes.length)host.append(dim('在浏览器打开已有的 Gemini 或 ChatGPT 对话，用 Mesh 扩展连接。'));
       if(!chats.length||!routes.length)return;
       const choices=(title,items)=>{
         const labels=items.map(v=>(v.site?v.site+' · ':'')+(v.title||'未命名'));
         const options=items.map(({id},i)=>{
           const name=labels[i],duplicate=labels.indexOf(name)!==labels.lastIndexOf(name);
           return [id,duplicate?name+' · '+id.slice(-8):name]
         });
         const picker=select([['',title],...options],'');
         picker.options[0].disabled=true;picker.dataset.find315='';return picker
       };
       const source=choices('选择 Codex 对话',chats),route=choices('选择官网对话',routes);
       const alias=input('例如 销售月报'),focus=input('可选，例如检查数据来源和结论', '',true);
       alias.maxLength=80;focus.maxLength=2000;focus.rows=2;
       const [remote,devices]=check('允许我的其他设备发起、查看和停止评审',false);
       const [live,active]=check('Codex 运行中也可送审和接收意见，不中断任务',false);
       const [continuous,repeat]=check('允许持续评审，直到我叫停',false);
       const note=dim('');
       const save=btn('添加授权',async()=>{
         if(!source.value||!route.value||!alias.value.trim()){
           note.textContent='选好两段对话，再填一个容易记的别名。';return
         }
         try{
           const next=await dispatch318('','save',{cid:source.value,route:route.value,alias:alias.value.trim(),focus:focus.value.trim(),remote:remote.checked,live:live.checked,continuous:continuous.checked});
           if(host.isConnected){paint(next);body.scrollTop=0;tip('已添加授权')}
         }catch(e){note.textContent=reason(e)}
       },'primary');
       host.append(field('从哪段对话取成果',source),field('送到哪里评审',route),field('别名',alias),
         field('评审重点',focus),devices,active,repeat,note,save)
     }
     dispatch318('','list').then(paint).catch(e=>host.replaceChildren(dim(reason(e))))
   })
 }
 function grantLink318(to){
   return !to&&privateLocal()?btn('自动评审权限',permissions318,'link'):
     dim('在「'+place(to)+'」的「设置 → Mesh 助手」里管理自动评审权限。')
 }
 function jobCard318(job,cancel,to,retry,browse){
   const card=el('article','grant318');
   const top=bar(el('b','',job.alias+(job.continuous?' ↔ ':' → ')+job.site),messageTime316(job.at));
   const state=el('div','phase318',(job.continuous?'第 '+job.round+' 轮 · ':'')+job.label);
   state.setAttribute('role','status');
   card.append(top,state);
   if(job.continuous&&!job.done){
     const stop=btn('停止持续评审',()=>cancel(job.id),'link');
     card.append(el('div','loop319',dim((job.completed?'已完成 '+job.completed+' 轮':'持续评审中')+' · 叫停后研究继续'),stop))
   }
   if(job.detail)card.append(dim(job.detail));
   if(job.receipt)card.append(dim(job.receipt));
   if(job.files){
     const count=job.files+' 份成果'+(job.checked?' · 回执已核验':'');
     if(job.names?.length)card.append(el('details','',el('summary','',count),plain(job.names.join('\n'))));
     else card.append(dim(count))
   }
   for(const [title,text] of [['评审意见',job.review],['Codex 后续进展',job.result]])if(text)
     card.append(el('details','',el('summary','',title),plain(text)));
   if(job.history?.length){
     const history=el('section','history319');
     for(const h of job.records319?job.history.slice(0,1):job.history){
       const title='第 '+h.round+' 轮 · '+h.files+' 份成果'+(h.checked?' · 回执已核验':'');
       const detail=el('details','',el('summary','',title),messageTime316(h.at));
       if(h.result)detail.append(el('b','','Codex 跟进'),plain(h.result));
       if(h.review)detail.append(el('b','',job.site+' 意见摘录'),plain(h.review));
       history.append(detail)
     }
     card.append(history)
   }
   const actions=el('div','shortcuts317');
   if(job.retry319)actions.append(btn(job.retry319.recheck?'重发本批并复核':job.retry319.read?'重新收件':'重新核对草稿',()=>retry(job.id,job.retry319),'primary'));
   if(job.records319)actions.append(btn(job.continuous?'查看逐轮记录':'查看完整记录',()=>browse(job),'link'));
   if(job.cid)actions.append(btn('查看原对话',async()=>{
     const t=getThread(to,job.cid)||(to&&await fetch392({peer392:to,key:job.key,cid:job.cid}));
     if(!t)throw Error('NOT_FOUND');
     enterThread(to,t.cid)
   },'link'));
   if(job.url)try{
     const target=parseWeb(job.url);
     if(target.existing&&target.site===job.site)actions.append(btn('查看官网对话',()=>launch(target),'link'))
   }catch{}
   if(!job.done&&!job.continuous)actions.append(btn('停止交接',()=>cancel(job.id),'link'));
   if(actions.childElementCount)card.append(actions);
   return card
 }
 function reviews318(host,to,initial){
   const list=el('div','choose317'),note=dim(''),archive=div();
   archive.hidden=true;
   host.replaceChildren(dim(place(to)+' · 自动评审'),list,archive,note,grantLink318(to));
   let timer,version=0,recordId='',page=0;
   const current=v=>v===version&&host.isConnected;
   function exitRecord(){
     page++;recordId='';archive.hidden=true;archive.replaceChildren();list.hidden=false
   }
   async function browse(job,num=job.records319){
     const token=++page,valid=()=>token===page&&host.isConnected;
     recordId=job.id;list.hidden=true;archive.hidden=false;
     const back=btn('返回进度',()=>{exitRecord();load();host.scrollIntoView({block:'nearest'})},'link');
     const card=el('article','grant318 record319');
     archive.replaceChildren(el('div','loop319',back,el('b','',job.alias+' · '+job.site)),card);
     const prev=btn('上一轮',()=>browse(job,num-1),'link'),next=btn('下一轮',()=>browse(job,num+1),'link');
     prev.disabled=num<=1;next.disabled=num>=job.records319;
     const position=el('b','phase318','第 '+num+' 轮');
     if(job.records319>1)card.append(bar(prev,position,next));else card.append(position);
     if(job.records319>6){
       const jump=input('轮次');jump.inputMode='numeric';jump.setAttribute('aria-label','输入轮次');
       const go=btn('跳转',()=>{
         const n=Number(jump.value);
         if(Number.isSafeInteger(n)&&n>0&&n<=job.records319)return browse(job,n);
         tip('请输入 1 到 '+job.records319+' 之间的轮次')
       },'link');
       jump.onkeydown=e=>{if(e.key==='Enter')go.click()};
       card.append(bar(dim('共 '+job.records319+' 轮'),jump,go))
     }
     const body=el('section','choose317',dim('正在读取记录…'));
     card.append(body);
     archive.scrollIntoView({block:'nearest'});
     const read=offset=>dispatch318(to,'round',{id:job.id,round:num,offset});
     try{
       const r=await read(0);
       if(!valid())return;
       const files=el('details','map319');
       if(r.files.length){
         const names=Object.keys(r.attachments);
         files.append(el('summary','',r.files.length+' 份原件'+(names.length?' → '+names.length+' 个附件':'')));
         if(names.length)files.append(dim('已发附件 · '+names.join('、')));
         for(const f of r.files)files.append(el('div','entry319',el('span','',f.path),dim('→ '+f.attachment)))
       }else files.append(el('summary','','原件清单'),plain(r.names.join('\n')));
       body.replaceChildren(messageTime316(r.at)||'',files);
       if(r.result)body.append(el('div','',el('b','','Codex 跟进'),plain(r.result)));
       const answer=div();
       body.append(el('div','',el('b','',job.site+(r.complete?' 评审意见':' 意见摘录')),answer));
       let text=r.review,more=r.more;
       const draw=()=>answer.replaceChildren(answer317(text));
       draw();
       if(more){
         const expand=btn('继续读',async()=>{
           const part=await read(more);
           if(!valid())return;
           if(!part.complete)throw Error('STALE');
           text+=part.review;more=part.more;draw();
           if(!more)expand.remove()
         },'link');
         body.append(expand)
       }
     }catch(e){
       if(valid())body.replaceChildren(dim('暂时无法读取这轮记录。'+reason(e)),btn('重试',()=>browse(job,num),'link'))
     }
   }
   function paint(jobs){
     const rows=initial?jobs.filter(j=>j.id===initial.id):jobs;
     if(recordId&&!rows.some(j=>j.id===recordId))exitRecord();
     const cards=rows.map(job=>{
       const key=JSON.stringify(job);
       const old=[...list.children].find(node=>node.jobId===job.id);
       if(old?.snapshot===key)return old;
       const card=jobCard318(job,id=>load('cancel',{id}),to,(id,{row,rev,recheck})=>load(recheck?'recheck':'retry',{id,row,rev}),browse);
       card.jobId=job.id;card.snapshot=key;
       const expanded=new Set([...(old?.querySelectorAll('details[open]')||[])].map(v=>v.firstElementChild.textContent));
       card.querySelectorAll('details').forEach(v=>v.open=expanded.has(v.firstElementChild.textContent));
       return card
     });
     if(!cards.length)list.replaceChildren(dim(initial?'当前设备看不到这次交接。':'还没有自动评审记录。'));
     else if(cards.length!==list.childElementCount||cards.some((node,i)=>list.children[i]!==node))list.replaceChildren(...cards);
     if(rows.some(job=>!job.done))timer=setTimeout(()=>load(),to?6000:3000)
   }
   async function load(action='list',data){
     clearTimeout(timer);
     const v=++version;
     if(!current(v))return;
     try{
       const out=await dispatch318(to,action,data);
       if(!current(v))return;
       note.textContent='';
       if(action==='cancel'&&!out.jobs)return load();
       paint(out.jobs||[])
     }catch(e){
       if(!current(v))return;
       note.textContent=(action==='cancel'?'未确认停止。':'暂时无法更新进度。')+reason(e);
       if(['REVOKED','EXPIRED','NO_PAIR'].includes(e.message)){exitRecord();list.replaceChildren()}
       else timer=setTimeout(()=>load(),10000)
     }
   }
   clean.push(()=>{page++;version++;clearTimeout(timer)});
   if(initial)paint([initial]);
   else{note.textContent='正在读取评审进度…';load()}
 }
 function mark(id,cid){
   if(id&&!roomOf(id)?.operator317)return;
   request(id,{cmd:'mark',cid}).catch(()=>{})
 }
 function resume(host){
   const places=[...(privateLocal()?[['',state.resume317]]:[]),...peers().map(c=>[c.id,c.peer.resume317])];
   const last=places.filter(([,v])=>v?.cid&&!v.here).sort((a,b)=>b[1].at-a[1].at)[0];
   if(!last)return;
   const [id,v]=last;
   host.append(listItem(label[v.provider],v.title,'接着看 · '+place(id)+' · '+statusTime(v.at),async()=>{
     const t=getThread(id,v.cid)||(id&&await fetch392({peer392:id,key:v.key,cid:v.cid}));
     if(!t)throw Error('NOT_FOUND');enterThread(id,t.cid)
   }))
 }
 function phase(t){
   const c=t.chat,x=c?.execution;
   if(x?.inbox395)return promptName395(x.inbox395);
   if(!live315(t))return '最近更新';
   if(wait394(c||{})||pending394(c||{})||x?.stopping)return phase394(c);
   const p=c?.progress316||{},at=seen316(p);
   if(at&&now3()-at>=90)return '等待新输出';
   return p.current?'正在'+p.current:'运行中'
 }
 function progress(t){
   const c=t.chat,p=c?.progress316||{},last=p.steps?.at(-1),note=dim('');
   note.dataset.at=seen316(p)||'';note.dataset.count=p.count||0;note.dataset.coverage=p.coverage||'';
   if(live315(t))age316(note);else note.textContent=statusTime(p.endedAt||t.at);
   const card=el('section','task317',bar(el('b','',name(t)),el('span','mode317',phase(t))),
     dim(where(t)),plain(short(last?.text||p.activity||(!live315(t)&&recentAnswer(t))||'暂无公开进展。',290)),note);
   card.append(btn('打开对话',()=>openEndpoint3151(t),'link'));
   if(c?.execution?.inbox395)card.append(btn(promptName395(c.execution.inbox395),()=>answer395(t),'primary'));
   else if(c)card.append(btn('问这段对话',()=>open(t),'link'));
   return card
 }
 function timelineEvents(scope,extra){
   const rows=[],allowed=new Set((scope||[]).map(linkKey313));
   const relevant=t=>!scope||allowed.has(linkKey313(t));
   const add=(at,title,desc,show)=>{
     if(Number(at)>0)rows.push({at:Number(at),title:short(title,130),desc:short(desc,200),show})
   };
   for(const t of allThreads().filter(relevant)){
     const c=t.chat,p=c.progress316||{},title=where(t)+' · '+name(t),go=()=>enterThread(t.id,t.cid);
     const tags=[];
     if(p.startedAt)tags.push([p.startedAt,'开始处理']);
     for(const v of p.recent||[])tags.push([v.at,v.label+(v.n>1?' × '+v.n:'')]);
     for(const v of p.steps||[])tags.push([v.at,v.text]);
     if(p.current)tags.push([p.currentAt,'正在'+p.current]);
     if(p.endedAt)tags.push([p.endedAt,'本轮结束']);
     if(c.execution?.inbox395)tags.push([c.execution.inbox395.at||seen316(p)||t.at,promptName395(c.execution.inbox395)]);
     if(!tags.length&&t.at)tags.push([t.at,live315(t)?'运行中':'最近一条消息']);
     for(const [at,text] of tags)add(at,title,text,go)
   }
   for(const j of [...(privateLocal()?ledger3102:[]),...extra.web]){
     if(j.phase==='closed'||scope&&!scope.some(t=>t.site?owner(t)===(j.to||'')&&(targetFor3151(t)?.r.id===j.route||routeOf3102(j,t)):t.cid&&t.id===(j.to||'')&&t.cid===j.chat))continue;
     const dest=()=>{if(!j.to)return job32(j.id);
       const g=groups3102().find(g=>g.to===j.to&&g.r.id===j.route);
       if(g)return openWeb315(g);directoryFor(j.to,j.site,j.title)
     };
     add(j.changed||j.created,place(j.to||'')+' · '+j.site+' · '+(j.name||j.title),
       [j.round397!=null&&'第 '+(j.round397+1)+' 轮',status3102(j),j.count&&j.count+' 份材料'].filter(Boolean).join(' · '),dest)
   }
   for(const a of extra.runs){
     if(scope&&!scope.some(t=>t.id===a.to&&(t.cid&&t.cid===a.chat||t.ds313&&t.sid===a.sid)))continue;
     add(a.updated,place(a.to)+' · DSH · '+a.topic,[labels313[a.state]||'研究',a.index+' / '+(a.cycles+1)].join(' · '),()=>result313(a.to,a.id))
   }
   if(!scope)for(const a of state.history){
     if(['native34','part33','slice35'].includes(a.kind))continue;
     const word={done:'已完成',running:'运行中',accepted:'已接收',refused:'未接收',waiting:'等待接收',stopped:'已停止',interrupted:'已中断',queued:'已排队'};
     if(word[a.state]&&a.title)add(a.at,a.title,word[a.state],()=>detail(a.id))
   }
   return rows.sort((a,b)=>b.at-a.at)
 }
 function timeline(scope){
   panel('协作时间线',d=>{
     const feed=el('section','feed317'),q=input('筛选助手、项目或操作'),note=dim(''),more=btn('再看 40 条',()=>{limit+=40;paint(true)},'link');
     const host=el('section','pilot317',q,note,feed,more);d.append(host);
     let extra={runs:[],web:[]},limit=40,last='',busy=false,stale=0;
     const grants=peers().map(c=>[c.id,c.peer.grant]);
     if(scope)host.prepend(dim(scope.map(name).join(' ↔ ')));
     const changed=()=>grants.some(([id,g])=>roomOf(id)?.grant!==g);
     function paint(force=false){
       if(!host.isConnected)return;
       if(changed()){host.replaceChildren(dim('设备连接已变化。'),btn('重新读取',()=>timeline()));return}
       const rows=timelineEvents(scope,extra).filter(r=>fold(r.title+r.desc).includes(fold(q.value))).slice(0,limit+1);
       const sig=JSON.stringify(rows);
       if(!force&&sig===last)return;
       if(!force&&last&&(d.scrollTop>50||feed.contains(document.activeElement))){
         note.replaceChildren(btn('有新活动，返回顶部',()=>{paint(true);d.scrollTop=0},'link'));return
       }
       last=sig;more.hidden=rows.length<=limit;
       note.textContent=(rows.length?'按设备记录的时间排列。':'没有匹配的活动。')+(stale?'部分设备未返回记录。':'');
       feed.replaceChildren(...rows.slice(0,limit).map(r=>{
         const b=btn('',r.show,'event317');
         b.append(messageTime316(r.at)||el('span','','—'),el('div','',el('small','',r.title),plain(r.desc)));return b
       }))
     }
     async function sync(){
       if(busy||!host.isConnected||document.hidden||changed())return;
       busy=true;
       const next={web:[],runs:[]},jobs=[index3102()];
       for(const c of peers().filter(v=>v.peer.operator317&&v.peer.official311))
         jobs.push(request(c.id,{cmd:'timeline'}).then(rows=>next.web.push(...rows.map(r=>({...r,to:c.id})))));
       for(const [id] of devices313())jobs.push(client312(id)('runs313').then(r=>next.runs.push(...r.items.map(v=>({...v,to:id})))));
       const all=await Promise.allSettled(jobs);
       stale=all.filter(v=>v.status==='rejected').length;busy=false;extra=next;paint()
     }
     q.oninput=()=>{limit=40;paint(true)};refreshPanel=()=>paint();
     paint(true);sync();
     const timer=setInterval(sync,15000);clean.push(()=>clearInterval(timer))
   })
 }

 async function readDirectory(a){
   const jobs=[index36()];
   const names=[a.agent,a.partner].filter(Boolean);
   const all=!names.length&&['open','connect','send','summarize'].includes(a.action);
   if(all||names.includes('DSH'))jobs.push(inventory313());
   for(const slot of scopes315())if(all||names.includes(slot.site))jobs.push(refreshSites315(slot));
   await Promise.allSettled(jobs);
   const people=bookends313();
   for(const r of remoteRows392().filter(v=>v.cid&&!v.archived)){
     if(!people.some(t=>t.id===r.peer392&&t.cid===r.cid))people.push({
       key:identity3(r.peer392,r.cid),id:r.peer392,cid:r.cid,title:r.title,agent:r.agent,
       device:r.device,catalog313:r,at:r.at,active:r.active})
   }
   return people
 }
 function find(people,a){
   const key=fold(a.target),agent=fold(a.agent),dev=fold(a.device);
   return people.filter(t=>!agent||fold(app(t))===agent)
     .filter(t=>!dev||dev===fold(place(owner(t)))||!owner(t)&&['本机','本地'].includes(dev))
     .map(t=>{
       const title=fold(name(t)),r=t.catalog313||meta394(t);
       const project=fold(project394(r)||t.chat?.execution?.cwd?.split(/[\\/]/).pop()||t.s?.cwd?.split(/[\\/]/).pop());
       const rank=!key?1:title===key?6:title.includes(key)?5:project===key?4:project.includes(key)?3:
         t.url&&fold(t.url).includes(key)?2:0;
       return {t,rank}
     }).filter(v=>v.rank).sort((a,b)=>b.rank-a.rank||Number(live315(b.t))-Number(live315(a.t))||
       (b.t.at||b.t.catalog313?.at||0)-(a.t.at||a.t.catalog313?.at||0)).map(v=>v.t)
 }
 function choices(host,people,plan,onPick,caption='选择对话'){
   const search=input('对话名或项目名',plan.target),list=div(),note=dim(''),more=btn('显示更多',()=>{limit+=25;paint()},'link');
   let limit=25;
   const devices=[...new Set(people.map(t=>place(owner(t))))];
   if(plan.device&&!devices.includes(plan.device))devices.unshift(plan.device);
   const device=select([['','所有设备'],...devices.map(n=>[n,n])],plan.device);
   const agent=select([['','所有助手'],...['Codex','Antigravity','DSH','ChatGPT','Gemini'].map(n=>[n,n])],plan.agent);
   const form=el('section','choose317',head(caption),search,el('div','filters317',device,agent),note,list,more);
   host.replaceChildren(form);
   function paint(){
     const m=find(people,{target:search.value,agent:agent.value,device:device.value});
     note.textContent=m.length?m.length+' 段对话':'没有匹配项。换个关键词，或检查设备是否在线。';
     more.hidden=m.length<=limit;
     list.replaceChildren(...m.slice(0,limit).map(t=>listItem(app(t),name(t),where(t)+(live315(t)?' · 运行中':''),()=>onPick(t))))
   }
   device.onchange=agent.onchange=search.oninput=()=>{limit=25;paint()};paint()
 }
 function context(t){
   const c=t.chat,p=c.progress316||{},stamp=at=>at?new Date(at*1000).toLocaleString('zh-CN'):'时间未知';
   return ['当前状态 '+phase(t),'上次活动 '+stamp(seen316(p)||t.at),
     '最近的完整答复（可能来自上一轮）',short(recentAnswer(t),5100)||'没有完整答复',
     '本轮公开说明',...(p.steps||[]).slice(-6).map(s=>stamp(s.at)+' '+short(s.text,540)),
     '操作记录',...(p.recent||[]).map(a=>stamp(a.at)+' '+a.label+' × '+a.n)
   ].join('\n').slice(0,11500)
 }
 function brief(host,t,to,text){
   const chunk=context(t),token=t.id?roomOf(t.id)?.grant:null,info=dim('');
   const disclosure=el('details','',el('summary','','查看发送内容 · '+chunk.length+' 字符'),plain(chunk));
   const card=el('div','',el('b','',name(t)),dim(where(t)));
   const send=btn('让 GPT 总结',async()=>{
     if(!getThread(t.id,t.cid)||t.id&&roomOf(t.id)?.grant!==token)throw Error('REVOKED');
     info.textContent='正在整理…';
     try{
       const out=await request(to,{cmd:'brief',text,excerpt:chunk});
       if(!host.isConnected||!disclosure.isConnected)return;
       if(!getThread(t.id,t.cid)||t.id&&roomOf(t.id)?.grant!==token){host.replaceChildren(dim('权限已变化。'));return}
       const actions=row(btn('打开原对话',()=>openEndpoint3151(t),'link'));
       if(canWrite(t))actions.append(btn('交给 '+app(t)+' 跟进',()=>{
         const target=getThread(t.id,t.cid);
         if(!target||t.id&&roomOf(t.id)?.grant!==token)throw Error('REVOKED');
         const note='根据下面的复核意见核对现状，判断哪些建议适用，再继续处理。\n\n'+out.summary;
         if(live315(target))return intervention(host,target,{action:'steer',message:note});
         writeTurn({...target,draftId396:opaque()},false,[],note)
       },'primary'));
       host.replaceChildren(card,answer317(out.summary),actions,el('small','',out.model+' · '+out.tokens+' tokens'),disclosure);
       card.scrollIntoView({block:'nearest'})
     }catch(e){info.textContent=reason(e)}
   },'primary');
   host.replaceChildren(card,dim('把最近答复和公开进展交给 OpenAI。文件不随附。'),disclosure,send,info)
 }
 function intervention(host,t,a){
   const c=t.chat,x=c.execution||{},stopping=a.action==='stop';
   if(!canWrite(t)||x.stopping||x.inbox395){
     host.replaceChildren(progress(t),dim(x.inbox395?'请先处理原对话的请求。':'当前不能写入这段对话。'));return
   }
   const text=input('要补充的指令',a.message,true);
   const id=t.id,grant=roomOf(id)?.grant,controls=row();
   const send=(cmd,title)=>{
     const button=btn(title,async()=>{
       const current=getThread(id,t.cid)?.chat,y=current?.execution||{};
       if(id&&roomOf(id)?.grant!==grant)throw Error('REVOKED');
       if(!current||current.rev!==c.rev||Boolean(current.running)!==Boolean(c.running)||current.progress316?.startedAt!==c.progress316?.startedAt||
          ['signal35','turn37','isolated37','ownerTurn','window36'].some(k=>x[k]!==y[k]))throw Error('STALE');
       if(!stopping)ensure3(text.value.trim(),'TEXT');
       const r=await api({op:'live',to:id,cid:t.cid,cmd,text:stopping?'':text.value,run:x.signal35||'',
         turn37:x.turn37||'',isolated37:x.isolated37||'',ownerTurn:x.ownerTurn||'',window36:x.window36||''});
       controls.replaceChildren(dim('已提交'));await update(true);
       if(!host.isConnected)return;
       enterThread(id,t.cid);tip(id?'已发出请求，等电脑确认':r==='unconfirmed'?'原客户端尚未确认':cmd==='stop'?'已请求停止':'已提交')
     },stopping?'danger':'primary');
     controls.append(button)
   };
   host.replaceChildren(progress(t));
   if(stopping){
     if(c.running||x.ownerTurn||x.window36||x.signal35)send('stop',wait394(c)?'取消等待':pending394(c)?'撤回排队':!c.running&&!x.ownerTurn&&!x.window36?'本步结束时停止':'停止这一轮')
   }else{
     host.append(text);
     if(x.ownerTurn||c.running&&x.inFlight&&c.provider!=='agy')send('steer','立即介入');
     else if(x.signal35)send('steer','本步结束时介入');
     if(c.running)send('queue','排到下一轮');
     else if(!x.signal35&&!x.ownerTurn&&x.isolated37&&!x.handoff37)send('handoff37','结束后接手')
   }
   host.append(controls.childElementCount?controls:dim(stopping?'当前回合没有可用的停止入口。':'暂时不能介入，请查看原对话。'))
 }
 async function pair(host,t,a,people){
   const rest=people.filter(v=>linkKey313(v)!==linkKey313(t));
   const plan={target:a.other,agent:a.partner,device:''};
   const choose=async other=>{
     const next=await open313(other);
     if(!host.isConnected||!next)return;
     if(a.action==='review'){
       if(next.site&&t.chat){
         if(!t.id&&!next.to313&&privateLocal()&&canWrite(t)&&t.chat.execution?.linked)return pairWeb315(true,t,next);
         return pairWeb315(false,t,next)
       }
       if(t.ds313&&next.chat&&t.id===next.id)return studio313(t.id,t.source,t.sid,next.chat.provider,a.message,next.cid);
       return transfer313(t,next)
     }
     const link=recordLink(t,next);await saveBook();route313(link)
   };
   const list=find(rest,plan);
   if(a.action==='review'&&t.chat&&['Gemini','ChatGPT'].includes(a.partner)&&!a.other){
     const choices=officialTargets3151().filter(v=>v.r.site===a.partner&&!v.reason3151);
     const fresh=freshTargets397(a.partner).filter(v=>!t.id&&!v.id&&privateLocal()&&canWrite(t)&&t.chat.execution?.linked);
     host.replaceChildren(head('用 '+a.partner+' 评审'),dim(title313(t)));
     for(const v of fresh)host.append(btn('新对话 · '+place(v.id),()=>sendRoute34(v.r,v.id,[],a.message||'独立评审本轮成果，提出可验证的修改建议。',{
       fresh397:true,source397:t.cid,review397:{chat:t.cid,includeLast:true,evidence399:true,rounds:1}
     }),'primary'));
     if(!choices.length&&!fresh.length)host.append(dim('没有可用的官网连接。'));
     host.append(btn('选择已有对话',()=>choicesForPeer(),'link'));return
   }
   function choicesForPeer(){choices(host,rest,plan,choose,(a.action==='review'?'交给谁评审':'连接到哪段对话')+' · '+short(name(t),32))}
   choicesForPeer()
 }
 function newChat(host,a){
   const match=id=>!a.device||fold(place(id))===fold(a.device)||!id&&a.device==='本机';
   const list=div();host.replaceChildren(head('新对话'),list);
   for(const x of sources3()){
     if(!match(x.id)||a.agent&&!label[x.p]?.startsWith(a.agent))continue;
     list.append(listItem(label[x.p],label[x.p],place(x.id),()=>writeTurn({...x,draftId396:opaque()},true,[],a.message)))
   }
   if(!a.agent||a.agent==='DSH')for(const [id,device] of devices313())if(match(id))
     list.append(listItem('DSH','DSH',device,()=>dshShelf312(id,true,a.message)));
   if(!a.agent||['Gemini','ChatGPT'].includes(a.agent))for(const v of freshTargets397(a.agent))if(match(v.id))
     list.append(listItem(v.r.site,v.r.site,place(v.id),()=>sendRoute34(v.r,v.id,[],a.message,{fresh397:true})));
   if(!list.childElementCount)host.append(dim('这台设备没有匹配的可用助手。'),btn('查看其他设备',()=>newThread(),'link'))
 }

 async function run(host,a,text,selected,to){
   if(a.action==='summarize'&&selected&&!a.target&&!a.device){
     const t=getThread(selected.id,selected.cid);
     if(!t)throw Error('REVOKED');
     if(t.chat&&(!a.agent||a.agent===app(t)))return brief(host,t,to,text)
   }
   if(a.action==='help'){host.replaceChildren(answer317(a.answer||'可以试试「看看哪些任务还在跑」。'));return}
   if(a.action==='new'){await index36();if(host.isConnected)newChat(host,a);return}
   if(a.action==='usage'){host.replaceChildren(btn('查看各助手用量',()=>usage313(to),'primary'));return}
   if(a.action==='files'&&(!selected||a.target)){
     host.replaceChildren(btn('打开成果'+(a.target?' · '+a.target:''),()=>{fileFilter315=a.target;viewTo('files')},'primary'));return
   }
   if(a.action==='timeline'&&!a.target&&!a.device&&!a.agent)return timeline(selected?[selected]:null);
   if(a.action==='pending'){
     const entries=prompts395();host.replaceChildren();
     for(const t of find(entries,a))host.append(listItem(app(t),name(t),where(t)+' · '+phase(t),()=>answer395(t)));
     for(const [id,device] of devices313())if((id?roomOf(id)?.pending312:state.pending312)&&(!a.agent||a.agent==='DSH'))
       host.append(listItem('DSH','DSH · 等你处理',device,()=>dshShelf312(id)));
     if(!host.childElementCount)host.append(dim('在线设备上没有匹配的待办。'));
     return
   }
   host.replaceChildren(dim('正在匹配设备与对话…'));
   const people=await readDirectory(a);
   if(!host.isConnected)return;
   const pick=async target=>{
     const t=await open313(target);
     if(!host.isConnected)return;
     if(!t)throw Error('NOT_FOUND');
     if(a.action==='open')return openEndpoint3151(t);
     if(a.action==='model'){
       if(t.ds313)return options312({to:t.id,key:t.source,modern:t.modern},t.s);
       if(t.site){const v=await destination3151(t);if(host.isConnected)sendRoute34(v.r,v.id);return}
       if(canWrite(t)&&!live315(t))return configureTurn(t);
       host.replaceChildren(progress(t),dim('等本轮结束并有写入权限后，可以更换模型。'));return
     }
     if(a.action==='timeline')return timeline([t]);
     if(a.action==='progress'){
       if(!t.chat)return openEndpoint3151(t);
       watch(host,[t]);return
     }
     if(a.action==='files')return t.chat?outputPage(t):openEndpoint3151(t);
     if(['connect','review'].includes(a.action))return pair(host,t,a,people);
     if(a.action==='summarize'){
       if(!t.chat){host.replaceChildren(dim('这类对话需要在原页面查看。'),btn('打开原文',()=>openEndpoint3151(t)));return}
       return brief(host,t,to,text)
     }
     if(!['send','steer','stop'].includes(a.action))throw Error('INVALID');
     if(a.action==='stop'&&!t.chat){
       host.replaceChildren(dim('请在原对话中查看可用的控制。'),btn('打开对话',()=>openEndpoint3151(t)));return
     }
     if(t.ds313)return chat312({to:t.id,key:t.source,modern:t.modern,seed:a.message},t.s);
     if(t.site){
       const v=await destination3151(t);
       if(host.isConnected)sendRoute34(v.r,v.id,[],a.message);return
     }
     if(live315(t)||a.action==='stop')return intervention(host,t,a);
     if(!canWrite(t)){host.replaceChildren(progress(t),dim('这段对话现在只能阅读。'));return}
     writeTurn({...t,draftId396:opaque()},false,[],a.message)
   };
   const focus=selected&&getThread(selected.id,selected.cid);
   if(focus&&!a.target&&!a.device&&(!a.agent||a.agent===app(focus)))return pick(focus);
   let list=find(people,a);
   if(a.action==='progress'){
     const active=list.filter(t=>live315(t)||t.catalog313?.active);
     if(active.length){watch(host,active);return}
     if(!a.target){host.replaceChildren(dim('在线设备中没有匹配的运行任务。'),btn('看看最近活动',()=>timeline(),'link'));return}
   }
   if(a.action==='timeline'&&list.length){host.replaceChildren(btn('查看匹配的时间线',()=>timeline(list),'primary'));return}
   if(list.length===1&&a.target&&['open','progress','summarize'].includes(a.action))return pick(list[0]);
   choices(host,people,a,pick,({send:'给哪段对话发消息',stop:'停止哪一段',steer:'给哪一段补充指令',review:'要评审的对话',connect:'先选第一段'})[a.action]||'选择对话')
 }
 function watch(host,rows){
   const keys=rows.map(v=>v.key),titles=rows.filter(t=>!t.chat);
   const show=()=>{
     if(!host.isConnected)return;
     const threads=allThreads().filter(t=>keys.includes(t.key));
     const scroll=body.scrollTop;
     host.replaceChildren(...threads.map(progress));
     for(const t of titles){
       if(t.id&&!roomOf(t.id)?.grant)continue;
       host.append(listItem(app(t),name(t),where(t),()=>openEndpoint3151(t)))
     }
     if(!host.childElementCount)host.append(dim('对话已离线或停止共享。'));
     body.scrollTop=scroll
   };
   show();refreshPanel=()=>{if(!host.contains(document.activeElement))show()}
 }
 const drafts317=new Map();
 const attempts318=new Map();
 let hostId=null;
 function open(selected=null){
   panel('问 Mesh',d=>{
     const list=sources(),pick=selected?selected.id:hostId,active=list.some(([x])=>x===pick)?pick:list[0]?.[0]||'';
     const picker=select(list,active);
     const area=el('section','pilot317'),quick=el('div','shortcuts317'),results=el('div','results317');
     d.append(area);
     const targets=selected?[getThread(selected.id,selected.cid)].filter(Boolean):null;
     if(targets?.length)area.append(el('b','focus317',name(selected)));
     const draftKey=selected?.key||'home';
     const box=input(selected?'例如，让 DSH 和 Gemini 一起评审这段对话':'例如，让 Codex、DSH 和 Gemini 联审两轮：比较两种方案',drafts317.get(draftKey)||'',true);
     box.rows=2;box.maxLength=4000;
     box.oninput=()=>{if(box.value)drafts317.set(draftKey,box.value);else drafts317.delete(draftKey)};
     const info=dim(''),controls=bar(list.length>1?picker:el('small','',list.length?'由 '+list[0][1]+' 执行':''));controls.classList.add('via317');
     const teams=btn('协作组',()=>team320.open(picker.value),'link');
     teams.hidden=!teamReady(active);
     picker.onchange=()=>{hostId=picker.value;teams.hidden=!teamReady(picker.value);refreshPanel=null;results.replaceChildren();info.textContent=''};
     const go=btn('提问',async()=>{
       const text=box.value.trim(),to=picker.value;
       if(!text){box.focus();return}
       if(/\b(?:sk-[\w-]{12,}|gh[pousr]_[\w-]{16,}|bearer\s+[\w.=-]+)/i.test(text)){info.textContent=reason(Error('GPT_SECRET'));return}
       const cid=selected&&selected.id===to&&getThread(to,selected.cid)?selected.cid:'';
       // The selected thread is already resolved. Avoid both the directory
       // refresh and the paid, non-deterministic planning call for this intent.
       if(selected&&/^(?:请|帮我|请帮我)?(?:总结|概括|归纳)(?:一下)?(?:这段|当前|本段|这个)(?:对话|聊天|会话)?(?:的)?(?:最新)?(?:进展|内容|情况)?[。！!]*$/.test(text.replace(/\s/g,''))){
         refreshPanel=null;info.textContent='';
         const pane=div();results.replaceChildren(pane);
         return run(pane,{action:'summarize'},text,selected,to)
       }
       // Keep the same request ID when a slow link loses the acknowledgement.
       const last=attempts318.get(draftKey);
       const nonce=last&&last.to===to&&last.cid===cid&&last.text===text?last.nonce:opaque();
       attempts318.set(draftKey,{to,cid,text,nonce});
       refreshPanel=null;info.textContent='正在理解指令…';results.replaceChildren();picker.disabled=true;
       try{
         const out=await request(to,{cmd:'plan',text,cid,nonce});
         if(!results.isConnected||to!==picker.value)return;
         if(attempts318.get(draftKey)?.nonce===nonce)attempts318.delete(draftKey);
         if(!out.note318&&!out.team320?.note&&box.value.trim()===text)drafts317.delete(draftKey);
         info.textContent=out.tokens?out.model+' · '+out.tokens+' tokens':'';
         const pane=div();results.replaceChildren(pane);
         if(out.team320){
           if(out.team320.job&&box.value.trim()===text)box.value='';
           team320.show(pane,to,out.team320)
         }else if(out.dispatch318){
           if(box.value.trim()===text)box.value='';
           reviews318(pane,to,out.dispatch318)
         }else if(out.note318){
           results.prepend(el('div','notice318',dim(out.note318)));
           reviews318(pane,to)
         }else{
           await run(pane,out.plan,text,selected,to)
         }
         if(pane.isConnected)(out.note318?results.firstElementChild:pane).scrollIntoView({block:'nearest'})
       }catch(e){if(results.isConnected&&to===picker.value)info.textContent=reason(e)}
       finally{picker.disabled=false}
     },'primary');
     controls.append(go);
     box.onkeydown=e=>{if(e.key==='Enter'&&!e.isComposing&&!e.shiftKey&&(e.metaKey||e.ctrlKey)){e.preventDefault();go.click()}};
     if(list.length)area.append(box,controls,dim('一起评审或依次接力。可指定轮数，也可说「持续到我叫停」。'));
     else area.append(dim(privateLocal()?'在这台电脑配置 OpenAI API 后，就可以直接说想做什么。':'没有可用的 GPT 连接。请让配置了 API 的电脑保持在线。'));
     const local=(action,prompt='')=>async()=>{
       if(go.disabled)return;
       refreshPanel=null;info.textContent='';
       const pane=div();results.replaceChildren(pane);
       await run(pane,{action,agent:'',target:'',device:''},prompt,selected,picker.value)
     };
     quick.append(btn('看进展',local('progress'),'link'),btn('等我处理',local('pending'),'link'),btn('协作时间线',()=>timeline(targets),'link'));
     if(list.length||privateLocal())quick.append(btn('自动评审',()=>{
       if(go.disabled)return;
       refreshPanel=null;info.textContent='';
       const pane=div();results.replaceChildren(pane);reviews318(pane,picker.value)
     },'link'));
     quick.append(teams);
     if(selected&&list.length)quick.prepend(btn('总结这段',local('summarize','总结这段对话的最新进展'),'link'));
     area.append(quick,info,results);
     if(privateLocal())area.append(btn('助手设置',settings,'link'));
     const grants=peers().map(c=>[c.id,c.peer.grant]);
     const timer=setInterval(()=>{
       if(grants.some(([id,g])=>roomOf(id)?.grant!==g)){
         refreshPanel=null;
         area.replaceChildren(dim('设备连接已变化。'),btn('重新打开',()=>open(),'link'));
         clearInterval(timer)
       }
     },900);
     clean.push(()=>clearInterval(timer));
     if(list.length&&matchMedia('(pointer:fine)').matches)box.focus({preventScroll:true})
   })
 }
 return {open,settings,mark,resume,timeline}
})();
