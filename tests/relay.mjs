// Runs the real Worker, static assets and Durable Object locally. Never contacts a live room.
import { createRequire } from 'node:module';
import { join, resolve } from 'node:path';
import { createHash, randomBytes } from 'node:crypto';
import { readFileSync, existsSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import assert from 'node:assert/strict';
import { checkRelay } from '../cloud/check-relay.mjs';

const root = fileURLToPath(new URL('../', import.meta.url));
const home = process.env.FAM_DEPLOY_TOOLS || join(process.env.LOCALAPPDATA, 'FAM', 'cloud-cli');
const { unstable_dev } = createRequire(import.meta.url)(join(resolve(home),'node_modules/wrangler'));
const room = randomBytes(32).toString('hex');
const digest = s => createHash('sha256').update(s).digest('hex');
const cloud = process.argv[2] ? resolve(process.argv[2]) : join(root,'cloud');
process.chdir(cloud);
process.env.WRANGLER_SEND_METRICS='false';
const app = await unstable_dev('worker.mjs', {
  config:'wrangler.toml',ip:'127.0.0.1',port:0,local:true,
  vars:{FAM_ROOM:room},experimental:{disableExperimentalWarning:true},
  logLevel:'error'
});
try {
  const base = 'http://127.0.0.1:' + app.port;
  const get = path => fetch(base + path, {signal:AbortSignal.timeout(9000)});
  assert.equal((await (await get('/ready')).json()).protocol, 33);
  for (const path of ['/','/mobile.js','/sw.js','/highlight3151.js','/connect','/viewer398.html']) {
    const r=await get(path);
    assert.equal(r.status,200,path);
    const file=path==='/'?'index.html':path==='/connect'?'connect.html':path.slice(1);
    assert.equal(digest(Buffer.from(await r.arrayBuffer())),digest(readFileSync(join(root,'src/web',file))),file);
  }
  assert.equal((await get('/mesh/'+ '0'.repeat(64)+'/'+ '1'.repeat(64))).status,404);
  assert.equal((await get('/android39.bin')).status,404);
  assert.equal((await get('/stable314.bin')).status,404);
  if(existsSync('web/stable314.bin')){
    const folder='/install/'+digest('Kiwi-Android-39:'+room)+'/';
    const r=await get(folder+'Mesh-3.15.4.apk');
    assert.equal(r.status,200);
    assert.equal(r.headers.get('Content-Type'),'application/vnd.android.package-archive');
    assert.equal(digest(Buffer.from(await r.arrayBuffer())),digest(readFileSync('web/android39.bin')));
    const meta=await (await get(folder+'stable314.bin')).json();
    const next=JSON.parse(Buffer.from(meta.payload,'base64'));
    const hash=createHash('sha256');
    for(let i=0;i<Math.ceil(next.windows.size/20971520);i++){
      const chunk=await get(folder+'win314-'+i+'.bin');
      assert.equal(chunk.status,200);
      hash.update(Buffer.from(await chunk.arrayBuffer()));
    }
    assert.equal(hash.digest('hex'),next.windows.sha256);
  }
  assert.equal(await checkRelay(base,room),true);
  console.log('PASS local Worker, client resources, object routing, encrypted round trip, download scope');
}finally{await app.stop();}
