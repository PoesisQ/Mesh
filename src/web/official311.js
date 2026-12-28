'use strict';
// The official reader is separate from delivery routes. No dispatch is made here.
const readReasons311={OFFLINE:'电脑已离线',REVOKED:'这台设备未获官网阅读权限',BROWSER311:'在电脑上打开官网，并检查 Mesh 扩展。',PROFILE311:'请先在对应浏览器中打开这段对话，再刷新列表。',EMPTY311:'页面暂时没有正文。请确认登录后再刷新。',EMPTY_INDEX311:'在电脑上打开一段官网对话后刷新。',SITE311:'官网页面未就绪，或已切换对话。',LIMIT311:'内容过长，暂时无法读取。',PERMISSION311:'请在官网允许 Mesh 扩展访问当前站点。',TIMEOUT:'读取超时，稍后可刷新。',WEB_URL:'请粘贴官网对话链接。',WEB_LINK:'请粘贴官网对话链接。',STALE:'内容已更新，请刷新。'};
const why311=e=>readReasons311[e.message]||'没读到正文，请刷新重试。';
const query311=(to,q)=>to?askNative34(to,'webRead311',q):api({op:'automation',cmd:'web311',...q});
const devices311=()=>[...(privateLocal()?[['',state.name||'本机']]:[]),...peers().filter(c=>c.peer.official311).map(c=>[c.id,c.name])];
function watch311(to,box){
 let alive=true;
 const ok=()=>alive&&box.isConnected&&(!to||lookup(to)?.peer?.official311);
 clean.push(()=>alive=false);
 if(to)refreshPanel=()=>{if(lookup(to)?.held321)return;if(!ok()&&alive){alive=false;box.replaceChildren(dim('电脑离线或已关闭官网阅读。'))}};
 return ok
}
async function waitWeb311(to,ticket,ok){
 for(let t=Date.now();ok()&&Date.now()-t<145000;){
   await new Promise(f=>setTimeout(f,to?800:550));
   if(!ok())return;
   const x=await query311(to,{mode:'check',ticket});
   if(!x.waiting){if(x.problem)throw Error(x.problem);return x.count}
 }
 if(ok())throw Error('TIMEOUT')
}
function shelf311(site='Gemini',preferred=device36){
 const opts=devices311();let to=opts.some(o=>o[0]===preferred)?preferred:opts[0]?.[0];
 panel('官网对话',d=>{
   if(!devices311().some(o=>o[0]===to)){d.append(dim('请让电脑上的 Mesh 保持联网。在电脑「连接」里点这台设备，打开「对话权限」中的官网阅读。'));return}
   const host=el('div','shelf311');d.append(host);
   const ok=watch311(to,host),status=dim('正在读取官网列表…'),list=div(),q=input('搜索标题，或粘贴对话链接'),top=row();
   let rows=[],total=0,tick=0;
   for(const s of ['Gemini','ChatGPT']){
      const b=btn(s,()=>{if(s!==site){site=s;load()}},'site311');b.dataset.site=s;top.append(b)
   }
   top.append(btn('刷新',()=>load(),'link'));
   if(opts.length>1){
     const pick=select(opts,to);pick.onchange=()=>shelf311(site,pick.value);top.append(pick)
   }
   const open=btn('读取链接',async()=>{
      try{
        const u=new URL(q.value.trim());if(u.username||u.password)throw Error('WEB_URL');
        const r=await query311(to,{mode:'lookup',url:u.origin+u.pathname});
        if(ok())readChat311(r,to)
      }catch(e){status.textContent=why311(e)}
   });open.hidden=true;
   q.onkeydown=e=>{if(e.key==='Enter'&&!open.hidden)open.click()};
   function paint(){
     const term=q.value.trim().toLowerCase();
     open.hidden=!term.startsWith('https://');
     list.replaceChildren();
     for(const r of rows.filter(r=>parsed3151(q.value)?address3151(r.url)===address3151(q.value):(r.title+' '+r.url).toLowerCase().includes(term))){
       const sub=[r.opened?'已打开':'',r.count?r.count+' 条':'',!r.online?'上次读取':''].filter(Boolean).join(' · ')||site;
       list.append(listItem('link',r.title,sub,()=>readChat311(r,to)))
     }
     if(rows.length<total)list.append(btn('更多对话',()=>load(true),'link'));
     if(!list.childNodes.length&&rows.length&&open.hidden)list.append(dim('列表里没找到，可以粘贴对话链接。'))
   }
   q.oninput=paint;host.append(top,q,open,status,list);
   async function load(append=false){
     const mark=++tick,valid=()=>ok()&&mark===tick;
     for(const b of top.querySelectorAll('[data-site]'))b.setAttribute('aria-pressed',String(b.dataset.site===site));
     if(!append){rows=[];q.value='';total=0;paint()}
     status.textContent='正在读取官网列表…';
     try{
       const fetchRows=async mode=>{
         const data=await query311(to,{mode,site,offset:append?rows.length:0});
         if(!valid())return;
         rows=append?rows.concat(data.rows):data.rows;total=data.total;paint();
         status.textContent=data.online?(data.tickets.length?'正在刷新…':total?'来自官网已打开的标签页和侧栏':'在电脑浏览器打开一段对话后刷新。'):readReasons311.BROWSER311;
         return data.tickets
       };
       const tickets=await fetchRows(append?'index':'refresh');
       if(tickets?.length){
         const results=await Promise.allSettled(tickets.map(t=>waitWeb311(to,t,valid)));
         if(!valid())return;
         await fetchRows('index');
         if(valid()&&results.every(x=>x.status==='rejected'))status.textContent=why311(results[0].reason)
       }
     }catch(e){if(valid())status.textContent=why311(e)}
   }
   load()
 })
}
function readChat311(r,to='',fromCase=null,restored=false){
 panel(r.title||r.site,d=>{
   modal.classList.add('wide31');
   const box=el('section','webChat3102');d.append(box);
   const ok=watch311(to,box),feed=el('section','webFeed3102'),status=dim('正在读取…'),nav=row(),ops=row();
   let loading=false,at=0,count=0,lastRows='',older=false;
   const refresh=btn('刷新',()=>{older=false;lastRows='';return updatePage()}),earlier=btn('读取更早',()=>updatePage(true),'link');
   ops.append(dim(r.site+' · 官网原文'),refresh,btn('打开官网',()=>launch(r),'link'));
   const endpoint={to313:to,official315:r,url:r.url};
   const dest=targetFor3151(endpoint);
   if((dest&&!dest.reason3151)||(!to&&privateLocal()&&!dest))ops.append(btn('继续对话',async()=>sendRoute34((await destination3151(endpoint)).r,to),'primary'));
   else if(!to&&privateLocal())ops.append(btn('启用发送',routes34,'link'));
   else ops.append(dim('仅可查看。发送权限由对方电脑设置。'));
   ops.append(btn('连接对话',()=>linkEditor({key:'official315/'+(to||'self')+'/'+r.id,site:r.site,name:r.title,url:r.url,to313:to,official315:r,existing:true}),'link'));
   const past=groups3102().find(x=>x.to===to&&x.r.id===r.id);
   if(past&&(past.data.length||past.r.read3102))ops.append(btn('交接记录',()=>webChat3102(past),'link'));
   if(!to)ops.append(btn('移除副本',()=>ask('移除 Mesh 中的副本？','官网内容保留。刷新列表时，官网可见的标题还会出现。','移除',async()=>{await query311(to,{mode:'forget',id:r.id});close()}),'link'));
   if(fromCase)box.append(dim('找到对应的回复后，点「选这条回复」。发送前还能修改。'));
   let cursor321;
   const reader=paged321('web/'+to+'/'+r.id,feed,ok,()=>cursor321,async()=>{try{await display(cursor321)}catch(e){status.textContent=why311(e)}});
   box.append(ops,status,nav,reader.wrap);
   if(to&&!fromCase)rememberLayer321({row:'web',id:to,info:{id:r.id,profile:r.profile,url:r.url,title:r.title,site:r.site}});
   function message311(m){
     const item=el('article','turn311 '+m.role,el('b','',m.role==='user'?'你':r.site,messageTime316(m.at)),m.role==='user'?userMath3111(m.text):text3102(m.text));
     item.record321=m;
     if(m.files?.length)item.append(dim(m.files.join(' · ')));
     if(m.role==='assistant'&&m.text&&fromCase)item.append(btn('选这条回复',async()=>{
       if(m.text.length<=8000)return returnPage(fromCase,[],m.text);
       return returnPage(fromCase,[await part3('官网回复.md',new TextEncoder().encode(m.text))],'请阅读附上的官网回复。')
     },'primary'));
     else if(m.role!=='user'&&m.text)item.append(btn('转交或同发',()=>assign({text:m.text}),'link'));
     return item
   }
   async function display(end,checking=false){
     const page=await join321(part=>query311(to,{mode:'page',id:r.id,end,at:end?at:undefined,...part}),'messages');
     if(!ok())return;
     const before=feed.scrollHeight,y=feed.scrollTop,wasAtEnd=before-y-feed.clientHeight<24;
     const rows=JSON.stringify(page.messages),same=!end&&!older&&lastRows===rows;
     const was=count;
     if(!end){if(!same)feed.replaceChildren();at=page.changed;count=page.count||0;lastRows=rows;older=false}
     else older=true;
     if(!same)feed.prepend(...page.messages.map(message311));
     if(end||!same)cursor321=page.earlier;
     nav.replaceChildren();
     if(page.earlier)nav.append(btn('查看前面的消息',async()=>{try{await display(page.earlier)}catch(e){status.textContent=why311(e)}}));
     if(r.online){earlier.textContent=page.partial?'读取更早':'检查更早消息';nav.append(earlier)}
     if(!page.messages.length)status.textContent='还没有读取过这段对话。';
     else status.textContent=[page.partial?'官网已载入 '+count+' 条':count+' 条',page.busy?'正在生成':'',new Date(page.changed*1000).toLocaleString('zh-CN')].filter(Boolean).join(' · ');
     if(checking&&count&&was===count&&!page.partial)status.textContent+=' · 本次没有读到更早消息';
     if(!same){
       feed.scrollTop=end||checking&&was?y+feed.scrollHeight-before:wasAtEnd?feed.scrollHeight:y;
       await reader.update()
     }
   }
   async function updatePage(deep=false,init=false){
     if(loading)return;
     loading=true;refresh.disabled=earlier.disabled=true;
     try{
       if(init)await display();
       if(!ok())return;
       if(init&&restored)return;
       if(init&&!r.online){status.textContent+=' · 浏览器离线';return}
       status.textContent=deep?'正在单独载入更早消息…':'正在读取官网…';
       const {ticket}=await query311(to,{mode:'read',id:r.id,deep});
       await waitWeb311(to,ticket,ok);
       if(ok()){
        r.online=true;
        if(older&&!deep){status.textContent='正在阅读历史 · 点刷新可查看最新消息';return}
        await display(undefined,deep)
       }
     }catch(e){if(ok())status.textContent=(count?'显示上次读取的副本。':'')+why311(e)}
     finally{loading=false;refresh.disabled=earlier.disabled=false}
   }
   updatePage(false,true)
 })
}
