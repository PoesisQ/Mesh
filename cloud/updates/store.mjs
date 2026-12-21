import {authenticate,compare,BLOCK,PART,requireOK} from './github.mjs';
import {Buffer} from 'node:buffer';

// Only the head row is visible to readers. A refresh writes into a separate
// generation. Keep the previous chunks until the next release attempt so
// downloads already being streamed can finish against their original head.
export class Store {
  constructor(storage){
    this.db=storage;
    this.sql=storage.sql;
    this.sql.exec('CREATE TABLE IF NOT EXISTS head (id INTEGER PRIMARY KEY, version TEXT, envelope TEXT, androidCode INTEGER)');
    this.sql.exec('CREATE TABLE IF NOT EXISTS chunks (version TEXT, platform TEXT, idx INTEGER, data BLOB, PRIMARY KEY(version,platform,idx))');
  }
  active(){
    return this.sql.exec('SELECT version,envelope,androidCode FROM head WHERE id=1').toArray()[0];
  }
  async refresh(source,key){
    const version=await source.latest(),old=this.active();
    requireOK(compare(version,'3.16.0')>=0,'too-old');
    if(old){
      const change=compare(version,old.version);
      requireOK(change>=0,'older');
      if(!change)return 'current';
    }
    const raw=await source.manifest(version),info=authenticate(raw,version,key);
    requireOK(!old||info.android.code>old.androidCode,'android-code');
    this.sql.exec('DELETE FROM chunks WHERE version<>?',old?.version||'');
    try{
      await source.mirror(version,info,(platform,idx,data)=>{
        this.sql.exec('INSERT INTO chunks(version,platform,idx,data) VALUES (?,?,?,?)',version,platform,idx,data);
      });
      this.db.transactionSync(()=>{
        for(const platform of ['windows','android']){
          const row=this.sql.exec('SELECT SUM(length(data)) AS size FROM chunks WHERE version=? AND platform=?',version,platform).one();
          requireOK(row.size===info[platform].size,'incomplete');
        }
        this.sql.exec('INSERT OR REPLACE INTO head VALUES (1,?,?,?)',version,raw,info.android.code);
      });
    }catch(e){
      this.sql.exec('DELETE FROM chunks WHERE version=?',version);
      throw e;
    }
    return 'updated';
  }
  serve(name,method,status){
    const head=this.active();
    const headers=new Headers({'Cache-Control':'no-store','X-Content-Type-Options':'nosniff',
      'Referrer-Policy':'no-referrer','X-Mesh-Feed':status?.result||'starting'});
    if(!head)return new Response(null,{status:503,headers});
    headers.set('X-Mesh-Version',head.version);
    headers.set('Content-Type','application/octet-stream');
    if(name==='stable314.bin'){
      if(status?.at)headers.set('X-Mesh-Checked',new Date(status.at).toISOString());
      return new Response(method==='HEAD'?null:head.envelope,{headers});
    }
    const match=/^win314-([0-7])\.bin$/.exec(name);
    const android=name==='android39.bin';
    if(!android&&!match)return new Response(null,{status:404,headers});
    const platform=android?'android':'windows';
    const info=JSON.parse(Buffer.from(JSON.parse(head.envelope).payload,'base64').toString('utf8'));
    const begin=android?0:Number(match[1])*PART;
    const length=Math.min(info[platform].size-begin,android?24*BLOCK:PART);
    if(length<=0)return new Response(null,{status:404,headers});
    headers.set('Content-Length',String(length));
    if(android){
      headers.set('Content-Type','application/vnd.android.package-archive');
      headers.set('Content-Disposition','attachment; filename="Mesh-'+head.version+'.apk"');
    }
    if(method==='HEAD')return new Response(null,{headers});
    // A desktop response can be 20 MiB. Keep at most one 1 MiB row queued per
    // transfer instead of buffering several installers in the same isolate.
    let index=begin/BLOCK,left=length;
    const source=new ReadableStream({
      pull:controller=>{
        const row=this.sql.exec('SELECT data FROM chunks WHERE version=? AND platform=? AND idx=?',
          head.version,platform,index++).one();
        const size=row.data.byteLength;
        requireOK(size===Math.min(left,BLOCK),'incomplete');
        controller.enqueue(new Uint8Array(row.data));
        left-=size;
        if(!left)controller.close();
      }
    });
    if(typeof FixedLengthStream!=='undefined'){
      const {readable,writable}=new FixedLengthStream(length);
      // pipeTo aborts the destination on failure. A client disconnect simply
      // cancels subsequent reads. The updater checks length and SHA-256 too.
      source.pipeTo(writable).catch(()=>{});
      return new Response(readable,{headers});
    }
    return new Response(source,{headers});
  }
}
