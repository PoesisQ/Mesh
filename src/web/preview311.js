'use strict';
const can311=ext=>/^(pdf|docx|pptx|xlsx|ppsx|zip|odt|ods|odp|epub|mdx|rtx|jsx|tsx|swift|kt|dart|vue|scss|java|vhdl|vhd|v|vh|sv|svh|asm|cxx|hpp|h|c|cpp|cs|ts|rb|lua|r|php|bash|jl|diff|bat|cmd|rs|go|ipynb|tex|sql|toml|ini|srt|vtt|jsonl?|yaml|yml|sh|ps1|py|txt|log|xml|js|css|csv|tsv|flac|opus|aac|weba|wav|m4a|mp3|ogg|webm|mp4|m4v|mov|mkv|ogv|avif|gif|webp|bmp|ico|jpg|jpeg|png)$/i.test(ext);
function pick311(){
 const pick=el('input');pick.type='file';
 pick.onchange=()=>{
   const f=pick.files[0];if(!f)return;
   panel(f.name,d=>{d.append(dim(size(f.size)+' · 仅在此设备预览'));preview311(d,f,f.name)})
 };pick.click()
}
async function preview311(host,blob,name,level=0){
 const ext=name.split('.').at(-1).toLowerCase(),root=el('section','reader311'),info=dim('正在打开…');root.append(info);host.append(root);
 const alive=()=>root.isConnected;
 try{
   if(ext==='pdf')return await pdf311(root,blob,alive);
   if(/^(zip|docx|pptx|ppsx|xlsx|odt|ods|odp|epub)$/.test(ext))return await archive311(root,blob,ext,alive,level);
   if(/^(flac|opus|aac|weba|wav|m4a|mp3|ogg|webm|mp4|m4v|mov|mkv|ogv)$/.test(ext)){
     const a=/^(flac|opus|aac|weba|wav|m4a|mp3|ogg)$/.test(ext),v=el(a?'audio':'video','media');
     const url=URL.createObjectURL(blob);v.controls=true;v.setAttribute('playsinline','');v.src=url;
     v.onerror=()=>v.replaceWith(dim('这台设备无法播放这种编码。'));
     clean.push(()=>{v.pause();v.removeAttribute('src');URL.revokeObjectURL(url)});root.replaceChildren(v);return
   }
   if(/^(avif|gif|webp|bmp|ico|jpg|jpeg|png)$/.test(ext)){
     const u=URL.createObjectURL(blob),img=el('img','media');img.src=u;img.alt=name;
     img.onerror=()=>img.replaceWith(dim('这张图片无法预览。'));root.replaceChildren(img);clean.push(()=>URL.revokeObjectURL(u));return
   }
   if(!can311(ext)&&!/^(md|markdown|html?|ts|bat|cmd|c|cpp|svg|rst)$/.test(ext)){info.textContent='这种文件还不能预览。';return}
   const step=180000,view=el('pre','plain311'),next=btn('继续阅读',add,'link'),decoder=new TextDecoder();
   let start=0;
   async function add(){
     const end=Math.min(blob.size,start+step),data=await blob.slice(start,end).arrayBuffer();
     if(!alive())return;
     const chunk=el('span','',decoder.decode(data,{stream:end<blob.size}));
     colour3151(chunk,ext);view.append(chunk);start=end;next.hidden=start>=blob.size
   }
   root.replaceChildren(view,next);await add()
 }catch(e){
   if(alive())root.replaceChildren(dim(e.user||'无法预览，文件可能已损坏、加密或格式不受支持。'))
 }
}
let pdfAssets311;
class Font311{
 async fetch({name,filename}){
   const data=await(pdfAssets311??=fetch('/assets311.txt').then(r=>r.json()).catch(e=>{pdfAssets311=null;throw e}));
   const key=filename||name+'.bcmap';
   if(!Object.hasOwn(data,key))throw Error('Missing font');
   const bytes=Uint8Array.from(atob(data[key]),x=>x.charCodeAt(0));
   return name?{isCompressed:true,cMapData:bytes}:bytes
 }
}
async function pdf311(root,blob,alive){
 const lib=await import('/pdf311.js');lib.GlobalWorkerOptions.workerSrc='/worker311.js';
 // Android appassets is served by shouldInterceptRequest. Load the local worker module
 // in this realm on WebView, where worker scripts can bypass appassets interception.
 if(window.kiwiAndroid39)await import('/worker311.js');
 if(!alive())return;
 const task=lib.getDocument({data:new Uint8Array(await blob.arrayBuffer()),isEvalSupported:false,useWasm:false,useWorkerFetch:false,CMapReaderFactory:Font311,StandardFontDataFactory:Font311});
 let drawing,closed=false,ro,serial=0,zoom=1,num=1;
 const dispose=()=>{if(closed)return;closed=true;ro?.disconnect();drawing?.cancel();task.destroy().catch(()=>{})};
 clean.push(dispose);
 if(!alive()){dispose();return}
 task.onPassword=(set,reason)=>{
   if(!alive())return;
   const password=input('PDF 密码');password.type='password';
   const unlock=btn('打开',()=>{const s=password.value;password.value='';root.replaceChildren(dim('正在打开…'));set(s)},'primary');
   password.onkeydown=e=>{if(e.key==='Enter')unlock.click()};
   root.replaceChildren(dim(reason===2?'密码不正确，请重试。':'这份 PDF 需要密码。'),password,unlock)
 };
 const doc=await task.promise;
 if(!alive())return;
 const viewport=el('div','pages311'),pageNo=input('页码','1'),scaleBtn=btn('适宽',()=>{zoom=zoom===1?1.5:1;render()}),note=dim(''),prev=btn('上一页',()=>go(num-1)),next=btn('下一页',()=>go(num+1));
 pageNo.inputMode='numeric';pageNo.setAttribute('aria-label','页码');pageNo.onchange=()=>go(+pageNo.value);pageNo.onkeydown=e=>{if(e.key==='Enter')pageNo.blur()};
 const controls=el('div','pdfbar311',prev,el('span','',pageNo,' / '+doc.numPages),next,scaleBtn,btn('＋',()=>{zoom=Math.min(4,zoom+.5);render()}));
 root.replaceChildren(controls,viewport,note);
 function go(n){num=Math.min(doc.numPages,Math.max(1,Math.round(n)||1));pageNo.value=String(num);return render()}
 async function render(){
   const id=++serial;drawing?.cancel();const active=()=>id===serial&&alive()&&!closed;
   try{
     note.textContent='正在显示第 '+num+' 页…';prev.disabled=num<=1;next.disabled=num>=doc.numPages;
     scaleBtn.textContent=zoom===1?'放大':'适宽';
     const page=await doc.getPage(num);if(!active())return;
     const width=Math.max(150,viewport.clientWidth)*zoom,scale=width/page.getViewport({scale:1}).width;
     const base=page.getViewport({scale}),dpr=Math.min(devicePixelRatio||1,2.5,Math.sqrt(7200000/(width*base.height)),8000/Math.max(width,base.height));
     const vp=page.getViewport({scale:scale*dpr}),canvas=el('canvas');
     canvas.width=Math.ceil(vp.width);canvas.height=Math.ceil(vp.height);canvas.style.width=width+'px';
     canvas.setAttribute('aria-label','PDF 第 '+num+' 页');
     drawing=page.render({canvasContext:canvas.getContext('2d',{alpha:false}),viewport:vp});
     await drawing.promise;if(!active())return;
     viewport.replaceChildren(canvas);viewport.scrollTo(0,0);note.textContent='';page.cleanup()
   }catch(e){if(active()){viewport.replaceChildren();note.textContent='这一页无法显示，可试试下一页。'}}
 }
 let width=viewport.clientWidth;ro=new ResizeObserver(()=>{if(width!==viewport.clientWidth){width=viewport.clientWidth;render()}});ro.observe(viewport);
 let xy;
 viewport.ontouchstart=e=>{xy=e.touches.length===1?[e.touches[0].clientX,e.touches[0].clientY]:null};
 viewport.ontouchend=e=>{
   if(!xy||zoom!==1)return;let p=e.changedTouches[0],dx=p.clientX-xy[0],dy=p.clientY-xy[1];xy=null;
   if(Math.abs(dx)>65&&Math.abs(dx)>2*Math.abs(dy))go(num+(dx<0?1:-1))
 };
 await render()
}
function guard311(ok,user='无法读取这个压缩包，请保存后用原软件查看。'){if(!ok)throw Object.assign(Error('VIEW'),{user})}
async function zip311(blob){
 const buf=async(start,n)=>new DataView(await blob.slice(start,start+n).arrayBuffer()),u=(v,p)=>v.getUint32(p,true),w=(v,p)=>v.getUint16(p,true);
 const tail=await buf(Math.max(0,blob.size-65557),65557);
 let i=tail.byteLength-22;while(i>=0&&(u(tail,i)!==0x06054b50||i+22+w(tail,i+20)!==tail.byteLength))i--;
 guard311(i>=0&&w(tail,i+4)===0&&w(tail,i+6)===0);
 const count=w(tail,i+10),len=u(tail,i+12),off=u(tail,i+16);
 guard311(count<65535&&len<=16777216&&off+len<=blob.size,'目录过大或使用了 ZIP64，请保存后打开。');
 const dir=await buf(off,len),entries=new Map(),utf=new TextDecoder(),gb=new TextDecoder('gb18030');
 for(let n=0,k=0;n<count;n++){
   guard311(k+46<=len&&u(dir,k)===0x02014b50);
   const flags=w(dir,k+8),l=w(dir,k+28),raw=new Uint8Array(dir.buffer,k+46,l);
   let path=utf.decode(raw);if(!(flags&2048)&&path.includes('�'))path=gb.decode(raw);
   if(!path.endsWith('/')){
     guard311(!entries.has(path));
     entries.set(path,{path,flags,method:w(dir,k+10),packed:u(dir,k+20),size:u(dir,k+24),pos:u(dir,k+42),crc:u(dir,k+16)})
   }
   k+=46+l+w(dir,k+30)+w(dir,k+32)
 }
 const table=Uint32Array.from({length:256},(_,k)=>{for(let i=0;i<8;i++)k=k&1?(k>>>1)^0xedb88320:k>>>1;return k});
 async function read(path,max=48*1024*1024){
   const e=entries.get(path);guard311(e);
   guard311(!(e.flags&1),'加密条目需要保存原件后解压。');
   guard311(e.size<=max&&e.packed<=max&&[0,8].includes(e.method),'这个条目过大或使用了其他压缩方式，请保存原件。');
   const head=await buf(e.pos,30),start=e.pos+30+w(head,26)+w(head,28);
   guard311(u(head,0)===0x04034b50&&start+e.packed<=off&&w(head,8)===e.method);
   let stream=blob.slice(start,start+e.packed).stream();
   if(e.method===8)stream=stream.pipeThrough(new DecompressionStream('deflate-raw'));
   const r=stream.getReader(),bytes=new Uint8Array(e.size);let pos=0,crc=0xffffffff;
   try{for(;;){let {value,done}=await r.read();if(done)break;
     guard311(value.byteLength+pos<=e.size);bytes.set(value,pos);pos+=value.byteLength;
     for(let i=0;i<value.length;i++)crc=(crc>>>8)^table[(crc^value[i])&255]
   }}finally{await r.cancel()}
   guard311(pos===e.size&&((crc^0xffffffff)>>>0)===e.crc,'条目校验失败，请重新取原件。');return bytes
 }
 return {entries,read}
}

