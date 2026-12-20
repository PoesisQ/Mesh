'use strict';
const box=document.querySelector('main'),statusText=document.querySelector('#state');
function say(s){statusText.textContent=s}
function show(t,s){let x=document.createElement(t);x.textContent=s;box.append(x);return x}
function act(s,fn){
 let x=show('button',s);x.onclick=async()=>{if(x.disabled)return;x.disabled=true;say('');try{await fn()}catch(e){say(e.message)}finally{x.disabled=false}};return x
}
async function script(tabId,func,...args){
 const [s]=await chrome.scripting.executeScript({target:{tabId},func,args});return s.result
}
async function packageFiles(input){
 const list=[...input.files];if(list.length>12||list.reduce((n,f)=>n+f.size,0)>16777216)throw Error('请选最多 12 件，合计不超过 16 MiB。');
 let result=[];
 for(const f of list){
  let b=new Uint8Array(await f.arrayBuffer()),body='';
  for(let i=0;i<b.length;i+=24576)body+=btoa(String.fromCharCode(...b.subarray(i,i+24576)));
  let sha=[...new Uint8Array(await crypto.subtle.digest('SHA-256',b))].map(x=>x.toString(16).padStart(2,'0')).join('');
  result.push({name:f.name,size:b.length,sha,body})
 }
 return result
}
async function deliver(p){
 const ok=await script(p.tab,restoreStage,p.origin,p.reply).catch(()=>false);
 if(!ok){say('请回到原 Mesh 标签页，再点扩展里的「收回回复」。若页面已刷新，请重新准备原来的交接。');return}
 await discard();box.replaceChildren();say('回复已带回。去 Mesh 核对接收人。');await chrome.tabs.update(p.tab,{active:true})
}

async function bind31(tab){
 const origin=new URL(tab.url).origin;
 const x=await script(tab.id,activeDesk,origin);
 if(!x?.nonce)throw Error('没认出工作台。请在电脑上启动 Mesh。');
 const desk={origin,nonce:x.nonce,tab:tab.id,name:x.name,stamp:x.stamp};
 const {desk:old}=await chrome.storage.session.get('desk');
 const same=old?.tab===desk.tab&&old?.origin===origin&&x.stamp&&old.stamp===x.stamp;
 await chrome.storage.session.set(same?{desk}:{desk,bound32:[]});return desk
}
async function pass31(p,desk){
 if(!desk){say('材料已暂存。回电脑工作台再点一次扩展，选「收回网页内容」。');return}
 const ok=await script(desk.tab,bringClip,desk,p.clip).catch(()=>null);
 if(ok==='ok'){await discard();say('已带回。请在工作台选接收方。');await chrome.tabs.update(desk.tab,{active:true});return}
 if(ok==='no')say('文件或内容未通过核对。请检查工作台提示。');
 else say('保留了这次内容。回到工作台再点扩展，选「收回网页内容」。')
}
async function websiteFirst(tab,here,p){
 if(!here.existing)throw Error('请打开具体的官网对话，已有对话的网址里有一串编号。');
 const {desk}=await chrome.storage.session.get('desk');
 show('b',here.site+' · 带回工作台');show('p',here.url);
 if(p?.clip){
    show('p','还有一份等待收取的内容。');
    act('继续上次收件',()=>pass31(p,desk));return
 }
 if(p)throw Error('还有一笔交接没结束。回到它打开的网页，或先清空暂存。');
 let title=show('input','');title.value=(tab.title||'').slice(0,64);title.maxLength=64;title.placeholder='给对话起个名字';
 const line=show('div','');line.className='line';
 let text=show('textarea','');text.placeholder='点上面一项取回文字，或自己粘贴。';text.maxLength=8000;
 let long=null;
 for(const [name,key] of [['最新答复','last'],['最近三条','recent'],['选区','selection']]){
    let button=act(name,async()=>{
       const r=await script(tab.id,chooseAnswer,tab.url,key);if(r?.error)throw Error(r.error);
       if(!r)throw Error('请直接粘贴文字。');
       long=null;
       if(r.text.length>8000){
          long=new File([r.text],'网页答复.md',{type:'text/markdown'});
          text.value='请阅读随附的网页答复，整理可以执行的下一步。';say('答复较长，全文将作为「网页答复.md」带回。')
       }else text.value=r.text;
       if(!title.value)title.value=r.title.slice(0,64)
    });line.append(button)
 }
 show('p','附上从官网下载的文件，可多选。');
 const input=show('input','');input.type='file';input.multiple=true;
 const target=desk?desk.name:'Mesh';let sending=false;
 async function send(onlyURL){
   if(sending)return;
   const live=await chrome.tabs.get(tab.id);checkLocation(here,live.url,true);
   if(!onlyURL&&!text.value.trim()&&!input.files.length&&!long)throw Error('请选择一段回复或文件。只要网址，可以点下方按钮。');
   const files=onlyURL?[]:await packageFiles({files:[...(long?[long]:[]),...input.files]});
   const clip={id:crypto.randomUUID().replaceAll('-',''),url:here.url,title:title.value.trim()||here.site,text:onlyURL?'':text.value,files};
   const packet={clip,expires:Date.now()+1800000};sending=true;
   try{await savePacket(packet);await pass31(packet,desk)}finally{sending=false}
 }
 act('交给工作台 · '+target,()=>send(false)).className='send';
 act('只存对话网址',()=>send(true));
 show('p','只有你确认的文字和文件会被带回。工作台里再选哪台电脑接手。')
}

