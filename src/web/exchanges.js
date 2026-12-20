'use strict';
function initExchanges(){
 Object.assign(statuses,{forwarded:'已传回'});Object.assign(errors,{WRONG_RETURN:'没有匹配的原交接，或回件来自其他设备。',TOO_LARGE:'记录已满，请先导出并删除不再需要的协作。'});
 if(state.pocket)return;
 const port=document.createElement('textarea');port.hidden=true;port.id='fam-receiver';port.dataset.nonce=opaque();port.dataset.label=state.name;port.dataset.desk=state.deskStamp;
 document.body.append(port);
 port.addEventListener('change',async()=>{
   if(port.dataset.lock)return;
   const serial=port.dataset.request;
   port.dataset.lock='1';port.dataset.result='';
   try{
      const r=JSON.parse(port.value);port.value='';
      ensure3(r.id===serial&&/^[a-f0-9]{32}$/.test(r.id),'WRONG_WEB');
      const site=parseWeb(r.url);ensure3(site.existing&&typeof r.title==='string'&&typeof r.text==='string'&&r.text.length<=8000&&Array.isArray(r.files)&&r.files.length<=12,'WRONG_WEB');
      const items=await validated3(r.files);
      let record=book.clips.find(x=>x.id===r.id);
      if(!record)record=await storeClip31(site,r.title,r.text,items,r.id);
      port.dataset.result='ok';
      if(!modal.open)openClip31(record);else tip('已收到网页材料，可在「协作」里查看。')
   }catch(e){port.dataset.result='no';tip(message(e))}
   finally{port.value='';port.dataset.receipt=serial;delete port.dataset.lock}
 })
}
async function storeClip31(site,name,text,items,id=opaque()){
 const old=book.web.find(s=>s.url===site.url);
 const w=old||{...site,id:opaque(),name:name.trim().slice(0,64)||site.site+' · '+site.url.split('/').at(-1).slice(-6),at:now3()};
 if(!old)book.web=[w,...book.web].slice(0,150);
 const record={clip:true,id,site:{...w},title:text.trim().slice(0,42)||items[0]?.name||w.name,text:text.trim(),at:now3(),items:items.map(({name,size,sha})=>({name,size,sha}))};
 if(items.length)await cache3(id,items);
 book.clips.unshift(record);try{await saveBook()}catch(e){book.clips.shift();throw e}
 render();return record
}
function clipItem31(c){return listItem(c.site.site,c.title,c.site.name+' · '+(c.items.length?c.items.length+' 个文件':'网页摘录'),()=>openClip31(c))}
function webInbox31(){
 panel('网页收件',d=>{
   d.append(btn('粘贴回复或选文件',()=>manualClip31(),'primary'),btn('只保存对话网址',()=>editSite()));
   if(!state.pocket)d.append(btn('连接浏览器扩展',extensionHelp31,'link'));
   for(const r of newReplies31())d.append(replyItem31(r));
   if(book.clips.length){d.append(head('最近带回的内容'));for(const c of book.clips.slice(0,15))d.append(clipItem31(c))}
   else d.append(dim('把网页里的指示、下载的压缩包或报告带回来，交给指定电脑。'));
   const cases=book.cases.filter(x=>activeCase3151(x)&&['waiting','ready','returned'].includes(x.phase));if(cases.length)d.append(head('在等回复的交接'));
   for(const c of cases)d.append(caseItem(c))
 })
}
function extensionHelp31(){
 panel('连接浏览器扩展',d=>{
   d.append(head('先在这台电脑上连一次'),el('p','','在浏览器的扩展管理页面，打开开发者模式，加载 Mesh 目录里的 extension 文件夹。'),dim('在这个工作台标签页点工具栏里的 Mesh，再点「连接此工作台」。保留这个标签页。'),head('回到官网'),el('p','','打开 ChatGPT 或 Gemini 的具体对话。点扩展 → 连接这个对话。两个标签页都留着。回工作台的「网页收发」选任务，点「填到原网页」。刷新工作台会尝试自动接回。关掉浏览器再开时，重新连接工作台和要用的官网对话。'),btn('知道了',close,'primary'))
 })
}
function manualClip31(start='',extra=[]){
 panel('带回网页内容',d=>{
   const where=input('粘贴 ChatGPT 或 Gemini 对话链接（选填）'),text=input('粘贴回复或写下一步指示',start,true),items=[...extra];
   text.maxLength=8000;
   const target=select([['','从其他网页或本机开始'],...book.web.map(w=>[w.url,w.name])]);
   target.onchange=()=>{where.value=target.value};d.append(field('哪段对话',target),where,field('网页内容',text));const paint=addFilesTo(d,items,null,'＋ 下载的文件或 ZIP');dragFiles31(d,items,paint);
   d.append(btn('选择接收方',async()=>{
      if(!where.value.trim())return assign({items,text:text.value});
      const web=parseWeb(where.value);ensure3(web.existing,'WEB_LINK');
      const clip=await storeClip31(web,'',text.value,items);
      if(!text.value&&!items.length)return sitePage(clip.site);
      assign({items,text:text.value,clip:clip.id,site:clip.site})
   },'primary'))
 })
}
async function openClip31(c){
 const items=await cache3(c.id);
 ensure3(items.length===c.items.length,'BAD_FILE');
 panel('来自 '+c.site.site,d=>{
    d.append(el('div','bar',el('b','',c.site.name),btn('回原网页',()=>launch(c.site),'link')));
    let text=input('写下指示',c.text,true);text.maxLength=8000;d.append(field('带回的内容',text));
    for(const f of items)d.append(fileLine(f),btn('保存 '+f.name,()=>downloadPart(f),'link tiny'));
    if(c.run&&findRun(c.run))d.append(btn('看上次进度',()=>showRun(c.run)));
    d.append(btn('选电脑和助手',()=>assign({items,text:text.value,clip:c.id,site:c.site}),'primary'));
    for(const l of pairList313().filter(v=>v.fromKey===c.site.id||v.toKey===c.site.id)){
      const t=resolveLink(l.fromKey===c.site.id?l.toKey:l.fromKey);
      if(t?.ds313)d.append(btn('交给 '+nick(t),()=>assign({selected:[destId31(t)],items,text:text.value}),'link'));
      else if(canWrite(t))d.append(btn('交给 '+nick(t),()=>writeTurn(t,false,items,text.value),'link'))
    }
    const relevant=book.cases.filter(x=>['waiting','ready'].includes(x.phase)&&x.site.url===c.site.url);
    for(const a of relevant)d.append(btn('补回「'+a.title+'」',()=>returnPage(a,items,text.value)));
    d.append(btn('删除这条摘录',()=>ask('删除摘录','删除这份本地内容，保留书签和已发出的协作。','删除',async()=>{
       await forgetCache(c.id);book.clips=book.clips.filter(x=>x!==c);await saveBook();close();render()
    }),'link'))
 })
}
const isReply31=f=>/^(?:Mesh|FAM)-[a-f0-9]{8}\.famreply$/.test(f.name);
const newReplies31=()=>state.files.filter(f=>isReply31(f)&&f.direction==='in'&&!book.notices.includes(f.sha));
const replyItem31=f=>listItem('link','收到网页回件',f.device+' · '+size(f.size),()=>receiveReply31(f),badge('核对'));
async function sendReply31(c,parts,text){
 const x=c.upstream;
 ensure3(x&&/^[a-f0-9]{32}$/.test(x.token)&&/^[a-f0-9]{32}$/.test(x.id),'WRONG_RETURN');
 const device=lookup(x.peer);ensure3(device?.state==='paired','OFFLINE');ensure3(device.peer.receive,'NO_RECEIVE');
 ensure3(text.trim()||parts.length,'TEXT');checkSet(parts,false);
 const doc={v:1,token:x.token,id:x.id,site:c.site.url,text,items:parts.map(({name,size,sha})=>({name,size,sha}))};
 const raw=te3.encode(JSON.stringify(doc)),head=new Uint8Array(4);
 new DataView(head.buffer).setUint32(0,raw.length);
 const file=new File([head,raw,...parts.map(f=>from64(f.body))],'Mesh-'+x.id.slice(0,8)+'.famreply');
 ensure3(file.size<=LIMIT3,'FILE_LIMIT');
 const id=await api({op:'file',to:x.peer},file);c.replyEvent=id;c.at=now3();await saveBook();close();await update(true);detail(id)
}
async function receiveReply31(f){
 const raw=await api({op:'file',id:f.id});ensure3(raw.length>5&&await digest3(raw)===f.sha,'BAD_FILE');
 const n=new DataView(raw.buffer,raw.byteOffset,4).getUint32(0);ensure3(n>0&&n<=65536&&4+n<=raw.length,'BAD_FILE');
 const meta=JSON.parse(td3.decode(raw.slice(4,n+4)));
 let c=openBox(meta.id),site=parseWeb(meta.site);
 ensure3(c&&c.forward&&meta.v===1&&c.forward.id===f.peerId&&c.forward.token===meta.token&&site.site===c.site.site&&(!c.site.existing||site.url===c.site.url),'WRONG_RETURN');
 ensure3(Array.isArray(meta.items)&&meta.items.length<=12&&typeof meta.text==='string'&&meta.text.length<=8000,'BAD_FILE');
 let parts=[],offset=4+n;
 for(const x of meta.items){
    ensure3(Number.isInteger(x.size)&&x.size>0&&x.size+offset<=raw.length&&/^[0-9a-f]{64}$/.test(x.sha),'BAD_FILE');
    parts.push(await part3(x.name,raw.slice(offset,offset+x.size),x.sha));offset+=x.size
 }
 checkSet(parts,false);ensure3(offset===raw.length&&(parts.length||meta.text.trim()),'BAD_FILE');
 panel('收到网页回件',d=>{
    d.append(el('b','',f.device+' · '+c.site.name),dim('对应交接 · '+c.title),el('div','reading',meta.text));
    for(const p of parts)d.append(fileLine(p));
    if(['ready','waiting'].includes(c.phase)&&!c.imported)d.append(btn('接回这次交接',async()=>{
       ensure3(['ready','waiting'].includes(c.phase)&&c.forward.token===meta.token&&!c.imported,'WRONG_RETURN');
       await cache3(c.back,parts);c.imported=f.sha;c.at=now3();c.response=meta.text;c.phase='returned';c.items=meta.items;
       if(!c.site.existing&&site.existing)c.site={...site,id:opaque(),name:site.site+' · '+site.url.split('/').pop().slice(-6)};
       book.notices=[f.sha,...book.notices].slice(0,200);await saveBook();close();render();await returnPage(c)
    },'primary'));
    else d.append(dim('原交接已有内容，保留两份供你选。'),btn('单独使用这一版',()=>assign({text:meta.text,items:parts,site:c.site})));
    d.append(btn('稍后在成果里找',async()=>{book.notices=[f.sha,...book.notices].slice(0,200);await saveBook();close();render()},'link'))
 })
}
function returnExtras31(d,c,keep,parts,text){
 if(c.upstream)d.append(btn('传回发起设备 · '+c.upstream.name,async()=>{
    await keep();
    if(c.replyEvent)return detail(c.replyEvent);
    panel('传回发起设备',z=>{
       z.append(el('div','destination',el('b','',c.upstream.name),dim(c.site.name+' · '+parts.length+' 个文件')),el('div','reading',c.response),
       btn('确认传回',()=>sendReply31(c,parts,c.response),'primary'))
    })
 },'accent3'));
 d.append(btn('同发多处',async()=>{await keep();assign({text:c.response,items:parts,site:c.site,sourceCase:c.id,origin:c.from})}));
 if(c.parent)d.append(btn('只放进对比栏',async()=>{await keep();close();render();showRun(c.parent)},'accent3'))
}
function ticketExtras31(c,d,area){
 if(c.parent&&findRun(c.parent))d.append(btn('回协作进度',()=>showRun(c.parent),'link'));
 if(c.run&&findRun(c.run))area.append(btn('查看分发进度',()=>showRun(c.run),'primary'));
 if(c.replyEvent)area.append(btn('查看回件进度',()=>detail(c.replyEvent)));
 if(c.forward&&!c.imported)area.append(dim('已交给 '+c.via+'。对方传回回复时，工作台将显示收件入口。'))
}
