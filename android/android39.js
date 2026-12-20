'use strict';
window.kiwiAndroid39=(()=>{
 const wait=[],bridge={};let port,ack,downloading=false;
 function post(op,data=''){if(port)port.postMessage(JSON.stringify({op,data}));else wait.push([op,data])}
 function savePart(op,data){return new Promise((ok,no)=>{ack={ok,no};post(op,data)})}
 async function save(blob,name){
   if(downloading){tip('还有一个文件正在保存');return}
   downloading=true;
   try{
     await savePart('save',name);
     for(let offset=0;offset<blob.size;offset+=49152){
       const b=new Uint8Array(await blob.slice(offset,offset+49152).arrayBuffer());
       await savePart('chunk',btoa(String.fromCharCode(...b)))
     }
     await savePart('finish');tip('已保存')
   }catch(e){if(e.message!=='cancel'){post('abort');tip('保存失败，请再试一次')}}
   finally{downloading=false;ack=null}
 }
 function incoming(text){
   const token=text.match(/FAM3-[A-Za-z0-9_-]{50,1800}/)?.[0];
   if(!token){tip('请使用电脑「添加设备」里的连接二维码');return}
   let decoded;
   try{
     decoded=JSON.parse(atob(token.slice(5).replaceAll('-','+').replaceAll('_','/')));
     if(!bridge.address(decoded.url)||decoded.pin||!/^[a-f0-9]{64}$/.test(decoded.key))throw Error()
   }catch{tip('邀请不完整，请重新扫码');return}
   function join(){sessionStorage.setItem('joining39',token);location.reload()}
   if(state?.room)panel('切换连接',d=>d.append(dim('切换后，需要重新核对设备。'),btn('接入这台电脑',join,'primary')));
   else join()
 }
 bridge.address=url=>typeof url==='string'&&/^(wss:\/\/[a-z0-9][a-z0-9.-]*(:\d{1,5})?|ws:\/\/127\.0\.0\.1:\d{1,5})$/i.test(url);
 bridge.updates=(cmd,value='')=>post('release314',JSON.stringify({cmd,value}));
 bridge.tone=t=>post('tone',t);bridge.save=save;
 bridge.buttons=()=>[
   btn('扫描连接码',()=>post('scan'),'primary'),
   btn('从相册选二维码',()=>post('photo')),
   btn('粘贴邀请',()=>panel('粘贴邀请',d=>{
     const t=input('粘贴电脑上的邀请或连接网址','',true);
     t.spellcheck=false;d.append(t,btn('连接',()=>incoming(t.value),'primary'));t.focus()
   }),'link')
 ];
 bridge.welcome=e=>{
   document.body.classList.add('welcome39');$('#tabs').hidden=true;$('#settings').hidden=true;
   const hero=el('img','');hero.src='/icon512.png';hero.alt='';
   const copy=e.name==='NotSupportedError'?'请先更新 Android System WebView，再重新打开。':e.message==='SCAN'?'在电脑上打开 Mesh，点「添加设备」→「手机扫码」。':'没能打开邀请，请重新扫描。';
   main.replaceChildren(el('section','hello39',hero,el('h1','','连接电脑'),el('p','',copy),el('div','actions39',...bridge.buttons())));
   if(e.message!=='SCAN')main.firstChild.append(btn('重试',()=>location.reload(),'link'))
 };
 bridge.ready=()=>{
   const pending=()=>state.contacts.find(c=>c.online&&c.state==='confirm');
   let n=0;
   const timer=setInterval(()=>{
     const c=pending();
     if(c||state.contacts.some(c=>c.online&&c.trusted)){
       clearInterval(timer);if(c&&!modal.open&&view==='home')device(c.id);return
     }
     if(++n===16){clearInterval(timer);if(!modal.open&&view==='home')tip(state.live?'电脑还没上线，连接后会自动显示。':'正在重连，请检查网络。')}
   },500)
 };
 addEventListener('message',e=>{
   if(e.source&&e.source!==window)return;
   if(e.data!=='kiwi39'||e.ports.length!==1||port)return;
   port=e.ports[0];
   port.onmessage=event=>{
     let {op,data}=JSON.parse(event.data);
     if(op==='release314')window.dispatchEvent(new CustomEvent('mesh-release',{detail:JSON.parse(data)}));
     if(op==='invite')incoming(data);
     if(op==='error')tip(data);
     if(op==='ack'||op==='saved')ack?.ok();
     if(op==='cancel'||op==='saveError')ack?.no(Error(op));
     if(op==='back'){
       if(menu38)dismiss38(true);
       else if(modal.open)back();
       else if(view==='thread')viewTo(lastView);
       else if(view!=='home')viewTo('home');
       else post('exit')
     }
   };
   for(const m of wait)post(...m);wait.length=0
 });
 return bridge
})();