async function openPanel(){
 const [tab]=await chrome.tabs.query({active:true,currentWindow:true});
 let u=new URL(tab.url),p=await loadPacket();
 if(u.protocol==='http:'&&u.hostname==='127.0.0.1'&&u.port){
    if(p?.clip){show('b','等待收取 · '+p.clip.title);act('收回网页内容',async()=>pass31(p,await bind31(tab)));return}
    if(p?.reply){
       if(p.origin!==u.origin||tab.id!==p.tab)throw Error('请回到开始交接的那个 Mesh 标签页。');
       act('收回回复',()=>deliver(p));return
    }
    const raw=await script(tab.id,readStage,u.origin);
    if(!raw){
       const x=await script(tab.id,activeDesk,u.origin);if(!x?.nonce)throw Error('请打开 Mesh 工作台。');
       show('b',x.name);show('p','连接一次，就可以从官网直接带回对话和下载的文件。');
       const linked=(await chrome.storage.session.get('desk')).desk?.nonce===x.nonce;
       act(linked?'已连接 · 重新连接':'连接此工作台',async()=>{const d=await bind31(tab);await attachDesk32(d);say('工作台已连接。打开一段官网对话，点扩展里的「连接这个对话」。')});
       if(linked)act('断开连接',async()=>{await chrome.storage.session.remove(['desk','bound32']);await script(tab.id,forgetDesk32,x.nonce);say('已断开。')});
       return
    }
    const current=JSON.parse(raw),target=checkedSite(current.url);checkLocation(current,current.url);
    if(!Array.isArray(current.files)||(!current.files.length&&!current.prompt)||!Number.isFinite(current.expires)||current.expires<=Date.now())throw Error('这批材料已过期。回到 Mesh 重新准备。');
    if(p&&p.id!==current.id)throw Error('上次交接还在。完成它或清空暂存后，再开始下一次。');
    show('b',target.site+(target.existing?' · 已有对话':' · 新对话'));show('p',target.url);
    for(const x of current.files)show('p',x.name+' · '+x.size+' B');
    show('p','暂存 30 分钟。到官网再点一次 Mesh。');
    act('带到 '+target.site,async()=>{
       await savePacket({...current,origin:u.origin,tab:tab.id});
       const created=await chrome.tabs.create({url:target.url,active:false});
       await savePacket({...current,origin:u.origin,tab:tab.id,web:created.id});
       await chrome.tabs.update(created.id,{active:true})
    });return
 }
 if(!p||p.clip){
    const target=checkedSite(tab.url);
    if(target.existing){
      const {bound32=[]}=await chrome.storage.session.get('bound32');
      if(bound32.some(b=>b.tab===tab.id&&b.url===target.url)){
        show('p','这段对话已连到工作台。');
        act('检查当前对话',async()=>{
          const r=await script(tab.id,page32,'probe',{url:target.url,site:target.site});
          if(!r?.ok)throw Error(r?.error||'无法检查当前对话。');
          say([r.mode||'未显示型号',r.ready?'输入框可用':'输入框暂不可用',r.attachments?'找到多文件入口':'多文件入口需在官网确认'].join(' · '))
        });
        act('断开这个对话',async()=>{await chrome.storage.session.set({bound32:bound32.filter(b=>b.tab!==tab.id)});say('已断开。')})
      }else act('连接这个对话',()=>bindSite32(tab,target))
    }
    return websiteFirst(tab,target,p)
 }
 if(tab.id!==p.web)throw Error('请切回这次交接打开的网页。');
 const here=checkLocation(p,tab.url,true);
 show('b',here.site+' · '+p.files.length+' 份材料');show('p',p.files.map(f=>f.name).join('、'));
 if(p.reply){act('收回回复',()=>deliver(p));return}
 if(here.url===p.url&&!p.offered){
    act(p.files.length?'填入问题和附件':'填入问题',async()=>{
       checkLocation(p,tab.url);
       const message=await script(tab.id,offer,tab.url,{prompt:p.prompt,files:p.files});
       say(message);
       if(message?.startsWith('已尝试')){p.offered=true;await savePacket(p);box.querySelector('button').disabled=true}
    })
 }
 act('复制问题',async()=>{await navigator.clipboard.writeText(p.prompt);say('已复制。附件请从 Mesh 下载后手动添加。')});
 show('p','在官网核对账号和文件，自己点发送。收到回复后可选中文字，再打开这个面板。');
 let text=show('textarea','');text.placeholder='粘贴回复，或写下给助手的指示';text.maxLength=8000;
 act('取最新答复',async()=>{const r=await script(tab.id,chooseAnswer,tab.url,'last');if(r.error)throw Error(r.error);if(r.text.length>8000)throw Error('超过 8000 字，请另存为文件或选取需要的部分。');text.value=r.text});
 act('用网页里选中的文字',async()=>{const value=await script(tab.id,getSelected,tab.url);if(!value)throw Error('请先选中文字。');text.value=value});
 show('p','加上你从官网下载的文件或 ZIP');
 let input=show('input','');input.type='file';input.multiple=true;
 act('带回 Mesh',async()=>{
    const live=await chrome.tabs.get(tab.id);if(checkedSite(live.url).url!==here.url)throw Error('网页已经切换，请重新打开扩展。');
    let files=await packageFiles(input);if(!files.length&&!text.value.trim())throw Error('请填入指示或选一个文件。');
    p.reply={id:p.id,url:here.url,text:text.value,files};p.files=[];await savePacket(p);await deliver(p)
 }).className='send'
}
document.getElementById('clear').onclick=async()=>{await discard();box.replaceChildren();say('已清空扩展暂存。')};
openPanel().catch(e=>say(e.message));
