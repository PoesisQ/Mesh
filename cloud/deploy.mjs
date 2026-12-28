// Standalone deployments take the selector from stdin. --desktop talks only to the signed-in local FAM process.
import {checkRelay} from './check-relay.mjs';
import {createInterface} from 'node:readline/promises';
import {fileURLToPath} from 'node:url';
import {join} from 'node:path';
import {readdirSync,readFileSync,lstatSync,existsSync} from 'node:fs';
import {spawnSync,spawn} from 'node:child_process';
import {request as localRequest} from 'node:http';
import {homedir} from 'node:os';
const dir=fileURLToPath(new URL('.',import.meta.url));process.chdir(dir);
const tools=process.env.FAM_DEPLOY_TOOLS||join(process.env.LOCALAPPDATA||homedir(),'FAM','cloud-cli');
const cli=join(tools,'node_modules','wrangler','bin','wrangler.js');
if(!existsSync(cli))throw Error('请先运行 Start-Relay.cmd 安装部署工具。');
const dry=process.argv.includes('--dry-run'),attach=process.argv.includes('--desktop');
let localStamp;
function local(payload){
 const base=process.platform==='win32'?join(process.env.LOCALAPPDATA,'FAM','Mesh'):join(homedir(),'.local','share','fam','mesh');
 const marker=join(base,'running');
 if(!existsSync(marker)||!lstatSync(marker).isFile()||lstatSync(marker).size>180)throw Error('请先打开 Mesh 工作台，再运行异地连接。');
 const found=/^(http:\/\/127\.0\.0\.1:\d+)\/#desk-([a-f0-9]{64})$/.exec(readFileSync(marker,'utf8'));
 if(!found||localStamp&&localStamp!==found[2])throw Error('工作台已重启，请重新运行异地连接。');
 localStamp=found[2];const data=JSON.stringify(payload);
 return new Promise((yes,no)=>{
    const req=localRequest(found[1]+'/api',{method:'POST',agent:false,headers:{Origin:found[1],Authorization:'Bearer '+found[2],'Content-Type':'application/json','Content-Length':Buffer.byteLength(data)}},res=>{
      let b='';res.setEncoding('utf8');res.on('data',chunk=>{b+=chunk;if(b.length>8192)res.destroy(Error('本地响应异常'))});
      res.on('error',no);res.on('end',()=>{
       try{const r=JSON.parse(b);if(res.statusCode!==200||!r.ok)throw Error();yes(r.value)}
       catch{no(Error('工作台未接通。若已经用这个地址，无需再切换。否则请检查网络和当前任务，再从「连接设备」粘贴上面的固定地址。'))}
      })
    });
    req.on('error',()=>no(Error('未找到运行中的 Mesh，请打开工作台。')));
    req.setTimeout(65000,()=>req.destroy());req.end(data)
 })
}
const env={...process.env,npm_config_prefix:tools,WRANGLER_SEND_METRICS:'false'};
function publish(args,name){
 return new Promise((yes,no)=>{
  const child=spawn(process.execPath,[cli,...args],{env,stdio:['inherit','pipe','inherit']});
  let result='';child.stdout.setEncoding('utf8');
  child.stdout.on('data',line=>{process.stdout.write(line);result=(result+line).slice(-16384)});
  child.once('error',no);child.once('close',rc=>{
    if(rc!==0)return no(Error('未完成部署。若尚未设置 workers.dev，请到 Cloudflare 控制台的 Workers & Pages 设置免费子域名。'));
    const addresses=result.match(/https:\/\/[a-z0-9-]+\.[a-z0-9-]+\.workers\.dev\b/g)||[];
    yes(addresses.find(a=>a.startsWith('https://'+name+'.')))
  })
 })
}
const io=createInterface({input:process.stdin,output:process.stdout});
try{
 const room=(!dry&&attach?(await local({op:'roomKey'})).room:dry?'e'.repeat(64):await io.question('在 Mesh 的「连接设备」复制部署用的网格编号，粘贴后回车\n')).trim();
 if(!/^[a-f0-9]{64}$/.test(room))throw Error('请输入 64 位编号。不要填入邀请或密钥。');
 const files='always.js app.webmanifest assets311.txt collab.css collab.js compose396.css compose396.js connect.html desk.js dmsans.txt dmsans.woff2 dsh312.css dsh312.js exchanges.js flow.css flow.js han.woff2 highlight3151.js highlight3151.txt icon.svg icon192.png icon512.png index.html katex3111.css katex3111.js katex3111.txt markdown39.js markdown39.txt materials.js math3111.js mobile.js notosanssc.txt official311.js pdf311.js pdf311.txt preview311.js reader311.css reader39.css reader39.js reply395.css reply395.js space.css style.css sw.js updates314.css updates314.js pilot317.js team320.css team320.js reading321.js reading321.css pilot317.css viewer398.html webjobs.js worker311.js workspace.js you.css you.js'.split(' ');
 if(existsSync(join('web','stable314.bin'))){
   files.push('stable314.bin','android39.bin');
   let i=0;
   while(i<8&&existsSync(join('web','win314-'+i+'.bin')))files.push('win314-'+(i++)+'.bin');
   if(!i)throw Error('更新包缺少 Windows 安装文件。');
 }else if(existsSync(join('web','android39.bin')))files.push('android39.bin');
 files.sort();
 const actual=readdirSync('web').sort();
 if(files.join('/')!==actual.join('/')||lstatSync('web').isSymbolicLink()||actual.some(n=>!lstatSync(join('web',n)).isFile()))throw Error('网页文件与发布清单不符，请重新解压完整安装包。');
 if(!readFileSync('wrangler.toml','utf8').includes('directory = "./web"'))throw Error('请使用随包提供的部署设置。');
 const name=process.env.FAM_WORKER_NAME||'mesh-relay';
 if(!/^[a-z](?:[a-z0-9-]{0,61}[a-z0-9])?$/.test(name))throw Error('请用小写字母开头，只能用小写字母、数字和连字符。');
 function run(args,quiet=false){
    const result=spawnSync(process.execPath,[cli,...args],{stdio:quiet?'ignore':'inherit',env:{...process.env,npm_config_prefix:tools,WRANGLER_SEND_METRICS:'false'}});
    if(result.error)throw result.error;
    if(result.status!==0&&!quiet)throw Error('Cloudflare 没有完成操作。请检查上面的提示。');
    return result.status===0
 }
 const base=['deploy','--name',name,'--config','wrangler.toml','--var','FAM_ROOM:'+room];
 if(!dry){
   io.pause();
   if(!run(['whoami','--json'],true))run(['login','--device','--scopes','account:read','user:read','workers_scripts:write',...(process.platform==='win32'?['--use-keyring']:[])]);
   run(['whoami']);
   io.resume();
   console.log('请确认是个人免费账号。同名项目会更新，其他网格请先设置不同的 FAM_WORKER_NAME。部署 '+name+' 会让手机网页和此网格的转发服务一直在线，直至主动停用或额度用完。');
   if((await io.question(attach?'请先核对登录账号，输入 YES 部署并将本机接到这个地址。直接回车退出。\n':'确认账号无误后输入 YES 部署，直接回车退出\n')).trim()!=='YES')process.exit(0)
 }
 if(dry)run([...base,'--dry-run']);
 else{
   io.pause();const url=await publish(base,name);
   if(attach&&url){
     if((await local({op:'roomKey'})).room!==room)throw Error('工作台已更换网格，未自动切换。');
     console.log('正在核对固定地址，首次部署可能需要一点时间。');
     let ready=false;
     for(let i=0;i<10;++i){
       try{const r=await fetch(url+'/ready',{redirect:'error',signal:AbortSignal.timeout(5000)});if(r.ok&&(await r.json()).protocol===33){ready=true;break}}catch{}
       await new Promise(ok=>setTimeout(ok,2500))
     }
     if(!ready)throw Error('固定地址暂时还打不开。稍后回到工作台，点「连接设备」，填入上面的 https 地址。');
     await checkRelay(url,room);
     console.log('双向加密收发通过，正在接入工作台。');
     await local({op:'moveRelay',name:'我的电脑',url});
     console.log('已接通。回到工作台，点「添加设备 → 手机扫码」或「连接另一台电脑」。')
   }else console.log('复制上面的 https 地址，粘贴回 Mesh 的「服务地址」后点连接。')
 }
}catch(e){console.error(e.message);process.exitCode=1}finally{io.close()}
