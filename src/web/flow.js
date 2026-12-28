'use strict';
// One appearance preference for the desktop, and a separate one on each paired device.
const root38=document.documentElement,system38=matchMedia('(prefers-color-scheme:dark)'),reduce38=matchMedia('(prefers-reduced-motion:reduce)');
const app38=location.hostname==='127.0.0.1'&&window.chrome?.webview,themeNames38={system:'跟随系统',light:'浅色',dark:'深色'};
const gl38={full:'M4 10V4h6m4 0h6v6m0 4v6h-6m-4 0H4v-6',exitfull:'M4 10h6V4m4 0v6h6m0 4h-6v6m-4 0v-6H4',close:'M5 5l14 14M19 5 5 19',min:'M4 12h16',max:'M5 5h14v14H5Z',restore:'M9 5h10v10M5 9h10v10H5Z',back:'M20 12H4m7-7-7 7 7 7',check:'M4 12l5 5L20 6',light:'M21 12h-2M5 12H3M12 3v2m0 14v2M5.6 5.6 7 7m10 10 1.4 1.4m0-12.8L17 7M7 17l-1.4 1.4M16.6 12a4.6 4.6 0 1 1-9.2 0 4.6 4.6 0 1 1 9.2 0Z',dark:'M20.8 14.2A9 9 0 0 1 9.8 3.1 9 9 0 1 0 20.8 14.2Z',system:'M12 3a9 9 0 1 0 0 18 9 9 0 1 0 0-18Zm0 0v18M15 7v10m3-7v4',folder:'M3 6a1 1 0 0 1 1-1h5l2 2h9a1 1 0 0 1 1 1v10a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1Z'};
const ease38='cubic-bezier(.22,.86,.25,1)';
let mode38='system',synced38=false,menu38,last38,paint38,asked38=false;
try{let p=localStorage.getItem('fam-appearance');if(Object.hasOwn(themeNames38,p))mode38=p}catch{}
function svg38(k){
 const ns='http://www.w3.org/2000/svg',s=document.createElementNS(ns,'svg'),p=document.createElementNS(ns,'path');
 s.setAttribute('viewBox','0 0 24 24');s.setAttribute('aria-hidden','true');s.classList.add('ink38');p.setAttribute('d',gl38[k]);s.append(p);return s
}
function glyph38(button,k,name){button.replaceChildren(svg38(k));button.setAttribute('aria-label',name)}
function apply38(p){
 mode38=p;let tone=p==='system'?(system38.matches?'dark':'light'):p;
 root38.dataset.tone=tone;root38.style.colorScheme=tone;
 document.querySelector('meta[name="theme-color"]').content=tone==='dark'?'#111111':'#f8f9fc';
 let t=document.getElementById('theme38');if(t){glyph38(t,mode38,'外观，'+themeNames38[p]);t.title='外观 · '+themeNames38[p]}
 app38?.postMessage?.(tone);window.kiwiAndroid39?.tone(tone)
}
reduce38.addEventListener('change',()=>{
 if(!reduce38.matches)return;
 paint38?.skipTransition();
 for(const a of document.getAnimations()){try{a.finish()}catch{}}
 document.querySelectorAll('.bubble38,.drop38').forEach(b=>b.remove())
});
apply38(mode38);system38.addEventListener('change',()=>{if(mode38==='system')apply38(mode38)});
function sync38(s){
 if(synced38||s.pocket)return;synced38=true;
 if(Object.hasOwn(themeNames38,s.appearance38))apply38(s.appearance38)
}
// Coherent, solid liquid edge. Fixed vertex count lets the compositor interpolate.
function bloom38(x,y,r,small=10){
 return [0,.18,.38,.6,.81,1].map(t=>{
   const edge=Array.from({length:84},(_,i)=>{
     const a=i*Math.PI/42,m=Math.sin(Math.PI*t),v=small+(r*1.017-small)*t;
     const length=v*(1+m*(.094*Math.sin(3*a+t*4)+.052*Math.sin(5*a-3*t)+.023*Math.cos(7*a+4*t)));
     return (x+length*Math.cos(a)).toFixed(1)+'px '+(y+length*Math.sin(a)).toFixed(1)+'px'
   });
   return {offset:t,clipPath:'polygon('+edge.join(',')+')'}
 })
}
async function theme38(p){
 if(!Object.hasOwn(themeNames38,p))return;
 try{localStorage.setItem('fam-appearance',p)}catch{}
 if(state&&!state.pocket)api({op:'appearance38',mode:p}).catch(()=>tip('未能保存外观'));
 if(!document.startViewTransition||reduce38.matches||mode38===p){apply38(p);return}
 const rect=$('#theme38').getBoundingClientRect(),x=rect.left+rect.width/2,y=rect.top+rect.height/2;
 paint38?.skipTransition();const change=paint38=document.startViewTransition(()=>apply38(p));
 try{
  await change.ready;const r=Math.hypot(Math.max(x,innerWidth-x),Math.max(y,innerHeight-y));
  root38.animate(bloom38(x,y,r,18),{duration:455,easing:'cubic-bezier(.32,.08,.14,1)',pseudoElement:'::view-transition-new(root)'})
 }catch{apply38(p)}
}
function dismiss38(restore=false){
 if(!menu38)return;
 const {box,anchor,abort}=menu38;menu38=null;abort.abort();anchor.removeAttribute('data-shown');anchor.setAttribute('aria-expanded','false');
 if(restore&&anchor.isConnected)anchor.focus({preventScroll:true});
 box.style.pointerEvents='none';box.inert=true;box.removeAttribute('role');
 if(reduce38.matches||!box.isConnected)box.remove();
 else box.animate([{opacity:1,transform:'scale(1)'},{opacity:0,transform:'scale(.88,.7)'}],{duration:120,easing:'ease-in'}).finished.finally(()=>box.remove())
}
// Keep source selects as the form and accessibility model. Use one floating listbox on every engine.
function choices38(anchor,options,idx,choose){
 dismiss38();if(!options.length&&!anchor.lookup3151)return;
 const box=el('div','options38'),abort=new AbortController(),sig={signal:abort.signal};
 box.role='listbox';box.setAttribute('aria-label',anchor.getAttribute('aria-label')||anchor.labels?.[0]?.firstChild?.textContent?.trim()||'选择');
 anchor.setAttribute('aria-expanded','true');anchor.dataset.shown='yes';
 const move=i=>{items.forEach((b,j)=>{b.tabIndex=i===j?0:-1});items[i].focus({preventScroll:true});items[i].scrollIntoView({block:'nearest'})};
 const items=options.map((it,i)=>{
    let b=el('button','opt38');b.type='button';b.role='option';b.setAttribute('aria-selected',String(i===idx));b.disabled=!!it.disabled;
    if(it.icon)b.append(svg38(it.icon));b.append(el('span','',it.label));if(i===idx)b.append(svg38('check'));
    b.addEventListener('click',()=>{dismiss38(true);choose(i)},sig);box.append(b);return b
 });
  const searchable=options.length>=9||anchor.dataset.find315!==undefined||/对话|交给|助手/.test(box.getAttribute('aria-label'));
  let find=null,enabled=[],first,paint,lookup;
  if(searchable){
    const tools=el('div','find315'),counts=el('small',''),filters=el('div','filter315');
    find=input(anchor.lookup3151?'搜索标题或粘贴官网对话链接':'搜索名称、项目或设备');find.type='search';find.setAttribute('aria-label','筛选可选项');
    const groups=options.map(x=>x.group||x.label.match(/(?:^|[\s/·])(Codex|Antigravity|DSH|ChatGPT|Gemini)(?:$|[\s/·])/i)?.[1]||'');
    let group='',reading=false;
    lookup=btn('在官网读取这段对话',async()=>{
      if(reading||!anchor.lookup3151)return;
      const raw=find.value.trim();
      reading=true;lookup.disabled=true;find.readOnly=true;counts.textContent='正在核对链接和标题…';
      try{
        const commit=await anchor.lookup3151(raw);
        if(sig.signal.aborted||!anchor.isConnected)return;
        dismiss38(true);commit()
      }catch(e){counts.textContent=readReasons311[e.message]||message(e)}
      finally{reading=false;find.readOnly=false;lookup.disabled=false}
    },'link');
    counts.setAttribute('role','status');
    paint=()=>{
      const words=find.value.trim().toLowerCase().split(/\s+/);
      const web=anchor.lookup3151&&parsed3151(find.value.trim()),paste=!!web;
      const address=paste&&address3151(web.url);
      enabled=[];let visible=0;items.forEach((b,i)=>{
        const full=[options[i].label,options[i].detail,groups[i]].join(' ').toLowerCase();
        const ok=paste?!!options[i].url&&address3151(options[i].url)===address:(!group||groups[i]===group)&&words.every(w=>full.includes(w));
        if(ok)visible++;
        b.hidden=!ok;b.tabIndex=-1;
        if(ok&&!b.disabled)enabled.push(i)
      });
      first=enabled.includes(idx)?idx:enabled[0];if(first!=null)items[first].tabIndex=0;
      lookup.hidden=!paste||visible>0;
      const total=options.filter(x=>!x.disabled).length;
      counts.textContent=enabled.length?'可选 '+enabled.length+' / '+total+(visible>enabled.length?' · 另有 '+(visible-enabled.length)+' 项不可发送':''):visible?'此对话仅可查看，需在对应电脑开启发送。':paste?'列表里还没有这条链接。':anchor.lookup3151?'未找到，可粘贴官网对话链接或刷新官网。':'没有匹配项，试试别的词';
      filters.querySelectorAll('button').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.group===group)));
      box.scrollTop=0
    };
    const names=[...new Set(groups.filter(Boolean))];
    if(names.length>=2)for(const name of ['',...names]){
      const b=btn(name||'全部',()=>{group=name;paint();find.focus({preventScroll:true})},'link');
      b.dataset.group=name;filters.append(b)
    }
    tools.append(find,filters,counts,lookup);box.prepend(tools);
    find.oninput=paint;paint()
  }else{
    enabled=items.map((b,i)=>b.disabled?-1:i).filter(i=>i!==-1);
    first=enabled.includes(idx)?idx:enabled[0]
  }
  let host=anchor.closest('dialog')||document.body;host.append(box);
  if(box.showPopover){box.popover='manual';box.showPopover()}
  menu38={box,anchor,abort};const r=anchor.getBoundingClientRect(),w=Math.min(innerWidth-24,Math.max(searchable?Math.min(480,innerWidth-24):anchor.id==='theme38'?178:r.width,Math.min(380,box.scrollWidth+22)));
  const place315=()=>{
    const v=window.visualViewport,top=v?.offsetTop||0,bottom=top+(v?.height||innerHeight);
    const above=r.top-top-18,below=bottom-r.bottom-18,up=below<Math.min(276,box.scrollHeight)&&above>below;
    const sheet=searchable&&(innerWidth<600||Math.max(above,below)<288);
    Object.assign(box.style,{width:w+'px',maxHeight:Math.max(60,sheet?Math.min(570,bottom-top-28):Math.min(searchable?456:356,up?above:below))+'px',left:Math.max(12,Math.min(innerWidth-w-12,anchor.id==='theme38'?r.right-w:r.left))+'px',transformOrigin:up?'bottom':'top'});
    box.style.top=(sheet?top+Math.max(10,(bottom-top-box.offsetHeight)*.30):up?Math.max(8,r.top-7-box.offsetHeight):r.bottom+7)+'px'
  };
  place315();
  if(first===undefined&&!find){dismiss38();return}
  if(find){
    window.visualViewport?.addEventListener('resize',place315,sig);
    if(matchMedia('(pointer:fine)').matches)find.focus({preventScroll:true})
  }else move(first);
