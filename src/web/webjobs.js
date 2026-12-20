'use strict';
const web32=(cmd,args={})=>api({op:'webJob',cmd,...args});
const phase32={after397:'等助手本轮完成',ready:'待发送',sending:'确认发送结果',unknown:'先查原对话',waiting:'等网页回件',received:'已收件',closed:'已归档'};
const effort32={low:'低',medium:'中',high:'高',xhigh:'极高'};
const models32={ChatGPT:['GPT-6.3 Astra','GPT-6.2 Sol','GPT-6.1 Terra','GPT-6 Luna'],Gemini:['4 Neon','4 Helium']};
function initJobs32(){
 Object.assign(errors,{UNCONFIRMED:'暂时读不到原回合的状态。点继续处理可重新核对。',REVIEW_SLICE399:'复算选段为空、过大或列名不匹配。请检查清单的 slices。',REVIEW_LIST399:'助手的文件清单不完整，修好后可继续。',REVIEW_PATH399:'交付清单里有无法读取的路径。请检查隐藏目录、文件链接和相对路径。材料未发出。',REVIEW_MISSING399:'还没找到这版的文件或清单。已保留答复。',REVIEW_SIZE399:'本次附件超过官网额度，尚未发送。',REVIEW_FORMAT399:'清单内有空文件、非 UTF-8 文本或暂不支持的文件。',REVIEW_UNREAD399:'网页未核对完整。已保留回件，尚未交给助手。',CARBON397:'当前账号未确认可用 Carbon。请改选 Neon 或读取官网菜单。',EXTENSION397:'请更新电脑端并重新加载 Mesh 官网执行扩展。',LOOP_BUSY397:'这段对话已有自动复审。请先停止原任务。',NATIVE_STOP397:'助手没有完成这一轮，没有发往官网。',WEB_PREPARE396:'官网准备失败，尚未发出。可取回编辑，或改用官网当前设置。',ROUTE_PARTIAL396:'有接收方未完成。继续处理只会重试未送达的对话。',PICK_MODEL396:'请选择模型，或改用官网当前设置。',GEM_POWER396:'Gemini 可选低、中、高。',EXTENSION396:'请在浏览器扩展页重新加载 Mesh · 官网执行。',TOO_LONG396:'消息超过 12.8 万字。可保存为附件再发。'});
 if(state.pocket)return;
 Object.assign(errors,{SEND_UNKNOWN:'先看原对话是否已有这条消息。',ALREADY_EXISTS:'这里已有同名文件。请换个新名字或空文件夹。',NOT_READY:'回件还没到。',NO_PORT:'先在工作台点 Mesh 扩展，选「连接此工作台」。',FOLDER:'找不到文件夹。请核对完整路径。',EMPTY_REPLY:'请粘贴文字或选择回件。'});
 const port=document.createElement('textarea');port.hidden=true;port.id='fam-jobs';document.body.append(port);
 port.addEventListener('fam:ready',()=>{if($('#bridge-state32'))$('#bridge-state32').textContent=port.dataset.connected?'工作台已连接':'交接单保存在本机。点 Mesh 扩展 → 连接此工作台。'});
}
function bridge32(op,p={}){
 const node=$('#fam-jobs');ensure3(node?.dataset.connected&&node.dataset.connected===$('#fam-receiver')?.dataset.nonce,'NO_PORT');
 ensure3(!node.dataset.request,'IN_PROGRESS');
 return new Promise((resolve,reject)=>{
    const key=opaque();
    const finish=()=>{clearTimeout(timer);node.removeEventListener('fam:result',receive);delete node.dataset.request;delete node.dataset.receipt;node.value=''};
    function receive(){
      if(node.dataset.receipt!==key)return;
      try{resolve(JSON.parse(node.value))}catch(e){reject(e)}finally{finish()}
    }
    const timer=setTimeout(()=>{finish();reject(Error('TIMEOUT'))},50000);
    node.addEventListener('fam:result',receive);node.dataset.request=key;node.value=JSON.stringify({...p,op});
    node.dispatchEvent(new Event('fam:request'))
 })
}
const opts32=j=>({id:j.id,rev:j.rev});
const mutate32=(cmd,j,x={})=>web32(cmd,{...opts32(j),...x});
const mode32=j=>j.model?j.model+' · '+(j.effort?(effort32[j.effort]||j.effort):'沿用官网强度'):'沿用网页设置';
function links32(d){
 const label=dim($('#fam-jobs')?.dataset.connected?'工作台已连接':'交接单保存在本机。点 Mesh 扩展 → 连接此工作台。');label.id='bridge-state32';
 d.append(bar(label,btn('怎么连接',extensionHelp31,'link')));
 if($('#fam-jobs')?.dataset.connected)bridge32('list').then(r=>{
   if(!r.ok||!d.isConnected)return;
   label.textContent=r.links.length?'已连接 '+r.links.length+' 段对话':'回到官网，点扩展 → 连接这个对话';
   for(const link of r.links)d.append(listItem(link.site,link.name,link.url,()=>review(null,[],{...parseWeb(link.url),name:link.name,id:opaque()})))
 }).catch(()=>{})
}
function jobs32(){
 panel('网页交接记录',d=>{
   d.append(btn('官网发送权限',routes34,'link'));
   d.append(row(btn('新交接',()=>review(null,[]),'primary'),btn('刷新',()=>jobs32Reload())));
   const pending=el('section','form');d.append(pending);
   let last,fetching;
   async function jobs32Reload(){
     if(fetching)return;
     fetching=true;
     try{
       const jobs=await web32('list'),signature=jobs.map(x=>x.id+x.rev+x.queue315?.label).join();
       if(!pending.isConnected||last===signature)return;
       last=signature;pending.replaceChildren();
       if(!jobs.length)pending.append(empty('从对话挑一份成果，或请助手用 Mesh 提交。'));
       let stopped=el('section','stopped396');pending.append(stopped);
       let archive=el('details','',el('summary','','已归档'));
       const manual=el('details','',el('summary','','手动记录 · 未在运行'));
       for(const j of jobs)(manual3151(j)?manual:recoverable396(j)?stopped:j.phase==='closed'?archive:pending).append(listItem(j.site,j.title,[j.sender,mode32(j),j.batch399?'明细 '+j.batch399.index+'/'+j.batch399.total:j.review397?'复审 '+(j.round397+1):j.id.slice(0,8)].join(' · '),()=>manual3151(j)&&openBox(j.case||j.id)?.phase==='waiting'?ticket(j.case||j.id):job32(j.id),badge(j.end397||(j.problem?'已暂停':j.checked399&&j.batch399?'已核对':'')||(j.next397?'已交回复审':j.review397&&j.delivery?'助手修改中':'' )||(recoverable396(j)?'取回原文':j.watching?'等下载':status3102(j)),!!j.problem)));
       if(manual.childElementCount>1)pending.append(manual);
       if(archive.childElementCount>1)pending.append(archive)
     }catch(e){pending.replaceChildren(dim(message(e)))}finally{fetching=false}
   }
   jobs32Reload();const t=setInterval(jobs32Reload,2600);clean.push(()=>clearInterval(t))
 })
}
function setup32(c,parts,prompt){
 ensure3(c.site.existing,'WEB_LINK');
 panel('交给已连接的网页',d=>{
    const model=select([['','沿用网页设置'],...models32[c.site.site].map(x=>[x,x])],c.webModel||'');
    const levels=Object.entries(effort32).filter(([k])=>k!=='xhigh'||c.site.site==='ChatGPT').map(([k,v])=>[k,v+' · '+k]);
    const level=select(levels,c.webEffort||'high');
    const which=field('思考强度',level);model.onchange=()=>which.hidden=!model.value;model.onchange();
    const desc=el('div','destination',el('b','',c.site.name),dim(c.site.url),dim((c.site.account||'')+' · '+parts.length+' 份材料'));
    d.append(desc,field('模型',model),which,el('div','reading',prompt),dim('开了官网直连的对话会自动发送。其他对话可用旧扩展手动交接。'));
    d.append(btn(c.phase==='waiting'?'接收这段对话的回件':'加入网页收发',async()=>{
      const q=await web32('submit',{id:c.id,case:c.id,posted:c.phase==='waiting',sender:c.upstream?'手机':'FAM',url:c.site.url,title:c.title.slice(0,118),files:parts,prompt,model:model.value,effort:model.value?level.value:'',current396:!model.value});
      c.prompt=q.prompt;c.job32=q.id;await saveBook();close();render();await job32(q.id)
    },'primary'))
 })
}
async function enter32(c,parts,prompt){
 const j=(await web32('list')).find(j=>j.case===c.id);
 if(j)return job32(j.id);
 setup32(c,parts,prompt)
}
async function syncJob32(j){
 if(!j.case)return;
 if(j.phase==='closed')return;
 const c=openBox(j.case);
 if(c&&['ready','waiting'].includes(c.phase)){
    if(c.job32!==j.id||(j.phase==='waiting'&&c.phase==='ready')){
       c.job32=j.id;if(j.phase==='waiting')c.phase='waiting';await saveBook();render()
    }
 }
}
async function toAgent32(j){
 const res=await web32('read',{id:j.id}),incoming=await validated3(res.files);
 let c=openBox(j.case||j.id);
 if(c&&!['ready','waiting'].includes(c.phase))return ticket(c.id);
 if(!c){
    const original=await web32('out',{id:j.id}),parts=await validated3(original.files);
    const site=book.web.find(x=>x.url===j.url)||{id:opaque(),...parseWeb(j.url),name:j.title};
    c=newCase31(site,j.prompt,parts,{id:j.id,job32:j.id,fromName:j.sender,title:j.title});
    await cache3(c.id,parts);book.cases.unshift(c)
 }
 ensure3(c.site.url===j.url,'WRONG_WEB');
 const back=opaque();await cache3(back,incoming);
 c.back=back;c.items=res.returned;c.response=res.text||'请先阅读随附材料，列出改动和验收条件，等我确认后再执行。';
 c.phase='returned';c.at=now3();await saveBook();close();render();await returnPage(c)
}
function collect32(j){
 panel('带回网页内容',d=>{
    const text=input('粘贴回复或写下要转交的内容','',true),parts=[],place=div();
    text.maxLength=8000;
    let reading=false,paint;
    async function take(op){
       if(reading)return;
       if(text.value.trim())throw Error('先保留或清空已填的文字，再换一段。');
       reading=true;
       try{
          const r=await bridge32(op,j);if(!r.ok)throw Error(r.error);
          if(!d.contains(text)||text.value.trim())return;
          if(r.text.length<=8000){text.value=r.text;place.replaceChildren(dim('请核对这段文字，确认后再保存。'))}
          else{
            const f=await part3(op==='latest'?'网页答复.md':'网页选区.md',r.text);checkSet([...parts,f]);parts.push(f);paint();
            place.replaceChildren(el('details','',el('summary','','全文已放进 '+f.name+'，点这里查看'),el('div','reading',r.text)))
          }
       }finally{reading=false}
    }
    d.append(dim(j.url),row(btn('取最新答复',()=>take('latest')),btn('取我在网页上选中的文字',()=>take('selection'))),text,place);
    paint=addFilesTo(d,parts,null,'附上下载的文件或 ZIP');dragFiles31(d,parts,paint);
    d.append(btn('存入收件箱',async()=>{
       ensure3(!reading,'IN_PROGRESS');ensure3(parts.length||text.value.trim(),'EMPTY_REPLY');
       await mutate32('receive',j,{url:j.url,files:parts,text:text.value});
       await job32(j.id,false)
    },'primary'))
 })
}
async function watch32(j){
 const path=await web32('downloads');
 panel('等指定文件下载',d=>{
   const names=input('每行一个文件名','Mesh-'+j.id.slice(0,8)+'-Changes.md',true),folder=input('浏览器保存下载的位置',path);
   const hours=select([['8','8 小时'],['24','1 天'],['168','7 天'],['720','30 天']],'168');
   d.append(field('要等的文件',names),field('下载位置',folder),field('等多久',hours),dim('把文件名发给官网，再点下载。只收新出现的同名文件，多件会等齐。'),
     btn('复制给网页的要求',async()=>{await navigator.clipboard.writeText('请生成可以下载的原件，使用这些文件名，每行一份。\n'+names.value.trim());tip('已复制。请在原网页发送。')}),
     btn('开始等下载',async()=>{
       await mutate32('watch',j,{hours:Number(hours.value),folder:folder.value.trim(),names:names.value.split('\n').map(n=>n.trim()).filter(Boolean)});
       await job32(j.id,false)
     },'primary'))
 })
}
function webSend32(d,j){
 const status=dim('先填到原网页，再核对账号和附件。'),group=row();
 const fill=btn('填到原网页',()=>prepare('prepare'),'primary'),verify=btn('重新核对',()=>prepare('verify'));
 const confirm=btn('确认发送',submit,'primary');confirm.hidden=true;
 async function prepare(op){
    confirm.hidden=true;fill.hidden=false;status.textContent='正在核对…';
    try{
      const p=op==='prepare'?await web32('out',{id:j.id}):j;
      ensure3(p.rev===j.rev,'STALE');
      const r=await bridge32(op,p);if(!r.ok)throw Error(r.error);
      status.textContent='已核对原文和 '+j.items.length+' 个文件名 · '+mode32(j)+'。请看一眼官网账号和对话。';
      confirm.hidden=false;fill.hidden=true
    }catch(e){status.textContent=message(e)}
 }
 async function submit(){
    confirm.hidden=true;
    const lease=await mutate32('lease',j,{url:j.url});
    let result;
    try{result=await bridge32('send',{...j,lease:lease.lease})}
    catch(e){result={error:message(e),outcome:e.message==='NO_PORT'||e.message==='IN_PROGRESS'?'no-click':'unknown'}}
    const changed=await mutate32('receipt',lease,{outcome:result.outcome||'unknown',lease:lease.lease});
    if(changed.phase==='ready'){await job32(j.id,false);tip(result.error||'未发送，请核对。');return}
    await syncJob32(changed);await job32(j.id,false)
 }
 group.append(fill,verify,confirm);d.append(group,status);
 d.append(btn('我在官网已经发送',async()=>{const n=await mutate32('posted',j);await syncJob32(n);await job32(n.id,false)},'link'))
}
async function job32(id,remember=true){
 const j=await web32('status',{id});await syncJob32(j);
 panel('网页交接 · '+status3102(j),d=>{
    const banner=el('div','destination',el('b','',j.title),dim(j.sender+'  →  '+j.site+' · '+mode32(j)),dim(j.url),dim('编号 '+j.id.slice(0,8)));
    d.append(banner);
    if(!j.new397&&j.url&&parseWeb(j.url).existing){
      const r=routes36.find(x=>x.url===j.url&&(!j.auto||x.id===j.auto))||{id:j.auto,url:j.url,site:j.site,title:j.site,past:true};
      d.append(row(btn('查看对话',()=>webChat3102({r,to:''},j.id)),btn('打开官网对话',()=>launch({url:j.url}),'link')))
    }
    if(j.review397){
      d.append(dim('第 '+(j.round397+1)+' 次评审 · '+(j.end397||(j.next397?'已提交修订':j.follow310?'正在跟踪原回合':j.delivery?'助手正在修改':phase32[j.phase]))));
      if(j.batch399)d.append(dim('数据明细 '+j.batch399.index+' / '+j.batch399.total+(j.checked399?' · 已核对':' · 等回执')));
      const ev=j.evidence399;
      if(ev){
        const details=el('details','',el('summary','',ev.files.length+' 份原件 · '+(j.checked399?'已核对回执':'待核对')));
        if(ev.parts)details.append(dim('明细分为 '+ev.parts+' 份。核对码只确认取到了对应数据。'));
        if(ev.notes)details.append(dim('总评附有 '+ev.notes+' 份明细复核摘录。'));
        for(const part of ev.slices||[])details.append(dim('随报告附上 '+part.path+' 的 '+part.count+' 行原始数据。'));
        if(ev.probe)details.append(dim('抽查 '+ev.probe.path+' 首行 '+ev.probe.column+' 列'));
        for(const f of ev.files)details.append(el('div','reading',f.path+' · '+f.size+' 字节'),dim(f.attachment));
        d.append(details)
      }
      if(j.review397.evidence399&&j.problem?.startsWith('REVIEW_')&&!ev&&!j.batch399)d.append(dim('本轮交付目录 · .fam/review/'+j.root397+'/r'+(j.phase==='after397'?0:j.round397+1)));
      if(j.next397)d.append(btn(j.batch399?'看下一批':'看下一轮',()=>job32(j.next397)));
      if(j.previous397)d.append(btn('看上一批',()=>job32(j.previous397),'link'));
      if(!j.end397&&j.phase!=='closed')d.append(btn('停止自动复审',async()=>{await api({op:'automation',cmd:'cancel',id});await jobs32()},'danger'))
    }
    const note=el('details','',el('summary','','原问题和材料 · '+j.items.length),el('div','reading',j.prompt));
    for(const f of j.items)note.append(btn('保存 '+f.name,async()=>{
      const all=await validated3((await web32('out',{id})).files);downloadPart(all.find(x=>x.name===f.name))
    },'link'));
    note.open=j.phase==='ready'&&j.prompt.length<390;d.append(note);
    d.append(row(btn('复制原文',async()=>{await navigator.clipboard.writeText(j.original396||j.prompt);tip('原文已复制')},'link'),btn('保存原文',async()=>downloadPart(await part3(j.site+'-'+id.slice(0,8)+'.txt',j.original396||j.prompt)),'link')));
    if(recoverable396(j))d.append(btn('取回编辑',()=>restoreJob396(j),'primary'));
    if(j.problem&&j.problem!=='STOPPED')d.append(dim(message(j.problem)));
    if(j.beforeStop396)d.append(dim('上次停止前 · '+message(j.beforeStop396)));
    if(j.phase==='closed'&&j.problem==='STOPPED'&&j.phaseAtStop396!=='ready')d.append(dim('请先在官网核对是否发过。取回原文不会发送。'));
    if(j.auto&&j.phase!=='closed'){
      if(j.inline34)d.append(dim(j.previousPrompt34?'这次补发了表格正文，官网可能同时收到暂存的附件。':'已选择表格正文，不上传附件。'));
      const line=dim(j.problem?'已暂停':j.filed?'已送达':'正在自动收发');d.append(line);
      const show=async()=>{const x=await api({op:'automation',cmd:'list'});const step=x.running.find(v=>v.id===id);const route=x.routes.find(r=>r.id===j.auto);if(!j.filed&&modal.open&&line.isConnected){
        const latest=await web32('status',{id});
        if((latest.rev!==j.rev||latest.queue315?.blocker!==j.queue315?.blocker)&&line.isConnected){await job32(latest.next397||id,false);return}
        if(latest.queue315?.label&&!j.problem){const x=latest.queue315;line.textContent=x.label+(x.age>=60?' · 已等 '+Math.floor(x.age/60)+' 分钟':'');return}
      }
      line.textContent=j.problem?'已暂停':j.filed?'已送达':j.follow310?(j.observedTurn310?'原对话正在处理，完成后自动交回。':'正在核对原对话。'):step?.step||(!route?.online?'等待浏览器上线':phase32[j.phase])};
      if(j.queue315?.blocker)d.append(btn('查看前一条',()=>job32(j.queue315.blocker),'link'));
      if(j.problem&&j.phase==='waiting')d.append(dim('提交过的消息只会继续读取回复。核对官网后再决定是否另发。'));
      void show().catch(()=>{});
      if(!j.filed){const t=setInterval(()=>show().catch(()=>{}),1800);clean.push(()=>clearInterval(t))}
      if(j.problem&&['ready','waiting','received','after397'].includes(j.phase))d.append(btn(j.phase==='waiting'?'继续收件':'继续处理',async()=>{await mutate32('retry34',j);await job32(id,false)}));
      if(!j.review397&&(!j.filed||j.delivery))d.append(btn('停止交接',async()=>{await api({op:'automation',cmd:'cancel',id});await job32(id,false)},'danger'))
    }
    if(!j.auto&&(j.phase==='ready'||j.phase==='waiting')){
       if(!$('#fam-jobs')?.dataset.connected)d.append(dim('交接单已保存。点 Mesh 扩展 → 连接此工作台。重开浏览器后，官网也要连一次。'))
       d.append(row(btn('看原对话',async()=>{try{const r=await bridge32('focus',j);if(!r.ok)throw Error(r.error)}catch{launch({url:j.url})}}),btn('连接方法',extensionHelp31,'link')))
    }
    if(!j.auto&&j.phase==='ready')webSend32(d,j);
    if(j.phase==='unknown')d.append(dim('发送结果没确认。请先看原网页。'),btn('网页里已有这条',async()=>{await mutate32('posted',j);await job32(id,false)},'primary'),btn('确认没发出，回到草稿',async()=>{await mutate32('reset',j,{verifiedMissing:true});await job32(id,false)}));
    if(!j.auto&&j.phase==='waiting'){
       if(j.watching)d.append(el('div','reading','正在等 '+j.expected.join('、')+'\n至 '+new Date(j.until*1000).toLocaleString()),btn('停止等待',async()=>{await mutate32('unwatch',j);await job32(id,false)}));
       else d.append(btn('等指定文件下载',()=>watch32(j),'primary'));
       if(j.watching)for(const name of j.expected){
         let active=false;
         const download=btn('从网页下载 '+name,async()=>{
           if(active)return;
           const v=await web32('status',{id:j.id});ensure3(v.rev===j.rev&&v.watching,'STALE');
           const r=await bridge32('download',{...v,name});
           if(!r.ok)throw Error(r.error);
           active=true;download.textContent='已请求下载 · '+name;tip('等文件保存完，页面会自动更新。')
         });
         d.append(download)
       }
       d.append(btn('带回文字或文件',()=>collect32(j)));
       if(j.source==='browser')d.append(dim('官网输入框已清空，发送结果请看原对话。'))
    }
    if(j.phase==='received'){
       const content=el('div','form');d.append(head('回件'),content);
       if(j.source==='download')d.append(dim('按指定文件名收取。请核对内容和来源。'));
       if(j.text)content.append(el('div','reading',j.text));
       web32('read',{id}).then(async r=>{
          const parts=await validated3(r.files);
          content.append(btn('交给多个设备或对话',()=>assign({text:j.text||'',items:parts}),'link'));
          for(let f of parts)content.append(fileLine(f),btn('保存 '+f.name,()=>downloadPart(f),'link'));
          if(r.materials)content.append(el('details','',el('summary','','查看提取的文字'),el('div','reading',r.materials)))
       }).catch(e=>content.append(dim(message(e))));
       if(j.deliveries396||j.deliveryErrors396){
          for(const [n,key] of Object.entries(j.deliveries396||{}))d.append(btn('查看接收方 '+(Number(n)+1)+' 的结果',()=>detail(key)));
          for(const [n,err] of Object.entries(j.deliveryErrors396||{}))d.append(dim('接收方 '+(Number(n)+1)+' · '+message(err)))
       }else if(j.delivery)d.append(btn('查看助手处理结果',()=>detail(j.delivery),'primary'));
       else d.append(btn('交给助手或发回设备',()=>toAgent32(j),'primary'))
    }
    if((!j.auto||j.filed)&&!['sending','closed'].includes(j.phase))d.append(btn('归档',async()=>{await mutate32('close',j);close();jobs32()},'link'));
    if(j.phase==='closed')d.append(btn('移除本机收发副本',async()=>{await mutate32('remove',j);close();jobs32()},'danger'));
    if(['waiting','sending'].includes(j.phase)||j.auto&&!j.filed&&j.phase!=='closed'){
       const timer=setInterval(async()=>{try{const n=await web32('status',{id});if(banner.isConnected&&n.rev!==j.rev)await job32(id,false)}catch{}},2500);
       clean.push(()=>clearInterval(timer))
    }
 },remember)
}


