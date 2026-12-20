'use strict';
const $=id=>document.getElementById(id);
(async()=>{
 const [tab]=await chrome.tabs.query({active:true,currentWindow:true});
 const u=new URL(tab.url||'about:blank'),url=u.origin+u.pathname.replace(/\/+$/,'');
 const home=/^https:\/\/(?:chatgpt\.com|gemini\.google\.com\/(?:u\/\d+\/)?app)$/.test(url);
 const valid=home||/^https:\/\/(?:chatgpt\.com\/(?:g\/g-[\w-]+\/)?c\/[\w-]{8,96}|gemini\.google\.com\/(?:u\/\d+\/)?app\/[\w-]{6,96})$/.test(url);
 $('title').textContent=valid?tab.title:'打开 ChatGPT 或 Gemini 的聊天页。';
 $('bind').disabled=!valid;
 if(home){
   $('title').textContent=(u.host==='chatgpt.com'?'ChatGPT':'Gemini')+' · 新对话';
   $('bind').textContent='允许 Mesh 新建对话';
   $('info').textContent='只连接当前浏览器。已有的对话和草稿不会发送。'
 }
 $('bind').onclick=async()=>{
   try{
     if(!await chrome.permissions.request({origins:[u.origin+'/*']}))return;
     const res=await chrome.runtime.sendMessage({op:'bind',url,title:tab.title});
     if(!res.ok)throw Error(res.error);
     $('bind').textContent='已连接';$('bind').disabled=true;$('state').textContent='工作台在线'
   }catch(e){$('info').textContent=e.message}
 };
 const res=await chrome.runtime.sendMessage({op:'status'});
 $('state').textContent=res.ok?'工作台在线 · 已连接 '+res.value.count+' 段对话':res.error
})().catch(e=>$('state').textContent=e.message)
