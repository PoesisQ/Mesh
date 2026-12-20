'use strict';
// These functions are also exercised in local DOM fixtures. Each injected operation checks its own tab.
function checkedSite(raw){
 const u=new URL(raw),t=u.pathname.replace(/\/+$/,'');
 if(u.username||u.password||u.port||u.protocol!=='https:')throw Error('请打开指定的官网。');
 if(u.hostname==='chatgpt.com'&&(t===''||/^\/(?:g\/g-[\w-]+\/)?c\/[a-z0-9-]{8,96}$/i.test(t)))return {site:'ChatGPT',url:u.origin+(t||'/'),existing:!!t};
 if(u.hostname==='gemini.google.com'&&/^\/(?:u\/\d+\/)?app(?:\/[a-z0-9_-]{6,96})?$/i.test(t))return {site:'Gemini',url:u.origin+t,existing:!t.endsWith('/app')};
 throw Error('请切换到指定的 ChatGPT 或 Gemini 对话。')
}
function checkLocation(p,raw,returning=false){
 const expected=checkedSite(p.url),here=checkedSite(raw);
 if(expected.site!==p.site||here.site!==expected.site||((expected.existing||!returning)&&expected.url!==here.url))throw Error('对话地址不匹配。请切回刚才打开的网页。');
 return here
}
function readStage(origin){
 if(location.origin!==origin||location.hostname!=='127.0.0.1')return '';
 return document.getElementById('fam-outgoing')?.value||''
}
async function restoreStage(origin,p){
 if(location.origin!==origin||location.hostname!=='127.0.0.1')return false;
 const input=document.getElementById('fam-incoming'),output=document.getElementById('fam-outgoing');
 if(!input||!output||JSON.parse(output.value).id!==p.id)return false;
 input.value=JSON.stringify(p);input.dispatchEvent(new Event('change'));
 for(let i=0;i<100;i++){
   if(input.dataset.delivered)return input.dataset.delivered==='yes';
   await new Promise(r=>setTimeout(r,100))
 }
 return false
}
function getSelected(expected){
 if(location.href!==expected)return '';
 return window.getSelection()?.toString().trim().slice(0,8000)||''
}
function offer(expected,p){
 if(location.href!==expected)return '页面变了，请在目标页面重新打开扩展。';
 const el=document.querySelector('#prompt-textarea, rich-textarea [contenteditable="true"], textarea[data-id="root"], [role="textbox"][contenteditable="true"], textarea[placeholder]');
 if(!el||el.disabled||el.getAttribute('aria-disabled')==='true'||!el.getClientRects().length)return '找不到输入框，请改用复制和手动上传。';
 if((el.value??el.innerText??'').trim())return '输入框已有内容，未覆盖。';
 const form=el.closest('form, input-area-v2, .input-area-container')||document;
 const inputs=x=>[...x.querySelectorAll('input[type="file"]:not([disabled])')].filter(x=>!x.webkitdirectory&&(!x.accept||x.accept==='*/*'||x.accept==='*')&&(p.files.length===1||x.multiple));
 let choices=inputs(form);if(!choices.length)choices=inputs(document);
 if(p.files.length&&choices.length!==1)return '没有找到唯一可用的附件入口。请从 Mesh 下载原件并手动添加。';
 const input=choices[0];
 if(input?.files.length||form.querySelector('[data-testid*="attachment-item"],.file-preview'))return '输入区已有附件，请先核对。';
 const dt=new DataTransfer();
 for(const f of p.files){
   const b=Uint8Array.from(atob(f.body),c=>c.charCodeAt(0));
   const ext=f.name.split('.').pop().toLowerCase();
   dt.items.add(new File([b],f.name,{type:({md:'text/markdown',txt:'text/plain',csv:'text/csv',zip:'application/zip',pdf:'application/pdf',png:'image/png',mp4:'video/mp4'})[ext]||'application/octet-stream'}))
 }
 if(el.tagName==='TEXTAREA')Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype,'value').set.call(el,p.prompt);
 else el.textContent=p.prompt;
 el.dispatchEvent(new InputEvent('input',{bubbles:true,inputType:'insertText',data:p.prompt}));
 if(!p.files.length)return '已尝试填入问题。请核对文字和账号，再点发送。';
 input.files=dt.files;input.dispatchEvent(new Event('change',{bubbles:true}));
 return '已尝试填入 '+p.files.length+' 件。等附件上传完，在官网核对内容和账号，再点发送。'
}
function activeDesk(origin){
 if(location.origin!==origin||location.hostname!=='127.0.0.1')return null;
 const receiver=document.getElementById('fam-receiver');
 return receiver?.dataset.nonce?{nonce:receiver.dataset.nonce,name:receiver.dataset.label,stamp:receiver.dataset.desk}:null
}
async function bringClip(link,clip){
 if(location.origin!==link.origin||location.hostname!=='127.0.0.1')return 'missing';
 const node=document.getElementById('fam-receiver');
 if(!node||node.dataset.nonce!==link.nonce||node.dataset.lock)return 'missing';
 node.dataset.request=clip.id;node.value=JSON.stringify(clip);node.dispatchEvent(new Event('change'));
 for(let j=0;j<120;j++){
   if(node.dataset.receipt===clip.id)return node.dataset.result;
   await new Promise(yes=>setTimeout(yes,75))
 }
 return 'unknown'
}
function chooseAnswer(expected,mode){
 if(location.href!==expected)return {error:'网页已切换，请重新打开扩展。'};
 const source=location.hostname==='chatgpt.com'?['[data-message-author-role="assistant"] .markdown','[data-message-author-role="assistant"]']:
   ['model-response .model-response-text','model-response message-content','model-response .markdown','model-response','[data-message-author-role="model"]'];
 let nodes=[];
 for(const q of source){
   nodes=[...document.querySelectorAll(q)].filter(x=>x.getClientRects().length&&x.innerText.trim());
   if(nodes.length)break
 }
 let text;
 if(mode==='selection')text=window.getSelection()?.toString().trim();
 else if(mode==='url')text='';
 else text=nodes.slice(mode==='recent'?-3:-1).map(x=>x.innerText.trim()).join('\n\n---\n\n');
 if(mode!=='url'&&!text)return {error:mode==='selection'?'请先在网页上选好文字。':'没识别出答复。选中想要的文字，再点「选区」。'};
 return {title:document.title.slice(0,90),text:text||''}
}
