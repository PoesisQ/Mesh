'use strict';
// Executed once inside the active local desk, scoped to this document and session.
function connectDesk32(origin,nonce){
 const receiver=document.querySelector('#fam-receiver'),node=document.querySelector('#fam-jobs');
 if(location.origin!==origin||location.hostname!=='127.0.0.1'||!node||receiver?.dataset.nonce!==nonce)return false;
 if(globalThis.famPort32)node.removeEventListener('fam:request',globalThis.famPort32);
 globalThis.famPort32=async()=>{
   const request=node.dataset.request;
   const raw=node.value;node.value='';
   if(!request||receiver.dataset.nonce!==nonce||location.origin!==origin)return;
   let answer;
   try{answer=await chrome.runtime.sendMessage({kind:'web32',nonce,request,job:JSON.parse(raw)})}
   catch{answer={ok:false,error:'扩展已断开。请在工作台再连接一次。'}}
   if(node.dataset.request!==request)return;
   node.value=JSON.stringify(answer);node.dataset.receipt=request;node.dispatchEvent(new Event('fam:result'))
 };
 node.addEventListener('fam:request',globalThis.famPort32);node.dataset.connected=nonce;
 node.dispatchEvent(new Event('fam:ready'));return true
}
function forgetDesk32(nonce){
 const node=document.querySelector('#fam-jobs');if(!node||node.dataset.connected!==nonce)return;
 if(globalThis.famPort32)node.removeEventListener('fam:request',globalThis.famPort32);
 delete node.dataset.connected;node.dispatchEvent(new Event('fam:ready'))
}
async function attachDesk32(desk){
 const linked=await script(desk.tab,connectDesk32,desk.origin,desk.nonce);
 if(!linked)throw Error('请打开 3.3 版工作台。');
 const {desk:old,bound32=[]}=await chrome.storage.session.get(['desk','bound32']);
 const same=old?.tab===desk.tab&&old?.origin===desk.origin&&old?.stamp&&old.stamp===desk.stamp;
 await chrome.storage.session.set({desk,bound32:same?bound32:[]})
}
async function bindSite32(tab,here){
 if(!here.existing||tab.url!==here.url)throw Error('请先打开没有附加参数的已有对话。');
 const {desk,bound32=[]}=await chrome.storage.session.get(['desk','bound32']);
 if(!desk)throw Error('请在 Mesh 工作台点扩展，选「连接此工作台」。');
 const live=await script(desk.tab,activeDesk,desk.origin).catch(()=>null);
 if(live?.nonce!==desk.nonce)throw Error('工作台已刷新。请先回去重新连接。');
 const retained=bound32.filter(x=>x.url!==here.url&&x.tab!==tab.id);
 if(retained.length>=12)throw Error('已连了 12 段对话，请先断开一段。');
 retained.push({url:here.url,tab:tab.id,site:here.site,name:tab.title.slice(0,72)});
 await chrome.storage.session.set({bound32:retained});
 say('已连接。在工作台的「网页收发」填入材料、核对并发送。')
}
