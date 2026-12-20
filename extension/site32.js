'use strict';
// Injected in the isolated world of one operator-linked tab. UI only.
async function page32(op,p){
 const delay=ms=>new Promise(r=>setTimeout(r,ms));
 const ok=(x,m)=>{if(!x)throw Error(m);return x};
 const same=()=>{
   const u=new URL(location.href);
   ok(!u.username&&!u.password&&!u.hash&&!u.search&&u.origin+u.pathname.replace(/\/+$/,'')===p.url,'对话变了。请回原来的标签页。')
 };
 const visible=x=>x&&x.getClientRects().length&&getComputedStyle(x).visibility!=='hidden';
 const all=(s,root=document)=>[...root.querySelectorAll(s)].filter(visible);
 const one=(nodes,why)=>ok(nodes.length===1&&nodes[0],why);
 const title=x=>[x.getAttribute('aria-label'),x.innerText].filter(Boolean).join(' ').replace(/\s+/g,' ').trim();
 const enabled=x=>!x.disabled&&x.getAttribute('aria-disabled')!=='true'&&!x.querySelector('mat-icon[fonticon="lock"]')&&!/\b(lock|unavailable)\b|已锁定|不可用/i.test(x.innerText);
 const click=x=>{same();ok(enabled(x),'官网未开放此项。');x.click()};
 const until=async(fn,why,n=25)=>{for(let i=0;i<n;i++){same();const v=fn();if(v)return v;await delay(120)}throw Error(why)};
 const menu=()=>all('[role=menuitemradio],[role=menuitem],[role=option]');
 const selected=x=>['aria-checked','aria-selected'].some(a=>x.getAttribute(a)==='true');
 const match=(x,re)=>re.test(title(x));
 const normal=s=>s.replace(/\r\n?/g,'\n').replace(/\u00a0/g,' ').trim();
 const text=x=>{
   if(typeof x.value==='string')return normal(x.value);
   const lines=[...x.childNodes];
   if(lines.length&&lines.every(n=>n.nodeName==='P'))return normal(lines.map(t=>t.innerText.trim()===''?'':t.innerText).join('\n'));
   return normal(x.innerText??'')
 };
 const editor=()=>one(all(p.site==='ChatGPT'?'#prompt-textarea,[role=textbox][contenteditable=true],textarea[data-id=root]':'rich-textarea [contenteditable=true],textarea[placeholder]'),'没找到唯一的输入框。请核对官网页面。');
 const wrap=el=>el.closest('form,input-area-v2,.input-area-container,chat-input')||el.parentElement.parentElement;
 const modelButton=()=>one(all('button').filter(b=>match(b,p.site==='ChatGPT'?/Select ChatGPT model|选择 ChatGPT 模型|选择模型/i:/mode picker|模式选择|选择模式|切换模式/i)),'无法确认官网的模型按钮。');
 const names={low:/\bLow\b|低/i,medium:/\bMedium\b|中等|适中/i,high:/\bHigh\b|高/i,xhigh:/\bExtra High\b|\bxhigh\b|极高|超高/i};
 const matchesPower=(s,key)=>!!names[key]?.test(s)&&!(key==='high'&&names.xhigh.test(s));
 const modelText=()=>p.model.replace(/^GPT-/,'');
 const currentGpt=()=>title(modelButton()).includes(modelText())&&matchesPower(title(modelButton()),p.effort);
 async function gpt(adjust){
   if(currentGpt())return;
   ok(adjust,'网页档位已改变。请重新核对。');
   click(modelButton());
   try{
     const pick=await until(()=>menu().find(x=>match(x,/Select model|选择模型/i)),'官网模型菜单变了。请在网页先选好模型。');
     if(!title(pick).includes(modelText())){
       click(pick);
       const it=await until(()=>menu().find(x=>title(x).includes(p.model)),'这个账号没有所选模型。');
       click(it);
       await until(()=>menu().some(x=>title(x).includes(modelText())&&match(x,/Select model|选择模型/i))||title(modelButton()).includes(modelText()),'型号没有切换。请在官网核对。')
     }
     if(!all('[role=slider]').length&&!currentGpt())click(modelButton());
     if(!currentGpt()||all('[role=slider]').length){
       const slider=await until(()=>all('[role=slider]')[0],'没找到强度滑杆。请在官网选择档位。');
       const power=slider.closest('[role=menuitem]')||slider;
       const label=()=>[slider.getAttribute('aria-valuetext')||'',...all('[role=status]',slider.closest('[role=menu]')||document).map(title),...menu().filter(m=>match(m,/Select model|选择模型/i)).map(title)].join(' ');
       for(let i=0;i<6&&!matchesPower(label(),p.effort);i++){
          const index=['low','medium','high','xhigh'].findIndex(k=>matchesPower(label(),k));
          ok(index>=0,'无法识别强度名称。请在网页选好档位。');
          const key=['low','medium','high','xhigh'].indexOf(p.effort)>index?'ArrowRight':'ArrowLeft';
          const before=label();same();power.focus();
          power.dispatchEvent(new KeyboardEvent('keydown',{key,code:key,bubbles:true,cancelable:true}));
          await until(()=>before!==label(),'官网没有接受调档。请在网页选好档位。',8)
       }
       ok(matchesPower(label(),p.effort),'没有切到指定的强度。')
     }
   }finally{
     same();if(modelButton().getAttribute('aria-expanded')==='true')modelButton().click();
     editor().focus()
   }
   await until(currentGpt,'无法确认模型和强度。请在网页手动选择。')
 }
 async function gem(adjust){
   const open=async()=>{if(modelButton().getAttribute('aria-expanded')!=='true')click(modelButton());await until(()=>menu().some(selected),'找不到当前选中的模式。')};
   const target=()=>menu().find(x=>title(x).includes(p.model));
   try{
     await open();
     let m=ok(target(),'这个账号未提供所选型号。');
     if(!selected(m)){
       ok(adjust,'网页模型变了。请先核对。');click(m);await delay(350);await open();ok(target()&&selected(target()),'未切到指定模型。')
     }
     const expand=async()=>{click(one(menu().filter(x=>match(x,/Thinking level|思考强度|思考级别|思考程度/i)),'官网未开放思考档位。'));return await until(()=>menu().find(x=>matchesPower(title(x),p.effort)),'没有这个思考档位。')};
     let level=await expand();
     if(!selected(level)){
       ok(adjust,'网页档位已改变。请重新核对。');click(level);await delay(350);await open();
       if(!menu().some(x=>selected(x)&&matchesPower(title(x),p.effort)))await expand()
     }
     ok(target()&&selected(target())&&menu().some(x=>selected(x)&&matchesPower(title(x),p.effort)),'无法确认 Gemini 的思考档位。')
   }finally{same();if(modelButton().getAttribute('aria-expanded')==='true')modelButton().click();editor().focus()}
 }
 const chips=root=>all('button[aria-label],[role=button][aria-label]',root).filter(x=>/^(Remove (file |attachment )?|移除(文件|附件)?\s*|删除附件\s*)/i.test(x.getAttribute('aria-label')));
 function complete(root){
   const cs=chips(root);
   if(cs.length!==p.items.length)return false;
   const listed=cs.map(c=>c.getAttribute('aria-label').replace(/^(Remove (file |attachment )?|移除(文件|附件)?\s*|删除附件\s*)/i,'').trim());
   return p.items.every(f=>listed.filter(n=>n===f.name||n==='"'+f.name+'"').length===1)
 }
 const sendButton=root=>all('button',root).filter(b=>/^(Send|Send prompt|Send message|提交|发送|发送提示|发送消息)$/i.test(b.getAttribute('aria-label')||b.innerText.trim()));
 const attachmentInputs=(box,n)=>{
   const pick=r=>[...r.querySelectorAll('input[type=file]:not([disabled])')].filter(x=>!x.webkitdirectory&&(x.multiple||n===1)&&(!x.accept||x.accept==='*/*'||x.accept==='*'));
   const found=pick(box);return found.length?found:pick(document)
 };
 const receipt=()=>({model:p.model||'官网当前设置',effort:p.effort||'',files:p.items.length});
 let touched=false;
 try{
   same();
   if(op==='probe'){
     const el=editor(),menuButton=modelButton();
     const label=title(menuButton).slice(0,86);
     return {ok:true,mode:label,ready:!el.disabled&&el.getAttribute('aria-disabled')!=='true',attachments:attachmentInputs(wrap(el),2).length===1}
   }
   if(op==='download'){
     ok(p.watching&&Array.isArray(p.expected)&&p.expected.includes(p.name)&&p.until>Date.now()/1000,'请先设定要等的文件。');
     const exact=(s,n)=>s.trim()===n||s.trim()==='"'+n+'"';
     const items=all('button[aria-label],a[download]').filter(b=>{
       if(b.tagName==='A')return b.download===p.name&&(b.protocol==='blob:'?new URL(b.href).origin===location.origin:b.origin===location.origin);
       if(!/^(Download file|Download|下载文件|下载)$/i.test(b.getAttribute('aria-label')))return false;
       let parent=b;
       for(let n=0;n<3;n++){
          parent=parent.parentElement;
          if(!parent||parent===document.body||parent.querySelector('[contenteditable=true]'))return false;
          const buttons=all('button[aria-label]',parent).filter(x=>/^(Download file|Download|下载文件|下载)$/i.test(x.getAttribute('aria-label')));
          if(buttons.length!==1)return false;
          const labels=parent.innerText.split('\n').map(x=>x.trim());
          if(labels.some(x=>exact(x,p.name)))return true
       }
       return false
     });
     const control=one(items,'没有找到唯一同名的下载按钮。请在原网页点下载，Mesh 会等原件。');
     click(control);return {ok:true,clicked:true}
   }
   if(op==='latest'){
     // Only after the operator asks to preview the last visible response of this exact tab.
     const latest=()=>{
       same();
       ok(!all('button[aria-label],button[data-testid]').some(b=>/stop (generating|response|streaming)|停止(生成|回答|回复)|stop-button/i.test(title(b)+' '+b.dataset.testid)),'官网还在回答，等它说完再取。');
       const gpt=p.site==='ChatGPT';
       const turns=all(gpt?'[data-message-author-role="assistant"],[data-message-author-role="user"]':'model-response,user-query,[data-message-author-role="model"],[data-message-author-role="user"]');
       const last=turns.at(-1);
       ok(last&&!last.matches('user-query,[data-message-author-role="user"]')&&!last.closest('[aria-busy="true"]'),'还没看到完整回复。可以在网页选中要带回的部分。');
       const selectors=gpt?['.markdown']:['.model-response-text','message-content','.markdown'];
       let pieces=[];
       for(const sel of selectors){pieces=all(sel,last);if(pieces.length)break}
       const s=(pieces.length?pieces:[last]).map(n=>n.innerText.trim()).join('\n\n').trim();
       ok(s&&s.length<=128000,'请在网页上选中一段文字，最多 12.8 万字。');return s
     };
     const before=latest();await delay(660);
     ok(before===latest(),'回答还在变化，请稍后再取。');
     return {ok:true,text:before}
   }
   if(op==='selection'){
     const s=window.getSelection()?.toString().trim()||'';
     ok(s&&s.length<=128000,'请在原网页选择一段文字，最多 12.8 万字。');
     return {ok:true,text:s}
   }
   ok(['prepare','verify','send'].includes(op),'操作无效。');
   if(op==='prepare'){
     const e=editor();ok(!text(e)||text(e)===normal(p.prompt),'网页有其他草稿，已保留。')
   }
   if(p.model){if(p.site==='ChatGPT')await gpt(op==='prepare');else await gem(op==='prepare')}
   same();
   const el=editor(),form=wrap(el);
   ok(!el.disabled&&el.getAttribute('aria-disabled')!=='true','官网输入框暂时不可用。');
   const prior=text(el),queue=chips(form);
   if(op==='prepare'&&!prior&&!queue.length){
     ok(!form.querySelector('[data-testid*="attachment-item"],.file-preview,[role=progressbar]'),'页面有待确认的附件。');
     let input,dt;
     if(p.items.length){
        const inp=attachmentInputs(form,p.items.length);
        input=one(inp,'官网附件入口不明确。请改用手动上传。');
        ok(!input.files.length&&p.files.length===p.items.length,'网页已有其他文件。');
        dt=new DataTransfer();
        for(let i=0;i<p.items.length;i++){
           let f=p.files[i],item=p.items[i],b=Uint8Array.from(atob(f.body),c=>c.charCodeAt(0));
           let hash=[...new Uint8Array(await crypto.subtle.digest('SHA-256',b))].map(x=>x.toString(16).padStart(2,'0')).join('');
           ok(item.name===f.name&&item.sha===hash&&b.length===item.size,'附件与原件不一致。');
           let mime=({txt:'text/plain',md:'text/markdown',csv:'text/csv',png:'image/png',jpg:'image/jpeg',jpeg:'image/jpeg',zip:'application/zip',pdf:'application/pdf',mp4:'video/mp4'})[f.name.split('.').pop().toLowerCase()]||'application/octet-stream';
           dt.items.add(new File([b],f.name,{type:mime}))
        }
     }
     same();ok(el.isConnected&&!text(el)&&!chips(form).length,'页面已改变，请重新核对。');
     el.focus();
     if(el.tagName==='TEXTAREA')Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype,'value').set.call(el,p.prompt);
     else{
       const paste=new DataTransfer();paste.setData('text/plain',p.prompt);
       el.dispatchEvent(new ClipboardEvent('paste',{bubbles:true,cancelable:true,clipboardData:paste}));
       await delay(80);same();
       if(!text(el)&&el.isConnected)el.innerText=p.prompt
     }
     el.dispatchEvent(new InputEvent('input',{bubbles:true,inputType:'insertText',data:p.prompt}));
     await delay(190);same();ok(text(editor())===normal(p.prompt),'文字和原稿不一致。请核对。');
     if(input){
       ok(input.isConnected&&!input.files.length&&!chips(wrap(editor())).length,'附件入口已改变。');
       input.files=dt.files;input.dispatchEvent(new Event('change',{bubbles:true}))
     }
   }
   await delay(220);same();const field=editor(),box=wrap(field);
   ok(text(field)===normal(p.prompt),'输入框内容已变。请回网页核对原文。');
   ok(complete(box)&&!all('[role=progressbar],[aria-busy=true],[role=alert]',box).length,'还没对上全部文件名，或上传未完成。请稍后再核对。');
   const go=one(sendButton(box),'暂时找不到发送按钮。请等官网就绪。');
   ok(enabled(go),'上传还没结束，请稍后核对。');
   if(p.model&&p.site==='ChatGPT')ok(currentGpt(),'模型或思考强度发生改变。');
   if(op!=='send')return {ok:true,...receipt()};
   same();touched=true;go.click();
   await until(()=>!text(editor())&&!chips(wrap(editor())).length,'发送结果未知，请核对原对话。',40);
   return {ok:true,outcome:'submitted',...receipt()}
 }catch(e){return {ok:false,outcome:touched?'unknown':'no-click',error:e.message}}
}