// Mesh reads its own journal, never the browser's unrelated history.
let ledger3102=[],poll3102=null;
const alive3102=j=>j.phase!=='closed'&&!j.filed&&!j.end397&&!manual3151(j);
const routeOf3102=(j,r)=>Boolean(j.url&&r.url&&j.url===r.url&&(!j.route||!r.id||j.route===r.id));
const same3102=(g,j)=>routeOf3102(j,g.r);
const when3102=t=>new Date(t*1000).toLocaleString('zh-CN',{month:'numeric',day:'numeric',hour:'2-digit',minute:'2-digit',hour12:false});
function status3102(j){
 if(j.phase==='closed')return '已归档';
 if(manual3151(j))return '手动记录 · 未在运行';
 if(j.watching&&!j.problem)return '等待文件下载';
 if(j.problem){
   if(j.phase==='after397')return '材料未发出';
   if(j.phase==='received')return j.hasReturn?'交回后暂停':'已收件，未交回';
   return '已暂停'
 }
 if(j.queue315?.label)return j.queue315.label;
 if(j.phase==='ready'&&j.checkAt3102)return '等待官网显示附件';
 if(j.end397)return j.end397;
 if(j.next397)return '已交下一轮';
 if(j.phase==='after397')return '等助手整理材料';
 if(j.phase==='received'){
   if(j.deliveryState==='done')return '助手已完成';
   if(['stopped','refused','interrupted'].includes(j.deliveryState))return '助手未完成';
   if(j.hasReturn)return j.filed?'已交回助手':'助手修改中';
   if(j.autoReview&&!j.filed)return '正在核对回件';
   return '已收到回复'
 }
 return phase32[j.phase]||'等待更新'
}
async function index3102(){
 if(!privateLocal())return;
 if(poll3102)return poll3102;
 poll3102=web32('history3102').then(rows=>{ledger3102=rows}).finally(()=>{poll3102=null});
 return poll3102
}
function groups3102(){
 const groups=[];
 function add(r,id='',saved=null){
    if(r.newOnly397||!r.site)return;
    if(!id){try{if(!parseWeb(r.url).existing)return}catch{return}}
    const prev=groups.find(x=>x.to===id&&(r.id&&x.r.id===r.id||r.url&&x.r.url===r.url&&(!r.id||!x.r.id)));
    if(prev){if(saved)prev.saved=saved;return}
    groups.push({r,to:id,saved})
 }
 if(privateLocal()){
   for(const r of routes36)add(r);
   for(const j of ledger3102)if(!j.new397&&j.phase!=='closed'&&!groups.some(x=>same3102(x,j)))
     add({id:j.route,site:j.site,title:j.name||j.title,url:j.url,past:true})
 }
 for(const {r,id}of direct396())if(id)add(r,id);
 for(const w of book.web)if(w.existing)add({title:w.name,url:w.url,site:w.site,past:true},'',w);
 for(const g of groups){
   const data=g.to?[]:ledger3102.filter(j=>same3102(g,j)&&j.phase!=='closed');
   g.data=data;g.top=data.find(j=>j.problem&&alive3102(j))||data.find(j=>!manual3151(j))||data[0];
   g.search=[g.r.title,g.r.url,g.r.site,...data.flatMap(j=>[j.name,j.title,j.model])].join(' ').toLowerCase()
 }
 return groups.sort((a,b)=>Number(!!b.top?.problem)-Number(!!a.top?.problem)||(b.top?.changed||0)-(a.top?.changed||0))
}
function webLine3102(g){
 const {r,to,top:j}=g;
 const info=[r.site,to&&place(to),j?status3102(j):r.online?'在线':r.past?'已保存':'未连接',j&&when3102(j.changed)].filter(Boolean).join(' · ');
 return listItem(r.site,r.title||r.site,info,()=>webChat3102(g),j?.problem?badge('待处理',true):null)
}
async function browse3102(site='',cid=''){
 if(privateLocal())await Promise.all([index36(),index3102()]);
 const choices=groups3102().filter(g=>(!site||g.r.site===site)&&(!site||!device36||g.to===device36)&&(!cid||g.data.some(j=>j.chat===cid)));
 if(choices.length===1&&cid)return webChat3102(choices[0]);
 panel(site||'网页对话',d=>{
   const bar1=row();
   if(!cid)bar1.append(btn('官网对话',()=>shelf311(site||'Gemini',device36)));
   if(!cid){
     for(const s of site?[site]:['Gemini','ChatGPT'])bar1.append(btn('新建'+(site?'对话':' '+s),()=>sitePage(webSites.find(w=>w.site===s)),'primary'));
     if(privateLocal())bar1.append(btn('连接设置',routes34,'link'));
     if(site)bar1.append(btn('打开官网',()=>launch(webSites.find(w=>w.site===site)),'link'))
   }
   if(bar1.children.length)d.append(bar1);
   if(!choices.length){d.append(dim('这里还没有收发记录。'));if(!cid)d.append(btn('保存已有对话',()=>editSite()));return}
   const q=input('搜索标题、提问或项目'),list=div();
   if(choices.length>4)d.append(q);
   d.append(list);
   const show=()=>{
     const a=choices.filter(g=>g.search.includes(q.value.trim().toLowerCase()));
     list.replaceChildren(...a.map(webLine3102));if(!a.length)list.append(dim('没有匹配的对话'))
   };
   show();q.oninput=show;
   if(!cid)d.append(btn('多选设备与对话',()=>assign({filter:'网页'}),'link'))
 })
}
function alerts3102(host){
 if(!host?.isConnected||!privateLocal())return;
 const stalled=ledger3102.filter(j=>alive3102(j)&&j.problem);
 host.replaceChildren(...stalled.slice(0,3).map(j=>listItem(j.site,j.name||j.title,j.site+' · '+status3102(j),()=>{
   const g=groups3102().find(g=>same3102(g,j));return g?webChat3102(g,j.id):job32(j.id)
 },badge('待处理',true))));
 if(stalled.length>3)host.append(btn('查看全部暂停的交接',jobs32,'link'))
}
function text3102(text){
 // Website output may contain invented local paths. Render prose with inert local links.
 const out=el('div','md3 prose39 webProse3102'),tmp=document.createElement('template');
 if(text.length>600000)return el('div','raw39',text);
 try{tmp.innerHTML=md39.render(text)}catch{return el('div','raw39',text)}
 out.append(tmp.content);
 for(const a of out.querySelectorAll('[data-target]')){
    const url=a.dataset.target;
    if(!a.hasAttribute('data-image')&&/^https:\/\//i.test(url)){
      const link=el('a','web39',a.textContent||url);link.href=url;link.target='_blank';link.rel='noopener noreferrer';a.replaceWith(link)
    }else a.replaceWith(a.textContent||url)
 }
 for(const table of out.querySelectorAll('table')){const box=el('div','scroll39');table.replaceWith(box);box.append(table)}
 codeBlocks3151(out);
 return out
}
async function part3102(j,f,received){
 const src=await web32(received?'read':'out',{id:j.id});
 const v=(await validated3(src.files)).find(a=>a.name===f.name);ensure3(v,'NOT_FOUND');
 panel(v.name,d=>{
   const ext=v.name.split('.').at(-1).toLowerCase(),bytes=from64(v.body);
   d.append(bar(dim(size(v.size)),btn('保存到设备',()=>downloadPart(v),'primary')));
   if(can311(ext))return preview311(d,new Blob([bytes]),v.name);
   if(/^(png|jpe?g|webp|gif)$/.test(ext)){
     const img=el('img','webImage3102'),url=URL.createObjectURL(new Blob([bytes],{type:'image/'+(ext==='jpg'?'jpeg':ext)}));
     img.src=url;img.alt=v.name;d.append(img);clean.push(()=>URL.revokeObjectURL(url))
   }else if(/^(md|txt|csv|tsv|json|py|js|css|html|rst|tex|xml|yaml)$/.test(ext)){
     const s=new TextDecoder().decode(bytes);
     d.append(ext==='md'?text3102(s):el('pre','webRaw3102',s))
   }else{
     d.append(fileLine(v));
     if(received&&src.materials)d.append(el('details','',el('summary','','提取的文字'),el('pre','webRaw3102',src.materials)))
   }
 })
}
function webChat3102(g,selectId=''){
 const {r,to}=g;
 if(to&&!r.read3102)return sendRoute34(r,to);
 const query=(a={})=>to?askNative34(to,'webHistory3102',{route:r.id,...a}):web32('history3102',a);
 panel(r.title||r.site,d=>{
   modal.classList.add('wide31');
   const layout=el('section','webChat3102'),ops=el('div','webOps3102'),feed=el('div','webFeed3102'),nav=el('div','webNav3102');
   const info=el('span','webNote3102',r.site+' · Mesh 收发记录');
   ops.append(info);
   if(r.url&&r.id&&!r.past&&!r.newOnly397&&(!to||lookup(to)?.peer?.official311))ops.append(btn('官网原文',()=>readChat311(r,to)));
   if(r.url)ops.append(action36('arrow','打开官网',()=>launch(r),'link'));
   if(r.enabled||to)ops.append(btn('继续对话',()=>sendRoute34(r,to),'primary'));
   if(!to&&r.id&&!r.past)ops.append(action39('dots','连接设置',()=>editRoute34(r)));
   if(g.saved)ops.append(btn('书签',()=>sitePage(g.saved,true),'link'));
   d.append(layout);layout.append(ops,nav,feed);feed.append(dim('正在读取…'));
   let busy=false,old='',rows=[],selected=selectId,version=0;
   function files(j,received){
     const parts=received?j.returned:j.items;
     if(!parts?.length)return;
     const n=el('details','files3102',el('summary','',(received?'收到的文件':j.phase==='after397'||j.phase==='ready'?'待发附件':'本轮附件')+' · '+parts.length));
     for(const f of parts)n.append(to?dim(f.name+' · '+size(f.size)):listItem('file',f.name,size(f.size),()=>part3102(j,f,received)));
     if(!received&&j.sources?.length){
       const z=el('details','sources3102',el('summary','',j.sources.length+' 份原件的去向'));
       for(const a of j.sources)z.append(el('div','',el('b','',a.path),el('span','',a.attachment)));
       n.append(z)
     }
     feed.append(n)
   }
   function section(who,text){
     feed.append(el('div','who3102',el('strong','',who),action39('copy','复制'+who+'内容',()=>copy39(text))),text3102(text))
   }
   async function paint(){
     const id=selected,token=++version;
     const idx=rows.findIndex(j=>j.id===id);
     if(idx<0){nav.replaceChildren();feed.replaceChildren(dim('这段对话暂无 Mesh 收发记录。官网可查看完整历史。'));return}
     const pick=select(rows.map((v,i)=>[v.id,when3102(v.created)+'  '+(v.title||r.site).slice(0,35)]),id);
     pick.setAttribute('aria-label','选择收发记录');
     const go=k=>{selected=k;body.scrollTop=0;paint().catch(e=>{if(layout.isConnected)feed.replaceChildren(dim(message(e)))})};
     pick.onchange=()=>go(pick.value);
     const earlier=btn('上一条',()=>go(rows[idx+1].id),'link'),later=btn('下一条',()=>go(rows[idx-1].id),'link');
     earlier.disabled=idx===rows.length-1;later.disabled=idx===0;
     nav.replaceChildren(earlier,pick,later);
     feed.setAttribute('aria-busy','true');feed.replaceChildren(dim('正在读取…'));
     const j=await query({id});
     if(token!==version||!layout.isConnected)return;
     if(!to&&!same3102(g,j))throw Error('WRONG_WEB');
     feed.removeAttribute('aria-busy');feed.replaceChildren();
     const meta=el('div','webState3102',el('span','',when3102(j.created)+' · '+mode32(j)),badge(status3102(j),Boolean(j.problem)));
     feed.append(meta);
     if(j.problem&&j.phase!=='closed')feed.append(el('p','webIssue3102',message(j.problem)));
     if(!to){
       const actions=row();
       if(j.chat&&getThread('',j.chat))actions.append(btn('查看 '+getThread('',j.chat).agent+' 原对话',()=>{close();enterThread('',j.chat)},'link'));
       actions.append(btn(j.problem?'查看并处理':'交接详情',()=>job32(j.id),j.problem?'primary':'link'));
       if(j.phase==='received'&&!j.hasReturn&&(!j.autoReview||j.filed))actions.append(btn('交给助手',async()=>toAgent32(await web32('status',{id:j.id})),'link'));
       feed.append(actions)
     }
     section('我的提问',j.prompt||'本轮仅有附件');
     if(j.fullPrompt&&j.prompt!==j.fullPrompt)feed.append(el('details','webFull3102',el('summary','','完整发件文字'),text3102(j.fullPrompt)));
     files(j,false);
     if(j.answer)section(j.site,j.answer);
     else if(!j.returned.length)feed.append(dim(({ready:'等待发送',after397:'这条提问还没有发到官网。',waiting:'正在等官网回复。',unknown:'没有确认是否发出，请在官网核对。',closed:'这条记录没有保存回复。'})[j.phase]||status3102(j)));
     files(j,true);
     if(j.answer&&j.answer.length>1000)feed.append(btn('回到提问',()=>{body.scrollTop=0},'link'))
   }
   async function refresh(){
     if(busy||!layout.isConnected||document.hidden&&old)return;
     busy=true;
     try{
       if(to&&!lookup(to)?.peer?.webRoutes?.some(x=>x.id===r.id&&x.read3102)){close();return}
       const data=await query();
       if(!layout.isConnected)return;
       const next=to?data:data.filter(j=>same3102(g,j)&&j.phase!=='closed');
       const sig=JSON.stringify(next.map(j=>[j.id,j.rev,j.deliveryState]));
       if(sig===old)return;
       const current=rows.find(j=>j.id===selected),before=rows[0];
       rows=next;old=sig;
       if(!rows.some(x=>x.id===selected)||before&&before.id===selected&&before.id!==rows[0]?.id&&body.scrollTop<48)selected=rows[0]?.id;
       const after=rows.find(j=>j.id===selected);
       if(current&&current.id===after?.id&&current.rev===after.rev&&current.deliveryState===after.deliveryState&&before?.id===rows[0]?.id)return;
       const y=body.scrollTop;await paint();if(layout.isConnected&&current?.id===selected)body.scrollTop=y
     }catch(e){old='';if(layout.isConnected)feed.replaceChildren(dim(message(e)),btn('重新读取',refresh))}finally{busy=false}
   }
   refresh();const interval=setInterval(refresh,to?18000:5000);clean.push(()=>clearInterval(interval))
 })
}
