'use strict';
// Keep message data inert until we classify each link. No web beacons on open.
const md39=window.markdownit({html:false,linkify:false,breaks:false,typographer:false,maxNesting:36});
// Chinese labels often end in punctuation and touch the next word. CommonMark
// leaves the closing stars literal in that case. Only handle plain labels here.
md39.inline.ruler.before('emphasis','mesh_zh_label',(state,silent)=>{
 const i=state.pos,src=state.src;
 if(src[i]!=='*'||src[i+1]!=='*'||src[i-1]==='*'||src[i+2]==='*')return false;
 const match=/^\*\*([^\s*`_~\[\]<>\\\n][^*`_~\[\]<>\\\r\n]{0,160}?[，。；：！？、）》」】])\*\*(?=[\p{Script=Han}A-Za-z0-9])/u.exec(src.slice(i,Math.min(state.posMax,i+168)));
 if(!match||!/\p{Script=Han}/u.test(match[1]))return false;
 if(!silent){
   state.push('strong_open','strong',1).markup='**';
   state.push('text','',0).content=match[1];
   state.push('strong_close','strong',-1).markup='**'
 }
 state.pos+=match[0].length;
 return true
});
const esc39=s=>md39.utils.escapeHtml(String(s||''));
md39.renderer.rules.link_open=(a,i)=>'<a data-target="'+esc39(a[i].attrGet('href'))+'">';
md39.renderer.rules.image=(a,i)=>'<span data-image data-target="'+esc39(a[i].attrGet('src'))+'">'+esc39(a[i].content)+'</span>';
Object.assign(gl38,{
 play391:'M6 4l13 8-13 8Z',copy:'M9 8h11v13H9zM15 5V3H4v13h2',dots:'M5 12h.1m6.9 0h.1m6.9 0h.1',
 send:'M4 18c1-6 5-9 11-9V4l6 7-6 7v-5c-5 0-8 1-11 5Z',
 arrow39:'M12 4v11m-4-4 4 4 4-4M5 16v4h14v-4',files39:'M4 6h7l2 2h7v11H4Zm0 0V4h7l2 2h6',
 doc39:'M5 3h9l5 5v13H5zM14 3v6h5M9 13h6M9 16h5',open39:'M6 18 18 6m-9 0h9v9',
});
function action39(icon,label,fn,cls=''){
 let b=btn('',fn,'plain39 '+cls);glyph38(b,icon,label);b.title=label;return b
}
async function copy39(text){try{await navigator.clipboard.writeText(text);tip('已复制')}catch{panel('复制内容',d=>{let a=input('',text,true);a.readOnly=true;d.append(a);a.select()})}}
function relative39(s){try{return decodeURIComponent(s).replaceAll('\\','/')}catch{return s}}
function save39(blob,name){
 if(window.kiwiAndroid39)return window.kiwiAndroid39.save(blob,name);
 let a=el('a');a.download=name.replace(/[\\/:*?"<>|\x00-\x1f\u202a-\u202e\u2066-\u2069]/g,'_')+(/\.(js|py|ts|xml|bat|cmd|ps1|vbs|sh|svg)$/i.test(name)?'.txt':'');
 a.href=URL.createObjectURL(blob);a.click();setTimeout(()=>URL.revokeObjectURL(a.href),30000)
}
function ref391(t,target,extra={}){
 if(!t||t.id||state.pocket)throw Error('REF_CHAT');
 return api({op:'reference39',cid:t.cid,target,refPage:t.refPage,manual:true,...extra})
}
const reads398=new Map();
function direct398(t){
 return !!(t?.id&&lookup(t.id)?.peer?.supportsRefs398&&(getThread(t.id,t.cid)?.chat.direct398||t.refPage&&t.chat?.direct398))
}
async function request398(t,target){
 const grant=lookup(t.id)?.peer?.grant;
 if(!grant)throw Error('OFFLINE');
 const key=JSON.stringify([grant,t.cid,target,t.refPage]);
 if(reads398.has(key))return reads398.get(key);
 const run=async()=>{
   const name=relative39(target).split('/').pop();
   const saved=state.files.find(f=>f.name===name&&f.peerId===t.id);
   const verify=()=>{
     const peer=lookup(t.id)?.peer;
     if(!peer?.grant)throw Error('OFFLINE');
     if(grant!==peer.grant||!direct398(t))throw Error('REVOKED');
     return peer
   };
   tip('正在从'+(t.device||place(t.id))+'取回文件…');
   const info=await askNative34(t.id,'reference398',{cid:t.cid,target,refPage:t.refPage,manual:true,known:saved?.sha});
   verify();
   if(info.name!==name||!Number.isSafeInteger(info.size)||info.size<0)throw Error('BAD_FILE');
   if(info.size===0)return new File([],name);
   return finishTransfer310(t,info,name,verify,tip)
 };
 reads398.set(key,run());
 try{return await reads398.get(key)}finally{reads398.delete(key)}
}
async function finishTransfer310(t,info,name,verify,report){
   const find=()=>state.files.find(x=>x.sha===info.sha&&x.size===info.size&&x.peerId===t.id);
   let item=find(),start=Date.now(),last=0;
   while(!item&&info.transfer&&Date.now()-start<Math.max(90000,info.size/65536*1000)){
     const err=verify().refErrors398?.[info.transfer];if(err)throw Error(err);
     await new Promise(r=>setTimeout(r,350));await update(true);
     item=find();
     const n=lookup(t.id)?.progress398?.[info.transfer]||0;
     if(n>last){last=n;start=Date.now();report('正在取回 '+name+' · '+Math.floor(n/info.size*100)+'%')}
   }
   if(!item)throw Error('TIMEOUT');
   const raw=await api({op:'file',id:item.id});
   if(raw.byteLength!==info.size||await digest3(raw)!==info.sha)throw Error('BAD_FILE');
   verify();return new File([raw],name,{type:mime3(name)})
}
async function attachment39(t,target,inline=false){
 if(!t)throw Error('REF_CHAT');
 if(!t.id&&!state.pocket)return ref391(t,target,{inline,manual:!inline});
 const name=relative39(target).split('/').pop();
 if(!inline&&direct398(t))return request398(t,target);
 if(!lookup(t.id)?.peer?.grant)throw Error('OFFLINE');
 const files=outputList(t).filter(f=>!f.summary&&f.name===name);
 if(files.length>1)throw Error('REF_DUPLICATE');
 if(!files.length&&t.id&&!lookup(t.id)?.peer?.supportsRefs398&&lookup(t.id)?.peer?.index392?.mode==='control')throw Error('REF_OLD');
 if(!files.length||inline&&files[0].size>12582912)throw Error('NO_SHARE');
 let [f]=await collectParts(files);return localFile3(f)
}
function document398(d,blob,name){
 const frame=el('iframe','lesson398');
 frame.title=name;frame.setAttribute('sandbox','allow-scripts');
 frame.referrerPolicy='no-referrer';
 const status=dim('正在打开…');
 modal.classList.add('document398');
 clean.push(()=>{modal.classList.remove('document398');frame.remove()});
 const ready=async()=>{
   try{
     const html=await blob.text();
     if(!frame.isConnected)return;
     const channel=new MessageChannel();
     channel.port1.onmessage=()=>{status.remove();channel.port1.close()};
     clean.push(()=>channel.port1.close());
     frame.contentWindow.postMessage({html},'*',[channel.port2])
   }catch{status.textContent='无法预览，请保存原件。'}
 };
 frame.addEventListener('load',ready,{once:true});
 const timer=setTimeout(()=>{if(status.isConnected)status.textContent='预览未响应，可保存原件。'},16000);
 clean.push(()=>clearTimeout(timer));
 frame.src='/viewer398.html';d.append(status,frame)
}
function media398(d,f,name){
 const ext=name.split('.').pop().toLowerCase(),video=/^(mp4|webm|m4v|mov)$/.test(ext);
 const player=el(video?'video':'audio','player391');
 player.controls=true;player.playsInline=true;player.preload='metadata';
 const type=({mp3:'audio/mpeg',m4v:'video/mp4',m4a:'audio/mp4',mov:'video/quicktime'})[ext]||((video?'video/':'audio/')+ext);
 const url=URL.createObjectURL(f.slice(0,f.size,type));
 player.onerror=()=>player.replaceWith(dim('此设备无法播放，可以保存原件。'));
 player.src=url;d.append(player);
 clean.push(()=>{player.onerror=null;player.pause();player.removeAttribute('src');player.load();URL.revokeObjectURL(url)})
}
function published398(t,f){
 if(can311(f.name.split('.').at(-1)))return preview311;
 const ext=f.name.split('.').pop().toLowerCase();
 return /\.(?:html?|mp4|webm|mov|m4v|mp3|wav|ogg|m4a)$/i.test(f.name)?(/^(html?)$/.test(ext)?document398:media398):null
}
const reasons391={
 REF_CHANGED:'这份文件刚刚发生了变化，请重新打开。',REF_MISSING:'这个位置已经没有该文件。',REF_PROJECT:'找不到项目目录，无法定位相对路径。',
 REF_PERMISSION:'Windows 拒绝了读取请求。',REF_IO:'读取中断，请检查硬盘连接。',
 REF_CHAT:'请重新打开原对话，再点这个文件。',REF_UNLISTED:'当前消息里找不到这条链接，请重新打开对话。',
 REF_LOCAL_ONLY:'这里只能打开本机磁盘上的文件。',REF_DRIVE:'这个磁盘未连接。',REF_LINK:'这是一个重定向路径，请用实际位置打开。',
 REF_PRIVATE:'这是受保护的应用数据或凭据文件。',REF_FOLDER:'这个地址指向文件夹。',REF_FORMAT:'当前播放器不支持这种格式。',
 REF_DUPLICATE:'有几份同名文件，请在对话成果里选择版本。',NO_SHARE:'这台设备只能取已发布的版本。请在来源电脑的「对话成果」里发布这份文件。',
 REF_OLD:'来源电脑还不支持直接取文件。更新电脑端 Mesh 后重试，或先在电脑上发布这份文件。',
 NO_RECEIVE:'请在这台设备上允许接收文件。',TIMEOUT:'文件还没传到。请检查来源电脑的连接后重试。',
 NETWORK:'工作台连接中断，请重新打开。',REF_CLICK:'点文件名打开。'
};
function why391(e){return reasons391[e.message]||errors[e.message]||'读取失败，请重试。'}
function reveal391(t,target){
 return btn('在文件夹中显示',async()=>{try{await ref391(t,target,{mode:'reveal'})}catch(e){tip(why391(e))}},'link')
}
async function player391(t,target,name,label){
 const info=await ref391(t,target,{mode:'play'});
 panel(label,d=>{
   let player=el(info.mime.startsWith('video')?'video':'audio','player391');
   const status=dim(name+' · '+size(info.size));
   player.controls=true;player.playsInline=true;player.preload='metadata';player.setAttribute('aria-label',label);
   let open=true;
   player.onerror=async()=>{
     if(!open)return;
     try{
       await ref391(t,target,{mode:'info'});
       if(open)status.textContent='这段媒体无法播放。可以在文件夹中找到原件。'
     }catch(e){if(open)status.textContent=why391(e)}
   };
   const save=btn('另存副本',()=>{
     const download=el('a');download.href=player.src;download.download=name;download.click()
   });
   d.append(player,status,row(save,reveal391(t,target),btn('复制路径',()=>copy39(relative39(target)),'link')));
   clean.push(()=>{
     open=false;player.onerror=null;player.pause();player.removeAttribute('src');player.load();
     api({op:'reference39',release:info.key}).catch(()=>{})
   });
   player.src='/media391/'+info.key;
   player.play().catch(()=>{})
 })
}
function inline391(t,path){
 if(!t||t.refPage)return false;
 if(t.id||state.pocket)return !direct398(t);
 if(!/^(?:[a-z]:|\/|file:)/i.test(path))return !path.split('/').includes('..');
 const root=t.chat?.execution?.cwd?.replaceAll('\\','/').replace(/\/+$/,'');
 const full=path.replace(/^file:\/\/\//i,'').replace(/^\/([A-Za-z]:)/,'$1');
 return !!root&&!full.split('/').includes('..')&&full.toLowerCase().startsWith(root.toLowerCase()+'/')
}
function fileLink39(link,t,target,photo){
 const path=relative39(target),name=path.split('/').at(-1),label=link.textContent.trim()||name;
 const ext=(name.split('.').at(-1)||'').toLowerCase();
 const pic=/^(png|jpe?g|gif|avif|webp|bmp)$/.test(ext),media=/^(mp4|webm|m4v|mov|mp3|wav|ogg|m4a)$/.test(ext);
 const text=/^(md|markdown|txt|csv|jsonl?|tsv|log|py|js|ts|xml|html?|css|yml|yaml|srt|cmd|bat|ps1|sh|svg|ini|c|cpp|java|toml|rst|sql|rs|go|tex)$/.test(ext);
 const local=!!t&&!t.id&&!state.pocket;
 const title=el('span','',label);
 const launch=async()=>{
   try{
     if(local&&media)return await player391(t,target,name,label);
     if(local&&!pic&&!text&&!can311(ext)&&!/^(zip|7z|gz|docx|pptx|xlsx|pdf|apk)$/.test(ext)){
       let info=await ref391(t,target,{mode:'info'});
       return panel(label,d=>d.append(dim(name+' · '+size(info.size)),el('p','refPath39',path),reveal391(t,target),
         btn('复制路径',()=>copy39(path),'link'),btn(ext==='exe'?'保存安装包':'另存副本',async()=>save39(await attachment39(t,target),name))))
     }
     let f=await attachment39(t,target);
     if(ext==='exe')return panel(label,d=>d.append(dim(name+' · '+size(f.size)),btn('保存安装包',()=>save39(f,name),'primary')));
     if(!pic&&!text&&!media&&!can311(ext))return panel(label,d=>d.append(dim(name+' · '+size(f.size)),dim('这种文件还不能预览。'),btn('保存到设备',()=>save39(f,name),'primary')));
     panel(label,d=>{
       if(/^(html?|md|markdown)$/.test(ext)&&(local||direct398(t)&&lookup(t.id)?.peer?.pages310))return page310(d,f,name,t,target);
       if(can311(ext))preview311(d,f,name);
       else if(/^html?$/.test(ext))document398(d,f,name);
       else if(media)media398(d,f,name);
       else if(pic){
         let image=el('img','media');image.alt=label;image.src=URL.createObjectURL(f.slice(0,f.size,ext==='jpg'?'image/jpeg':'image/'+ext));
         image.onerror=()=>image.replaceWith(dim('无法预览这张图片，可以保存原件。'));
         clean.push(()=>URL.revokeObjectURL(image.src));d.append(image)
       }else{
         let box=el('div','reading');d.append(box);
         f.slice(0,250000).text().then(s=>box.append(ext==='md'?readable(s):s));
         if(f.size>250000)d.append(dim('这里只显示开头。'))
       }
       d.append(row(dim(size(f.size)),btn('保存到设备',()=>save39(f,name),'primary')));
       if(local)d.append(reveal391(t,target));
       if(local&&t.cid&&!t.refPage)d.append(btn('发布到对话成果',async()=>{
          let item=await part3(name,await f.arrayBuffer());
          await act({op:'publish',cid:t.cid,attachments:[item]},'已发布，共享这段对话的设备现在可以读取')
       },'link'))
     })
   }catch(e){
     panel(label,d=>{
       d.append(dim(why391(e)),el('p','refPath39',path),btn('复制路径',()=>copy39(path)));
       if(t?.cid&&getThread(t.id,t.cid)){
         const versions=outputList(getThread(t.id,t.cid)).filter(x=>!x.summary);
         if(versions.some(v=>v.name===name))d.append(btn('选择已发布的版本',()=>outputPage(t),'link'));
         if(['TIMEOUT','REF_CHANGED','REF_IO','OFFLINE','NETWORK','REF_MISSING'].includes(e.message))d.append(btn('再试一次',()=>{back();return launch()},'link'))
       }
     })
   }
 };
 const b=btn('',async()=>{b.setAttribute('aria-busy','true');try{await launch()}finally{b.removeAttribute('aria-busy')}},'file39');b.append(svg38(media?'play391':'doc39'),title);
 b.title=name;b.path398=target;
 if(ext.length<7&&label.toLowerCase().indexOf('.'+ext)<0)b.append(el('span','type39',ext.toUpperCase()));
 b.append(svg38(pic||text||media||can311(ext)?'open39':'arrow39'));
 link.replaceWith(b);
 if(pic&&photo&&!t?.indexOnly398&&inline391(t,path)){
   b.classList.add('picture39');b.dataset.preview='';
   b.show39=async()=>{
     if(!b.isConnected)return;
     try{
       const f=await attachment39(t,target,true);
       if(!b.isConnected)return;
       const image=el('img');image.alt=label;
       const url=URL.createObjectURL(f.slice(0,f.size,ext==='jpg'?'image/jpeg':'image/'+ext));image.src=url;
       try{await image.decode()}finally{URL.revokeObjectURL(url)}
       if(!b.isConnected)return;
       const list=b.closest('.messages3'),follow=list&&list.scrollHeight-list.scrollTop-list.clientHeight<88;
       b.prepend(image);b.classList.add('loaded39');if(follow)list.scrollTop=list.scrollHeight
     }catch(e){b.classList.remove('picture39');b.title=name+' · '+why391(e)}
   };
   requestAnimationFrame(()=>{if(b.isConnected)lazy39.observe(b)})
 }
}
const lazy39=new IntersectionObserver(entries=>{for(let e of entries)if(e.isIntersecting){lazy39.unobserve(e.target);e.target.show39?.()}},{rootMargin:'180px'});
const plainPath391=/^[ \t]*((?:file:\/\/\/|\/)?[a-zA-Z]:[\\/][^\x60<>"|\r\n]+\.[a-z0-9_]{1,16})[ \t]*\r?$/im;
function readable(text,t=null){
 const out=el('div','md3 prose39');
 if(text.length>600000){out.append(el('div','raw39',text));return out}
 const template=document.createElement('template');
 try{
   let source=text.replace(/\]\(file:\/\/\/(?=[a-z]:[\\/])/gi,'](').replace(/^([ \t]*)• +/gm,'$1- ').replace(/\]\(((?:[A-Za-z]:[\\/]|\/{0,2}[A-Za-z]:\/|\.{1,2}\/)[^\n()<>]+)\)/g,(_,path)=>'](<'+path.replaceAll('\\','/').replaceAll(' ','%20')+'>)');
   template.innerHTML=md39.render(source)
 }catch{out.append(el('div','raw39',text));return out}
 out.append(template.content);
 if(t)for(const code of out.querySelectorAll(':not(pre)>code')){
   if(code.closest('a,pre')||! /^(?:file:\/\/\/|\/)?[A-Za-z]:[\\/][^\r\n]+\.\w{1,12}$/i.test(code.textContent))continue;
   const target=code.textContent;code.textContent=relative39(target).split('/').pop();
   fileLink39(code,t,target,false)
 }
 for(const p of out.querySelectorAll('p')){
   if(t&&p.childNodes.length===1&&p.firstChild.nodeType===3&&plainPath391.test(p.textContent)){
     const parts=p.textContent.split('\n');
     p.replaceChildren();
     for(const [i,line] of parts.entries()){
       if(i)p.append('\n');
       const m=line.match(plainPath391);
       if(!m){p.append(line);continue}
       const span=el('span','',relative39(m[1]).split('/').pop());
       p.append(span);fileLink39(span,t,m[1],false)
     }
   }
   if(p.childNodes.length===1&&p.firstChild.tagName==='STRONG'&&p.textContent.length<64)p.replaceWith(el('h3','',p.textContent))
 }
 for(const item of out.querySelectorAll('a[data-target] [data-image]'))item.replaceWith(item.textContent);
 for(const link of out.querySelectorAll('[data-target]')){
   let dest=link.dataset.target;
   if(/^https:\/\//i.test(dest)){
     let x=el('a','web39',link.textContent||dest);x.href=dest;x.rel='noopener noreferrer';x.target='_blank';x.title=dest;link.replaceWith(x)
   }else if(!dest||dest.startsWith('#')||/^(?![A-Za-z]:[\\/])[a-z][+\w.-]*:|^\/\//i.test(dest))link.replaceWith(link.textContent||dest);
   else fileLink39(link,t,dest,link.hasAttribute('data-image'))
 }
 for(const table of out.querySelectorAll('table')){
   const wrap=el('div','scroll39');table.replaceWith(wrap);wrap.append(table)
 }
 codeBlocks3151(out);
 for(const ul of out.querySelectorAll('ul,ol')){
   if([...ul.children].every(li=>li.firstElementChild?.matches('.file39')&&li.innerText.trim()===li.firstElementChild.innerText.trim()))ul.classList.add('files39')
 }
 return out
}
function codeBlocks3151(out){
 for(const pre of out.querySelectorAll('pre')){
   const code=pre.querySelector('code'),language=code?.className.replace(/^language-/,'')||'代码',box=el('div','code39');
   const detected=code&&colour3151(code,language==='代码'?'':language);
   const b=action39('copy','复制代码',()=>copy39(pre.textContent));
   pre.replaceWith(box);box.append(el('div','head39',el('span','',detected==='VHDL'||language==='代码'&&detected?detected:language),b),pre)
 }
}
function rawLinks391(text,t){
 const raw=el('div','raw39',text);
 if(!t||!plainPath391.test(text)&&!/(?:\]\(\s*|\x60)(?:<?(?:file:\/\/\/|\/)?)[a-zA-Z]:[\\/]/.test(text))return raw;
 const rendered=readable(text,t);
 const links=[...rendered.querySelectorAll('.file39')];
 if(links.length)raw.append(el('div','rawFiles391',...links));
 return raw
}
function message39(r,t){
 let mine=r.role==='user';
 const box=el('section','utterance'+(mine?' mine':''));
 let head=el('div','who39',mine?null:icon36(t.agent),el('small','',mine?'你':t.agent),messageTime316(r.at),action39('copy','复制这条消息',()=>copy39(r.text)));
 const content=el('div','bodyText',mine?rawLinks391(r.text,t):readable(r.text,t));
 box.append(head,content);box.text39=r.text;box.role39=r.role;box.at316=r.at;
 if(mine&&r.text.length>650){
   box.classList.add('clamp39');
   const b=btn('展开全文',()=>{let short=box.classList.toggle('clamp39');b.textContent=short?'展开全文':'收起'},'link fold39');box.append(b)
 }
 return box
}
Object.assign(gl38,{
 pin394:'M9 3h6l-1 7 4 4v1H6v-1l4-4Z M12 15v6',
 link394:'M10 8l3-3a4.25 4.25 0 0 1 6 6l-3 3m-2 2-3 3a4.25 4.25 0 0 1-6-6l3-3m1 6 6-6',
 share394:'M9 9l8-4m-8 9 8 4M4 12a2.5 2.5 0 1 0 5 0 2.5 2.5 0 1 0-5 0m12-7a2.5 2.5 0 1 0 5 0 2.5 2.5 0 1 0-5 0m0 14a2.5 2.5 0 1 0 5 0 2.5 2.5 0 1 0-5 0',
 queue394:'M4 6h14M4 11h9M4 16h5m5 1h7m-3.5-3.5v7',
 edit394:'M4 15 16 3l5 5L9 20l-6 1ZM13 6l5 5',
 pc394:'M3 4h18v12H3zM8 20h8m-4-4v4',
 shield394:'M12 3 4 6v5q0 7 8 10 8-3 8-10V6ZM9 12l2 2 4-5',
 next394:'M9 6l6 6-6 6',menu394:'M4 7h5m4 0h7M9 4v6m-5 7h11m0-3v6m4-3h1',
 stop394:'M6 6h12v12H6z',sync394:'M20 10a8 8 0 0 0-14-3L4 9m0-5v5h5M4 14a8 8 0 0 0 14 3l2-2m-5 0h5v5'
});
function wait394(c){return c.running&&(c.execution?.writerWait394??/^原窗口仍在使用|^原窗口的模型/.test(c.stream||''))}
function pending394(c){return c.running&&!c.execution?.consumed394&&(c.execution?.queued394??/^已交给 Codex，正在等/.test(c.stream||''))}
function phase394(c){
 const x=c.execution||{};
 if(x.stopping)return '正在停止';
 if(wait394(c))return '等待接手';
 if(pending394(c))return '已排队';
 if(x.consumed394)return '原客户端执行中';
 if(x.inbox395)return x.inbox395.kind==='permission'?'等待批准':'等待回答';
 return x.inFlight||c.stream?'生成中':'正在连接'
}
function group394(host,title,items){
 const ready=items.filter(i=>i?.[0]);if(!ready.length)return;
 const box=el('section','options394');
 if(title)box.append(el('h3','',title));
 for(const [b,icon,label,hint='',next=true] of ready){
   const name=label||b.textContent;
   b.className='action394'+(b.classList.contains('danger')?' risk394':'');
   b.replaceChildren(svg38(icon),el('span','label394',name));
   if(hint)b.append(el('span','value394',hint));
   if(next)b.append(svg38('next394'));
   box.append(b)
 }
 host.append(box)
}
function options394(t,d){
 const c=t.chat,live=el('div'),menu=el('div','menu394');
 liveTools34(live,t);
 const buttons=new Map([...live.querySelectorAll('button')].map(b=>[b.textContent,b]));
 const take=(name,...args)=>{let b=buttons.get(name);buttons.delete(name);return [b,...args]};
 const pin=btn(book.stars.includes(t.key)?'取消置顶':'置顶',async()=>{
   book.stars=book.stars.includes(t.key)?book.stars.filter(k=>k!==t.key):[t.key,...book.stars];await saveBook();close();render()
 });
 const run=[];
 if(c.running&&!c.execution?.stopping){
   run.push(take('排到下一轮','queue394'));
   if(!wait394(c)&&!pending394(c))run.push(take('停止并改指令','edit394'))
 }
 const mode=['原生权限','完整执行','项目模式','按请求确认'].find(k=>buttons.has(k));
 group394(menu,'本轮',run);
 group394(menu,'协作',[
   [btn('解释一次',()=>pairWeb315(false,t)),'doc39'],[btn('来回评审',()=>reviewStart315(t)),'link394'],
   !t.id&&[btn('网页交接记录',()=>browse3102('',t.cid)),'doc39'],
   [btn('转交或同发',()=>fromThread31(t)),'send'],[btn('连接对话',()=>linkEditor(t)),'link394'],
   !t.id&&[btn('共享',()=>share(c.id)),'share394','共享对话']
 ]);
 const chat=[[pin,'pin394',null,'',false],take('原始消息','doc39'),take('原客户端','pc394'),take(mode,'shield394','执行权限',mode)];
 for(const [name,b]of buttons){
   if(b.matches('.primary,.danger')||['立即介入','更改位置','本步结束时介入','排到下一轮','停止并改指令'].includes(name))continue;
   chat.push([b,'menu394'])
 }
 if(!t.id)chat.push([btn('更多设置',()=>threadTools(t)),'menu394']);
 group394(menu,'对话',chat);
 const meta=meta394(t),work=c.execution?.cwd||meta?.work394||meta?.path;
 if(work&&meta?.project&&(meta.original395&&meta.original395!==work||meta.project!==work.split(/[\\/]/).filter(Boolean).pop())){
   const line=el('details','where394',el('summary','','项目和工作目录'),el('p','','项目　'+meta.project),el('p','','工作目录　'+work));
   if(meta.original395&&meta.original395!==work)line.append(el('p','','原目录　'+meta.original395));
   menu.append(line)
 }
 if(c.running&&c.execution?.actions?.length)menu.append(el('details','where394',el('summary','','本轮动态'),...c.execution.actions.map(a=>el('p','',a))));
 d.append(menu)
}
function head39(t,nav,top,tools,old){
 const c=t.chat;
 const more=()=>panel('对话选项',d=>options394(getThread(t.id,t.cid)||t,d));
 const out=action39('files39','对话成果',()=>outputPage(t),'out39');
 out.append(el('span','','成果'));
 nav.append(action39('back','返回',()=>viewTo(lastView)),top,out,action39('send','转交或同发',()=>fromThread31(t),'send39'),action39('dots','对话选项',more,'moreButton39'));
 tools.append(btn('问 Mesh',()=>pilot317.open(t),'link'));
 const actions=el('div');liveTools34(actions,t);
 for(const b of [...actions.children]){
   if(c.running&&!b.matches('button'))continue;
   if(c.execution?.inbox395&&b.textContent==='立即介入')continue;
   if(c.running&&b.matches('.danger')){
     if(wait394(c))b.textContent='取消等待';
     else if(pending394(c))b.textContent='撤回排队';
     else if(c.execution?.consumed394)b.textContent='请求停止';
     if(c.execution?.stopping)continue
   }
   if(!b.matches('button')||b.matches('.primary,.danger')||['立即介入','更改位置','本步结束时介入'].includes(b.textContent))tools.append(b)
 }
 if(!t.id){
   const last=ledger3102.find(j=>j.chat===t.cid&&j.phase!=='closed');
   if(last)tools.append(btn(last.site+' · '+status3102(last),()=>browse3102('',t.cid),'link'))
 }
 if(old)tools.scrollLeft=old.scrollLeft
}
function fit39(){
 if(main.dataset.mode!=='thread')return;
 let bar=$('#tabs'),blocked=getComputedStyle(bar).position==='fixed'?bar.getBoundingClientRect().height:0;
 main.style.setProperty('--bar39',(main.getBoundingClientRect().top+scrollY+blocked)+'px')
}
addEventListener('resize',fit39);
addEventListener('DOMContentLoaded',()=>{
 if(!app38)return;
 app38.addEventListener('message',e=>{
   if(!['normal39','full39','max39'].includes(e.data))return;
   const full=e.data==='full39',b=$('[data-win=full]');
   glyph38(b,full?'exitfull':'full',full?'退出全屏':'全屏 F11');b.title=full?'退出全屏 Esc':'全屏 F11';
   root38.classList.toggle('full39',full);root38.classList.toggle('sizing39',e.data==='normal39');
   fit39()
 });
 addEventListener('keydown',e=>{
   if(e.key==='F11'||(e.key==='Escape'&&root38.classList.contains('full39')&&!modal.open&&!menu38&&!document.querySelector('dialog[open]'))){
     e.preventDefault();if(!e.repeat)app38.postMessage('full')
   }
 },true);
 for(let i=10;i<=17;i++){
   const edge=el('div','edge39 e'+i);
   edge.onpointerdown=e=>{if(e.button===0){e.preventDefault();app38.postMessage('size:'+i)}};
   document.body.append(edge)
 }
});

function links398(t){
 if(t.id&&!direct398(t))return [];
 const seen=new Map();
 for(const r of [...t.chat.rows].reverse()){
   if(!/\]\(|[a-zA-Z]:[\\\\/]/.test(r.text))continue;
   const source={...t,indexOnly398:true};
   const view=r.role==='user'?rawLinks391(r.text,source):readable(r.text,source);
   for(const b of view.querySelectorAll('.file39')){
     const path=relative39(b.path398);
     if(!path||seen.has(path))continue;
     b.title=path;
     seen.set(path,b)
   }
 }
 return [...seen.values()]
}

// Assets exist only for this dialog. Ask the source again for every uncached range.
Object.assign(reasons391,{PAGE_LIMIT310:'引用的文件太多，请拆分网页。',REVIEW_SIZE399:'材料超出单次提交量，请分批发送。'});
const kinds310={html:'text/html',htm:'text/html',md:'text/markdown',png:'image/png',jpg:'image/jpeg',jpeg:'image/jpeg',gif:'image/gif',svg:'image/svg+xml',webp:'image/webp',avif:'image/avif',bmp:'image/bmp',mp4:'video/mp4',webm:'video/webm',mp3:'audio/mpeg',wav:'audio/wav',ogg:'audio/ogg',m4a:'audio/mp4',woff:'font/woff',woff2:'font/woff2',ttf:'font/ttf',json:'application/json',css:'text/css',js:'text/javascript',mjs:'text/javascript',pdf:'application/pdf'};
function page310(d,original,name,t,target){
 const grant=t.id?lookup(t.id)?.peer?.grant:'';
 let active=true,view=0,ticket='',graph,frame,port,timer,painted=0;
 const status=dim('正在查找随页文件…'),controls=el('div','tools310'),tray=el('div','tray310');
 const stack=[],known=new Map(),cache=new Map(),requests=[];
 let working=false,weight=0;
 const ext=p=>p.split('.').pop().toLowerCase();
 const valid=()=>active&&(!t.id||grant&&grant===lookup(t.id)?.peer?.grant&&direct398(t));
 const call=async options=>{
   if(!valid())throw Error('REVOKED');
   const data={cid:t.cid,target,refPage:t.refPage,manual:true,bundle310:{ticket,...options}};
   const result=t.id?await api({op:'resource310',to:t.id,data}):await ref391(t,target,data);
   if(!valid())throw Error('REVOKED');return result
 };
 function release(){
   port?.close();frame?.remove();clearTimeout(timer);tray.replaceChildren();view++
 }
 modal.classList.add('document398');
 d.append(tray,status,controls);
 clean.push(()=>{
   if(ticket&&valid())call({mode:'close'}).catch(()=>{});
   active=false;release();cache.clear();modal.classList.remove('document398')
 });
 const monitor=setInterval(()=>{if(active&&!valid()){release();cache.clear();status.textContent='连接已结束，请重新打开。';controls.remove();clearInterval(monitor);active=false}},800);
 clean.push(()=>clearInterval(monitor));
 function announce(){
   if(!valid())return;
   const gaps=graph.missing.length+graph.excluded.length;
   status.textContent='已取 '+painted+' 项'+(gaps?' · '+gaps+' 项未随页提供':'');
 }
 async function pump(){
   if(working)return;working=true;
   try{
     while(active&&requests.length){
       const batch=requests.splice(0,10);
       try{
         const pieces=await call({mode:'get',items:batch.map(x=>({path:x.path,level:x.level,offset:x.offset}))});
         if(!pieces?.length)throw Error('BAD_FILE');
         for(let i=0;i<batch.length;i++){
            const q=batch[i],r=pieces[i];
            if(!r){requests.unshift(q);continue}
            const bytes=from64(r.body);
            ensure3(r.path===q.path&&r.offset===q.offset&&r.size>=q.offset+bytes.length&&(q.total==null||q.total===r.size)&&r.sha===await digest3(bytes),'BAD_FILE');
            q.total=r.size;q.offset+=bytes.length;q.parts.push(bytes);
            if(q.offset<r.size){ensure3(bytes.length>0,'BAD_FILE');requests.push(q);continue}
            const data=new Blob(q.parts,{type:r.mime||kinds310[ext(q.path)]||'application/octet-stream'});
            painted++;announce();q.ok(data);
            weight+=data.size;
            while(weight>48*MB&&cache.size>1){const key=cache.keys().next().value;const victim=cache.get(key);cache.delete(key);victim.then(v=>{weight-=v.size},()=>{});break}
         }
       }catch(e){
         for(const q of batch)q.no(e);
         for(let i=requests.length-1;i>=0;i--)if(batch.includes(requests[i]))requests.splice(i,1);
         if(active)status.textContent=why391(e)
       }
     }
   }finally{working=false}
 }
 function read(path,level='raw'){
   ensure3(valid()&&known.has(path),'REF_UNLISTED');
   if(path===graph.entry)return Promise.resolve(original);
   const key=JSON.stringify([path,level]);
   if(!cache.has(key)){
     cache.set(key,new Promise((ok,no)=>{
       const q={ok,no,path,level,offset:0,parts:[]};
       if(level==='thumb')requests.push(q);else requests.unshift(q);
       if(!working)setTimeout(pump,22)
     }).catch(e=>{cache.delete(key);throw e}))
   }
   return cache.get(key)
 }
 async function show(path,anchor='',push=true){
    if(!known.has(path)||!valid())return;
    release();const here=view;
    if(push)stack.push([path,anchor]);prev.hidden=stack.length<2;
    status.textContent='正在打开 '+path.split('/').pop()+'…';
    const blob=await read(path);
    if(view!==here||!valid())return;
    if(known.size===1&&!graph.missing.length&&!graph.excluded.length){
      if(/^m/i.test(ext(path))){
        const raw=await blob.text();if(view!==here||!valid())return;
        tray.append(readable(raw));announce();return
      }
      document398(tray,blob,path);announce();return
    }
    if(/^(png|jpe?g|avif|gif|webp|bmp)$/i.test(ext(path))){
      const pic=el('img','media');pic.alt=path;pic.src=URL.createObjectURL(blob);
      clean.push(()=>URL.revokeObjectURL(pic.src));tray.append(pic);announce();return
    }
    if(can311(ext(path)))return preview311(tray,blob,path);
    if(!/^(html?|md|markdown)$/i.test(ext(path))){
      if(/^(txt|csv|json|css|js|tsv|xml|svg)$/i.test(ext(path))){
        const text=await blob.text();if(view===here&&valid())tray.append(el('pre','reading',text))
      }else tray.append(btn('保存 '+path.split('/').pop(),()=>save39(blob,path.split('/').pop())));
      announce();return
    }
    let html=await blob.text();
    if(view!==here||!valid())return;
    if(/^m/i.test(ext(path))){
      const md=window.markdownit({html:false,linkify:false,typographer:false});
      html='<!doctype html><meta charset="utf-8"><style>body{font:16px/1.8 system-ui;margin:20px auto;max-width:68ch;padding:0 1em;overflow-wrap:anywhere}img{max-width:100%}pre,table{overflow:auto;display:block}a{color:#425abe}@media(prefers-color-scheme:dark){body{background:#1b1d27;color:#eee}a{color:#bbc6ff}}</style>'+md.render(html)
    }
    frame=el('iframe','lesson398');frame.title=path;frame.setAttribute('sandbox','allow-scripts');frame.referrerPolicy='no-referrer';
    frame.addEventListener('load',()=>{
      if(view!==here||!valid())return;
      const pipe=new MessageChannel(),p=port=pipe.port1;
      p.onmessage=async({data:m})=>{
        if(view!==here||!valid())return;
        if(m==='shown'){clearTimeout(timer);announce();return}
        if(m.failed){status.textContent='页面无法显示，可以下载离线包。';return}
        if(m.missing){status.textContent='未载入 · '+String(m.missing).slice(0,120);return}
        try{
          if(m.open&&known.has(m.open))return await show(m.open,m.anchor);
          if(!known.has(m.path)||!['thumb','view','raw'].includes(m.level))return;
          const blob=await read(m.path,m.level);
          if(view===here&&valid())p.postMessage({id:m.id,blob})
        }catch(e){if(view===here){p.postMessage({id:m.id,error:e.message});status.textContent=why391(e)}}
      };
      frame.contentWindow.postMessage({html,page:path,anchor,paths:[...known.keys()]},'*',[pipe.port2])
    },{once:true});
    timer=setTimeout(()=>{if(valid()&&here===view)status.textContent='页面还在加载，可保存离线包。'},25000);
    frame.src='/viewer398.html';tray.append(frame)
 }
 const prev=btn('返回页面',()=>{stack.pop();return show(...stack.at(-1),false)},'link');
 const originalButton=btn('保存原件',async()=>{const path=stack.at(-1)?.[0]||name;await save39(await read(path),path.split('/').pop())},'link');
 async function download(){
   try{
     status.textContent='正在整理原件…';
     const result=await call({mode:'zip'});
     let filename=name.replace(/\.[^.]+$/,'').slice(0,64)+'-offline.zip',blob=result;
     if(t.id){
        filename=result.name;ensure3(/-offline\.zip$/i.test(filename),'BAD_FILE');
        blob=await finishTransfer310(t,result,filename,()=>{ensure3(valid(),'REVOKED');return lookup(t.id)?.peer},s=>status.textContent=s)
     }
     if(valid()){await save39(blob,filename);status.textContent='解压后打开 '+graph.entry}
   }catch(e){status.textContent=why391(e)}
 }
 async function review(){
    try{
      status.textContent='正在整理图版和正文…';
      const list=await call({mode:'review'}),files=[];
      for(const f of list){
         const data=new Uint8Array(f.size);let offset=0;
         while(offset<f.size){
            const piece=await call({mode:'material',path:f.path,offset}),bytes=from64(piece.body);
            ensure3(bytes.length&&piece.sha===await digest3(bytes),'BAD_FILE');
            data.set(bytes,offset);offset+=bytes.length
         }
         files.push(await part3(f.path,data,f.sha))
      }
      if(!valid())return;
      const text='请按 Mesh-Index.txt 中的路径和图号逐项审阅正文及图版。请指出具体问题和修改建议，标明缺失或无法核实的部分。';
      const info=td3.decode(from64(files[0].body)).split('\n=====')[0];
      panel('交给网页 AI',box=>{
        box.append(dim(files.length+' 个附件 · 图版使用预览尺寸'),el('pre','legend310',info));
        const choices=freshTargets397();
        if(!choices.length)box.append(dim('请先在来源电脑连接官网对话。'));
        for(const x of choices)box.append(listItem(x.icon,x.r.site+' · 新对话',place(x.id),()=>sendRoute34(x.r,x.id,files,text,{fresh397:true})));
        box.append(btn('选择已有对话',()=>assign({items:files,text}),'link'))
      })
    }catch(e){status.textContent=why391(e)}
 }
 async function start(){
   const sha=await digest3(await original.arrayBuffer());
   graph=await call({mode:'index',sha});ticket=graph.ticket;
   ensure3(graph.sha===sha&&graph.entry===name,'REF_CHANGED');
   for(const item of graph.files)known.set(item.path,item);
   const summary=btn('随页文件 '+(known.size-1),()=>panel('随页文件',box=>{
      box.append(dim('解压后打开 '+graph.entry+' · '+size(graph.size)));
      for(const [label,paths] of [['未找到',graph.missing],['未附带',graph.excluded]])if(paths.length)box.append(el('strong','',label),el('p','refPath39',paths.join('、')));
      for(const f of graph.files)box.append(el('div','path310',el('span','',f.path),dim(size(f.size))))
   }),'link');
   controls.append(prev,summary,originalButton,btn('离线包',download),btn('交给网页 AI',review,'primary'));
   await show(name)
 }
 start().catch(e=>{
    if(!active)return;
    release();status.textContent=why391(e);
    controls.replaceChildren(btn('保存原件',()=>save39(original,name)));
    if(!ticket&&valid()){
       if(/\.html?$/i.test(name))document398(tray,original,name);
       else original.text().then(s=>{if(valid())tray.append(readable(s))})
    }
 })
}

// Small HDL fragments occur often in lecture notes. Match expressions and
// attributes even without a surrounding entity. Never auto-detect these
// grammars in explicitly labelled text or in diagrams.
if(window.hljs){
 const words3211=(scope,words)=>({scope,match:new RegExp('\\b(?:'+words.split(' ').join('|')+')\\b')});
 const line3211={scope:'comment',begin:/--/,end:/$/};
 const op3211={scope:'operator',match:/<=|>=|:=|=>|\/=|\*\*|<>|[&+\-*\/=<>]/};
 const name3211={scope:'variable',match:/\b[a-zA-Z_]\w*/};
 hljs.registerLanguage('vhdl',h=>({
  name:'VHDL',aliases:['vhd','vhdl-93','vhdl-2008','vhdl-2019'],case_insensitive:true,
  contains:[
   line3211,h.C_BLOCK_COMMENT_MODE,
   {scope:'string',match:/'(?:[^'\r\n]|'')'|(?:\d*(?:[su]?[box]|d))?"(?:""|[^"\r\n])*"/},
   {scope:'symbol',match:/'[a-z]\w*/},
   {scope:'number',match:/\b\d[\d_]*(?:#[a-f\d_]+(?:\.[a-f\d_]+)?#|\.\d[\d_]*)?(?:e[+-]?\d[\d_]*)?\b/},
   {scope:'variable',match:/\\[^\r\n\\]+\\/},
   words3211('keyword','abs access after alias all and architecture array assert assume assume_guarantee attribute begin block body buffer bus case component configuration constant context cover default disconnect downto else elsif end entity exit fairness file for force function generate generic group guarded if impure in inertial inout is label library linkage literal loop map mod nand new next nor not null of on open or others out package parameter port postponed procedure process property protected pure range record register reject release rem report restrict restrict_guarantee return rol ror select sequence severity shared signal sla sll sra srl strong subtype then to transport type unaffected units until use variable view vmode vprop vunit wait when while with xnor xor'),
   words3211('type','bit bit_vector boolean boolean_vector character integer integer_vector natural positive real real_vector string time time_vector std_logic std_logic_vector std_ulogic std_ulogic_vector signed unsigned unresolved_signed unresolved_unsigned sfixed ufixed line text severity_level delay_length ieee work std std_logic_1164 numeric_std math_real textio'),
   words3211('built_in','rising_edge falling_edge to_integer to_unsigned to_signed to_stdlogicvector resize shift_left shift_right rotate_left rotate_right conv_integer conv_std_logic_vector conv_signed conv_unsigned std_match is_x now'),
   words3211('literal','true false note warning error failure fs ps ns us ms sec min hr'),
   op3211,name3211
  ]
 }));
 hljs.registerLanguage('verilog',h=>({
  name:'Verilog',aliases:['v','vh','sv','svh','systemverilog'],
  contains:[h.C_LINE_COMMENT_MODE,h.C_BLOCK_COMMENT_MODE,h.QUOTE_STRING_MODE,
   {scope:'meta',match:/\x60\w+/},{scope:'built_in',match:/\$\w+/},
   {scope:'number',match:/(?:\d[\d_]*)?'[sS]?[bodhBODH][a-fA-F\d_xXzZ?]+|'[01xXzZ]|\b\d[\d_]*(?:\.\d[\d_]*)?\b/},
   words3211('keyword','module endmodule parameter localparam assign always always_ff always_comb always_latch initial begin end posedge negedge if else for while repeat case casex casez endcase default function endfunction task endtask generate endgenerate genvar input output inout typedef enum interface endinterface package endpackage import or and nand nor xor xnor not buf'),
   words3211('type','wire reg logic signed unsigned integer real bit time int shortint longint byte struct string'),
   op3211,{scope:'operator',match:/[|~^!@%?]/},name3211]
 }));
 hljs.registerLanguage('asm',h=>({
  name:'Assembly',case_insensitive:true,
  contains:[{scope:'comment',begin:/;/,end:/$/},h.C_LINE_COMMENT_MODE,h.QUOTE_STRING_MODE,
   {scope:'title',match:/\b\w+(?=:)/},words3211('keyword','load store mov move push pop in out add sub mul div adc sbc inc dec and or xor not cmp test jmp jump jz jnz jge jle jg jl je jne call ret nop halt hlt shl shr rol ror lea ldr str ldi st br beq bne'),
   {scope:'number',match:/\b(?:0x[\da-f]+|\d[\da-f]*h|\d+)\b/},name3211]
 }));
}
// Only tokens are decorated. The original text remains the source for copy and save.
function colour3151(node,tag){
 const text=node.textContent;
 if(!window.hljs||!text||text.length>180000)return;
 try{
   const k=String(tag).trim().toLowerCase();
   const aliases={rs:'rust',jsx:'javascript',tsx:'typescript',vue:'xml',cs:'csharp','c#':'csharp','c++':'cpp',cxx:'cpp',hpp:'cpp',h:'c',ps1:'powershell',cmd:'dos',bat:'dos',kt:'kotlin',tex:'latex',jsonl:'json',ipynb:'json',jl:'julia',mdx:'markdown',m:'matlab'};
   let lang=Object.hasOwn(aliases,k)?aliases[k]:k;
   if(!lang&&text.length<30000){
     if(/\b(?:library\s+ieee\s*;|use\s+ieee\.|architecture\s+\w+\s+of\s+\w+\s+is\b|end\s+process\s*;|(?:rising|falling)_edge\s*\(|(?:signal|variable)\s+\w+\s*:\s*std_(?:u)?logic\b)/i.test(text))lang='vhdl';
     else if(/\b(?:fn \w+\(|impl \w+|if let |let mut |use \w+::)/.test(text))lang='rust';
     else if(/(?:[{};=]|^#!|^\s*(?:import|from|def|function|SELECT|class|const|return)\s)/mi.test(text)){
       const guess=hljs.highlightAuto(text.slice(0,2500),['python','javascript','typescript','java','cpp','go','json','bash','sql','rust','css']);
       if(guess.relevance>=3)lang=guess.language
     }
   }
   if(!lang||!hljs.getLanguage(lang)||['plaintext','text','txt'].includes(lang))return;
   const result=hljs.highlight(text,{language:lang,ignoreIllegals:true});
   const t=document.createElement('template');t.innerHTML=result.value.replace(/\r/g,'&#13;');
   if(t.content.textContent!==text||t.content.querySelector(':not(span)'))return;
   node.classList.add('syntax3151');
   if(['VHDL','Verilog','Assembly'].includes(hljs.getLanguage(lang).name))node.classList.add('hdl3211');
   node.replaceChildren(t.content);
   return hljs.getLanguage(lang).name
 }catch{return}
}
