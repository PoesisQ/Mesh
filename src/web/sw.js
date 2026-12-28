const cache='mesh-shell-3210-1',shell=['/','/reading321.js','/reading321.css','/team320.js','/team320.css','/pilot317.js','/pilot317.css','/updates314.css','/updates314.js','/katex3111.js','/katex3111.css','/math3111.js','/dsh312.js','/dsh312.css','/official311.js','/preview311.js','/reader311.css','/assets311.txt','/pdf311.js','/worker311.js','/style.css','/space.css','/materials.js','/workspace.js','/collab.css','/collab.js','/exchanges.js','/webjobs.js','/always.js','/desk.js','/mobile.js','/you.js','/you.css','/flow.js','/markdown39.js','/highlight3151.js','/reader39.js','/reader39.css','/reply395.js','/reply395.css','/compose396.js','/compose396.css','/flow.css','/dmsans.woff2','/han.woff2','/icon192.png','/icon512.png','/app.webmanifest'];
self.addEventListener('install',e=>e.waitUntil(caches.open(cache).then(c=>c.addAll(shell)).then(()=>self.skipWaiting())));
self.addEventListener('activate',e=>e.waitUntil(Promise.all([self.clients.claim(),caches.keys().then(keys=>Promise.all(keys.filter(k=>(k.startsWith('mesh-shell-')||k.startsWith('fam-shell-'))&&k!==cache).map(k=>caches.delete(k))))])));
self.addEventListener('fetch',e=>{let u=new URL(e.request.url);if(e.request.method==='POST'&&u.origin===location.origin&&u.pathname==='/receive'){e.respondWith(receive(e.request));return}if(e.request.method!=='GET'||u.origin!==location.origin||!shell.includes(u.pathname)||u.search)return;e.respondWith(fetch(e.request).catch(()=>caches.open(cache).then(c=>c.match(u.pathname))))});
async function receive(r){
 try{
  let data=await r.formData(),files=data.getAll('files'),text=['title','text','url'].map(k=>data.get(k)).filter(x=>typeof x==='string').join('\n').trim();
  if(!files.length&&!text||text.length>8000||files.some(f=>!(f instanceof File)))throw Error();
  const id=crypto.randomUUID(),at=Date.now();
  await new Promise((resolve,reject)=>{
    const q=indexedDB.open('fam-incoming',1);
    q.onupgradeneeded=()=>q.result.createObjectStore('share');
    q.onsuccess=()=>{const db=q.result,t=db.transaction('share','readwrite'),s=t.objectStore('share'),cur=s.openCursor();
      cur.onsuccess=()=>{let c=cur.result;if(c){if(at-c.value.at>600000)c.delete();c.continue()}};
      s.add({at,files,text},id);t.oncomplete=()=>{db.close();resolve()};t.onabort=()=>reject(t.error)
    };q.onerror=()=>reject(q.error)
  });
  return Response.redirect(new URL('/?incoming='+id,location.origin),303)
 }catch{return new Response('分享未完成。请检查浏览器存储空间，文字限 8000 字。',{status:400,headers:{'Content-Type':'text/plain;charset=utf-8'}})}
}
