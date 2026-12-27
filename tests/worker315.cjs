// Run the shipped worker's run() loop on a scripted tab and a deterministic clock.
// No network, browser credentials or service calls.
const {readFileSync}=require('node:fs');
const vm=require('node:vm');
const path=require('node:path');
const assert=require('node:assert/strict');
const file=process.argv[2]||path.join(__dirname,'..','web-control','runner.js');
const src=readFileSync(file,'utf8');
const body=src.slice(src.indexOf('async function run(job,token)'),src.indexOf('const reading311='));
assert.ok(body.includes('async function run('));
async function exercise(mode,phase='waiting'){
 const clock= {ms:1000},events=[],used=new Set(),token={stop:false},busy=new Map();
 const job={url:'https://example.invalid/thread',site:'Gemini',id:'j',rev:54,phase,items:[],names:[],baseline:'bound'};
 let clicks=0,reads=0,owner=false,probes=0,removed=0,checked=0,previewAt=0;
 const chrome={tabs:{
   async create(q){assert.deepEqual([q.url,q.active],[job.url,false]);probes++;previewAt=clock.ms;return {id:2}},
   async get(id){assert.equal(id,2);return {active:false,url:job.url}},
   async remove(id){assert.equal(id,2);removed++},
   onActivated:{addListener:cb=>used.add(cb),removeListener:cb=>used.delete(cb)}
 },storage:{local:{remove:async()=>{}}}};
 const rpc=async(cmd,o)=>{
   events.push({cmd,...o});
   if(cmd==='lease')return {rev:55,lease:'k'};
   if(cmd==='receipt')return {rev:56,phase:'waiting'};
 };
 const page=async(tab,op,options)=>{
   if(op==='baseline')return {busy:mode==='prequeue'&&checked++<9,queued315:true,baseline:'bound'};
   if(op==='prepare')return {};
   if(op==='send'){clicks++;return {outcome:'submitted'}}
   assert.equal(op,'collect34');
   assert.ok(++reads<500,'worker did not release');
   if(tab===2&&mode==='user'&&!owner){owner=true;used.forEach(cb=>cb({tabId:2}))}
   const answer={digest:'receipt',text:'right',files:[]};
   if(tab===2)assert.equal(options.probe3152,true);
   if(mode==='empty'||mode==='stale'||mode==='recoverLater'||mode==='noLabel'){
     if(tab===2){
       if(mode==='recoverLater'&&probes===1)return {waiting:true,reason315:'官网正在生成'};
       return answer
     }
     if(mode==='noLabel')return {waiting:true};
     if(mode==='stale')return {waiting:true,idle315:false,reason315:'官网正在生成',progress3152:'no-change'};
     return {waiting:true,hollow3152:true,progress3152:'no-content',reason315:'官网回复框还是空的'}
   }
   if(mode==='stream'){
     if(clock.ms>=350000)return answer;
     return {waiting:true,idle315:false,reason315:'官网正在生成',progress3152:String(Math.floor(clock.ms/26000))}
   }
   if(mode==='prequeue'||(mode==='probe'||mode==='user')&&tab===2)return answer;
   if(mode==='slow'||mode==='queued'){
     if(clock.ms>310000)return answer;
     return {waiting:true,idle315:false,reason315:mode==='slow'?'官网正在生成':'官网排队中'}
   }
   if(mode==='stop'&&tab===2)token.stop=true;
   return {waiting:true,idle315:true,reason315:'官网还没显示本次提问'}
 };
 const ctx=vm.createContext({chrome,Date:{now:()=>clock.ms},page,rpc,busy,sleep:async ms=>{clock.ms+=ms},openTarget:async()=>1});
 vm.runInContext(body,ctx);
 busy.set('j',token);
 await ctx.run(job,token);
 assert.equal(clicks,phase==='ready'?1:0);
 assert.equal(busy.size,0);
 assert.equal(used.size,0);
 assert.equal(probes,['stream','slow','queued','prequeue'].includes(mode)?0:mode==='recoverLater'?2:1);
 if(mode==='recoverLater')assert.ok(previewAt>=131000);
 else if(mode==='stale')assert.ok(previewAt>=106000&&previewAt<=108500);
 else if(probes)assert.ok(previewAt>=41000&&previewAt<=43500);
 assert.equal(removed,mode==='user'?0:probes);
 const finals=events.filter(x=>x.cmd==='error'||x.cmd==='complete');
 if(mode==='stop')assert.equal(finals.length,0);
 else{
   assert.equal(finals.length,1);
   if(mode==='idle'){
     assert.ok(clock.ms>=121000&&clock.ms<126000);
     assert.equal(finals[0].cmd,'error');assert.match(finals[0].error,/不会重发/);
   }else{
     assert.equal(finals[0].cmd,'complete');assert.equal(finals[0].text,'right');assert.equal(finals[0].baseline,'bound');
   }
 }
 if(mode==='prequeue')assert.equal(events.filter(x=>x.step==='官网已有待发消息').length,9);
 console.log(mode,phase,'ms',clock.ms-1000,'clicks',clicks,'background reads',probes,'OK');
}
async function adoption(){
 const fn=src.slice(src.indexOf('async function adopt397('),src.indexOf('async function run(job,token)'));
 async function replay(urls,site='ChatGPT',match=true){
   const url=site==='ChatGPT'?'https://chatgpt.com':'https://gemini.google.com/u/0/app';
   const job={site,url,id:'j',baseline:'initial',phase:'unknown',new397:true};
   const inspected=[],sent=[];
   const chrome={tabs:{get:async tab=>{
     assert.equal(tab,51);
     return {url:urls.length>1?urls.shift():urls[0]}
   }},storage:{local:{remove:async()=>{}}}};
   const ctx=vm.createContext({URL,chrome,newTabKey:()=>'',sleep:async()=>{},
     page:async(tab,op,p)=>{
       assert.equal(op,'identify397');
       inspected.push(p.url);
       return {matched:match}
     }});
   vm.runInContext(fn,ctx);
   let message='';
   try{
     await ctx.adopt397(51,job,async(op,data)=>{
       assert.equal(op,'adopt397');
       assert.equal(data.baseline,'initial');
       sent.push(data.createdUrl);
       return {phase:'waiting',rev:6,url:data.createdUrl}
     },{},async()=>{});
   }catch(e){message=e.message}
   return {inspected,sent,message}
 }
 const temp='https://chatgpt.com/c/_temporary',target='https://chatgpt.com/c/abcde-12345678';
 assert.deepEqual(await replay([temp,temp,target]),{inspected:[target],sent:[target],message:''});
 for(const r of [await replay(['https://example.invalid/c/abcdefgh']),await replay(['https://gemini.google.com/u/1/app/abcdef12345'],'Gemini')]){
   assert.ok(r.message);assert.deepEqual(r.inspected,[]);assert.deepEqual(r.sent,[])
 }
 assert.deepEqual((await replay([target],'ChatGPT',false)).sent,[]);
 assert.deepEqual((await replay([target,temp,temp])).sent,[]);
 console.log('fresh tab: intermediate navigation, origin, account and first-prompt checks OK');
}
(async()=>{
 await adoption();
 for(const m of ['idle','probe','empty','noLabel','recoverLater','stale','stream','slow','queued','user','stop'])await exercise(m);
 await exercise('idle','unknown');
 await exercise('prequeue','ready');
})().catch(e=>{console.error(e);process.exitCode=1});
