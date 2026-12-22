'use strict';
// Isolated-world reader. Never touches the composer, hidden app state, cookies or online APIs.
function readWeb311(op,site,expected,walk){
 const norm=s=>String(s||'').replace(/\u00a0/g,' ').replace(/\u200b/g,'').trim();
 const visible=x=>!!x&&x.getClientRects().length>0&&!x.closest('[hidden],[inert],[aria-hidden=true]')&&getComputedStyle(x).visibility!=='hidden';
 const uniq=arr=>arr.filter(x=>!arr.some(y=>y!==x&&y.contains(x)));
 const list=(s,r=document)=>Array.from(r.querySelectorAll(s)).filter(visible);
 const gpt=site==='ChatGPT',origin=gpt?'https://chatgpt.com':'https://gemini.google.com';
 const clean=url=>{
   try{
     const u=new URL(url,location.href),p=u.pathname.replace(/\/+$/,'');
     if(u.origin!==origin||u.username||u.password)return '';
     if(!(gpt?/^\/(?:g\/g-[\w-]+\/)?c\/[a-zA-Z0-9-]{8,96}$/:/^\/(?:u\/\d+\/)?app\/[a-zA-Z0-9_-]{6,96}$/).test(p))return '';
     return u.origin+p
   }catch{return ''}
 };
 const url=clean(location.href),title=norm(document.title.replace(/^(ChatGPT|Google Gemini)\s*[-·–]\s*|\s*[-·–]\s*(Google Gemini|ChatGPT)$/g,'')).slice(0,196);
 if(location.origin!==origin)return {problem:'SITE311'};
 if(op==='index'){
   const rows=new Map();
   if(url)rows.set(url,{url,title:title||site,opened:true});
   for(const a of list('a[href]')){
     if(a.closest('main article,model-response,user-query,[data-message-author-role],.markdown,[contenteditable=true]'))continue;
     const link=clean(a.href),name=norm(a.innerText||a.getAttribute('aria-label')||a.title).replace(/\s+/g,' ').slice(0,196);
     if(link&&name&&!rows.has(link))rows.set(link,{url:link,title:name});
   }
   return {rows:[...rows.values()]}
 }
 if(!url||expected!==url)return {problem:'SITE311'};
 let turns=uniq(list(gpt?'[data-message-author-role="assistant"],[data-message-author-role="user"]':'user-query,model-response'));
 if(!gpt){
   // Older turns in Gemini may be rendered directly as query/response content
   // without the live user-query / model-response wrapper.
   const visiblePart=e=>visible(e)||visible(e.querySelector('.query-text,.markdown,.model-response-text,p'));
   const texts=Array.from(document.querySelectorAll('user-query,user-query-content,[id^="user-query-content-"],.query-text,model-response,model-response-content,[id^="model-response-message-content"],.model-response-text,message-content'))
     .filter(e=>!e.closest('nav,[role="navigation"],[contenteditable="true"],details:not([open]),[class*=thoughts-container],code,pre,aside')&&visiblePart(e));
   turns=uniq(texts)
 }
 if(!turns.length&&gpt){
   turns=uniq(list('[data-turn="user"],[data-turn="assistant"],[data-testid^="conversation-turn-"]'));
   if(!turns.length)turns=list('.bg-user-message,h4.sr-only,h5.sr-only,[role=heading].sr-only').filter(x=>x.matches('.bg-user-message')||/^(ChatGPT said|ChatGPT 说|ChatGPT 回复)/i.test(x.innerText.trim())).map(x=>x.matches('.bg-user-message')?x:x.parentElement)
 }
 // Chromium may skip layout for content-visibility:auto above the viewport.
 // In a recognized, rendered message body, retain paragraph boundaries without
 // reading hidden controls, collapsed details, scripts or off-page application state.
 // Read only rendered messages. KaTeX has both visual and accessible math.
 // Read each expression once from its own semantic source, without editing the DOM.
 const ext311=/\.(?:pdf|txt|md|docx?|xlsx?|pptx?|csv|zip|png|jpe?g|json|py|html?)\b/i;
 function citationName(e){
   const hint=norm(e.getAttribute('aria-label'));
   const m=hint.match(/^(?:View source details for citation from [^:：]+|[^:：]{1,50}(?:引用|来源)[^:：]{0,20})[:：]\s*([^/\\\r\n]{1,179}?\.(?:pdf|txt|md|docx?|xlsx?|pptx?|csv|zip|png|jpe?g|json|py|html?))(?=[.。 ]|$)/i);
   return m?m[1]:''
 }
 function mathProse(root){
   const expr='.katex-display,.katex,math,math-block,math-inline,.math-block,.math-inline,.math-container,[data-math],[data-tex],[data-latex],mjx-container';
   if(!root.matches(expr)&&!root.querySelector(expr))return '';
   const skip='script,style,template,noscript,button,textarea,input,select,[contenteditable=true],[hidden],[inert],[aria-hidden=true],.sr-only,.cdk-visually-hidden,details:not([open]),[class*=thoughts-container],svg,canvas,iframe';
   let s='',found=0;
   const nl=(n=1)=>{s=s.replace(/[ \t]+$/,'');if(s)s+='\n'.repeat(Math.max(0,n-(s.match(/\n+$/)?.[0].length||0)))};
   function formula(e){
     const ann=e.querySelector('annotation[encoding="application/x-tex" i],annotation[encoding="application/x-latex" i]');
     const a=e.matches('[data-math],[data-tex],[data-latex]')?e:e.querySelector('[data-math],[data-tex],[data-latex]');
     const m=e.matches('math')?e:e.querySelector('math');
     const t=ann?.textContent?.trim()||a?.getAttribute('data-latex')||a?.getAttribute('data-tex')||a?.getAttribute('data-math')||m?.getAttribute('alttext')||e.getAttribute('alttext');
     let block=e.matches('.katex-display,math-block,.math-block,[display="block"],[display="true"]')||!!e.querySelector('.katex-display,math[display=block]')||!!e.closest('.katex-display,math-block,.math-block');
     if(!t||!t.trim()||/^(true|false|inline|block)$/.test(t))return false;
     let src=t.trim();
     for(const [l,r,b] of [['\\[','\\]',true],['$$','$$',true],['\\(','\\)',false],['$','$',false]]){
       if(src.startsWith(l)&&src.endsWith(r)&&src.length>l.length+r.length){
         block||=b;src=src.slice(l.length,-r.length).trim();break
       }
     }
     if(!src)return false;
     found++;
     if(block)nl(2);
     s+=(block?'\\[':'\\(')+src+(block?'\\]':'\\)');
     if(block)nl(2);
     return true
   }
   function walk(e){
     if(e.nodeType===Node.TEXT_NODE){const t=e.nodeValue.replace(/[\t\n\r ]+/g,' ');if(t!==' '||s&&!/[\n ]$/.test(s))s+=t;return}
     if(e.nodeType!==Node.ELEMENT_NODE)return;
     // Inline citations can be buttons on either site. Keep only the visible
     // file label at its reference point, never toolbar commands or link targets.
     if(e.matches('button,[role=button]')&&!e.closest('[hidden],[inert],[aria-hidden=true],details:not([open]),pre,code')){
       const label=citationName(e)||norm(e.innerText||'');
       if(visible(e)&&label.length<220&&/\.(?:pdf|txt|md|docx?|xlsx?|pptx?|csv|zip|png|jpe?g|json|py|html?)\b/i.test(label)){
         s+=' '+label.replace(/\s+/g,' ')+' ';return
       }
     }
     if(e.matches(skip))return;
     const css=getComputedStyle(e);
     if(css.display==='none'||css.visibility==='hidden'||css.contentVisibility==='hidden')return;
     if(e.matches('pre,code')){
       const pre=e.matches('pre'),v=(pre?e.querySelector('code')||e:e).textContent;
       const q='\x60'.repeat((v.match(/\x60+/g)||[]).reduce((n,x)=>Math.max(n,x.length+1),pre?3:1));
       if(pre)nl(2);s+=pre?q+'\n'+v.replace(/\n$/,'')+'\n'+q:q+' '+v+' '+q;
       if(pre)nl(2);return
     }
     if(e.matches(expr)&&formula(e))return;
     if(e.matches('.katex,.katex-display,math,mjx-container')){
       const linear=(e.querySelector('math,.katex-html')||e).textContent.trim().replace(/\s+/g,' ');
       if(linear){s+=linear;found++;return}
     }
     if(e.matches('br')){s+='\n';return}
     if(e.matches('img')){s+=e.alt||'';return}
     const h=/^H[1-6]$/.test(e.tagName);
     const block=h||e.matches('p,div,section,article,blockquote,ul,ol,li,hr,table,tr,figcaption');
     const cell=e.matches('th,td'),list=e.matches('li'),row=e.matches('tr');
     const gap=list||row||e.closest('li,td,th')?1:2;
     if(block&&!e.closest('td,th')&&!(e.matches('p')&&e.parentElement?.matches('li')&&!e.previousElementSibling))nl(gap);
     if(h)s+='#'.repeat(Number(e.tagName[1]))+' ';
     if(list)s+=e.parentElement?.matches('ol')?(Array.from(e.parentElement.children).indexOf(e)+(e.parentElement.start||1))+'. ':'- ';
     if(row)s+='| ';
     if(e.matches('hr'))s+='---';
     const start=s.length;
     for(const child of e.childNodes)walk(child);
     if(cell)s=s.slice(0,start)+s.slice(start).replace(/\n+/g,' ').replace(/\|/g,'\\|')+' | ';
     if(row&&e===e.closest('table')?.rows[0]&&e.cells.length)s+='\n|'+' --- |'.repeat(e.cells.length);
     if(block&&!e.closest('td,th'))nl(gap)
   }
   walk(root);return found?norm(s):''
 }
 function prose(x){
   const math=mathProse(x);if(math)return math;
   let s=norm(x.innerText);
   if(!s){
     // Ask the browser for normal layout of skipped content, synchronously. Restore
     // the CSS before paint. Never change hidden, aria-hidden or display:none.
     const anchors=[];
     try{
       for(let el=x;el&&el!==document.body;el=el.parentElement){
         const mode=getComputedStyle(el).contentVisibility;if(mode!=='auto')continue;
         anchors.push([el,el.getAttribute('style')]);
         el.style.setProperty('content-visibility','visible','important')
       }
       if(anchors.length)s=norm(x.innerText)
     }finally{
       for(const [el,style] of anchors)if(style===null)el.removeAttribute('style');else el.setAttribute('style',style)
     }
   }
   if(s||gpt||!x.matches('.query-text,.model-response-text,message-content,.markdown,[id^="model-response-message-content"],user-query-content'))return s;
   let result='';
   const newline=()=>{if(result&&!result.endsWith('\n'))result+='\n'};
   const block=/^(P|DIV|LI|H[1-6]|SECTION|ARTICLE|PRE|BLOCKQUOTE|UL|OL|TR)$/;
   function walkText(n){
     if(n.nodeType===Node.TEXT_NODE){result+=n.nodeValue;return}
     if(n.nodeType!==Node.ELEMENT_NODE||n.matches('textarea,input,[contenteditable=true],template,svg,img,style,script,noscript,iframe,canvas,[hidden],[inert],[aria-hidden=true],details:not([open]),[class*=thoughts-container],.cdk-visually-hidden,.sr-only'))return;
     const css=getComputedStyle(n);
     if(css.display==='none'||css.visibility==='hidden'||css.contentVisibility==='hidden')return;
     if(n.tagName==='BR'){result+='\n';return}
     if(block.test(n.tagName))newline();
     for(const child of n.childNodes)walkText(child);
     if(n.matches('th,td'))result+='\t';
     if(block.test(n.tagName))newline()
   }
   walkText(x);return norm(result)
 }
 const messages=[];
 for(const turn of turns){
    const user=!!(turn.matches('user-query,user-query-content,[id^="user-query-content-"],.query-text,[data-message-author-role="user"],[data-turn="user"],.bg-user-message')||turn.querySelector('[data-testid="user-message"],.bg-user-message'));
    let parts=[];
    for(const s of (user?['.query-text','[data-testid="user-message"]','.whitespace-pre-wrap','.bg-user-message']:gpt?['.markdown','[data-testid="assistant-message"]']:['.model-response-text','message-content','.markdown'])){
       parts=uniq(turn.matches(s)?[turn]:list(s,turn)).filter(x=>!x.closest('details:not([open]),[class*=thoughts-container]'));
       if(parts.length)break
    }
    if(!parts.length)parts=[turn];
    const text=parts.map(prose).join('\n\n').trim();
    if(!text)continue;
    const labels=[...new Set(list('button[aria-label],a[download],.file-name,.attachment-name',turn)
       .map(x=>citationName(x)||norm(x.getAttribute('download')||x.getAttribute('aria-label')||x.innerText)).filter(x=>x.length<200&&ext311.test(x)))].slice(0,40);
    // Only accept message metadata. A date inside the answer is not its send time.
    const stamp=turn.getAttribute('data-message-timestamp')||turn.getAttribute('data-created-at')||
       turn.querySelector(':scope > time[datetime],:scope > header time[datetime],:scope > footer time[datetime]')?.dateTime;
    const at=stamp&&(/^\d{10}(?:\d{3})?$/.test(stamp)||/^\d{4}-\d\d-\d\dT.*(?:Z|[+-]\d\d:\d\d)$/.test(stamp))?stamp:null;
    messages.push({role:user?'user':'assistant',text,files:labels,...(at?{at}:{})})
 }
 const busy=!!list('button[data-testid="stop-button"],button[aria-label*="Stop response"],button[aria-label*="停止回答"],button[aria-label*="停止生成"]').length;
 let more=false,position=0,meta=[];
 if(turns.length){
   let sc=turns[0].parentElement;
   while(sc&&!(sc.scrollHeight>sc.clientHeight+80&&/(auto|scroll)/.test(getComputedStyle(sc).overflowY)))sc=sc.parentElement;
   if(!sc)sc=document.scrollingElement;
   more=sc.scrollTop>24;position=Math.round(sc.scrollTop);
   if(!gpt){
     const all=s=>Array.from(document.querySelectorAll(s));
     const prompts=all('user-query'),replies=all('model-response');
     const first=prompts[0],last=prompts.at(-1);
     meta=[position,sc.scrollHeight,sc.clientHeight,prompts.length,replies.length,all('.query-text').length,all('message-content').length,all('.conversation-container').length,
       prompts.filter(visible).length,replies.filter(visible).length,turns.length,messages.length,first?.getClientRects().length||0,first?.innerText?.length||0,last?.innerText?.length||0,
       all('[id^="user-query-content-"]').length,all('[id^="model-response-message-content"]').length,Math.round(first?.getBoundingClientRect().top||0),Math.round(last?.getBoundingClientRect().top||0),first?.closest('[aria-hidden="true"]')?1:0,all('.model-response-text').length,first?.querySelector('.query-text')?.textContent?.length||0,replies[0]?.querySelector('.model-response-text')?.textContent?.length||0,all('.query-text').filter(visible).length]
   }
   if(walk&&more)sc.scrollTo({top:Math.max(0,sc.scrollTop-Math.max(240,sc.clientHeight*.65)),behavior:'instant'})
 }
 return {url,title,messages,busy,more,position,meta,incomplete:messages.length<turns.length,problem:messages.length?'':'EMPTY311'}
}