async function archive311(root,blob,ext,alive,level){
 const {entries,read}=await zip311(blob);if(!alive())return;
 const list=[...entries.keys()],area=el('div','sheet311'),info=dim(''),tools=row();
 root.replaceChildren(info,tools,area);
 if(ext==='zip'){
   info.textContent=list.length+' 个文件';
   const search=input('查找压缩包内的文件');if(list.length>16)tools.append(search);
   const show=()=>{
     area.replaceChildren();let start=0;
     const paths=list.filter(x=>x.toLowerCase().includes(search.value.toLowerCase())),more=btn('显示更多',add,'link');
     function add(){
       more.remove();
       for(const path of paths.slice(start,start+80)){
         const e=entries.get(path),type=path.split('.').at(-1).toLowerCase(),leaf=path.split(/[\\/]/).at(-1);
         const item=btn('',async()=>{
           try{
             const data=await read(path);if(!alive())return;
             panel(leaf,d=>{
               const f=new Blob([data]);
               if(level<2||type!=='zip')preview311(d,f,leaf,level+1);else d.append(dim('请保存后打开内层压缩包。'));
               d.append(row(dim(size(f.size)),btn('保存此文件',()=>save39(f,leaf.replace(/[\x00-\x1f<>:"|?*]/g,'_')),'primary')))
             })
           }catch(e){tip(e.user||'无法读取这个条目。')}
         },'entry311');
         item.append(el('span','',path),el('small','',e.flags&1?'已加密':size(e.size)));area.append(item)
       }
       start+=80;if(start<paths.length)area.append(more)
     }
     add()
   };search.oninput=show;show();return
 }
 const nodes=(xml,n)=>Array.from(xml.getElementsByTagNameNS('*',n));
 async function doc(path){
   const xml=new TextDecoder().decode(await read(path,12*1024*1024));
   guard311(!/<!DOCTYPE|<!ENTITY/i.test(xml),'文件包含外部声明，无法预览。');
   const tree=new DOMParser().parseFromString(xml,'application/xml');
   guard311(!nodes(tree,'parsererror').length);return tree
 }
 const val=(xml,n='t')=>nodes(xml,n).map(t=>t.textContent).join('');
 let version=0;
 async function display(parts,renderer){
   const selectPage=select(parts.map(([name],i)=>[String(i),name]));
   if(parts.length>1)tools.append(selectPage);
   async function show(){
     const ticket=++version,section=div();area.replaceChildren(dim('正在打开…'));
     try{await renderer(parts[Number(selectPage.value)||0][1],section)}catch(e){section.replaceChildren(dim(e.user||'这一部分无法预览。'))}
     if(version===ticket&&alive()){
       if(!section.childNodes.length)section.append(dim('未找到可提取的文字。'));
       area.replaceChildren(section);area.scrollTo(0,0)
     }
   }
   selectPage.onchange=show;await show()
 }
 function table(data,host){
   const t=el('table'),wrap=el('div','scroll39',t);let i=0;
   const more=btn('更多行',next,'link');
   function next(){
     for(const values of data.slice(i,i+100)){
       const tr=el('tr');for(const s of values)tr.append(el('td','',s??''));t.append(tr)
     }
     i+=100;more.hidden=i>=data.length
   }
   host.append(wrap,more);next()
 }
 const paragraphs=(parts,host)=>{
   let i=0;const more=btn('继续阅读',next,'link');
   function next(){
     more.remove();for(const part of parts.slice(i,i+120)){
       if(Array.isArray(part))table(part,host);
       else if(part.trim())host.append(el('p','plain311',part))
     }
     i+=120;if(i<parts.length)host.append(more)
   }
   next()
 };
 if(ext==='docx'){
   info.textContent='正文和表格 · 图片与版式见原件';
   const tree=await doc('word/document.xml'),lines=[];
   for(const p of nodes(tree,'body')[0].children){
     if(p.localName==='tbl')lines.push(nodes(p,'tr').map(tr=>nodes(tr,'tc').map(td=>val(td))));
     else lines.push(val(p))
   }
   paragraphs(lines,area)
 }else if(ext==='xlsx'){
   info.textContent='单元格内容 · 公式显示上次保存的值';
   const ss=entries.has('xl/sharedStrings.xml')?nodes(await doc('xl/sharedStrings.xml'),'si').map(n=>val(n)):[];
   const book=nodes(await doc('xl/workbook.xml'),'sheet');
   const rels=nodes(await doc('xl/_rels/workbook.xml.rels'),'Relationship');
   const sheets=book.map(s=>{
     const path=rels.find(n=>n.getAttribute('Id')===s.getAttribute('r:id'))?.getAttribute('Target')||'';
     return [s.getAttribute('name'),path.startsWith('/')?path.slice(1):'xl/'+path]
   });
   await display(sheets,async(path,host)=>{
     const rows=nodes(await doc(path),'row'),data=[];let clipped=false;
     for(const row of rows){
       const cells=[row.getAttribute('r')||String(data.length+1)];
       for(const c of nodes(row,'c')){
         const ref=c.getAttribute('r')||'',type=c.getAttribute('t'),raw=val(c,'v'),ix=[...ref.replace(/\d/g,'')].reduce((a,k)=>a*26+k.charCodeAt(0)-64,0)||cells.length;
         if(ix>512){clipped=true;continue}
         cells[ix]=type==='s'?ss[Number(raw)]:type==='inlineStr'?val(c):type==='b'?(raw==='1'?'TRUE':'FALSE'):raw||val(c,'f')
       }
       data.push(cells)
     }
     if(clipped)host.append(dim('这里只显示前 512 列。'));
     table(data,host)
   })
 }else if(ext==='pptx'||ext==='ppsx'){
   info.textContent='幻灯片文字 · 图形与版式见原件';
   const pages=list.filter(x=>/^ppt\/slides\/slide\d+\.xml$/.test(x)).sort((a,b)=>a.localeCompare(b,'en',{numeric:true}));
   let ordered=pages;
   if(entries.has('ppt/presentation.xml')&&entries.has('ppt/_rels/presentation.xml.rels')){
     const rels=nodes(await doc('ppt/_rels/presentation.xml.rels'),'Relationship');
     const actual=nodes(await doc('ppt/presentation.xml'),'sldId').map(s=>rels.find(n=>n.getAttribute('Id')===s.getAttribute('r:id'))?.getAttribute('Target')).map(v=>v?.startsWith('/')?v.slice(1):'ppt/'+v);
     if(actual.length&&actual.every(v=>pages.includes(v)))ordered=actual
   }
   await display(ordered.map((p,i)=>['第 '+(i+1)+' 页 / '+ordered.length,p]),async(p,host)=>paragraphs(nodes(await doc(p),'p').map(n=>val(n)),host))
 }else if(ext==='epub'){
   info.textContent='章节文字 · 图片与版式见原件';
   await display(list.filter(x=>/\.x?html?$/i.test(x)).map(p=>[p,p]),async(p,host)=>paragraphs(nodes(await doc(p),'p').map(n=>n.textContent),host))
 }else{
   info.textContent='文字摘录 · 版式见原件';
   const tree=await doc('content.xml');
   paragraphs([...tree.querySelectorAll('*')].filter(n=>['p','h'].includes(n.localName)).map(n=>n.textContent),area)
 }
 if(!area.childNodes.length)area.append(dim('没找到可读的正文。'))
}
