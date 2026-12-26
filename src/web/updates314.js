'use strict';
const updates314=(()=>{
 const android=!!window.kiwiAndroid39;
 const progress=['checking','downloading','verifying','switching'];
 const ready=['available','retry','permission','space','staged','busy','deferred','idleReady'];
 const phrases={idle:'尚未检查',checking:'正在检查更新…',current:'已是最新版',available:'有新版本',offline:'暂时连不上更新服务',invalid:'更新包未通过校验，已保留当前版本',retry:'没有完成更新，可重新试一次',space:'空间不足，清理后再试',permission:'需要允许 Mesh 更新自己',downloading:'正在下载',verifying:'正在校验安装包',staged:'已准备好，重启后生效',switching:android?'正在安装，请留意系统提示':'正在重启 Mesh…',busy:'任务还在运行，结束后再点更新',unconfigured:'请先连接使用云端中转的电脑'};
 Object.assign(phrases,{deferred:'已准备好，任务结束后更新',idleReady:'已准备好，空闲时重启 Mesh',busy:'任务还在运行，可安排稍后更新',staged:'已下载，等待安装'});
 let info={phase:'idle',auto:true},paint,requesting=false,timer=0,lastTry=0,started=false,lastUse=Date.now();
 const pending=()=>!android&&['deferred','idleReady'].includes(info.phase);
 for(const name of ['pointerdown','keydown','wheel','input'])window.addEventListener(name,()=>{lastUse=Date.now()},{passive:true});
 const available=()=>ready.includes(info.phase);
 function decorate(){
   const b=document.getElementById('settings');
   b?.classList.toggle('new314',available());
   b?.setAttribute('aria-label',available()?'设置，有新版本':'设置');
   for(const x of document.querySelectorAll('.entry314 small'))x.textContent=available()?'更新到 '+info.release?.version:(info.current||'');
   paint?.()
 }
 function accept(result){
   info=result;decorate();clearTimeout(timer);
   if(!android&&['checking','downloading','verifying'].includes(info.phase)){
     timer=setTimeout(()=>query('status'),info.phase==='checking'?650:900)
   }
   if(pending()){
     const safe=()=>!!document.querySelector('.upgrade314')||(!modal.open&&!document.querySelector('input:focus,textarea:focus,[contenteditable=true]:focus')&&Date.now()-lastUse>15000);
     timer=setTimeout(()=>query(info.phase==='idleReady'&&safe()?'resume':'status'),2500)
   }
   if(!android&&info.phase==='switching'){blocked=true;app38?.postMessage?.('close')}
 }
 async function query(cmd,value){
   if(cmd==='check')lastTry=Date.now();
   if(android){window.kiwiAndroid39.updates(cmd,cmd==='auto'?(value?'on':'off'):info.release?.version||'');return}
   if(requesting)return;
   requesting=true;
   let result;
   try{result=await api({op:'upgrade314',cmd,value,version:info.release?.version})}
   catch{result={...info,phase:'offline'}}
   finally{requesting=false}
   accept(result)
 }
 function open(){
   panel('软件更新',d=>{
     const box=el('section','upgrade314'),ver=el('small'),status=el('h3'),note=dim(''),bar=el('progress'),actions=el('div','actions314');
     status.setAttribute('aria-live','polite');
     bar.setAttribute('aria-label','下载进度');
     const [a,label]=check('自动检查更新',info.auto);
     a.onchange=()=>query('auto',a.checked);
     const mainBtn=btn('检查更新',()=>{
       if(!available())return query('check');
       if(pending())return query('unschedule');
       if(!android&&(info.phase==='staged'||info.phase==='busy'))return query('schedule');
       return query('install',!android)
     },'primary');
     const checkBtn=btn('重新检查',()=>query('check'),'link');
     actions.append(mainBtn,checkBtn);
     box.append(ver,status,note,bar,actions,label,dim('启动时和每隔 6 小时检查一次。点更新才下载。'));
     d.append(box);
     paint=()=>{
       if(!box.isConnected)return;
       const {current,release:r,phase,last,auto,received}=info;
       ver.textContent='Mesh '+(current||'')+' · '+(android?'Android':'Windows');
       status.textContent=phase==='available'?'可更新到 '+r.version:phrases[phase]||'检查更新';
       const active=available()&&r;
       const size=r?(r.size/1048576).toFixed(1)+' MB':'';
       note.textContent=active?(phase==='permission'?'在系统设置中打开「允许来自此来源的应用」，再返回 Mesh。':r.note+' · '+size):
        phase==='downloading'?((received||0)/1048576).toFixed(1)+' / '+size:
        last?'上次检查 '+new Date(last*1000).toLocaleString('zh-CN',{month:'numeric',day:'numeric',hour:'2-digit',minute:'2-digit'}):'';
       note.hidden=!note.textContent;
       bar.hidden=!progress.includes(phase);
       if(phase==='downloading'){bar.max=r.size;bar.value=received||0}else bar.removeAttribute('value');
       mainBtn.hidden=progress.includes(phase);
       mainBtn.textContent=pending()?'取消自动重启':phase==='permission'?'打开系统设置':active?(android?'立即更新':'空闲时更新并重启'):'检查更新';
       checkBtn.hidden=!active||pending()||android&&['staged','busy'].includes(phase);
       a.checked=auto;a.disabled=progress.includes(phase)
     };
     paint();query('status')
   })
 }
 function entry(){
   const b=btn('软件更新',open,'entry314');
   b.append(el('small','',available()?'更新到 '+info.release?.version:info.current||''));return b
 }
 async function start(){
   if(started||(!android&&!privateLocal()))return;
   started=true;
   const refresh=async()=>{
     if(document.hidden||progress.includes(info.phase))return;
     if(android){
       if(info.auto&&!available()&&Date.now()-Math.max((info.last||0)*1000,lastTry)>6*3600000)query('check')
     }else await query('status')
   };
   if(android){
     window.addEventListener('mesh-release',e=>accept(e.detail));
     query('status');setTimeout(refresh,2200)
   }else{await query('status');setTimeout(refresh,12000)}
   setInterval(refresh,android?600000:60000);
   document.addEventListener('visibilitychange',refresh);
   window.addEventListener('online',()=>{if(info.auto&&info.phase==='offline')query('check')})
 }
 return {start,entry}
})();
