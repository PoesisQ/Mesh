import {randomBytes,createCipheriv,createDecipheriv} from 'node:crypto';
// Only random probes go over the wire. Neither socket gets an invitation or a FAM identity.
export async function checkRelay(endpoint,room){
 const destination=new URL(endpoint);
 if(!/^[a-f0-9]{64}$/.test(room)||!(destination.protocol==='https:'||destination.hostname==='127.0.0.1'&&destination.protocol==='http:')||destination.pathname!=='/'||destination.username||destination.password||destination.search||destination.hash)throw Error('服务地址不正确。');
 const base=destination.origin.replace(/^http/,'ws')+'/mesh/'+room+'/';
 const ids=[randomBytes(32).toString('hex'),randomBytes(32).toString('hex')],key=randomBytes(32);
 const conns=[];
 const signal=AbortSignal.timeout(45000);
 try{
    for(const id of ids){
       const s=new WebSocket(base+id);conns.push(s);
       await new Promise((yes,no)=>{
         s.addEventListener('open',yes,{once:true});s.addEventListener('error',no,{once:true});
         signal.addEventListener('abort',no,{once:true})
       });
    }
    for(const [i,j]of [[0,1],[1,0]]){
       const data=randomBytes(i?65536:96),iv=randomBytes(12);
       const enc=createCipheriv('aes-256-gcm',key,iv);
       const wire=Buffer.concat([enc.update(data),enc.final(),enc.getAuthTag()]).toString('base64');
       const recv=new Promise((yes,no)=>{
          const stop=()=>no(Error('连接中断'));
          const got=e=>{
             if(typeof e.data!=='string'||!e.data.startsWith(ids[i]+'|'))return;
             conns[j].removeEventListener('message',got);yes(e.data.slice(65))
          };
          signal.addEventListener('abort',stop,{once:true});
          conns[j].addEventListener('message',got);conns[j].addEventListener('close',stop,{once:true});
       });
       conns[i].send(ids[j]+'|'+wire);
       const msg=Buffer.from(await recv,'base64');
       const dec=createDecipheriv('aes-256-gcm',key,iv);dec.setAuthTag(msg.subarray(-16));
       if(!Buffer.concat([dec.update(msg.subarray(0,-16)),dec.final()]).equals(data))throw Error('比对失败');
    }
    return true
 }catch{throw Error('网页已打开，双向传输未通过。原连接保留。请确认网络可用、地址和编号匹配后再试。')}
 finally{for(const s of conns)s.close()}
}
