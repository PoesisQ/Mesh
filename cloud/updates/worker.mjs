import {DurableObject} from 'cloudflare:workers';
import publicKey from '../../src/mesh-release.pub';
import * as github from './github.mjs';
import {Store} from './store.mjs';

const INTERVAL=5*60*1000;
const codes=new Set(['redirect','tag','host','range','short','zip-size','zip-end','zip-directory','zip-item',
  'zip-bounds','zip-entry','zip-missing','zip-format','zip-local','zip-inflate','metadata','signature','version',
  'package','android','asset-size','overflow','digest','too-old','older','android-code','incomplete']);

export class ReleaseStore extends DurableObject {
  constructor(ctx,env){
    super(ctx,env);
    this.store=new Store(ctx.storage);
  }
  async fetch(request){
    const name=new URL(request.url).pathname.slice(1);
    if(!['GET','HEAD'].includes(request.method)||!/^(stable314\.bin|android39\.bin|win314-[0-7]\.bin)$/.test(name))
      return new Response(null,{status:404});
    // Bootstrap on the first request. A persisted alarm continues without a client.
    const db=this.ctx.storage;
    const status=await db.get('status');
    const pending=await db.getAlarm();
    if(pending===null||pending<Date.now()-INTERVAL||pending>Date.now()+INTERVAL)
      await db.setAlarm(Date.now()+100);
    return this.store.serve(name,request.method,status);
  }
  async alarm(){
    const db=this.ctx.storage;
    await db.setAlarm(Date.now()+INTERVAL);
    let result,stage='latest';
    try{
      result=await this.store.refresh({
        latest:github.latest,
        manifest:async version=>{
          stage='zip';
          const raw=await github.manifest(version,s=>{stage=s});
          stage='check';
          return raw;
        },
        mirror:async(...args)=>{
          stage='assets';
          await github.mirror(...args);
          stage='activate';
        },
      },publicKey);
    }
    catch(e){
      // Never record a redirect URL, temporary query string, or an upstream response.
      const type=['TypeError','RangeError','SyntaxError','TimeoutError','AbortError'].includes(e.name)?e.name:'error';
      result=stage+'-'+(codes.has(e.message)?e.message:type);
    }
    await db.put('status',{at:Date.now(),result});
  }
}
// No public route, no management API. Only the two official services have bindings.
export default {fetch(){return new Response(null,{status:404})}};