if(!reduce38.matches)box.animate([{opacity:.3,transform:'scale(.96,.69)'},{opacity:1,transform:'scale(1)'}],{duration:185,easing:ease38});
 let str='',when=0;
 box.addEventListener('keydown',e=>{
  if(e.key==='Tab'){dismiss38(true);return}
  if(e.key==='Escape'){e.preventDefault();e.stopPropagation();dismiss38(true);return}
  if(e.isComposing)return;
  if(e.target===find){
    if(e.key==='Enter'){e.preventDefault();if(!lookup.hidden)lookup.click();else if(enabled.length===1||enabled.length&&!parsed3151(find.value))items[enabled[0]].click();else if(enabled.length)move(enabled[0]);return}
    if(!['ArrowUp','ArrowDown'].includes(e.key))return
  }
  if(!enabled.length)return;
  let k=enabled.indexOf(items.indexOf(document.activeElement)),n=enabled.length,i;
  if(e.key==='ArrowDown')i=enabled[(k+1)%n];else if(e.key==='ArrowUp')i=enabled[(k+n-1)%n];else if(e.key==='Home')i=enabled[0];else if(e.key==='End')i=enabled[n-1];
  else if(e.key.length===1&&e.key!==' '){let t=performance.now();str=(t-when<700?str:'')+e.key.toLowerCase();when=t;i=enabled.find(j=>options[j].label.toLowerCase().startsWith(str))}
  else return;e.preventDefault();if(i!==undefined)move(i)
 },sig);
 // A scroll that brought the field into view can be delivered *after* the
 // pointer opens its menu. Dismiss only when the field actually moved.
 document.addEventListener('scroll',e=>{
   if(box.contains(e.target)||(find&&document.activeElement===find))return;
   const now=anchor.getBoundingClientRect();
   if(!anchor.isConnected||Math.abs(now.left-r.left)>1||Math.abs(now.top-r.top)>1)dismiss38()
 },{...sig,capture:true});
 window.addEventListener('resize',()=>find?place315():dismiss38(),sig);
 document.addEventListener('focusin',e=>{if(!box.contains(e.target)&&e.target!==anchor)dismiss38()},sig);
 const watcher=new MutationObserver(()=>{if(!anchor.isConnected||anchor.disabled||anchor.nodeName==='SELECT')dismiss38()});
 watcher.observe(anchor,{childList:true,attributes:true,attributeFilter:['disabled']});if(anchor.parentElement)watcher.observe(anchor.parentElement,{childList:true});
 abort.signal.addEventListener('abort',()=>watcher.disconnect())
}
function pick38(s){
 if(!s||s.disabled||s.multiple||s.size>1)return;
 if(menu38?.anchor===s){dismiss38(true);return}
 let list=[...s.options].filter(o=>!o.hidden);
 choices38(s,list.map(o=>({label:o.label,detail:o.dataset.detail315,url:o.dataset.url3151,group:o.dataset.group315,disabled:o.disabled||o.parentElement.disabled&&o.parentElement!==s})),list.indexOf(s.selectedOptions[0]),i=>{
 if(!s.isConnected||s.disabled||!s.contains(list[i])||list[i].selected)return;
 s.selectedIndex=list[i].index;s.dispatchEvent(new Event('input',{bubbles:true}));s.dispatchEvent(new Event('change',{bubbles:true}))
 })
}

