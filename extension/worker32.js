'use strict';
importScripts('bridge.js','site32.js','courier32.js');
const occupied32=new Set();
async function serve32(m,sender){
 const {desk,bound32=[]}=await chrome.storage.session.get(['desk','bound32']);
 if(!desk||sender.tab?.id!==desk.tab||sender.frameId!==0||sender.origin!==desk.origin||m.nonce!==desk.nonce||!/^http:\/\/127\.0\.0\.1:\d+$/.test(desk.origin))throw Error('工作台连接已过期。');
 const p=m.job,op=p.op;
 if(op==='list'){
   const links=[];
   for(const t of bound32){
     const tab=await chrome.tabs.get(t.tab).catch(()=>null);
     if(tab?.url===t.url)links.push({name:t.name,url:t.url,site:t.site})
   }
   return {ok:true,links}
 }
 const here=checkedSite(p.url),item=bound32.find(q=>q.url===here.url&&q.site===here.site);
 if(!here.existing||here.url!==p.url||here.site!==p.site||!item)throw Error('在这段官网对话里点 Mesh 扩展，选择「连接这个对话」。');
 const tab=await chrome.tabs.get(item.tab);
 if(tab.url!==item.url)throw Error('之前连接的标签页已切换。请在目标对话重新连接。');
 if(op==='focus'){await chrome.tabs.update(tab.id,{active:true});return {ok:true}}
 if(!['prepare','verify','send','selection','latest','download'].includes(op)||occupied32.has(tab.id))throw Error('这一页正在处理其他请求。');
 if(!/^[a-f0-9]{32}$/.test(p.id)||p.prompt.length>8000||p.items.length>12||p.items.reduce((a,f)=>a+f.size,0)>16777216)throw Error('请检查这笔交接的内容。');
 const serial='once-'+p.id;
 if(op==='send'&&(!/^[a-f0-9]{32}$/.test(p.lease)||(await chrome.storage.session.get(serial))[serial]===p.lease))throw Error('这次发送已处理，先核对原对话。');
 if(occupied32.has(tab.id))throw Error('请等上一项完成。');
 occupied32.add(tab.id);
 try{
   if(op==='send')await chrome.storage.session.set({[serial]:p.lease});
   const [answer]=await chrome.scripting.executeScript({target:{tabId:tab.id},func:page32,args:[op,p]});
   if(!answer?.result)throw Error('网页没有返回结果。');
   return answer.result
 }finally{occupied32.delete(tab.id)}
}
chrome.runtime.onMessage.addListener((m,sender,resolve)=>{
 if(m.kind!=='web32')return;
 serve32(m,sender).then(resolve,e=>resolve({ok:false,error:e.message?.startsWith('Cannot access')?'已失去这个标签页的授权，请重新连接。':e.message,outcome:m.job?.op==='send'?'unknown':'no-click'}));
 return true
});
chrome.tabs.onRemoved.addListener(async id=>{
 const {desk,bound32=[]}=await chrome.storage.session.get(['desk','bound32']);
 if(desk?.tab===id)return chrome.storage.session.remove(['desk','bound32']);
 if(bound32.some(x=>x.tab===id))await chrome.storage.session.set({bound32:bound32.filter(x=>x.tab!==id)})
});
 // Rebind only a refresh of this already approved local tab in this browser
 // session and the same Mesh process. No host permissions or website scripts added.
chrome.tabs.onUpdated.addListener(async(tab,change,info)=>{
 if(change.status!=='complete'||!info.url?.startsWith('http://127.0.0.1:'))return;
 try{
   const {desk}=await chrome.storage.session.get('desk');
   if(!desk?.stamp||desk.tab!==tab||info.url!==desk.origin+'/')return;
   for(let delay of [0,200,500,1200,2000]){
     if(delay)await new Promise(r=>setTimeout(r,delay));
     const [reply]=await chrome.scripting.executeScript({target:{tabId:tab},func:activeDesk,args:[desk.origin]});
     const x=reply?.result;if(!x?.nonce)continue;
     if(x.stamp!==desk.stamp||x.nonce===desk.nonce)return;
     const {desk:old}=await chrome.storage.session.get('desk');
     if(old?.nonce!==desk.nonce||old.tab!==tab||old.stamp!==x.stamp)return;
     const [bound]=await chrome.scripting.executeScript({target:{tabId:tab},func:connectDesk32,args:[desk.origin,x.nonce]});
     const {desk:still}=await chrome.storage.session.get('desk');
     if(bound?.result&&still?.nonce===desk.nonce&&still.tab===tab)await chrome.storage.session.set({desk:{...desk,nonce:x.nonce}});
     return
   }
 }catch{ /* User can reconnect with an activeTab gesture. */ }
});
