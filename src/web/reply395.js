'use strict';
// A question belongs to one live native turn. Never turn it into another chat message.
const prompts395=()=>allThreads().filter(t=>t.chat.execution?.inbox395);
const promptName395=i=>i.kind==='permission'?'处理授权':i.kind==='form'?'填写请求':'回答问题';
function sync395(){
 const prompts=prompts395(),badge=document.querySelector('#pending395');
 if(view==='thread'&&prompts.some(t=>threadKey?.id===t.id&&threadKey.cid===t.cid)&&prompts.length===1){badge?.remove();return}
 if(!prompts.length){badge?.remove();return}
 const b=badge||btn('',()=>{
   const active=prompts395();if(!active.length)return;
   if(active.length===1)return answer395(active[0]);
   panel('等你处理',d=>{
     let last='';
     const paint=()=>{
       const live=prompts395(),sig=JSON.stringify(live.map(t=>[t.id,t.cid,t.chat.execution.inbox395.id,t.title]));
       if(last===sig)return;
       last=sig;d.replaceChildren();
       if(!live.length){close();tip('待办已处理');return}
       for(const t of live)d.append(listItem(t.agent,t.title,displayPath(t)+' · '+promptName395(t.chat.execution.inbox395),()=>answer395(t)))
     };
     refreshPanel=paint;paint()
   })
 },'inbox395');
 b.id='pending395';
 const hint=prompts.length>1?prompts.length+' 项待办':promptName395(prompts[0].chat.execution.inbox395);
 if(b.getAttribute('aria-label')!==hint)b.setAttribute('aria-label',hint);
 if(b.textContent!==hint)b.textContent=hint;
 if(!b.isConnected){const theme=$('#theme38');if(theme)theme.before(b);else document.querySelector('header').append(b)}
}
function answer395(entry){
 const t=getThread(entry.id,entry.cid),x=t?.chat.execution,i=x?.inbox395;
 if(!i||i.id!==entry.chat.execution?.inbox395?.id)return tip('这项请求已经结束');
 const alive=()=>{const e=getThread(t.id,t.cid)?.chat.execution;return e?.inbox395?.id===i.id&&(i.method==='agentMessage/questions'||e.turn37===x.turn37)};
 panel(promptName395(i),d=>{
  if(!alive()){d.append(dim('请求已结束'));return}
  const wrap=el('section','answer395'),foot=el('div','submit395'),note=el('span','err395');
  note.setAttribute('role','alert');
  d.append(wrap);
  wrap.append(el('div','from395',t.device+' / '+t.agent),el('h3','',t.title));
  let busy=false;
  const fields=[];
  const drop=()=>{for(const a of fields)a.clear()};
  clean.push(drop);
  refreshPanel=()=>{if(!alive()&&wrap.isConnected&&!busy){drop();close();tip('这项请求已结束')}};
  async function send(data){
    if(busy)return;
    if(!alive()){close();return tip('这项请求已结束')}
    const body={cid:t.cid,key:i.id,turn:x.turn37,...data};
    busy=true;note.textContent='正在提交…';wrap.setAttribute('aria-busy','true');
    try{
     if(t.id)await askNative34(t.id,'answer395',body);
     else await api({op:'approve',...body});
     if(wrap.isConnected)close();
     await update(true);tip(data.skip?'已跳过':'已提交')
    }catch(e){
     if(!wrap.isConnected)return;
     busy=false;wrap.removeAttribute('aria-busy');
     if(!alive()||['REVOKED','STALE','OFFLINE'].includes(e.message)){close();tip('请求已结束或连接已断开');return}
     note.textContent=message(e)
    }
  }
  if(i.kind==='permission'){
   wrap.append(el('div','question395',i.title),el('pre','brief395',i.summary));
   if(i.method==='session/request_permission'){
     const opts=i.options||[];
     for(const o of opts)foot.append(btn(o.label,()=>send({option:o.value}),o.kind==='allow_once'?'primary':''));
     if(!opts.some(o=>o.kind?.startsWith('reject')))foot.prepend(btn('拒绝',()=>send({allow:false})))
   }else{
     foot.append(btn('拒绝',()=>send({allow:false})));
     if(!i.decisions||i.decisions.includes('accept'))foot.append(btn(i.method==='item/permissions/requestApproval'?'本轮允许':'允许一次',()=>send({allow:true}),'primary'))
   }
  }else{
   if(i.method==='agentMessage/questions')wrap.append(dim('提交后，回答会写进这段对话。'));
   if(i.kind==='form')wrap.append(el('p','',i.summary));
   if(i.url)wrap.append(el('pre','brief395',i.url),btn('复制网址',()=>copy39(i.url),'link'));
   if(i.unsupported)wrap.append(dim('此表单包含当前版本无法填写的字段。'));
   for(const [idx,q]of (i.questions||[]).entries()){
     const block=el('fieldset','field395'),legend=el('legend','question395',q.question+(q.optional?'（选填）':''));
     if(q.header)block.append(el('div','from395',q.header));
     block.prepend(legend);wrap.append(block);
     const opts=q.options||[],name='q395-'+idx,secret=!!q.isSecret;
     let chosen=null;
     const controls=[];
     const own=input(secret?'输入回答':opts.length?'也可以自己填写':'写下你的回答','',!secret);
     own.autocomplete='off';own.setAttribute('aria-label',q.question);own.spellcheck=false;
     if(secret)own.type='password';
     for(const o of opts){
       const radio=el('input');radio.type='radio';radio.name=name;radio.value=o.label;
       const words=el('span','',el('span','',o.label));if(o.description)words.append(el('small','',o.description));
       const label=el('label','choice395',radio,words);
       radio.onchange=()=>{chosen=o.label;own.value='';note.textContent=''};
       controls.push(radio);block.append(label)
     }
     own.oninput=()=>{chosen=null;for(const r of controls)r.checked=false;note.textContent=''};
     if(!opts.length||i.kind!=='form'||q.isOther)block.append(own);
     fields.push({value:()=>chosen??own.value,required:!q.optional,clear:()=>{own.value='';chosen=null},focus:()=>{block.scrollIntoView({block:'center'});(controls[0]||own).focus()}})
   }
   foot.append(i.kind==='form'?btn('拒绝',()=>send({allow:false})):btn('跳过',()=>send({skip:true})));
   if(!i.unsupported)foot.append(btn(i.url?'已在网站完成':'提交回答',()=>{
     let blank=fields.find(f=>f.required&&!f.value().trim());
     if(blank){note.textContent='还有问题没回答';blank.focus();return}
     return send({answers:fields.map(f=>f.value()),allow:true})
   },'primary'))
  }
  wrap.append(note,foot)
 })
}
