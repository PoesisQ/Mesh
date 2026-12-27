'use strict';
// The same interface is served by the workbench, phone and offline Android shell.
const team320=(()=>{
 const apps=['Codex','Antigravity','DSH','ChatGPT','Gemini'];
 const phase={draft:'主笔起草',review:'成员评审',revise:'主笔修订',paused:'需要处理',stopped:'已停止',done:'已完成'};
 const role={draft:'首稿',review:'评审',revise:'修订'};
 const error={TEAM_ALIAS:'换一个未被使用的组名。',TEAM_HOST:'请检查设备名称。',TEAM_TOPIC:'请输入课题。',
  TEAM_OCCUPIED:'这段对话已有评审在跑，原任务保持不变。',TEAM_PERMIT:'请在对应电脑上检查协作组权限。',TEAM_SCOPE:'这组只允许单轮或本机发起。',
  TEAM_REPEAT:'同一段对话只能加入一次。',TEAM_AMBIGUOUS:'有多个匹配的对话，请指定一个。',TEAM_UPGRADE:'这台电脑需要更新 Mesh。',TEAM_OFFLINE:'等这台电脑上线后再试。',
  TEAM_PAIR:'对方还没开放助手。请在对方的「设备」里选这台电脑，查看「对话权限」。',
  TEAM_SHARE_OFF:'请在对方的「Mesh 助手」里查看「允许我的其他设备使用」。',
  TEAM_GROUP_OFF:'请在对方的「协作 → 协作组 → 权限」里查看是否允许其他设备参与。',
  TEAM_STORAGE:'对方无法读出协作记录。原记录已保留。',
  TEAM_CHANGED:'成员有变化。请重新选择对话。',TEAM_UNAVAILABLE:'这台设备上暂时没有可用的助手或账号。',TEAM_MEMBERS:'至少需要两位成员。',TEAM_STORAGE:'协作记录读取失败。',
  TEAM_COUNT:'请输入正整数，或选择持续运行。',PRIVATE_FILE:'请去掉本机路径、密钥等敏感信息。'};
 const why=e=>error[e.message]||message(e);
 const send=(to,action,data={})=>api({op:'operator317',to,data:{cmd:'team320',action,...data}});
 const active=j=>!['done','stopped'].includes(j.state);
 const rounds=j=>'第 '+j.round+(j.total?' / '+j.total:'')+' 轮';
 const name=j=>j.topic||j.alias;
 const clip=(s,n=65)=>s.length>n?s.slice(0,n)+'…':s;
 const roles=j=>j.seats.map(s=>s.app).join(j.mode==='chain'?' → ':' · ');
 const btnLine=(...buttons)=>el('div','teamActions320',...buttons);
 const column=(...children)=>el('section','team320',...children);
 const pair=(title,subtitle)=>el('div','teamLabel320',el('b','',title),dim(subtitle));
 const convert=text=>{
   const view=readable(text);view.classList.add('teamReply320');
   for(const x of view.querySelectorAll('a,.file39'))x.replaceWith(x.textContent);
   return view
 };
 function watch(node,load){
   let running=false;
   const t=setInterval(async()=>{
     if(!node.isConnected){clearInterval(t);return}
     if(document.hidden||running)return;
     running=true;
     try{await load()}catch(e){if(node.isConnected)node.setAttribute('data-issue',why(e))}
     finally{running=false}
   },3500);
   clean.push(()=>clearInterval(t))
 }
 function member(p,i,j){
   const current=p.step?.round===j.round;
   const returned=p.step?.state==='done';
   let note=p.step?.detail||'等待首稿';
   if(j.state==='stopped'&&(!current||!returned))note='已停止';
   else if(j.state==='paused'&&(!current||(!returned&&p.step?.state!=='blocked')))note='已暂停';
   else if(j.state==='review'&&!i){
      const have=j.seats.slice(1).filter(r=>r.step?.round===j.round&&r.step.state==='done').length;
      note='已收 '+have+' / '+(j.seats.length-1)+' 份意见'
   }else if(j.state==='review'&&!current)note='等待接力';
   else if(returned)note=role[p.step.role]+'已回 · '+when(p.step.at);
   else if(current&&p.step.state==='waiting'&&p.step.at)note+=' · '+when(p.step.at);
   const m=el('div','teamMember320',reviewIcon(p.app),pair(p.app+' · '+p.device,(i?'评审':'主笔')+' · '+p.title),el('span','teamStatus320',note));
   m.dataset.state=current?p.step.state:'';
   return m
 }
 function summary(j,to,refresh,full=false){
   const root=el('article','teamSummary320');
   root.append(el('div','teamCaption320',el('b','',phase[j.state]),el('span','',rounds(j)+' · '+(j.mode==='chain'?'依次接力':'一起评审'))),
     el('h3','',clip(name(j),full?220:82)));
   if(j.state==='paused'||j.state==='stopped')root.append(dim(j.detail));
   root.append(el('div','teamMembers320',...j.seats.map((p,i)=>member(p,i,j))));
   const actions=btnLine();
   const change=op=>async()=>{
     try{await send(to,op,{id:j.id});if(root.isConnected)await refresh()}
     catch(e){tip(why(e))}
   };
   if(!full)actions.append(btn('查看每轮回复',()=>inspect(to,j.id),'link'));
   if(j.state==='paused')actions.append(btn('重新核对',change('resume'),'primary'));
   if(active(j))actions.append(btn('停止后续协作',change('stop'),'link stopTeam320'));
   if(actions.childNodes.length)root.append(actions);
   return root
 }
 function attachment(to,id,st,f,index){
   panel(f.name,d=>{
     const progress=dim('正在读取原件…'),view=div(),tray=column(progress,view);
     d.append(tray);
     (async()=>{
        checkName(f.name);
        const bytes=new Uint8Array(f.size);
        let offset=0;
        while(offset<f.size){
           const chunk=await send(to,'file',{id,key:st.id,index,sha:f.sha,offset});
           if(!tray.isConnected)return;
           const data=from64(chunk.body);
           if(!data.length||offset+data.length>f.size)throw Error('BAD_FILE');
           bytes.set(data,offset);offset+=data.length;
           progress.textContent='读取原件 · '+Math.floor(offset*100/f.size)+'%'
        }
        if((await digest3(bytes))!==f.sha)throw Error('BAD_FILE');
        if(!tray.isConnected)return;
        const ext=f.name.split('.').pop().toLowerCase(),file=new Blob([bytes]);
        progress.textContent=size(f.size)+' · 原件已核对';
        tray.append(btn('保存到设备',()=>save39(file,f.name),'primary'));
        if(can311(ext))await preview311(view,file,f.name);
        else if(/^html?$/.test(ext))document398(view,file,f.name);
        else if(/^(md|markdown|txt|csv|tsv|jsonl?|xml|css|log|py|rs|sql|js|ts|tex|yaml|yml)$/.test(ext)){
           const text=await file.slice(0,250000).text();
           view.append(/^m(d|arkdown)$/.test(ext)?convert(text):el('pre','reading',text));
           if(file.size>250000)view.append(dim('预览仅显示开头，保存可获取全部。'))
        }else view.append(dim('这种文件可以保存后打开。'))
     })().catch(e=>{progress.textContent=why(e)})
   })
 }
 function original(st){
   if(!st.website||!/^https:\/\/(?:chatgpt\.com\/(?:g\/g-[\w-]+\/)?c\/[\w-]+|gemini\.google\.com\/(?:u\/\d+\/)?app\/[\w-]+)$/.test(st.website))return null;
   const link=el('a','web39','打开官网对话');
   link.href=st.website;link.target='_blank';link.rel='noopener noreferrer';
   return link
 }
 function material(to,id,st,seat){
   panel(seat.app+' · 本次材料',d=>{
     const wait=dim('正在读取…');
     const body=column(dim(seat.device+' · 第 '+st.round+' 轮'+role[st.role]),wait);
     d.append(body);
     (async()=>{
       const link=original(st);
       if(link)body.prepend(link);
       let count=1;
       for(let batch=0;batch<count;batch++){
         let offset=0,text='',files=[];
         do{
           const res=await send(to,'material',{id,key:st.id,batch,offset});
           if(!body.isConnected)return;
           if(offset===0){count=res.batches;files=res.files}
           text+=res.text;offset=res.more
         }while(offset!==null);
         const title=(count>1?'第 '+(batch+1)+' / '+count+' 批 · ':'')+(files.length?files.length+' 个附件':'仅正文');
         body.append(btnLine(el('b','',title),btn('复制原稿',()=>copy39(text),'link')));
         for(const f of files){
           const item=el('details','teamSaved320',el('summary','',pair(f.name,size(f.size))));
           item.append(el('code','','SHA-256  '+f.sha));
           body.append(item)
         }
         body.append(el('div','teamPrompt320',text))
       }
       wait.remove()
     })().catch(e=>{wait.textContent=why(e)})
   })
 }
 function answer(to,id,st,seat){
   panel(seat.app+' · 第 '+st.round+' 轮'+role[st.role],d=>{
     const body=column(dim(seat.device+' · '+seat.title),dim('正在读取…'));d.append(body);
     const actions=btnLine(),link=original(st);
     if(st.material)actions.append(btn('查看本次材料',()=>material(to,id,st,seat),'link'));
     if(link)actions.append(link);
     if(actions.childNodes.length)body.prepend(actions);
     (async()=>{
       let text='',offset=0,files=[];
       do{
         const res=await send(to,'answer',{id,key:st.id,offset});
         if(!body.isConnected)return;
         text+=res.text;files=res.files;offset=res.more
       }while(offset!==null);
       body.lastChild.remove();
       if(text)body.append(convert(text));
       if(files.length){
          body.append(head('本次原件'));
          files.forEach((f,i)=>body.append(listItem('file',f.name,size(f.size)+' · 打开或保存',()=>attachment(to,id,st,f,i))))
       }
     })().catch(e=>{body.lastChild.textContent=why(e)})
   })
 }
 function inspect(to,id){
   panel('协作记录',d=>{
     const body=column(),now=div(),log=column(),pagers=btnLine();body.append(now,log,pagers);d.append(body);
     let page=0,last='',seq=0;
     async function load(){
       const n=++seq;
       const data=await send(to,'detail',{id,page});
       if(!body.isConnected||n!==seq)return;
       body.removeAttribute('data-issue');
       const j=data.job,next=JSON.stringify(data);if(next===last)return;last=next;
       now.replaceChildren(summary(j,to,load,true));log.replaceChildren();pagers.replaceChildren();
       let previous=0;
       for(const st of data.steps){
         if(st.round!==previous){log.append(head('第 '+st.round+' 轮'));previous=st.round}
         const p=j.seats[st.seat];
         const line=st.state==='done'?['查看回复',st.files?st.files+' 个文件':'',st.verified?'已核对原件':''].filter(Boolean).join(' · '):st.detail;
         const title=p.app+' · '+role[st.role],time=el('time','',when(st.at));
         if(st.state==='done')log.append(listItem(p.app,title,line,()=>answer(to,id,st,p),time));
         else if(st.material)log.append(listItem(p.app,title,line+' · 查看材料',()=>material(to,id,st,p),time));
         else log.append(el('div','teamMember320',reviewIcon(p.app),pair(title,line),time))
       }
       if(page)pagers.append(btn('更新的记录',async()=>{page--;await load()},'link'));
       if(data.more)pagers.append(btn('更早的记录',async()=>{page++;await load()},'link'));
       if(!active(j))last=next
     }
     load().catch(e=>{now.textContent=why(e)});watch(body,load)
   })
 }
 function show(host,to,out){
    const body=column();host.replaceChildren(body);
    if(out.note){body.append(dim(out.note),btn('查看协作组',()=>open(to),'link'));return}
    if(!out.job){open(to);return}
    let j=out.job,last='';
    function draw(){
       const tag=JSON.stringify(j);if(last===tag)return;last=tag;
       body.replaceChildren(summary(j,to,load))
    }
    async function load(){
       if(!body.isConnected||!active(j))return;
       const next=await send(to,'detail',{id:j.id});
       if(body.isConnected){j=next.job;body.removeAttribute('data-issue');draw()}
    }
    draw();watch(body,load)
 }
 function configure(to,prefs){
    panel('协作组权限',d=>{
      const host=column(dim('只影响这台电脑。关闭权限会停止相关的后续交接，已开始的对话会继续。'));
      const toggles=[];
      for(const [key,label] of Object.entries({direct:'允许一句话临时组队',remote:'允许我的设备发起和参与协作',continuous:'允许多轮和持续协作',web:'允许交给已连接的官网',dsh:'允许调用 DSH，可能计费',files:'允许主笔交付原件'})){
        const [box,line]=check(label,prefs[key]);toggles.push([key,box]);host.append(line)
      }
      host.append(btn('保存权限',async()=>{try{
        await send(to,'policy',{prefs:Object.fromEntries(toggles.map(([k,b])=>[k,b.checked]))});back()
      }catch(e){tip(why(e))}},'primary'));
      d.append(host)
    })
 }
 function create(to,info){
    panel('新建协作组',d=>{
      const host=column(),alias=input('例如 论文精读'),topic=input('也可以在每次发起时再说','',true);
      alias.maxLength=60;topic.rows=2;topic.maxLength=3000;
      const members=column(),rows=[],note=dim('');
      const deviceLabel=z=>z.name+(!z.online?' · 离线':z.capable?'':z.issue==='TEAM_UPGRADE'?' · 需要更新':
        z.issue==='TEAM_PAIR'?' · 待授权':z.issue==='TEAM_STORAGE'?' · 暂不可用':' · 未开放协作');
      const deviceOptions=()=>info.devices.map(z=>[z.host,deviceLabel(z)]);
      let refresh=null;
      async function refreshDevices(){
        if(!refresh)refresh=send(to,'list').then(r=>{
          info.devices=r.devices;
          for(const {dev} of rows){
            const selected=dev.value;
            const old=dev.selectedOptions[0]?.textContent;
            const options=deviceOptions();
            if(!options.some(([id])=>id===selected))options.push([selected,old||'设备已移除']);
            dev.replaceChildren(...options.map(([id,title])=>new Option(title,id)));
            dev.value=selected
          }
        }).finally(()=>{refresh=null});
        await refresh
      }
      const mode=select([['parallel','一起评审'],['chain','依次接力']],'parallel'),hint=dim('');
      const [multi,allow]=check('允许多轮和持续协作',true),[remote,access]=check('允许我的设备使用这个组',true);
      const [file,share]=check('让主笔交付报告和原件',false);
      function rename(){
        rows.forEach((r,i)=>{
          r.label.textContent=i?'评审 '+i:'主笔';
          r.remove.hidden=rows.length<=2;
          r.up.hidden=!i;
          r.up.setAttribute('aria-label',i===1?'设为主笔':'向上移动')
        });
        hint.textContent=mode.value==='chain'?'按上面的顺序传递。每位成员都能看到前面的意见，最后交回主笔。':'各自看同一份稿件，意见收齐后交回主笔。'
      }
      function add(initial){
        const app=select(apps.map(s=>[s,s]),initial),dev=select(deviceOptions(),''),choice=div(),label=el('b',''),line=el('section','teamSeat320');
        const remove=btn('×',()=>{rows.splice(rows.indexOf(record),1);line.remove();rename()},'link');
        const up=btn('上移',()=>{
          const i=rows.indexOf(record);if(i<=0)return;
          members.insertBefore(line,rows[i-1].line);
          rows.splice(i,1);rows.splice(i-1,0,record);rename()
        },'link');
        const record={line,app,dev,choice,label,remove,up,read:()=>{}};
        rows.push(record);members.append(line);
        dev.setAttribute('aria-label','设备');app.setAttribute('aria-label','助手');
        line.append(btnLine(label,up,remove),el('div','teamWhich320',dev,app),choice);
        let epoch=0;
        const retry=()=>btn('重试',()=>fill(true),'link');
        async function fill(recheck=false){
          const tag=++epoch;record.read=()=>null;
          choice.replaceChildren(dim('正在读取对话…'));rename();
          const host=dev.value,provider=app.value;
          try{
            if(recheck===true){
              await refreshDevices();
              if(epoch!==tag||!line.isConnected)return
            }
            const target=info.devices.find(z=>z.host===host);
            if(!target?.capable){
              const hint=!target?'设备已移除，请重新选择。':!target.online?'设备离线，连上后重试。':
                error[target.issue]||'请检查对方的对话权限和 Mesh 版本。';
              choice.replaceChildren(dim(hint),retry());return
            }
            let list=[],total=0;
            do{
              const r=await send(to,'choices',{app:provider,host,offset:list.length});
              if(epoch!==tag||!line.isConnected)return;
              list.push(...r.items);total=r.count;
              if(!r.items.length)break
            }while(list.length<total);
            if(!list.length){choice.replaceChildren(dim('这台电脑还没有可用的 '+provider+' 对话或账号。'),retry());return}
            const fresh=list.filter(v=>v.new);
            const options=list.map(v=>[v.ref,v.title+(v.project?' · '+v.project:'')]);
            if(fresh.length!==1)options.unshift(['',fresh.length?'选择账号或对话':'选择对话']);
            const s=select(options,fresh.length===1?fresh[0].ref:'');
            s.dataset.find315='';s.setAttribute('aria-label','选择对话');choice.replaceChildren(s);
            record.read=()=>{
              const row=list.find(r=>r.ref===s.value);
              return row?{app:provider,host,ref:row.ref,pin:row.pin}:null
            }
          }catch(e){if(tag===epoch)choice.replaceChildren(dim(why(e)),retry())}
        }
        app.onchange=dev.onchange=fill;fill()
      }
      host.append(field('组名',alias),members,btn('添加成员',()=>add(apps.find(a=>!rows.some(s=>s.app.value===a))||'Codex'),'link'),
        field('评审方式',mode),hint,field('课题',topic),allow,access,share,note,
        btn('保存协作组',async()=>{
          const seats=rows.map(s=>s.read());
          if(!alias.value.trim()){alias.focus();return}
          if(!seats.every(Boolean)){note.textContent='请为每位成员选好对话。';return}
          try{
            await send(to,'save',{alias:alias.value.trim(),seats,mode:mode.value,topic:topic.value.trim(),files:file.checked,remote:remote.checked,continuous:multi.checked});
            back();tip('已保存，可在「问 Mesh」里直接说出组名')
          }catch(e){note.textContent=why(e)}
        },'primary'));
      d.append(host);mode.onchange=rename;add('Codex');add('Gemini')
    })
 }

 function start(to,g){
    panel(g.alias,d=>{
      const host=column(),topic=input('写下要研究的问题',g.topic,true),status=dim('');
      topic.maxLength=3000;
      const choices=[['1','一轮']];
      if(g.continuous)choices.push(['2','两轮'],['3','三轮'],['custom','指定轮数'],['0','持续到我叫停']);
      const count=select(choices,'1'),amount=input('例如 5','5'),custom=field('轮数',amount);
      amount.inputMode='numeric';custom.hidden=true;
      count.onchange=()=>{custom.hidden=count.value!=='custom'};
      let draft=null;
      host.append(dim(roles(g)+' · '+(g.mode==='chain'?'依次接力':'一起评审')),field('课题',topic),field('运行',count),custom,status,
        btn('开始协作',async()=>{
          const n=count.value==='custom'?Number(amount.value):Number(count.value);
          if(!Number.isSafeInteger(n)||n<0||(!n&&count.value!=='0')){status.textContent=error.TEAM_COUNT;return}
          const tag=JSON.stringify([topic.value,n]);
          if(draft?.tag!==tag)draft={nonce:opaque(),tag};
          try{
            const res=await send(to,'start',{id:g.id,topic:topic.value.trim(),total:n,nonce:draft.nonce});
            if(host.isConnected)show(host,to,res)
          }catch(e){status.textContent=why(e)}
        },'primary'));
      d.append(host)
    })
 }
 function open(to=''){
   panel('协作组',d=>{
      const host=column(dim('读取中…'));d.append(host);
      let last='',seq=0,page=0;
      async function load(){
         const n=++seq,r=await send(to,'list',{page});
         if(!host.isConnected||n!==seq)return;
         host.removeAttribute('data-issue');
         const tag=JSON.stringify(r);if(tag===last)return;last=tag;
         const running=r.jobs.filter(active),finished=r.jobs.filter(j=>!active(j));
         const text='让 Codex、DSH 和 Gemini 一起评审两轮：三次测量为 3、5、5，算均值前该不该去重？';
         const expanded=new Set([...host.querySelectorAll('.teamSaved320[open]')].map(x=>x.dataset.id));
         host.replaceChildren();
         if(r.local)host.append(btnLine(btn('新建协作组',()=>create(to,r),'primary'),btn('权限',()=>configure(to,r.prefs),'link')));
         for(const j of running)host.append(summary(j,to,load));
         if(r.groups.length){
           host.append(head('常用组'));
           for(const g of r.groups){
             const actions=btnLine(btn('开始',()=>start(to,g),'link'));
             if(r.local)actions.append(btn('移除',()=>ask('移除「'+g.alias+'」？','会停止这个组的后续交接，已收到的回复仍保留。','移除',async()=>{
               await send(to,'remove',{id:g.id});back()
             }),'link'));
             const view=el('details','teamSaved320',el('summary','',pair(g.alias,roles(g))));
             view.dataset.id=g.id;view.open=expanded.has(g.id);
             view.append(...g.seats.map((s,i)=>pair((i?'评审':'主笔')+' · '+s.app+' · '+s.device,s.title)),actions);
             host.append(view)
           }
         }
         if(!running.length&&!r.groups.length){
           host.append(head('在「问 Mesh」里直接说'),el('blockquote','',text),
            dim('第一位写稿，其他人各自评审，意见一起交回。想按顺序传递，可以说「依次接力」。指定旧对话时，用「」标出标题。'));
           if(!r.local)host.append(dim('在电脑上可以保存常用组。'))
         }
         if(finished.length){
           host.append(head('已结束'));
           for(const j of finished)host.append(listItem(j.seats[0].app,clip(name(j)),phase[j.state]+' · '+j.completed+' 轮 · '+roles(j),()=>inspect(to,j.id)))
         }
         if(page||r.more){
           const nav=btnLine();
           if(page)nav.append(btn('更新的协作',async()=>{page--;await load()},'link'));
           if(r.more)nav.append(btn('更早的协作',async()=>{page++;await load()},'link'));
           host.append(nav)
         }
      }
      load().catch(e=>{host.textContent=why(e)});watch(host,load)
   })
 }
 function hub(){
    const options=[...(privateLocal()&&state.team320?[['',state.name]]:[]),
      ...peers().filter(c=>c.peer.mine316&&c.peer.operator317?.team320).map(c=>[c.id,c.name])];
    if(options.length===1)return open(options[0][0]);
    panel('选择负责协作的电脑',d=>{
      if(!options.length){d.append(dim('请让一台已更新 Mesh 的电脑保持在线，并打开协作组权限。'));return}
      for(const [id,title] of options)d.append(listItem('link',title,id?'我的设备':'本机',()=>open(id)))
    })
 }
 return {open,show,inspect,hub}
})();
