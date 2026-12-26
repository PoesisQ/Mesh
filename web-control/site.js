'use strict';
// Shared by official-site history and automatic receipt collection.
// Only serialize math when the site exposes it. Keep the original plain
// layout for other messages, and never change the pre-send fingerprint.
function meshMarkup319(){
 const norm=s=>String(s||'').replace(/\u00a0/g,' ').replace(/\u200b/g,'').trim();
 const visible=x=>!!x&&x.getClientRects().length>0&&!x.closest('[hidden],[inert],[aria-hidden=true]')&&getComputedStyle(x).visibility!=='hidden';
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
 return {mathProse,citationName}
}
globalThis.meshMarkup319=meshMarkup319;
function answerText319(parts){
 const {mathProse}=meshMarkup319();
 return parts.map(n=>mathProse(n)||n.innerText.trim()).join('\n\n').trim()
}
// Injected in the isolated world of one operator-linked tab. UI only.
async function page32(op,p){
 const delay=ms=>new Promise(r=>{
   if(document.hidden&&globalThis.chrome?.runtime?.id){
     chrome.runtime.sendMessage({op:'ui-delay',ms}).then(ok=>ok?r():setTimeout(r,ms),()=>setTimeout(r,ms));return
   }
   // A hidden tab may delay timers for a minute. React to its next UI update, too.
   let timer,obs;
   const start=performance.now(),done=()=>{obs?.disconnect();clearTimeout(timer);r()};
   if(document.hidden&&ms<600){
     obs=new MutationObserver(()=>{if(performance.now()-start>=ms)done()});
     obs.observe(document.documentElement,{subtree:true,childList:true,attributes:true})
   }
   timer=setTimeout(done,ms)
 });
 const ok=(x,m)=>{if(!x)throw Error(m);return x};
 const same=()=>{
   const u=new URL(location.href);
   ok(!u.username&&!u.password&&u.origin+u.pathname.replace(/\/+$/,'')===p.url,'对话变了。请回原来的标签页。')
 };
 const visible=x=>x&&x.getClientRects().length&&getComputedStyle(x).visibility!=='hidden';
 const all=(s,root=document)=>[...root.querySelectorAll(s)].filter(visible);
 const one=(nodes,why)=>ok(nodes.length===1&&nodes[0],why);
 const title=x=>[x.getAttribute('aria-label'),x.innerText].filter(Boolean).join(' ').replace(/\s+/g,' ').trim();
 const enabled=x=>!x.disabled&&x.getAttribute('aria-disabled')!=='true'&&!x.querySelector('mat-icon[fonticon="lock"]')&&!/\b(lock|unavailable)\b|已锁定|不可用/i.test(x.innerText);
 const click=x=>{same();ok(enabled(x),'官网未开放此项。');x.click()};
 const until=async(fn,why,n=25)=>{
   const start=Date.now();
   for(let i=0;i<n;i++){same();const v=fn();if(v)return v;if(Date.now()-start>n*185)break;await delay(120)}
   throw Error(why)
 };
 const menu=()=>all('[role=menuitemradio],[role=menuitem],[role=option]');
 const selected=x=>['aria-checked','aria-selected'].some(a=>x.getAttribute(a)==='true');
 const match=(x,re)=>re.test(title(x));
 const normal=s=>s.replace(/\r\n?/g,'\n').replace(/\u00a0/g,' ').trim();
 // Gemini turns numbered lines into real lists on paste. innerText omits
 // the browser-generated numbers. Only reconstruct unambiguous ordered items.
 const listText=(x,posted=false)=>{
   if(p.site!=='Gemini'||!x.querySelector('ol'))return null;
   const rows=[];
   for(const n of x.childNodes){
     if(n.nodeType===8||n.nodeType===3&&!n.textContent.trim())continue;
     // A posted .query-text has a generated H5 summary preceding the full blocks.
     // Never skip a heading in an editable draft, or inside the actual question.
     if(posted&&!x.isContentEditable&&n===x.firstElementChild&&n.nodeName==='H5')continue;
     if(n.nodeName==='P'){
       if(n.querySelector('img,[contenteditable=false],ol,ul'))return null;
       rows.push(n.innerText.trim()===''?'':n.innerText);continue
     }
     if(n.nodeName!=='OL'||n.reversed||!n.childElementCount||n.type&&n.type!=='1')return null;
     let no=n.start;
     for(const li of n.childNodes){
       if(li.nodeType===8||li.nodeType===3&&!li.textContent.trim())continue;
       if(li.nodeName!=='LI'||li.dataset.list&&li.dataset.list!=='ordered'
          ||li.querySelector('li,ul,ol,img,[contenteditable=false]:not(.ql-ui:empty),.ql-ui:not(:empty)')
          ||/\bql-indent-\d+/.test(li.className))return null;
       if(li.hasAttribute('value'))no=li.value;
       rows.push(no+'. '+li.innerText);no++
     }
   }
   return normal(rows.join('\n'))
 };
 const text=x=>{
   if(typeof x.value==='string')return normal(x.value);
   if(!x.textContent?.replace(/[\s\u200B\uFEFF]/g,'')&&!x.querySelector('img,[contenteditable=false]'))return '';
   // The website may put a full, non-editable suggested prompt inside the empty paragraph.
   // Ignore that widget alone. Leave any typed text, mentions and user files intact.
   if(p.site==='ChatGPT'&&x.querySelector(':scope > p.placeholder > span.ProseMirror-widget[aria-hidden=true][contenteditable=false]')){
     const copy=x.cloneNode(true);
     for(const w of copy.querySelectorAll(':scope > p.placeholder > span.ProseMirror-widget[aria-hidden=true][contenteditable=false]'))w.remove();
     if(!copy.textContent.replace(/[\s\u200B\uFEFF]/g,'')&&!copy.querySelector('img:not(.ProseMirror-separator),[contenteditable=false]'))return ''
   }
   const ordered=listText(x);
   if(ordered!==null)return ordered;
   const lines=[...x.childNodes];
   if(lines.length&&lines.every(n=>n.nodeName==='P'))return normal(lines.map(t=>t.innerText.trim()===''?'':t.innerText).join('\n'));
   return normal(x.innerText??'')
 };
 const editor=()=>{
   const g=p.site==='ChatGPT';
   const groups=g?['#prompt-textarea','[aria-label="Ask ChatGPT"][contenteditable],textarea[aria-label="Ask ChatGPT"]','form [role=textbox][contenteditable=true],form textarea','[data-lexical-editor=true],.ProseMirror[contenteditable=true]']:['rich-textarea .ql-editor[contenteditable=true]','rich-textarea [contenteditable=true]','input-area-v2 [contenteditable=true],.input-area-container [contenteditable=true]','[contenteditable=true].ql-editor'];
   groups.push('[role=textbox][contenteditable=true]','[contenteditable=true]','textarea[placeholder]');
   let counts=[];
   for(const group of groups){
     const found=all(group).filter(x=>!x.closest('pre,code,.cm-editor,[data-message-author-role],model-response,user-query,[aria-hidden="true"]')&&!/edit code|编辑代码/i.test(x.getAttribute('aria-label')||'')&&!x.disabled&&x.getAttribute('contenteditable')!=='false');
     counts.push(found.length);
     if(found.length===1)return found[0];
     const focused=found.filter(x=>x===document.activeElement);
     if(focused.length===1)return focused[0]
   }
   const dialog=all('[role=dialog]').at(-1);
   if(dialog)throw Error('官网有弹窗。请先处理这段对话上方的提示。');
   throw Error('未定位聊天输入区 '+counts.join('/')+' · '+document.readyState)
 };
 const wrap=el=>el.closest('form,input-area-v2,.input-area-container,chat-input')||el.closest('[data-testid*=composer],fieldset')||el.parentElement.parentElement;
 const modelButton=()=>one(all('button').filter(b=>match(b,p.site==='ChatGPT'?/Select ChatGPT model|选择 ChatGPT 模型|选择模型/i:/mode picker|模式选择|选择模式|切换模式/i)),'无法确认官网的模型按钮。');
 const names={low:/\bLow\b|低/i,medium:/\bMedium\b|中等|适中/i,high:/\bHigh\b|高/i,xhigh:/\bExtra High\b|\bxhigh\b|极高|超高/i};
 Object.assign(names,{minimal:/\bMinimal\b|最低/i,max:/\bMax\b|最高/i,ultra:/\bUltra\b|超强/i,persistent:/\bPersistent\b|持续/i});
 const matchesPower=(s,key)=>!!names[key]?.test(s)&&!(key==='high'&&names.xhigh.test(s));
 const modelText=()=>p.model.replace(/^GPT-/,'');
 const currentGpt=()=>title(modelButton()).includes(modelText())&&(!p.effort||matchesPower(title(modelButton()),p.effort));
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
     if(!p.effort)return;
     if(!all('[role=slider]').length&&!currentGpt())click(modelButton());
     if(!currentGpt()||all('[role=slider]').length){
       const slider=await until(()=>all('[role=slider]')[0],'没找到强度滑杆。请在官网选择档位。');
       const power=slider.closest('[role=menuitem]')||slider;
       const label=()=>[slider.getAttribute('aria-valuetext')||'',...all('[role=status]',slider.closest('[role=menu]')||document).map(title),...menu().filter(m=>match(m,/Select model|选择模型/i)).map(title)].join(' ');
       for(let i=0;i<6&&!matchesPower(label(),p.effort);i++){
          const index=['low','medium','high','xhigh'].findIndex(k=>matchesPower(label(),k));
          ok(index>=0,'无法识别强度名称。请在网页选好档位。');
          ok(['low','medium','high','xhigh'].includes(p.effort),'未识别此滑杆的档位');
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
 // Gemini has shipped both flat and nested menus, in English and Chinese.
 // Only use controls associated with the composer, never labels inside an answer.
 const safeGem=x=>!x.closest('user-query,model-response,pre,code,[contenteditable=true],[data-message-author-role],nav,[role=navigation],[aria-hidden=true]');
 const tagGem=x=>[x.getAttribute('aria-label'),x.getAttribute('title'),x.innerText].filter(Boolean).join(' ').replace(/\s+/g,' ').trim();
 const gemPicker=/\b(?:mode|model)[ -]?(?:picker|selector|switcher)|(?:pick|choose|change|switch|select)(?: a| the| gemini)? (?:mode|model)\b|(?:模型|模式)(?:选择|切换|选单)|(?:切换|选择|更改|更换|选取|挑选)(?:\s*Gemini\s*)?(?:模型|模式)/i;
 const powerPicker=/thinking (?:level|depth|effort|budget)|(?:思考|推理)(?:强度|级别|等级|程度|深度|档位|水平|时长)|思考層級|思考等級/i;
 const dataGem=x=>[x.getAttribute('data-test-id'),x.getAttribute('data-testid'),x.id].filter(Boolean).join(' ');
 const modelCode=s=>String(s||'').normalize('NFKC').toLowerCase().replace(/gemini\s*/g,'').trim();
 const gemKnown=/\b(?:neon|helium|hydrogen|carbon|flash|pro|auto|fast)\b|自动选择|快速模式/i;
 function gemButton(){
   const items=all('button,[role=button],[role=combobox]').filter(x=>safeGem(x)&&!x.closest('[role=menu],[role=listbox],.cdk-overlay-pane')&&!x.parentElement?.closest('button'));
   const root=wrap(editor());
   const filters=[
     b=>/(?:bard-|gemini-)?(?:mode|model)-(?:picker|switcher|selector)(?:-button)?(?:$|\s)/i.test(dataGem(b))||b.closest('bard-mode-switcher,model-selector,model-switcher'),
     b=>gemPicker.test(tagGem(b)),
     b=>root.contains(b)&&gemKnown.test(tagGem(b))&&b.hasAttribute('aria-haspopup')&&!powerPicker.test(tagGem(b))
   ];
   for(const filter of filters){
     const hits=items.filter(filter),near=hits.filter(x=>root.contains(x));
     if(near.length===1)return near[0];if(hits.length===1)return hits[0]
   }
   return null
 }
 const gemMenu=()=>all('[role=menuitemradio],[role=menuitem],[role=option],[role=radio],[role=menuitemcheckbox],[role=listbox] button,[role=menu] button,.cdk-overlay-pane button,[role=dialog] button,mat-option,mat-radio-button,button[data-test-id*="mode-option"]').filter(x=>safeGem(x)&&!x.parentElement?.closest('[role=menuitemradio],[role=option],[role=radio],mat-option'));
 const gemOn=x=>selected(x)||x.getAttribute('aria-pressed')==='true'||x.getAttribute('data-state')==='checked'||x.getAttribute('aria-current')==='true'||/(?:^|\s)(?:selected|checked|mat-mdc-option-active-selected|mdc-list-item--selected|mat-mdc-radio-checked)(?:\s|$)/.test(x.className)||!!x.querySelector('input:checked,[aria-checked=true],[aria-selected=true],mat-icon[fonticon="check"],mat-icon[fonticon="done"],[data-test-id="selected-icon"]')||/(?:^|\s)(?:selected|已选中|当前所选)(?:\s|$)/i.test(tagGem(x));
 const modelMatch=(s,name)=>{
   const raw=modelCode(name),label=modelCode(s);
   if(!raw)return false;
   const parts=raw.match(/^(\d+(?:\.\d+)*)\s+(.+)$/),token=parts?parts[2]:raw;
   const words=label.replace(/[^a-z0-9.\u3400-\u9fff]+/g,' ').trim().split(/\s+/);
   if(!(' '+words.join(' ')+' ').includes(' '+token+' ')&&!label.includes('模型'+token))return false;
   const at=words.indexOf(token.split(' ')[0]),version=words[at-1];
   if(!parts)return true;
   if(version&&/^\d+(?:\.\d+)*$/.test(version))return Number(version)===Number(parts[1]);
   // The compact control abbreviates the 4-series family to its codename.
   return Number(parts[1])===4&&/^(neon|helium|hydrogen|carbon)$/.test(token)
 };
 const gemPower=s=>{
   const text=s.normalize('NFKC').toLowerCase().replace(/thinking (level|depth|effort)|(?:思考|推理)(强度|级别|等级|程度|深度|档位|水平|时长)/g,' ');
   if(/\b(?:xhigh|extra high|very high|highest|max)\b|极高|超高|最高|最低/.test(text))return '';
   const levels=[['low',/(?:^|\W)(?:low|低)(?=\W|$)/],['medium',/(?:^|\W)(?:medium|中等|适中|中)(?=\W|$)/],['high',/(?:^|\W)(?:high|高)(?=\W|$)/]];
   const seen=levels.filter(([,re])=>re.test(text));return seen.length===1?seen[0][0]:''
 };
 async function gem(adjust,inspect=false){
   const requested=p.effort||'';
   if(requested)ok(['low','medium','high'].includes(requested),'Gemini 可选低、中、高。请重选思考强度。');
   const button=()=>ok(gemButton(),'找不到 Gemini 的模型按钮。可改选「沿用官网当前设置」。');
   await until(()=>gemButton(),'找不到 Gemini 的模型按钮。可改选「沿用官网当前设置」。',16);
   const shown=()=>tagGem(button()),seen=()=>modelMatch(shown(),p.model);
   const choices=()=>gemMenu().filter(x=>!powerPicker.test(tagGem(x))&&modelMatch(tagGem(x),p.model));
   const trigger=()=>{
     const list=[...new Set([...gemMenu(),...all('button,[role=button]').filter(x=>safeGem(x)&&wrap(editor()).contains(x))])].filter(x=>x!==gemButton()&&powerPicker.test(tagGem(x)));
     return list.length===1?list[0]:null
   };
   const levels=()=>gemMenu().filter(x=>!powerPicker.test(tagGem(x))&&gemPower(tagGem(x))&&!/\b(neon|helium|hydrogen|carbon|auto)\b/i.test(tagGem(x)));
   const chosen=()=>choices().length===1&&gemOn(choices()[0]);
   const selectedPower=()=>{const found=levels().filter(gemOn);return found.length===1?gemPower(tagGem(found[0])):trigger()?gemPower(tagGem(trigger())):''};
   const collapse=async()=>{
     const b=gemButton();if(!b)return;
     if(b.getAttribute('aria-expanded')==='true')b.click();
     else if(opened&&gemMenu().length&&b.getAttribute('aria-expanded')!=='false'){
       gemMenu()[0].dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',code:'Escape',keyCode:27,bubbles:true,cancelable:true}))
     }
     opened=false
   };
   let opened=false;
   const menuVisible=()=>choices().length||trigger()||levels().length||gemMenu().some(x=>gemKnown.test(tagGem(x)));
   const open=async()=>{
     if(!menuVisible()&&button().getAttribute('aria-expanded')!=='true'){click(button());opened=true}
     await until(menuVisible,'Gemini 的模型菜单没有展开。原文已保存。',20)
   };
   const power=async()=>{
     if(levels().length)return;
     const t=await until(trigger,'当前模型没有显示思考强度选项。可只选模型，沿用官网强度。',12);
     click(t);opened=true;
     await until(()=>levels().length,'官网没有显示低、中、高选项。请检查当前模型。',16)
   };
   try{
     if(!inspect&&seen()&&(!requested||gemPower(shown())===requested))return;
     await open();
     if(inspect){
       const models=[...new Set(gemMenu().filter(x=>enabled(x)&&!powerPicker.test(tagGem(x))&&!/upgrade|升级|unlock|解锁/i.test(tagGem(x))).map(x=>(tagGem(x).match(/(?:\d+(?:\.\d+)?\s+)?(?:Neon|Helium|Hydrogen|Carbon|Flash|Pro|Auto)\b/i)||[])[0]).filter(Boolean))];
       const mode=shown().slice(0,80),active=gemMenu().filter(x=>gemOn(x)&&gemKnown.test(tagGem(x))).map(x=>tagGem(x).slice(0,60));
       if(trigger()&&!levels().length)await power();
       return {ok:true,mode,active,models,levels:[...new Set(levels().filter(enabled).map(x=>gemPower(tagGem(x))))],effort:selectedPower()||gemPower(mode)}
     }
     if(!seen()&&!chosen()){
       ok(adjust,'Gemini 的模型已改变，尚未发送。');
       if(/carbon/i.test(p.model))ok(choices().length===1&&enabled(choices()[0])&&!/upgrade|升级|unlock|解锁/i.test(tagGem(choices()[0])),'CARBON397');
       const item=one(choices(),'官网没有唯一匹配的「'+p.model+'」。请查看可选模型。');
       click(item);await delay(320);
       if(!seen()&&!chosen())await open();
       await until(()=>seen()||chosen(),'未能确认已切换到「'+p.model+'」。',15)
     }
     if(!requested)return;
     if(seen()&&gemPower(shown())===requested)return;
     if(!levels().length&&!trigger())await open();
     if(selectedPower()===requested)return;
     await power();
     if(selectedPower()===requested)return;
     ok(adjust,'Gemini 的思考强度已改变，尚未发送。');
     click(one(levels().filter(x=>gemPower(tagGem(x))===requested),'当前模型没有这个思考强度。'));
     await delay(320);
     if(seen()&&gemPower(shown())===requested)return;
     if(!levels().length&&!trigger())await open();
     if(selectedPower()!==requested)await power();
     await until(()=>selectedPower()===requested,'未能确认 Gemini 的思考强度，尚未发送。',12);
     // A submenu can replace the model list. Recheck the model separately.
     if(!seen()&&!chosen()){await collapse();await delay(180);await open();ok(seen()||chosen(),'未能确认调档后的 Gemini 模型。')}
   }finally{same();await collapse()}
 }
 const previews=root=>[...root.querySelectorAll('uploader-file-preview')];
 const previewName=(card,f)=>{
   const dot=f.name.lastIndexOf('.'),ext=dot<0?'':f.name.slice(dot+1).toUpperCase(),stem=dot<0?f.name:f.name.slice(0,dot),display=stem;
   const content=card.textContent.trim();
   return content===ext+display||content===display+ext||content===f.name
 };
 const chips=root=>[...new Set([...previews(root),...all('button[aria-label],[role=button][aria-label]',root).filter(x=>!x.closest('uploader-file-preview')&&/^(Remove( |$)|移除|删除附件|删除文件)/i.test(x.getAttribute('aria-label')))])];
 function complete(root){
   const cs=chips(root);
   // Current Gemini: "close <stem>" without file suffix. Only for a verified upload.
   if(p.site==='Gemini'&&p.id&&p.items.length&&globalThis.meshUpload397?.get(p.id)===JSON.stringify(p.items)){
     const labels=all('button[aria-label],[role=button][aria-label]',root).map(x=>(x.getAttribute('aria-label')||'').trim()).filter(s=>/^(close|关闭)\s+\S/i.test(s)).map(s=>s.replace(/^(close|关闭)\s+/i,''));
     // Gemini renders a filename for documents but two generic controls per image.
     // Match only this isolated-world upload, then pin its image controls through send.
     const images=p.items.filter(f=>/\.(?:png|jpe?g|webp)$/i.test(f.name));
     const docs=p.items.filter(f=>!images.includes(f));
     const controls=[...root.querySelectorAll('button[aria-label],[role=button][aria-label]')];
     const removals=controls.filter(b=>/^(Remove attachment|移除附件|删除附件)$/i.test(b.getAttribute('aria-label').trim()));
     const edits=controls.filter(b=>/^(Edit image|编辑图片|编辑图像)$/i.test(b.getAttribute('aria-label').trim()));
     if(images.length&&edits.length===images.length&&removals.length===images.length&&
       labels.length===docs.length&&new Set(labels).size===labels.length&&cs.length<=p.items.length&&
       labels.every(v=>docs.filter(f=>v===f.name||v===f.name.replace(/\.[^.]+$/,'')).length===1)&&
       docs.every(f=>labels.some(v=>v===f.name||v===f.name.replace(/\.[^.]+$/,'')))){
        const pins=globalThis.meshImages399??=new Map();
        const initial=pins.get(p.id);
        if(!initial&&op!=='send')pins.set(p.id,removals);
        return initial?initial.every((btn,i)=>btn===removals[i]&&btn.isConnected):op!=='send'
     }
     if(labels.length===p.items.length&&new Set(labels).size===labels.length&&cs.length<=labels.length&&
       labels.every(v=>p.items.filter(f=>v===f.name||v===f.name.replace(/\.[^.]+$/,'')).length===1)&&
       p.items.every(f=>labels.some(v=>v===f.name||v===f.name.replace(/\.[^.]+$/,''))))return true;
   }
   if(!p.items.length)return !cs.length;
   const cards=previews(root);
   if(cards.length)return cards.length===p.items.length&&cs.length===cards.length&&p.items.every(f=>cards.filter(c=>previewName(c,f)).length===1);
   const labels=cs.map(c=>[c.getAttribute('aria-label')||'',c.parentElement?.innerText||'',c.parentElement?.parentElement?.innerText||''].join('\n'));
   if(cs.length===p.items.length&&p.items.every(f=>labels.some(s=>s.includes(f.name))))return true;
   if(cs.length&&cs.length!==p.items.length)return false;
   const fileCards=all('[data-testid*=attachment],.file-preview,file-preview,.file-chip,.attachment-chip,[aria-label*="file" i],[title]',root);
   return p.items.every(f=>fileCards.some(el=>[el.title,el.getAttribute('aria-label'),el.innerText].some(s=>s?.includes(f.name))));
 }
 const sendButton=root=>all('button',root).filter(b=>/^(Send|Send prompt|Send message|提交|发送|发送提示|发送消息)$/i.test(b.getAttribute('aria-label')||b.innerText.trim()));
 // Some Gemini drafts keep the question while dropping *all* files. Only
 // re-stage the same verified bytes, never a message with a send baseline.
 const recoverKey='restage319.'+p.id;
 const cleanTray=(box,field,staging=false)=>{
   if(p.site!=='Gemini'||!p.id||!p.items?.length||p.phase!=='ready'||p.baseline||
      !p.prompt||text(field)!==normal(p.prompt)||
      !field.isConnected||!box.contains(field)||!box.querySelector('uploader'))return false;
   const trays=box.querySelectorAll('.attachment-preview-wrapper');
   const fresh=trays.length===0&&box.querySelector('.simplified-file-uploader')&&!box.querySelector('[class*=attachment],[class*=preview]');
   if(box.querySelector('.with-file-preview')||box.matches('.with-file-preview')||
     !fresh&&(trays.length!==1||trays[0].childElementCount||trays[0].textContent.trim())||
     chips(box).length||box.querySelector('[role=progressbar],[aria-busy=true],.file-preview,[data-testid*=attachment-item],.file-chip,.attachment-chip')||
     field.querySelector('img,[contenteditable=false]')||
     [...box.querySelectorAll('input[type=file]')].some(x=>x.files?.length)||
     [...box.querySelectorAll('[aria-label]')].some(x=>/^(close\s|remove\s|edit image|关闭\s|移除|删除附件|编辑图[像片])/i.test(x.getAttribute('aria-label').trim())))return false;
   const pr=normal(p.prompt).replace(/\s+/g,' ');
   return !all('user-query,[data-message-author-role=user]').some(x=>normal(x.innerText).replace(/\s+/g,' ').includes(pr))
      &&(staging||sendButton(box).length===1&&enabled(sendButton(box)[0]))
 };
 async function draftKey319(){
   const raw=new TextEncoder().encode(JSON.stringify([p.url,p.prompt,p.items]));
   return [...new Uint8Array(await crypto.subtle.digest('SHA-256',raw))].map(v=>v.toString(16).padStart(2,'0')).join('')
 }
 // A background Gemini tab can suspend rendering indefinitely. The form
 // then changes to with-file-preview but its preview template never paints.
 // Only evidence packages (independent, in-file challenges) can use this
 // path. Do not confuse a suspended preview with an empty upload tray.
 const sealedReview=()=>p.site==='Gemini'&&p.id&&p.phase==='ready'&&!p.new397&&
   p.items?.length>0&&p.items.length<=10&&p.proof319===true&&
   p.items.every(x=>/^R\d+-(?:Report|Methods|Evidence|File-\d+|Tables-\d+)\.[a-z0-9]+$/i.test(x.name));
 function pendingTray(box){
   const tray=box.querySelector('.attachment-preview-wrapper');
   return document.hidden&&box.querySelector('.with-file-preview')&&tray&&!tray.childElementCount&&
     !tray.textContent.trim()&&!chips(box).length&&!box.querySelector('[role=progressbar],[aria-busy=true]')&&
     ![...box.querySelectorAll('[aria-label]')].some(x=>/^(close\s|remove\s|edit image|关闭\s|移除|删除附件|编辑图[像片])/i.test(x.getAttribute('aria-label').trim()))&&tray
 }
 function trace319(box,field,digest){
   const traces=globalThis.meshPackages319??=new Map();
   traces.get(p.id)?.release();
   const record={box,field,digest,at:Date.now(),sealed:false};
   const edits=event=>{if(event.isTrusted)record.edited=true};
   const events=['drop','paste','input','keydown','pointerdown'];
   for(const type of events)box.addEventListener(type,edits,true);
   const warnings=new MutationObserver(()=>{
     if(all('mat-snack-bar-container,[role=alert],[class*=snack],[class*=toast]').some(n=>
       !n.closest('model-response,user-query')&&/not be uploaded|limit|fail|error|try again|failed|出错|失败|上限|无法|超出|重试|最多上传/i.test(n.innerText)))record.failed=true
   });
   warnings.observe(document.body,{subtree:true,childList:true});
   const expiry=setTimeout(()=>record.release(),600000);
   record.release=()=>{
      clearTimeout(expiry);warnings.disconnect();
      for(const type of events)box.removeEventListener(type,edits,true);
      if(traces.get(p.id)===record)traces.delete(p.id)
   };
   traces.set(p.id,record);
   return record
 }
 async function deferred319(box,field){
   if(!sealedReview()||!pendingTray(box)||!['send','verify'].includes(op)||
      globalThis.meshUpload397?.get(p.id)!==JSON.stringify(p.items))return false;
   const hash=await draftKey319();
   const record=globalThis.meshPackages319?.get(p.id);
   if(!record||record.edited||record.failed||record.box!==box||record.field!==field||record.digest!==hash||
      field!==editor()||!field.isConnected||text(field)!==normal(p.prompt))return false;
   const tray=pendingTray(box),go=sendButton(box);
   if(!tray||go.length!==1||!enabled(go[0]))return false;
   if(op==='send')return !!p.baseline&&record.sealed&&record.tray===tray&&record.button===go[0];
   if(p.baseline)return false;
   if(record.tray!==tray||record.button!==go[0]){
     Object.assign(record,{tray,button:go[0],at:Date.now(),sealed:false});
     return false
   }
   if(Date.now()-record.at<9000)return false;
   record.sealed=true;
   return true
 }
 async function recoverTray(box,field){
   if(op!=='verify'||p.stageKey!=='prepared.'+p.id||!globalThis.chrome?.storage?.local||!cleanTray(box,field)||
      globalThis.meshUpload397?.get(p.id)!==JSON.stringify(p.items))return;
   const state=await chrome.storage.local.get([p.stageKey,recoverKey]);
   if(!state[p.stageKey]||state[recoverKey]||p.items.length>10||p.new397||
      p.items.some(f=>/\.(csv|tsv)$/i.test(f.name)))return;
   const observations=globalThis.meshEmpty319??=new Map(),initial=observations.get(p.id);
   if(!initial||initial.field!==field||initial.box!==box||initial.rev!==p.rev){
     observations.set(p.id,{field,box,rev:p.rev,at:Date.now()});return
   }
   if(Date.now()-initial.at<12500)return;
   const digest=await draftKey319();
   same();if(!cleanTray(box,field)||field!==editor())return;
   await chrome.storage.local.set({[recoverKey]:digest});
   await chrome.storage.local.remove(p.stageKey);
   observations.delete(p.id);
   throw Error('官网保留了问题，但附件栏为空。等待重新附加原件。')
 }
 const attachmentInputs=(box,n)=>{
   const accepts=x=>{
     if(!x.accept||x.accept==='*/*'||x.accept==='*')return true;
     const types=x.accept.toLowerCase().split(',').map(k=>k.trim());
     const mime={md:'text/markdown',csv:'text/csv',txt:'text/plain',pdf:'application/pdf',zip:'application/zip',jpg:'image/jpeg',png:'image/png',mp4:'video/mp4'};
     return p.items?.length&&p.items.every(f=>{
       const ext=f.name.split('.').pop().toLowerCase(),kind=mime[ext];
       return types.includes('.'+ext)||kind&&(types.includes(kind)||types.includes(kind.split('/')[0]+'/*'))
     })
   };
   const pick=r=>[...r.querySelectorAll('input[type=file]:not([disabled])')].filter(x=>!x.webkitdirectory&&(x.multiple||n===1)&&accepts(x)&&!x.closest('model-response,user-query,[data-message-author-role]'));
   const local=pick(box),found=local.length?local:pick(document);
   if(p.site==='Gemini'){
     const inner=found.filter(x=>x.parentElement.tagName==='UPLOADER');
     if(inner.length===1)return inner
   }
   return found
 };
 const receipt=()=>({model:p.model||'官网当前设置',effort:p.effort||'',files:p.items.length});
 let touched=false;
 try{
   same();
   if(op==='draft397'||op==='isolate397'){
     ok(p.new397&&p.site==='Gemini'&&/^https:\/\/gemini\.google\.com\/(?:u\/\d+\/)?app$/.test(p.url),'WRONG_WEB');
     const el=editor(),form=wrap(el),value=text(el);
     if(!value||value===normal(p.prompt||''))return {ok:true,digest:''};
     ok(!chips(form).length&&!all('model-response,user-query,[data-message-author-role]').length&&!el.querySelector('img,[contenteditable=false]'),'网页上有其他内容，已保留。');
     const digest=[...new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(value)))].map(x=>x.toString(16).padStart(2,'0')).join('');
     if(op==='draft397')return {ok:true,digest};
     // Clear only the duplicate in the extension-created tab. The original stays untouched.
     ok(p.match397===digest&&text(editor())===value&&el.isConnected&&!chips(form).length,'网页草稿已变化，已保留。');
     same();el.focus();
     const sel=window.getSelection(),range=document.createRange();
     range.selectNodeContents(el);sel.removeAllRanges();sel.addRange(range);
     ok(document.execCommand('delete',false),'新标签的草稿未分离。');
     await delay(300);same();ok(!text(editor()),'新标签的草稿未分离。');
     return {ok:true}
   }
   if(op==='visibility35')return {ok:true,hidden:document.hidden};
   if(op==='stage35'){
     const cache=globalThis.kiwiStaged35??=new Map();
     const key=p.id+'-'+p.index;
     if(p.slice===0)cache.set(key,[]);
     const pieces=cache.get(key);
     ok(pieces&&pieces.length===p.slice,'附件分段顺序有变，请重新打开这条任务。');
     const raw=atob(p.body),bytes=new Uint8Array(raw.length);
     for(let i=0;i<raw.length;i++)bytes[i]=raw.charCodeAt(i);
     pieces.push(bytes);
     if(p.slice===0)setTimeout(()=>{if(cache.get(key)===pieces)cache.delete(key)},1800000);
     return {ok:true}
   }
   if(['baseline','identify397','collect34','stop34','download34'].includes(op)){
     let stop=all('button[aria-label],button[data-testid]').find(b=>/stop (generating|response|streaming)|停止(生成|回答|回复)|stop-button/i.test(title(b)+' '+b.dataset.testid));
     const g=p.site==='ChatGPT';
     const queued315=all('button[aria-label],[role=status],[data-testid*="queue"],[role=alert]').some(x=>
       /^(?:remove (?:message )?from queue|cancel queued (?:message|prompt)|message queued|in queue|从队列中移除|取消排队|已加入队列|消息已排队|排队中)(?:$|[，。 ·])/i.test((x.getAttribute('aria-label')||x.innerText||'').trim()));
     let turns=all(g?'[data-message-author-role="assistant"],[data-message-author-role="user"]':'model-response,user-query,[data-message-author-role="assistant"],[data-message-author-role="model"],[data-message-author-role="user"]');
     if(g&&!turns.length){
       const speakers=all('.bg-user-message,h4.sr-only,h5.sr-only,[role=heading].sr-only')
         .filter(x=>x.matches('.bg-user-message')||/^(ChatGPT said|ChatGPT 说|ChatGPT 说道|ChatGPT 回复)/i.test(x.innerText.trim()));
       turns=speakers.map(x=>x.matches('.bg-user-message')?x:x.nextElementSibling||x.parentElement).filter(Boolean)
     }
     const isUser=x=>x.matches('.bg-user-message,user-query,[data-message-author-role="user"]');
     const compact=x=>normal(x||'').replace(/\s+/g,' ');
     const isQuestion315=user=>user&&[...all('.query-text,.whitespace-pre-wrap,[data-testid="user-message"]',user),user].some(n=>{
       const t=compact(n.innerText),pr=compact(p.prompt);
       if(!g&&n.matches('.query-text')&&n.querySelector('ol'))return compact(listText(n,true))===pr;
       if(n.matches('.query-text,.whitespace-pre-wrap,[data-testid="user-message"]')&&compact(n.textContent)===pr)return true;
       return t===pr||t.endsWith(' '+pr)||t===compact([...(p.items||[]).map(i=>i.name),pr].join(' '))
     });
     async function fingerprint315(rows){
       const a=rows.filter(x=>!isUser(x)).at(-1);
       let nodes=[];
       if(a)for(const s of g?['.markdown']:['.model-response-text','message-content','.markdown']){nodes=all(s,a);if(nodes.length)break}
       const body=a?(nodes.length?nodes:[a]).map(n=>n.innerText.trim()).join('\n\n').trim():'';
       const key=a?.getAttribute('data-message-id')||a?.closest('[data-turn-id]')?.getAttribute('data-turn-id')||a?.id||'';
       return [...new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(JSON.stringify([key,body,rows.length]))))].map(x=>x.toString(16).padStart(2,'0')).join('')
     }
     // A later question can be present even after the correct answer appears.
     // Only accept a historical pair with the exact pre-click fingerprint.
     if(['collect34','download34'].includes(op)&&p.baseline&&p.prompt){
       for(let i=turns.length-2;i>=0;i--){
         if(!isUser(turns[i])||isUser(turns[i+1])||!isQuestion315(turns[i]))continue;
         if(await fingerprint315(turns.slice(0,i))!==p.baseline)continue;
         if(i+2<turns.length&&isUser(turns[i+2])){turns=turns.slice(0,i+2);stop=null}
         break
       }
     }
     const answer=turns.filter(x=>!isUser(x)).at(-1),user=turns.filter(isUser).at(-1);
     const promptMatches=()=>isQuestion315(user);
     if(op==='identify397')return {ok:true,matched:!!promptMatches()&&turns.filter(isUser).length===1};
     if(op==='stop34'){
        if(stop&&promptMatches())click(stop);
        return {ok:true,clicked:!!stop&&!!promptMatches()}
     }
     let pieces=[];
     if(answer)for(const s of g?['.markdown']:['.model-response-text','message-content','.markdown']){pieces=all(s,answer);if(pieces.length)break}
     const prose=answer?(pieces.length?pieces:[answer]).map(n=>n.innerText.trim()).join('\n\n').trim():'';
     const receiptText=op==='collect34'&&answer?answerText319(pieces.length?pieces:[answer]):prose;
     const ident=answer?.getAttribute('data-message-id')||answer?.closest('[data-turn-id]')?.getAttribute('data-turn-id')||answer?.id||'';
     const digest=[...new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(JSON.stringify([ident,prose,turns.length]))))].map(x=>x.toString(16).padStart(2,'0')).join('');
     if(op==='baseline'){
       if(p.new397)ok(!turns.length,'这个标签页已有消息，已保留原对话。');
       if(!g&&p.phase==='ready'){
         const promo=all('[role=dialog][aria-label="Gemini Feature Information"]').find(x=>x.innerText.includes('connecting your Google apps'));
         const skip=promo&&all('button',promo).find(x=>x.innerText.trim()==='Use without content apps');
         if(skip){click(skip);await until(()=>!visible(promo),'请先关闭官网提示')}
       }
       if(!all('[role=dialog]').length&&p.phase==='ready')editor();return {ok:true,busy:!!stop||queued315,queued315,baseline:digest}}
     // A completed but different question must not keep the worker polling forever.
     if(!g&&op==='collect34'&&p.id&&p.baseline&&user&&!stop&&answer&&prose&&turns.at(-1)===answer
         &&digest!==p.baseline&&!answer.closest('[aria-busy=true]')&&!promptMatches()){
       const seen=globalThis.meshReplyMismatch399??=new Map();
       const now=Date.now(),old=seen.get(p.id);
       if(!old||old.digest!==digest)seen.set(p.id,{digest,at:now});
       else if(now-old.at>15000){
         seen.delete(p.id);
         const q=all('.query-text',user).at(-1)||user;
         const actual=compact(q.innerText),expected=compact(p.prompt);
         const sameWords=actual===compact(p.prompt.replace(/^\d+\. /gm,''));
         const sameNumbers=actual===compact(p.prompt.replace(/^(\d+\.) /gm,'$1'));
         const kind=sameWords?'缺少序号':sameNumbers?'编号空格':q.querySelector('ol')?'列表格式':'内容有变化';
         throw Error('官网已回复，问题与原稿不一致（'+kind+'，'+actual.length+' / '+expected.length+' 字）。请核对原对话。继续处理只会收件。')
       }
     }else if(op==='collect34'&&p.id)globalThis.meshReplyMismatch399?.delete(p.id);
     if(stop||!answer||turns.at(-1)!==answer||!promptMatches()||digest===p.baseline||answer.closest('[aria-busy=true]')){
       const generating=!!stop||!!answer?.closest('[aria-busy=true]')||!!all('model-response [role=progressbar],model-response [aria-busy=true],[data-testid=stop-button],.thinking-indicator,.response-loading').length;
       const pending=generating||queued315;
       const reason315=queued315?'官网排队中':generating?'官网正在生成':!promptMatches()?'官网还没显示本次提问':digest===p.baseline?'回复尚未更新':'官网已显示提问，暂未回复';
       return {ok:true,waiting:true,reason315,idle315:!pending,progress3152:digest}
     }
     const controls=new Map();
     for(const button of all('a[download],button,[role="button"],a[href]',answer)){
       let name='';
       const prefix=/^(?:Download(?: file)?(?=\s|$)|下载(?:文件)?)\s*/i;
       const labels=[button.getAttribute('aria-label'),button.title,button.innerText,button.textContent]
         .filter(Boolean).map(compact);
       const command=labels.find(t=>prefix.test(t)&&t.replace(prefix,'').trim())||labels.find(t=>prefix.test(t));
       if(button.tagName==='A'&&button.hasAttribute('href')){
         if(button.protocol==='blob:'?new URL(button.href).origin!==location.origin:button.origin!==location.origin&&!button.download)continue;
         name=button.download||(command||button.innerText.trim()).replace(prefix,'')
       }else{
         if(!command)continue;
         name=command.replace(prefix,'').trim();
         if(!name&&button.matches('button,[role=button]')&&/^[^\\/:*?"<>|\n]{1,155}\.[a-z0-9]{1,12}$/i.test(button.innerText.trim()))name=button.innerText.trim();
         for(let parent=button.parentElement,i=0;!name&&parent&&parent!==answer&&i<4;i++,parent=parent.parentElement){
           const names=parent.innerText.split('\n').map(t=>t.trim()).filter(t=>/^[^\\/:*?"<>|]{1,155}\.[a-z0-9]{1,12}$/i.test(t));
           if(names.length===1)name=names[0]
         }
       }
       if(!/^[^\\/:*?"<>|\x00-\x1f]{1,155}\.[a-z0-9]{1,12}$/i.test(name))continue;
       if(controls.has(name))controls.set(name,null);else controls.set(name,button)
     }
     // The Gemini document preview is a sibling of the conversation.
     // A matching name in this answer and its own preview header are both required.
     const canvas=new Map();
     const exportBars=()=>{
       const exports=new Map();
       for(const e of all('button').filter(x=>/^(Export\b|导出)/i.test(title(x)))){
         const bar=e.closest('gem-button')?.parentElement||e.parentElement?.parentElement;
         if(!bar||bar.contains(editor()))continue;
         const labels=bar.innerText.split('\n').map(x=>x.trim()).filter(x=>/^[^\\/:*?"<>|]{1,146}\.[a-z0-9]{1,12}$/i.test(x));
         if(labels.length!==1||!answer.innerText.includes(labels[0]))continue;
         const name=labels[0];exports.set(name,exports.has(name)?null:e)
       }
       return exports
     };
     const exports=new Map();
     if(!g){
       for(const b of all('button[aria-label]',answer)){
         const label=b.getAttribute('aria-label')||'';
         const name=label.match(/^Open (.+) in Canvas$/i)?.[1]||label.match(/^在\s*(?:Canvas|画布)\s*中打开\s*(.+)$/i)?.[1];
         if(!name||!/^[^\\/:*?"<>|\x00-\x1f]{1,146}\.[a-z0-9]{1,12}$/i.test(name)||!answer.innerText.includes(name))continue;
         canvas.set(name,canvas.has(name)?null:b)
       }
       for(const [name,e] of exportBars())if(!controls.has(name)){exports.set(name,e);controls.set(name,e)}
       for(const [name,b] of canvas)if(!controls.has(name))controls.set(name,b)
     }
     if(op==='download34'){
       let control=ok(controls.get(p.name),'本条回答里没有唯一的同名原件');
       if(!g&&control===canvas.get(p.name)){
         click(control);
         control=await until(()=>exportBars().get(p.name),'还没有打开这份文档',70);
         exports.set(p.name,control)
       }
       if(exports.has(p.name)){
         const ext=p.name.slice(p.name.lastIndexOf('.')).toLowerCase();
         const option=()=>menu().filter(n=>n.innerText.trim().toLowerCase()===ext);
         if(!option().length)click(control);
         await until(()=>option().length===1,'当前文档没有原格式下载选项');
         same();click(one(option(),'无法确认唯一的格式选项'))
       }else click(control);
       return {ok:true}
     }
     if(!g&&op==='collect34'&&answer.querySelector('.markdown > .pending')&&document.hidden){
       // Gemini defers reveal animations on background tabs, even after generation stops.
       // Read again once from the same conversation if its composer is still empty.
       if(!p.probe3152)return {ok:true,waiting:true,reason315:'原标签没有显示完整回复',hollow3152:true,progress3152:digest};
       const key='fam-recheck-'+digest.slice(0,14),seen=Number(sessionStorage.getItem(key)||0);
       if(!seen)sessionStorage.setItem(key,String(Date.now()));
       else if(seen>0&&Date.now()-seen>8500&&!text(editor())&&!chips(wrap(editor())).length){
         same();sessionStorage.setItem(key,'-1');
         setTimeout(()=>{if(document.hidden&&location.origin+location.pathname===p.url&&!text(editor())&&!chips(wrap(editor())).length)location.reload()},100)
       }
       return {ok:true,waiting:true}
     }
     if(!prose&&!controls.size)return {ok:true,waiting:true,reason315:'官网回复框还是空的',hollow3152:true,progress3152:digest};
     // A completed message can be a vendor error. Never pass it to the project as an answer.
     if(!g&&op==='collect34'&&p.id&&p.items?.some(f=>/\.(?:csv|tsv)$/i.test(f.name))&&!controls.size){
       const failed=/^(?:I (?:seem to be encountering an error|encountered an error doing what you asked|am having (?:a hard time|trouble))|I'm having (?:a hard time|trouble)|There was (?:an error|a problem)|Something went wrong|我无法.{0,50}语言模型|我只是一个语言模型|我只是.{0,12}(?:AI|模型)|我无法.{0,10}(?:文件|表格|CSV)|抱歉.{0,14}(?:出错|错误|无法读取)|I(?:'m| am) (?:just|only) a language model|I (?:can't|cannot) (?:access|read|see) (?:the |your )?(?:attachment|file|csv)|我似乎遇到了(?:一些)?(?:问题|错误)|出了点问题|发生错误|我在(?:处理|执行).{0,32}(?:遇到|出现).{0,8}(?:错误|问题))/i;
       if(prose.length<340&&failed.test(compact(prose))){
         if(p.probe3152)return {ok:true,waiting:true,reason315:'等原标签检查附件'};
         const key='retry35.'+p.id;
         const memo=(await chrome.storage.local.get(key))[key];
         if(memo){
           if(Date.now()-memo<20000)return {ok:true,waiting:true};
           throw Error('Gemini 没能读取本轮表格。原件已保留，未交给助手。')
         }
         ok(!text(editor())&&!chips(wrap(editor())).length,'已保留草稿，本轮未重试。');
         const redo=all('button[aria-label]',answer).filter(x=>/^(Redo|Retry|重新回答|重做|重新生成|重试)$/i.test(x.getAttribute('aria-label')));
         ok(redo.length===1,'Gemini 未能读取表格。没有找到本轮的重试按钮。');
         await chrome.storage.local.set({[key]:Date.now()});
         same();ok(answer.isConnected&&promptMatches(),'对话已变，本轮未重试。');
         click(redo[0]);await delay(600);
         const again=menu().filter(x=>/^(Try again|Retry|Regenerate|Redo|重新回答|重试|再试一次|重新生成)(?:\s|$)/i.test(x.innerText.trim())&&enabled(x));
         if(again.length===1&&answer.isConnected&&promptMatches())click(again[0]);
         return {ok:true,waiting:true}
       }
     }
     return {ok:true,digest,text:receiptText,files:[...controls.keys()]}
   }
   if(op==='options396'&&p.site==='Gemini'){
      if(p.apply396&&p.model){
         ok(!text(editor()),'网页有未发出的草稿。请先保留它，再试选。');
         await gem(true);await delay(400);
         await gem(false);await delay(240)
      }
      return await gem(false,true)
   }
   if(op==='probe'){
     const el=editor(),menuButton=p.site==='Gemini'?gemButton():modelButton();
     const label=menuButton?title(menuButton).slice(0,86):'沿用官网设置';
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
       const turns=all(gpt?'[data-message-author-role="assistant"],[data-message-author-role="user"]':'model-response,user-query,[data-message-author-role="assistant"],[data-message-author-role="model"],[data-message-author-role="user"]');
       const last=turns.at(-1);
       ok(last&&!last.matches('user-query,[data-message-author-role="user"]')&&!last.closest('[aria-busy="true"]'),'还没看到完整回复。可以在网页选中要带回的部分。');
       const selectors=gpt?['.markdown']:['.model-response-text','message-content','.markdown'];
       let pieces=[];
       for(const sel of selectors){pieces=all(sel,last);if(pieces.length)break}
       const s=answerText319(pieces.length?pieces:[last]);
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
   if(p.new397)ok(!all('model-response,user-query,[data-message-author-role],.bg-user-message').length,'新页面已有消息。');
   if(op==='prepare'){
     const e=editor();
     ok(!text(e)||text(e)===normal(p.prompt),'网页有其他草稿，已保留。请检查输入框中的 '+text(e).length+' 个字符。')
   }
   if(p.site==='Gemini'&&p.id&&op!=='prepare'&&p.items?.length&&!globalThis.meshUpload397?.has(p.id)&&globalThis.chrome?.storage?.local){
     const key='prepared.'+p.id;
     if((await chrome.storage.local.get(key))[key]){
       const active='fresh397.'+p.id,prior=(await chrome.storage.local.get(active))[active];
       if(p.new397&&prior?.url===p.url&&text(editor())===normal(p.prompt))
          (globalThis.meshUpload397??=new Map()).set(p.id,JSON.stringify(p.items))
     }
   }
   if(p.model){if(p.site==='ChatGPT')await gpt(op==='prepare');else await gem(op==='prepare')}
   same();
   const el=editor(),form=wrap(el);
   ok(!el.disabled&&el.getAttribute('aria-disabled')!=='true','官网输入框暂时不可用。');
   const prior=text(el);
   const queue=chips(form);
   const restored=op==='prepare'&&p.site==='Gemini'&&p.stageKey&&globalThis.chrome?.storage?.local&&
     (await chrome.storage.local.get(recoverKey))[recoverKey];
   if(restored)ok(restored===await draftKey319()&&cleanTray(form,el),'草稿或附件已有变化，已保留原内容。');
   if(op==='prepare'&&p.site==='Gemini'&&!complete(form)){
     ok(!form.matches('.with-file-preview')&&!form.querySelector('.with-file-preview')&&
        !form.querySelector('.attachment-preview-wrapper')?.childElementCount,'官网已有附件，已保留草稿。')
   }


   // A covered window can accept attachments. Verify the rendered files before sending.
   if(op==='prepare'&&queue.length&&!complete(form))throw Error('草稿里的附件和本次不同，已保留草稿。');
   if(op==='prepare'&&(!prior||prior===normal(p.prompt)&&p.items.length&&!complete(form))&&!queue.length){
     ok(!form.querySelector('[data-testid*="attachment-item"],.file-preview,[role=progressbar]'),'页面有待确认的附件。');
     let input,dt,picked=false;
     if(p.items.length){
        const inp=attachmentInputs(form,p.items.length);
        input=!restored&&inp.length===1?inp[0]:null;
        if(!restored&&!input&&p.site==='Gemini'&&form.querySelector('uploader')&&form.querySelector('.attachment-preview-wrapper')?.childElementCount===0){
          const menuButton=all('button',form).find(x=>match(x,/Upload & tools|上传和工具|上传与工具/i));
          if(menuButton){
            if(menuButton.getAttribute('aria-expanded')!=='true')click(menuButton);
            const option=await until(()=>all('button,[role=menuitem],[role=option]').find(x=>match(x,/Upload files?|上传文件|从设备上传/i)&&!match(x,/Drive|云端硬盘/i)),'没有找到本地文件菜单');
            let target;
            const capture=e=>{if(e.target.matches?.('input[type=file]')&&form.contains(e.target)){target=e.target;e.preventDefault()}};
            document.addEventListener('click',capture,true);
            try{click(option);await delay(180)}finally{document.removeEventListener('click',capture,true)}
            if(target){input=target;picked=true}
          }
        }
        ok(p.files.length===p.items.length,'网页已有其他文件。');
        if(input?.files?.length){
          ok(prior&&input.files.length===p.items.length,'网页已有其他文件。');
          for(const [i,f] of [...input.files].entries()){
            const hash=[...new Uint8Array(await crypto.subtle.digest('SHA-256',await f.arrayBuffer()))].map(x=>x.toString(16).padStart(2,'0')).join('');
            ok(f.name===p.items[i].name&&hash===p.items[i].sha,'网页已有其他文件。')
          }
        }
        dt=new DataTransfer();
        for(let i=0;i<p.items.length;i++){
           const f=p.files[i],item=p.items[i],key=p.id+'-'+i;
           let b;
           if(f.staged35){
              const chunks=globalThis.kiwiStaged35?.get(key)||[];
              globalThis.kiwiStaged35?.delete(key);
              b=new Uint8Array(await new Blob(chunks).arrayBuffer());
              chunks.length=0
           }else{
              const raw=atob(f.body);b=new Uint8Array(raw.length);
              for(let j=0;j<raw.length;j++)b[j]=raw.charCodeAt(j)
           }
           let hash=[...new Uint8Array(await crypto.subtle.digest('SHA-256',b))].map(x=>x.toString(16).padStart(2,'0')).join('');
           ok(item.name===f.name&&item.sha===hash&&b.length===item.size,'附件与原件不一致。');
           let mime=({txt:'text/plain',md:'text/markdown',csv:'text/csv',png:'image/png',jpg:'image/jpeg',jpeg:'image/jpeg',zip:'application/zip',pdf:'application/pdf',mp4:'video/mp4'})[f.name.split('.').pop().toLowerCase()]||'application/octet-stream';
           dt.items.add(new File([b],f.name,{type:mime}))
        }
     }
     same();ok(el.isConnected&&text(el)===prior&&!chips(form).length,'页面已改变，请重新核对。');
     if(!prior){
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
     }
     // Persist before the first upload. A browser restart or retry must only verify existing files.
     if(dt&&p.id&&globalThis.chrome?.storage?.local){
       const key='prepared.'+p.id;
       ok(!(await chrome.storage.local.get(key))[key],'已选择过这批文件，请先检查原网页。');
       if(restored)ok(cleanTray(form,el)&&el===editor(),'附件栏已有变化，已保留原内容。');
       if(sealedReview()&&cleanTray(form,el,true)){
         const digest=await draftKey319();
         same();ok(editor()===el&&cleanTray(form,el,true),'附件栏已有变化，已保留原内容。');
         trace319(form,el,digest)
       }
       await chrome.storage.local.set({[key]:true});same();
       (globalThis.meshUpload397??=new Map()).set(p.id,JSON.stringify(p.items))
     }
     if(p.site==='Gemini'&&dt&&form.querySelector('uploader')&&!input){
       ok(!p.items.some(f=>/\.(csv|tsv)$/i.test(f.name)),'官网暂未提供表格上传入口，原件还没发送。');
       const active=editor();active.focus();
       active.dispatchEvent(new ClipboardEvent('paste',{bubbles:true,cancelable:true,clipboardData:dt}));
       await delay(1850);
       const notice=all('[role=status],[role=alert],[class*=snack],[class*=toast]').map(x=>x.innerText?.trim()).find(x=>x&&/upload|最多上传|at a time|failed/i.test(x)&&x.length<420);
       if(notice&&!chips(wrap(editor())).length)throw Error('Gemini 上传提示 · 请检查上传数量和格式');
     }
     else if(input?.files.length&&!picked){/* A previous attempt already selected exactly these bytes. */}
     else if(input){
       ok(input.isConnected&&(!input.files.length||picked)&&!chips(wrap(editor())).length,'附件入口已改变。');
       input.files=dt.files;input.dispatchEvent(new Event('input',{bubbles:true}));input.dispatchEvent(new Event('change',{bubbles:true}));if(p.site==='Gemini')await delay(p.items.some(i=>/\.(csv|tsv)$/i.test(i.name))?12000:5200);
     }else if(dt){
       const active=editor();active.focus();
       if(p.site==='Gemini'||prior){
         const drag=(node,type)=>node.dispatchEvent(new DragEvent(type,{dataTransfer:dt,bubbles:true,composed:true,cancelable:true}));
         drag(active,'dragenter');drag(active,'dragover');
         await delay(150);same();
         const drop=all('file-dropzone,drop-zone,.drop-zone,.dropzone,[class*="drop-zone"],[class*=dropzone]').at(-1)||active;
         drag(drop,'dragover');drag(drop,'drop');
       }else active.dispatchEvent(new ClipboardEvent('paste',{bubbles:true,cancelable:true,clipboardData:dt}))
     }
   }
   await delay(220);same();const field=editor(),box=wrap(field);
   ok(text(field)===normal(p.prompt),'输入框内容已变。请回网页核对原文。');
   const loading=all('[role=progressbar],[aria-busy=true]',box);
   if(loading.length||!complete(box)&&!await deferred319(box,field)){
     if(!loading.length)await recoverTray(box,field);
     if(op==='verify'&&!loading.length&&!complete(box)&&!chips(box).length)throw Error('没有识别到本轮附件。请检查官网是否支持这种文件。');
     throw Error('上传未完成，请稍后查看（'+chips(box).length+'/'+p.items.length+'）')
   }
   const go=one(sendButton(box),'暂时找不到发送按钮。请等官网就绪。');
   ok(enabled(go),'上传还没结束，请稍后核对。');
   if(p.model&&p.site==='ChatGPT')ok(currentGpt(),'模型或思考强度发生改变。');
   if(op!=='send')return {ok:true,...receipt()};
   same();touched=true;go.click();globalThis.meshImages399?.delete(p.id);
   globalThis.meshEmpty319?.delete(p.id);globalThis.meshUpload397?.delete(p.id);
   globalThis.meshPackages319?.get(p.id)?.release();
   if(p.id&&globalThis.chrome?.storage?.local)chrome.storage.local.remove(recoverKey).catch(()=>{});
   if(p.new397)return {ok:true,outcome:'unknown',...receipt()};
   await until(()=>!text(editor())&&!chips(wrap(editor())).length,'发送结果未知，请核对原对话。',40);
   return {ok:true,outcome:'submitted',...receipt()}
 }catch(e){return {ok:false,outcome:touched?'unknown':'no-click',error:e.message}}
}
;globalThis.kiwiSite34=page32;
