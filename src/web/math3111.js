'use strict';
// Parse formulas before Markdown escapes are consumed. Do not inspect or mutate HTML
// from a website. Backtick spans and fenced code remain under markdown-it's control.
(()=>{
 const pairs=[['\\[','\\]',true],['\\(','\\)',false],['$$','$$',true],['$','$',false]];
 const escape=md39.utils.escapeHtml;
 const endOf=(s,start,close,limit)=>{
   for(let i=start;i<=Math.min(limit-close.length,start+16000);i++){
     if(s.startsWith(close,i))return i;
     if(s[i]==='\\')i++;
   }
   return -1
 };
 function token(t,src,block){t.content=src.trim();t.meta={display:block}}
 md39.inline.ruler.before('escape','mesh_math',(st,silent)=>{
   const s=st.src,pos=st.pos;
   if(s[pos]!=='$'&&s[pos]!=='\\')return false;
   const found=pairs.find(([l])=>s.startsWith(l,pos));if(!found)return false;
   const [open,close,display]=found,start=pos+open.length;
   if(open==='$'&&(!s[start]||/\s/.test(s[start])||s[pos-1]==='$'))return false;
   const end=endOf(s,start,close,st.posMax);
   if(end<=start)return false;
   const value=s.slice(start,end);
   if(!value.trim()||!display&&value.includes('\n'))return false;
   if(open==='$'&&(/[\x60]/.test(value)||/^\d+(?:[.,]\d+)*(?:[\s，。]|[\u4e00-\u9fff])/.test(value)||/\s/.test(s[end-1])||/\d/.test(s[end+1]||'')||/^\d+(?:[,.]\d+)*$/.test(value)||s[end+1]==='$'))return false;
   if(!silent)token(st.push('mesh_math','',0),value,display);
   st.pos=end+close.length;return true
 });
 // Capture multiline equations before lines such as "=" or "- x" become headings or lists.
 md39.block.ruler.before('fence','mesh_equation',(st,first,last,silent)=>{
   const from=st.bMarks[first]+st.tShift[first];
   const open=st.src.slice(from,from+2);
   if(open!=='\\['&&open!=='$$')return false;
   const value=st.src.slice(from,st.eMarks[first]);
   const close=open==='$$'?'$$':'\\]';
   let line=first,parts=[],len=0;
   while(line<last){
     const text=line===first?value.slice(2):st.src.slice(st.bMarks[line]+st.tShift[line],st.eMarks[line]);
     if((len+=text.length+1)>16000)return false;
     const n=endOf(text,0,close,text.length);
     if(n>=0){
       if(text.slice(n+2).trim())return false;
       parts.push(text.slice(0,n));break
     }
     parts.push(text);line++
   }
   if(line===last||!parts.join('').trim())return false;
   if(silent)return true;
   const t=st.push('mesh_math','',0);token(t,parts.join('\n'),true);
   t.map=[first,line+1];st.line=line+1;return true
 },{alt:['paragraph','reference','blockquote','list']});
 md39.renderer.rules.mesh_math=(tokens,n,opts,env)=>{
   const t=tokens[n],tex=t.content,display=t.meta.display;
   const wrapper=display?'mathBlock3111':'mathInline3111';
   let inner;
   try{
     const key=(display?'D':'I')+tex,cache=env.meshMath3111??=new Map();
     inner=cache.get(key);
     if(!inner){
       inner=katex.renderToString(tex,{displayMode:display,output:'htmlAndMathml',trust:false,strict:'ignore',
         throwOnError:true,maxSize:12,maxExpand:800,macros:{}});
       if(cache.size<512)cache.set(key,inner)
     }
   }catch{
     inner='<span class="mathSource3111">'+escape(tex)+'</span>'
   }
   return '<span class="'+wrapper+'">'+inner+'</span>'+(t.block?'\n':'')
 }
})();

function userMath3111(text){
 if(!/\\[([]|\$[^\s$].*?\$|\$\$/.test(text))return el('div','plain311',text);
 const v=text3102(text);v.classList.add('promptMath3111');return v
}