// The same rounded fill runs from the press to the panel, then folds back in.
function origin38(node){
 const r=node.getBoundingClientRect(),p=last38&&performance.now()-last38.at<900?last38:{x:innerWidth/2,y:innerHeight*.6};
 const x=Math.max(16,Math.min(r.width-16,p.x-r.left)),y=Math.max(16,Math.min(r.height-16,p.y-r.top));
 return {x,y,r,edge:Math.ceil(Math.hypot(Math.max(r.width-x,x),Math.max(r.height-y,y)))}
}
function pour38(node){
 if(reduce38.matches||!node?.animate)return;
 const {x,y,r}=origin38(node),edge=Math.ceil(Math.hypot(Math.max(x,r.width-x),Math.max(y,innerHeight-y))),rad=68;
 node.animate(bloom38(x,y,edge,rad),{duration:245,easing:ease38})
}
function expand38(node){
 if(reduce38.matches)return;
 const {x,y,r,edge}=origin38(node);node.style.transformOrigin=x+'px '+y+'px';
 node.animate(bloom38(x,y,edge,8).map(k=>({...k,transform:'scale('+(.89+.11*k.offset)+')'})),{duration:255,easing:ease38})
}
function retract38(node){
 if(reduce38.matches)return;
 const {x,y,r,edge}=origin38(node),shell=el('div','drop38');
 shell.setAttribute('aria-hidden','true');
 Object.assign(shell.style,{width:r.width+'px',height:r.height+'px',top:r.top+'px',left:r.left+'px',borderRadius:getComputedStyle(node).borderRadius,transformOrigin:x+'px '+y+'px'});
 document.body.append(shell);
 shell.animate(bloom38(x,y,edge,3).reverse().map(k=>({...k,offset:1-k.offset,transform:'scale('+(.58+.42*k.offset)+')'})),{duration:186,easing:'cubic-bezier(.4,0,.44,1)'}).finished.finally(()=>shell.remove())
}
function pop38(b,p){
 if(reduce38.matches||!b||b.disabled||b.matches('.node,.hub36,.point36,.item3,.entry,.opt38,[data-win]'))return;
 const r=b.getBoundingClientRect();if(!r.width||!r.height)return;
 // Small actions already have a pressed scale. A uniform state change stays inside the button.
 if(r.width<=190&&r.height<=68||b.matches('.tiny,.circle,.plain39,.chevron38')){
   b.animate([{opacity:1},{opacity:.72,offset:.35},{opacity:1}],{duration:165,easing:'ease-out'});
   return
 }
 const paint=el('span','bubble38'),x=Math.min(r.width,Math.max(0,p.clientX-r.left)),y=p.clientY-r.top;
 paint.setAttribute('aria-hidden','true');
 Object.assign(paint.style,{left:r.left+'px',top:r.top+'px',width:r.width+'px',height:r.height+'px',borderRadius:getComputedStyle(b).borderRadius});
 const parent=b.closest('dialog')||document.body;parent.append(paint);
 for(const [ox,oy,d,t] of [[0,0,1,0],[-16,7,.44,30],[22,-5,.32,50]]){
   const a=el('i'),z=Math.max(r.height*1.46,Math.min(135,r.width))*d;
   Object.assign(a.style,{width:z+'px',height:z+'px',left:x+ox-z/2+'px',top:y+oy-z/2+'px'});paint.append(a);
   a.animate([{transform:'scale(.08)'},{transform:'scale(1.12,.97)',offset:.48},{transform:'scale(.22,.16)'}],{duration:264,delay:t,fill:'both',easing:'cubic-bezier(.3,0,.3,1)'})
 }
 setTimeout(()=>paint.remove(),320)
}
function swipe38(sheet,cap,finish){
 let drag;
 cap.addEventListener('pointerdown',e=>{
  if(e.pointerType==='mouse'||e.target.closest('button')||innerWidth>700)return;
  drag={id:e.pointerId,y:e.clientY,dy:0};if(cap.hasPointerCapture(e.pointerId)||e.isTrusted)cap.setPointerCapture(e.pointerId)
 });
 cap.addEventListener('pointermove',e=>{
   if(e.pointerId!==drag?.id)return;
   drag.dy=Math.max(0,e.clientY-drag.y);sheet.style.translate='0 '+drag.dy+'px'
 });
 function end(e){
   if(e.pointerId!==drag?.id)return;
   const dy=drag.dy;drag=null;sheet.style.translate='';
   if(e.type==='pointerup'&&dy>Math.min(82,sheet.offsetHeight*.28)){finish();return}
   if(!reduce38.matches)sheet.animate([{translate:'0 '+dy+'px'},{translate:'0 0'}],{duration:190,easing:ease38})
 }
 cap.addEventListener('pointerup',end);cap.addEventListener('pointercancel',end)
}
document.addEventListener('pointerdown',e=>{
 if(e.button!==0)return;
 last38={x:e.clientX,y:e.clientY,at:performance.now()};
 if(menu38&&!menu38.box.contains(e.target)&&!menu38.anchor.contains(e.target))dismiss38();
 pop38(e.target.closest('button'),e)
},true);
document.addEventListener('mousedown',e=>{
 const s=e.target.closest('select:not([multiple])');if(!s||s.size>1||s.disabled||e.button!==0)return;
 e.preventDefault();pick38(s)
},true);
document.addEventListener('click',e=>{
 const s=e.target.closest('select:not([multiple])');if(!s||s.size>1)return;e.preventDefault();if(!e.detail&&!menu38)pick38(s)
},true);
document.addEventListener('keydown',e=>{
 if(e.key==='Escape'&&menu38){e.stopImmediatePropagation();e.preventDefault();dismiss38(true);return}
 if(e.target.matches?.('select:not([multiple])')&&[' ','Enter','F4','ArrowDown','ArrowUp'].includes(e.key)&&!e.ctrlKey){e.stopImmediatePropagation();e.preventDefault();pick38(e.target)}
},true);
document.addEventListener('DOMContentLoaded',()=>{
 apply38(mode38);
 const theme=$('#theme38');
 theme.setAttribute('aria-haspopup','listbox');
 theme.onclick=()=>{
   if(menu38?.anchor===theme){dismiss38(true);return}
   const keys=['system','light','dark'];choices38(theme,keys.map(k=>({label:themeNames38[k],icon:k})),keys.indexOf(mode38),i=>theme38(keys[i]))
 };
 glyph38($('#close'),'close','关闭');glyph38($('#back'),'back','返回');
 swipe38($('#layer'),$('#layer .cap'),close);
 if(!app38)return;
 root38.classList.add('native38');$('#frame38').hidden=false;
 const desktop=matchMedia('(min-width:920px)'),frame=$('#frame38'),bar38=document.querySelector('header');
 function adapt(){
   if(desktop.matches)frame.insertBefore(bar38,frame.querySelector('[data-win]'));
   else frame.after(bar38)
 }
 adapt();desktop.addEventListener('change',adapt);
 for(let b of document.querySelectorAll('[data-win]')){b.append(svg38(b.dataset.win));b.onclick=()=>app38.postMessage(b.dataset.win)}
 app38.addEventListener('message',e=>{
    if(e.data==='files38')resolveFiles38?.(e.additionalObjects||[]);
    if(e.data==='saved38')tip('已保存到下载文件夹');
    if(e.data==='failed38')tip('下载未完成，请重试');
    if(e.data==='devices'){if(state)connection38();else asked38='devices'}
    if(e.data==='connect'){if(state)guest38();else asked38=true}
    if(['restore','max'].includes(e.data))glyph38($('[data-win=max]'),e.data,e.data==='restore'?'还原':'最大化')
 })
});
function ready38(){
 Object.assign(errors,{FOLDER:'找不到文件夹，请检查路径。',PACKET_WRITE:'无法写入，请检查空间和写入权限。',BRIDGE38:'连不上发出邀请的电脑，请检查两台电脑的网络。',TICKET38:'口令不对或邀请过期，请重新核对。',SELF38:'请在另一台电脑打开连接包。',CONFLICT38:'已在另一个网格中，原连接已保留。'});
 app38?.postMessage?.('ready');
 if(asked38==='devices')connection38();else if(asked38)guest38()
}

function pickFolder38(start='',target=null){
 return new Promise(resolve=>{
   const chosen=new Set(),title=target?'选择文件':'选择文件夹';
   let sheet=el('dialog','sheet38'),field38=input('粘贴路径或选择文件夹',start),items=el('div','paths38'),position='',seq=0;
   sheet.setAttribute('aria-label',title);field38.setAttribute('aria-label','文件夹路径');
   const finish=value=>{dismiss38();retract38(sheet);sheet.close();sheet.remove();resolve(value)};
   let back38=btn('',()=>load(back38.dataset.parent),'circle'),x=btn('',()=>finish(''),'circle');
   glyph38(back38,'back','上一级');glyph38(x,'close','关闭');
   const cap=el('div','cap',el('div','grip38'),back38,el('h2','',title),x);
   const accept=btn(target?'添加文件':'选这个文件夹',async()=>{
     if(target&&chosen.size){recent38=position;finish([...chosen]);return}
     if(field38.value!==position){await load(field38.value);return}
     if(!target&&position)finish(position)
   },'primary');
   async function load(path){
      const n=++seq;accept.disabled=true;
      try{
         const v=await api({op:'folders38',path,files:!!target});if(seq!==n||!sheet.open)return;
         position=field38.value=v.here;accept.textContent=target?'添加文件':'选这个文件夹';back38.hidden=!position;back38.dataset.parent=v.parent;
         items.replaceChildren();let count=0;
         const list=v.dirs.concat((v.files||[]).map(([name,p])=>[name,p,true]));
         function showCount(){if(!target)return;accept.disabled=!chosen.size;accept.textContent=chosen.size?'添加 '+chosen.size+' 个文件':'添加文件'}
         const draw=()=>{
            const next=list.slice(count,count+100);count+=next.length;
            for(const [s,p,isFile] of next){
              if(isFile){
                const [box,label]=check(s,chosen.has(p));
                box.onchange=()=>{
                  if(!target.multiple&&box.checked){chosen.clear();for(const other of items.querySelectorAll('input'))if(other!==box)other.checked=false}
                  if(box.checked)chosen.add(p);else chosen.delete(p);showCount()
                };items.append(label);continue
              }
              const b=btn('',()=>load(p),'entry');b.append(svg38('folder'),el('span','grow',s));items.append(b)}
            if(count<list.length){const more=btn('显示更多',()=>{more.remove();draw()},'link');items.append(more)}
         };
         draw();if(!list.length)items.append(empty(target?'这里没有文件':'没有子文件夹'));
         items.scrollTop=0;accept.disabled=!position;showCount();
      }catch{if(seq===n){items.replaceChildren(empty('无法打开这个位置，请检查路径。'));back38.hidden=false;back38.dataset.parent='';accept.disabled=true}}
   }
   field38.oninput=()=>{if(target)return;accept.disabled=!field38.value;accept.textContent=field38.value===position?'选这个文件夹':'打开路径'};
   field38.onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();load(field38.value)}};
   field38.onchange=()=>{if(target)return;accept.textContent='选这个文件夹'};
   sheet.append(cap,el('div','scrollSheet395',bar(btn('常用位置',()=>load(''),'tiny'),btn('打开路径',()=>load(field38.value),'tiny')),field38,items,el('div','action38',btn('取消',()=>finish('')),accept)));
   sheet.oncancel=e=>{e.preventDefault();finish('')};sheet.onclick=e=>{if(e.target===sheet){const r=sheet.getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)finish('')}};
   document.body.append(sheet);sheet.showModal();expand38(sheet);swipe38(sheet,cap,()=>finish(''));load(start)
 })
}
function pairRows38(d){
 const list=div();function draw(){list.replaceChildren();for(const c of state.contacts.filter(v=>v.state==='confirm'||v.state==='pending'||v.state==='paired'&&v.online))list.append(entry('↗',c.name,states[c.state],()=>device(c.id)))}
 d.append(list);draw();refreshPanel=draw
}
async function apk39(source='public'){
 const relay=source==='relay';
 const a=await api({op:'apk39',source:relay?'relay':'public'});
 panel(relay?'从自建服务下载':'下载 Mesh 安卓版',d=>{
   let code=el('img','qr');code.src=a.qr;code.alt='Mesh 安卓版下载';
   d.append(dim('用手机系统相机扫码，打开下载的 APK。系统询问安装来源时，确认是 Mesh 再允许。'),code,btn('复制下载链接',async()=>{await navigator.clipboard.writeText(a.url);tip('已复制')},'link'),
    dim(relay?'需要服务已部署对应版本。此链接只供你的网格使用。':'从 GitHub 下载最新稳定版。安装后还需要单独配对。'));
   if(state.live&&state.kind!=='folder')d.append(btn('显示连接码',()=>invite('phone'),'primary'));
   else d.append(btn('设置手机连接',()=>connect316('phone'),'primary'));
   if(!state.pin&&(state.kind==='web'||state.kind==='join'))d.append(btn(relay?'从 GitHub 下载':'从自建服务下载',()=>apk39(relay?'public':'relay'),'link'))
 })
}
async function connect316(kind){
 if(state.live)return invite(kind);
 if(state.kind&&!state.managed316)return setupRoom('web');
 const box=div(dim('正在准备这台电脑的专属连接…'));
 panel('添加设备',d=>d.append(box));
 try{
   await api({op:'managed316',name:state.name||'我的电脑'});await update(true);
   if(box.isConnected)await invite(kind)
 }catch(e){
   if(box.isConnected)box.replaceChildren(dim(message(e)),btn('重试',()=>connect316(kind),'primary'),btn('其他连接方式',setupRoom,'link'))
 }
}
function connection38(){
 if(window.kiwiAndroid39)return panel('连接电脑',d=>d.append(...window.kiwiAndroid39.buttons(),btn('刷新连接',()=>location.reload(),'link')));
 if(state.pocket)return panel('添加设备',d=>d.append(dim('在电脑上打开 Mesh，点「添加设备」，再用手机扫码。'),btn('刷新连接',()=>location.reload(),'primary')));
 panel('添加设备',d=>{
    let byPhone=btn('手机扫码',()=>connect316('phone'),'primary');
    let byComputer=btn('连接另一台电脑',()=>connect316('computer'));
    if(state.live&&state.kind==='folder')d.append(btn('邀请电脑',()=>invite('computer'),'primary'));else if(state.live)d.append(el('div','group38',byPhone,...(state.kind==='local'?[]:[byComputer])));
    else if(!state.kind||state.managed316)d.append(dim(state.managed316?message(state.fault||'WAIT_LINK'):'选一台设备，Mesh 会为你建立私人网格。'),el('div','group38',byPhone,byComputer));
    else d.append(dim('原连接暂时离线。'),btn('重试连接',()=>act({op:'retry'},'正在重连'),'primary'));
    d.append(btn('安装安卓应用',()=>apk39()));
    if(state.live&&!state.pin&&(state.kind==='web'||state.kind==='join'))d.append(btn('给另一台电脑准备文件',prepare38));
    if(!state.kind||state.managed316&&state.fault==='PAIR_REMOVED')d.append(btn('我有邀请',()=>setupRoom('join')));
    d.append(btn(state.kind?'更换连接方式':'其他连接方式',setupRoom,'link'));pairRows38(d)
 })
}
async function prepare38(){
 const info=await api({op:'packet38',cmd:'state'});
 if(info.code)return media38(info);
 const path=await pickFolder38();if(!path)return;
 const hint=dim('正在准备连接文件…');body.append(hint);
 try{const packet=await api({op:'packet38',cmd:'start',path});if(hint.isConnected)media38(packet)}finally{hint.remove()}
}
function media38(p){
 panel('在另一台电脑输入口令',d=>{
  const info=dim('正在连接…'),pin=el('div','key',p.code),stop=btn('取消这次邀请',async()=>{await api({op:'packet38',cmd:'cancel'});back()},'link');
  d.append(mono(p.path),dim('在另一台电脑双击文件夹里的 Mesh-Connect。'),pin,dim('口令到 '+when(p.until)+' 有效。'),info,stop);
  const poll=async()=>{
    if(!info.isConnected)return;
    const status=await api({op:'packet38',cmd:'state'});if(!info.isConnected)return;
    info.textContent=({ready:'文件已备好，可以弹出 U 盘了。',retry:'正在重连…',sent:'已收到口令，等待对方连接。',linked:'已接入。请核对两边的设备。',ended:'这次邀请已结束。',preparing:'准备中…'})[status.stage]||'邀请已取消';
    if(!status.code){pin.textContent='';stop.hidden=true;clearInterval(handle)}
  };
  pairRows38(d);let handle=setInterval(()=>poll().catch(()=>{}),1400);clean.push(()=>clearInterval(handle))
 })
}
function guest38(){
 panel('加入电脑的网格',d=>{
    let pin=input('输入另一台电脑的 4 组口令'),name=input('设备名','电脑 B');name.maxLength=30;pin.type='password';pin.maxLength=32;
    const go=btn('连接',async()=>{
       const code=pin.value;pin.value='';
       const owner=await api({op:'packet38',cmd:'join',code,name:name.value});
       await update(true);if(!pin.isConnected)return;
       if(lookup(owner))device(owner);else panel('核对设备',v=>{v.append(dim('点开另一台电脑，核对两边的数字和字母。'));pairRows38(v)})
    },'primary');
    d.append(field('这台电脑',name),field('连接口令',pin),go);
    pin.addEventListener('keydown',e=>{if(e.key==='Enter'&&!e.isComposing)go.click()})
 })
}
async function wakeSettings(){
 const call=a=>api({op:'browserWake',...a});
 const statuses={online:'插件在线',idle:'等有任务时唤醒',off:'未开启',pending:'等待唤醒',opening:'正在等插件连接',
   unanswered:'插件未响应，请检查个人资料和扩展。',missing:'找不到这个个人资料，请重新选择。',failed:'没能启动浏览器。'};
 const first=await call({});
 panel('自动唤醒浏览器',d=>{
   d.append(dim('网页有任务、插件离线时，Mesh 会尝试最小化打开对应的浏览器。电脑需保持登录和唤醒。'));
   const list=div();d.append(list);
   let busy=false,latest=first;
   function paint(info){
     latest=info;
     list.replaceChildren();
     if(!info.profiles.length)list.append(empty('先在浏览器扩展里连接一段官网对话。'));
     for(const r of info.profiles){
       const options=[['','不自动打开'],...info.choices.map(t=>[t.key,t.label])];
       if(r.target&&!info.choices.some(t=>t.key===r.target))options.push([r.target,'已找不到该个人资料']);
       const picker=select(options,r.target);
       const save=btn('保存',()=>change({cmd:'set',profile:r.profile,target:picker.value}),'primary');
       const status=dim(statuses[r.state]);
       const retry=btn('重新唤醒',()=>change({cmd:'retry',profile:r.profile}),'link');
       const sync=value=>{
         status.textContent=statuses[value.state];
         retry.hidden=!(value.target&&value.pending&&['unanswered','failed'].includes(value.state));
       };
       sync(r);picker.syncWake=sync;picker.dataset.wake=r.profile;
       list.append(head(r.sites.join(' / ')),el('small','preview',r.example),field('浏览器个人资料',picker),bar(status,save),retry)
     }
   }
   async function change(action){
     if(busy)return;
     busy=true;
     try{
       const next=await call(action);
       if(!list.isConnected)return;
       const updated=next.profiles.find(r=>r.profile===action.profile);
       if(!updated){paint(next);return}
       latest=next;
       list.querySelector('[data-wake="'+action.profile+'"]')?.syncWake(updated);
       tip(action.cmd==='retry'?'正在唤醒':action.target?'已开启自动唤醒':'已关闭自动唤醒')
     }catch(e){
       tip(({WAKE_MISSING:'个人资料已变更，请刷新。',WAKE_DUPLICATE:'这个个人资料已绑定其他扩展。'})[e.message]||message(e))
     }finally{busy=false}
   }
   paint(first);
   d.append(btn('刷新',async()=>{const next=await call({});if(list.isConnected)paint(next)},'link'));
   const timer=setInterval(async()=>{
     if(busy||!list.isConnected||!latest.profiles.some(r=>r.pending))return;
     const before=latest;
     try{
       const next=await call({});
       if(before!==latest||busy||!list.isConnected)return;
       latest=next;
       for(const r of next.profiles)list.querySelector('[data-wake="'+r.profile+'"]')?.syncWake(r)
     }catch{}
   },5000);
   clean.push(()=>clearInterval(timer))
 })
}
function preferences38(d){
 const deviceName=bar(el('h3','',state.name),badge(state.live?'在线':'本机'));
 const tones=select(Object.entries(themeNames38),mode38);
 tones.onchange=()=>theme38(tones.value);
 d.append(deviceName,field('外观',tones));
 if(window.kiwiAndroid39||privateLocal())d.append(updates314.entry());
 if(privateLocal())d.append(btn('Mesh 助手',pilot317.settings,'entry314'));
 if(state.pocket){
   const name=input('设备名称',state.name);name.maxLength=30;
   d.append(field('设备名称',name),btn('保存',()=>act({op:'rename',name:name.value}),'primary'),dim(window.kiwiAndroid39?'卸载应用会移除配对和未另存的文件。':'清除浏览器数据会移除这台设备上的文件。'))
 }else{
   const group=(...buttons)=>el('div','group38',...buttons);
   const webGroup=group(btn('添加设备',connection38),btn('官网发送权限',routes34));
   if(state.browserWake)webGroup.append(btn('自动唤醒浏览器',wakeSettings));
   webGroup.append(btn('网页交接记录',jobs32));
   d.append(head('助手与项目'),group(btn('所有项目',()=>library36('')),btn('自动接入',settings36),btn('执行设置',()=>owner34Page())),head('设备与网页'),webGroup);
   if(state.kind&&!state.live)d.append(btn('重新连接',()=>act({op:'retry'},'正在连接')));
   const more=el('details','',el('summary','','更多设置'),group(btn('原生对话',directory34),btn('导入旧对话',oldList),btn('中转 API',routeSettings),btn('重新检测',()=>act({op:'refresh'},'正在检测'))),status33(),group(btn(state.kind?'切换网格':'连接设备',setupRoom),btn('看操作视频',video31)));
   for(let [k,x]of Object.entries(state.me.errors))more.append(dim(label[k]+' · '+message(x)));
   d.append(more);login33(d)
 }
 if(window.kiwiAndroid39)d.append(btn('扫描连接码',connection38),el('small','dim','Mesh · Android 3.21.1'));
 if(state.kind)d.append(btn('退出并忘记网格',()=>ask('忘记这个网格','将清除本机的配对和授权。','退出网格',()=>act({op:'leave'},'已退出')),'danger'));
 if(privateLocal())d.append(bar(el('small','','Mesh 3.21.1 · '+(state.room||'本机')),btn('彻底退出 Mesh',()=>ask('退出并断开连接？','执行中的任务会停止。只关窗口，手机还能连接。','退出 Mesh',async()=>{
    blocked=true;try{await api({op:'exit'})}catch{}close();main.replaceChildren(empty('已退出。双击 Mesh 可重新打开。'));document.querySelector('header').hidden=true;app38?.postMessage?.('close')
 }),'link')))
}
// WebView2 supplies read-only File objects only for paths chosen in this sheet.
let recent38='',resolveFiles38;
async function chooseFiles38(control){
 if(!control.isConnected||!app38||resolveFiles38)return;
 const paths=await pickFolder38(recent38,control);
 if(!paths?.length||!control.isConnected)return;
 try{
  const handles=await new Promise((resolve,reject)=>{
   const timeout=setTimeout(()=>{resolveFiles38=null;reject(Error('TIMEOUT'))},6000);
   resolveFiles38=items=>{clearTimeout(timeout);resolveFiles38=null;resolve(items)};
   app38.postMessage('files38:'+JSON.stringify(paths))
  });
  if(!handles||handles.length!==paths.length)throw Error('BAD_FILE');
  const transfer=new DataTransfer();for(const h of handles)transfer.items.add(await h.getFile());
  if(!control.isConnected)return;
  control.files=transfer.files;control.dispatchEvent(new Event('input',{bubbles:true}));control.dispatchEvent(new Event('change',{bubbles:true}))
 }catch{tip('无法读取，请重新选择文件。')}
}
document.addEventListener('click',e=>{
 if(!app38||!e.target.matches?.('input[type=file]'))return;
 e.preventDefault();chooseFiles38(e.target)
},true);
document.addEventListener('contextmenu',e=>{
 if(!app38)return;
 const t=e.target.closest('input:not([type=checkbox],[type=file],[type=password],[type=radio]),textarea,[contenteditable=true]');
 const selection=t?t.value?.slice(t.selectionStart,t.selectionEnd):getSelection()?.toString();
 if(!t&&!selection)return;
 e.preventDefault();
 const commands=[];
 if(selection)commands.push(['复制',()=>navigator.clipboard.writeText(selection)]);
 if(t&&!t.readOnly&&t.setRangeText)commands.push(['粘贴',async()=>{
    const text=await navigator.clipboard.readText();t.focus();t.setRangeText(text,t.selectionStart,t.selectionEnd,'end');t.dispatchEvent(new Event('input',{bubbles:true}))
 }]);
 if(t?.select)commands.push(['全选',()=>t.select()]);
 if(!commands.length)return;
 const a=el('button','contextAnchor38');a.setAttribute('aria-label','编辑');Object.assign(a.style,{left:e.clientX+'px',top:e.clientY+'px'});
 (e.target.closest('dialog')||document.body).append(a);
 choices38(a,commands.map(([label])=>({label})),-1,async i=>{try{if(t)t.focus();await commands[i][1]()}catch{tip('请用键盘快捷键复制或粘贴。')}});
 if(menu38)menu38.abort.signal.addEventListener('abort',()=>a.remove());else a.remove()
});
function stepper38(title,x){
 const id='number38-'+opaque(),label=el('label','',title),small=btn('',()=>step(-1),'circle'),big=btn('',()=>step(1),'circle');
 x.id=id;x.inputMode='numeric';label.htmlFor=id;
 glyph38(small,'min','减少'+title);big.append(icon36('plus'));big.setAttribute('aria-label','增加'+title);
 const updateState=()=>{
   small.disabled=x.disabled||x.min!==''&&x.value!==''&&Number(x.value)<=Number(x.min);
   big.disabled=x.disabled||x.max!==''&&x.value!==''&&Number(x.value)>=Number(x.max)
 };
 function step(n){
   if(x.disabled)return;
   if(n>0)x.stepUp();else x.stepDown();
   x.dispatchEvent(new Event('input',{bubbles:true}));x.dispatchEvent(new Event('change',{bubbles:true}));queueMicrotask(updateState)
 }
 x.addEventListener('input',updateState);
 const watcher=new MutationObserver(updateState);watcher.observe(x,{attributes:true,attributeFilter:['disabled','min','max']});
 clean.push(()=>watcher.disconnect());updateState();
 return el('div','number38',label,el('div','step38',small,x,big))
}
function modelPicker38(title,model,models){
 const id='model38-'+opaque(),caption=el('label','',title);
 model.id=id;caption.htmlFor=id;
 const choose=el('button','chevron38');choose.type='button';choose.setAttribute('aria-label','选择'+title);choose.setAttribute('aria-haspopup','listbox');choose.append(svg38('back'));
 const open=()=>{
    if(menu38?.anchor===model){dismiss38(true);return}
    const names=[...new Set(['',...models])];
    choices38(model,names.map(k=>({label:k||model.placeholder})),names.indexOf(model.value),i=>{
       model.value=names[i];model.dispatchEvent(new Event('input',{bubbles:true}));model.dispatchEvent(new Event('change',{bubbles:true}))
    })
 };
 choose.onclick=open;
 model.onkeydown=e=>{if(e.key==='ArrowDown'&&!e.isComposing){e.preventDefault();open()}};
 return el('div','number38',caption,el('div','combo38',model,choose))
}
