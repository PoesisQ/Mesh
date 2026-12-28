"""Execution settings owned by the local user. Remote clients can address only grants."""
from pathlib import Path
import asyncio,threading,queue,time,contextlib,os,hashlib
import turnlog
from native import Problem,check
from wire import uid,now
import bridge35,history37,ownership37,decisions395
MODES=('native','project','owner','ask')
def prefs(n):
    return n.data.get('owner34',dict(mode='native',cwd='',agy='cli',seconds=0,parallel=0))
def configure(n,a):
    mode=a['mode'];origin=a.get('agy','cli')
    seconds=a.get('seconds',0);parallel=a.get('parallel',0)
    check(mode in MODES and origin in ('cli','desktop') and type(seconds)is int and seconds>=0 and type(parallel)is int and parallel>=0)
    p=a.get('cwd','').strip()
    if p:
        path=Path(p).expanduser()
        check(path.is_absolute() and path.is_dir(),'FOLDER')
        p=str(path.resolve())
    n.data['owner34']=dict(mode=mode,cwd=p,agy=origin,seconds=seconds,parallel=parallel,hooks=a.get('hooks',prefs(n).get('hooks',True)) is True)
    n.save();return prefs(n)
def work(n,c):
    check(not c.get('needsFolder37'),'FOLDER_MOVED')
    p=Path(c.get('cwd')or n.root/'work'/c['id'])
    if c.get('cwd'):check(p.is_absolute() and p.is_dir() and p.resolve()==p,'FOLDER')
    else:p.mkdir(parents=True,exist_ok=True)
    return p
def materialize(root,n,parts,key):
    if not parts:return ''
    import re
    dest=root/'.fam'/'inbox'/key
    check(dest.resolve()==dest and dest.is_relative_to(root),'FOLDER')
    dest.mkdir(parents=True,exist_ok=True)
    names=[]
    for f in parts:
        name=f['name'];check(Path(name).name==name and not re.search(r'[:/\\\x00]',name),'BAD_FILE')
        p=dest/name;check(p.resolve()==p and not p.is_symlink(),'BAD_FILE')
        import transfers
        if not p.exists():
            with p.open('xb')as fp:
                if f.get('count'):
                    for piece in transfers.pieces(n,f):fp.write(piece)
                else:fp.write(n.vault.get(f['id']+'.blob'))
        with p.open('rb') as fp:
            check(p.stat().st_nlink==1 and p.stat().st_size==f['size'] and hashlib.file_digest(fp,'sha256').hexdigest()==f['sha'],'BAD_FILE')
        names.append(str(p))
    return '\n\n项目内的附件原件\n'+'\n'.join(names)
class Control:
    def __init__(self,owner,c):
        self.shared=None;self.cancellation='';self.owner=owner;self.c=c;self.mode=c.get('mode',prefs(owner)['mode'])
        self.origin=c.get('agy','cli');self.cancel=threading.Event()
        self.seconds=prefs(owner).get('seconds',0)
        self.inputs=queue.Queue();self.turn=None;self.inbox=decisions395.Inbox(self)
        self.async395=None;self.inputsDone=[];self.actions=[];self.closed=False;self.loop=asyncio.get_running_loop()
        self.submitted316=int(time.time());self.inputsAt316=[];self.public316={}
    def report316(self,kind,text=''):
        at=int(time.time())
        def apply():
            if self.closed:return
            if kind=='started':turnlog.started(self.public316,text,at)
            else:turnlog.record(self.public316,kind,at,text)
            self.owner.changed()
        self.loop.call_soon_threadsafe(apply)
    def is_set(self):return self.cancel.is_set()
    def set(self):self.cancel.set()
    def notify(self):
        self.loop.call_soon_threadsafe(self.owner.changed)
    def ready(self,tid,turn):
        self.thread=tid;self.turn=turn;self.notify()
    def accepted310(self,turn):
        # Persist the exact accepted desktop turn before any later transport failure.
        def commit():
            n=self.owner
            if self.closed or n.locks.get(self.c['id'])!=self.request393:return
            event=n.find(self.request393)
            if event and event.get('way')=='local' and event.get('delivery'):
                event['desktopTurn310']=turn
                n.save()
        self.loop.call_soon_threadsafe(commit)
    def activity(self,name):
        if name not in self.actions:self.actions.append(name);self.notify()
    def finish(self):
        self.closed=True;self.turn=None;self.inbox.close()
        while not self.inputs.empty():
            try:self.inputs.get_nowait()[1].put('FINISHED')
            except queue.Empty:break
    @property
    def waiting(self):
        if self.closed or self.is_set():return None
        return self.inbox.waiting() or self.async395
    async def steer(self,text):
        check(not self.closed and self.turn and not self.is_set(),'NOT_ACTIVE')
        check(not self.inbox.waiting(),'WAIT_PERMISSION')
        ans=queue.Queue()
        self.inputs.put((text,ans))
        while not self.closed or not ans.empty():
            if not ans.empty():
                result=ans.get_nowait()
                check(result=='accepted',result)
                return result
            await asyncio.sleep(.1)
        raise Problem('FINISHED')
    def drain(self,q,method,params,event):
        while not self.inputs.empty() and not self.is_set():
            message,ticket=self.inputs.get_nowait()
            try:
                q.call(method,params(message),timeout=14,on_event=event)
                self.inputsAt316.append(int(time.time()));self.inputsDone.append(message);ticket.put('accepted')
            except Problem as e:ticket.put(str(e))
def runtime(n,cid):
    j=n.jobs.get(n.locks.get(cid))
    return j and j.get('control')
def view(n,c,peer=False):
    ctl=runtime(n,c['id'])
    hub=getattr(getattr(n,'core',n),'bridge',None)
    status=hub.view(c) if hub else {}
    win=getattr(getattr(n,'core',n),'windows36',None)
    token=win.token(c) if win and not ctl else ''
    item=ctl.waiting if ctl else c.get('async395')
    if item and (c.get('readonly') or item['id']==c.get('answered395') or (peer and not decisions395.enabled(n,c['id']))):item=None
    return dict(**status,writerWait394=bool(getattr(ctl,'writer37',False)),queued394=bool(getattr(ctl,'queue393',False)),
        consumed394=bool(getattr(ctl,'desktopTurn393',None)),turn37=n.locks.get(c['id'],'') or '',handoff37=ownership37.token(n,c) or '',isolated37=c.get('isolated37','') if not ctl else '',needsFolder37=bool(c.get('needsFolder37')),moved37=bool(not peer and c.get('originalPath37') and not c.get('needsFolder37') and history37.key(c['originalPath37'])!=history37.key(c.get('cwd'))),window36=token if not peer else "",resume36='',stopMs36=c.get('stopMs36'),ownerTurn=c.get('serviceTurn35')or '',cancellation=getattr(ctl,'cancellation','') if ctl else c.get('cancellation',''),mode=c.get('mode','native'),cwd='' if peer else c.get('cwd',''),origin=c.get('agy',''),
        linked=bool(c.get('native')),inFlight=bool(ctl and ctl.turn),stopping=bool(ctl and ctl.is_set()),
        inbox395=item,approvals=None,actions=list(ctl.actions) if ctl else c.get('actions',[]),
        interrupted=bool(c.get('interrupted')),external=bool(token or status.get('signal35') or c.get('external',False) or (not ctl and c.get('isolated37'))))
async def steer(n,cid,text):
    from desk import safe_text
    ctl=runtime(n,cid)
    check(ctl,'NOT_ACTIVE')
    check(ctl.c['provider']!='agy','NO_HOOK')
    return await ctl.steer(safe_text(text))
def stop(n,cid):
    ctl=runtime(n,cid);check(ctl,'NOT_ACTIVE');ctl.set();n.changed();return True
async def approve(n,a,request=None):
    cid=a.get('cid')
    ctl=runtime(n,cid)
    c=n.chats.get(cid)
    check(c and not c.get('readonly'),'STALE')
    item=ctl.waiting if ctl else c.get('async395')
    check(item and item['id']==a.get('key') and item['id']!=c.get('answered395'),'STALE')
    if item['method']!='agentMessage/questions':
        check(ctl and n.locks.get(cid)==a.get('turn'),'STALE')
        return ctl.inbox.answer(a)
    # Async questions survive turn/completed. A reply during a turn is
    # steering. A reply after release is an explicit new message in that thread.
    check(c.get('native'),'STALE')
    control=getattr(n,'core',n)
    busy=control.__dict__.setdefault('sending395',set())
    check(cid not in busy,'STALE')
    busy.add(cid)
    try:
        if not a.get('skip'):
            msg=decisions395.message395(item,a)
            if ctl:
                check(n.locks.get(cid)==a.get('turn') and ctl.turn==item['sourceTurn'],'STALE')
                await ctl.steer(msg)
            elif c.get('external') and c.get('serviceTurn35'):
                check(c['serviceTurn35']==item['sourceTurn'],'STALE')
                await command(n,dict(cid=cid,cmd='steer',ownerTurn=item['sourceTurn'],text=msg,
                      grant=(request or {}).get('grant'),until=(request or {}).get('until')))
            else:
                check(room(n),'BUSY')
                n.valid_model(c['provider'],c['model'],c.get('effort'))
                params={}
                if request:
                    check(n.link.permitted() and n.version==request['grant'] and now()<request['until'] and
                          c['model'] in n.link.saved()['models'].get(c['provider'],[]) and n.left>0,'REVOKED')
                    params=dict(peer=n.active(),grant=request['grant'],deadline=request['until'])
                n.spawn(c,msg,c['model'],c.get('effort'),answerTurn=item['sourceTurn'],**params)
                if request:spend(n)
        c['answered395']=item['id']
        if c.get('async395')==item:c.pop('async395',None)
        if ctl and ctl.async395==item:ctl.async395=None
        n.save()
        return True
    finally:busy.discard(cid)
def claim(n,cid,mode):
    c=n.chats.get(cid);check(c and cid not in n.locks and mode in MODES,'BUSY')
    c.update(mode=mode,rev=c['rev']+1);n.save();return True
def room(n):
    limit=prefs(n).get('parallel',0)
    return not limit or len(n.jobs)<limit
UNMETERED=9007199254740991
def spend(n):
    check(n.left>0,'BUDGET')
    if n.left!=UNMETERED:n.left-=1
async def history(n,a):
    import native
    skip=a.get('offset',0);check(type(skip)is int and skip>=0,'INVALID')
    extra=False
    cid=a.get('cid')
    if cid:
        c=n.chats.get(cid);check(c,'NOT_FOUND')
        tid=c.get('native') or c.get('watch',{}).get('id')
        if tid and c['provider']=='agy':
            rows=await asyncio.to_thread(native.read_agy,c.get('cwd') if history37.present(c.get('cwd')) else n.root/'discovery'/'agy',tid,c.get('watch',{}).get('origin')or c.get('agy','cli'))
        elif tid:
            page=await asyncio.to_thread(native.inspect_thread,n.root/'discovery'/'codex',tid,skip+81)
            rows=page['rows'];extra=page['more37']
        else:rows=c['rows']
    else:
        check(n.preview and a.get('key')==n.preview['token'],'STALE')
        rows=n._previewRows
    end=max(0,len(rows)-skip);start=max(0,end-80)
    size=0
    for j in range(end-1,start-1,-1):
        size+=len(rows[j]['text'])
        if size>850000 and j<end-1:start=j+1;break
    return dict(rows=rows[start:end],more=start>0 or extra,offset=len(rows)-start,total=len(rows),partial=extra)
def original(c,cmd,text,root):
    import native,subprocess
    tid=c.get('native')
    check(tid and c['provider'] in ('codex','route') and native.permitted_id(tid),'NOT_FOUND')
    if cmd=='desktop':
        exe=native.install('codex');check(exe,'NO_AGENT')
        proc=subprocess.run([str(exe),'queue','--thread',tid,'--message',text,'--resume'],cwd=root,capture_output=True,timeout=50,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        check(proc.returncode==0,'QUEUE_FAILED')
        return 'queued-warning' if b'warn' in proc.stderr.lower() else 'queued'
    try:
        with native.Pipe('codex',root,proxy=True)as q:
            page={}
            while True:
                ids=q.call('thread/loaded/list',page)
                if tid in ids['data']:break
                check(ids.get('nextCursor'),'OWNER_OFFLINE')
                page={'cursor':ids['nextCursor']}
            t=history37.live(q,tid)
            last=(t.get('turns')or [{}])[-1]
            check(t['id']==tid and last.get('status')=='inProgress','NOT_ACTIVE')
            if cmd=='stop':q.call('turn/interrupt',dict(threadId=tid,turnId=last['id']))
            elif cmd=='steer':q.call('turn/steer',dict(threadId=tid,expectedTurnId=last['id'],input=[dict(type='text',text=text)]))
            return 'accepted'
    except (OSError,Problem) as e:
        if str(e)=='NOT_ACTIVE':raise
        raise Problem('OWNER_OFFLINE')from e
async def command(n,a):
    from desk import safe_text
    cid=a['cid'];cmd=a['cmd'];c=n.chats.get(cid)
    check(c and not c.get('readonly'),'READ_ONLY')
    remote=hasattr(n,'core')
    version=n.version
    def valid():
        if remote:
            check(n.version==version==a.get('grant') and n.access.get(cid)=='write' and n.link.permitted() and now()<a['until'],'REVOKED')
            if cmd!='stop':check(c['model'] in n.link.saved()['models'].get(c['provider'],[]),'MODEL_UNKNOWN')
    valid()
    msg='' if cmd in ('stop','cancelHandoff37') else safe_text(a['text'])
    task=n.jobs.get(n.locks.get(cid))
    if a.get('turn37'):check(n.locks.get(cid)==a['turn37'],'STALE')
    if task and remote and not a.get('turn37'):raise Problem('STALE')
    hub=getattr(getattr(n,'core',n),'bridge',None)
    signal=hub and hub.find(c)
    if cmd=='cancelHandoff37':
        check(a.get('isolated37') and ownership37.token(n,c)==a['isolated37'],'STALE')
        ownership37.origin(n).pending37.pop(cid,None);n.changed();return True
    if cmd=='handoff37':
        check(not task and not c.get('serviceTurn35'),'BUSY')
        if remote:return await ownership37.handoff(n,c,a,valid,msg,signal)
        record=n.event('agent','等待原回合结束','queued',way='local',chat=cid,note=msg[:4000])
        async def switch():
            from desk import safe_error
            try:
                await ownership37.handoff(n,c,a,valid,msg,signal)
                n.finish(record['id'],'done')
            except Exception as exc:n.finish(record['id'],'interrupted',reason=safe_error(exc))
            n.save()
        job=asyncio.create_task(switch());hub.refresh.add(job);job.add_done_callback(hub.refresh.discard)
        await asyncio.sleep(0)
        return 'pending-step'
    if task and (a.get('ownerTurn') or a.get('window36')):raise Problem('STALE')
    if a.get('run'):check(signal and a['run']==signal['run'],'STALE')
    if cmd=='stop' and not remote and not task and a.get('window36') and not a.get('ownerTurn'):
        return await getattr(n,'core',n).windows36.interrupt(c,a['window36'],valid)
    if not task and cmd in ('stop','steer') and c['provider']!='agy':
        shared=getattr(getattr(n,'core',n),'shared',None)
        if shared and shared.live:
            svc,t=await shared.locate(c['native'])
            if svc and (t.get('turns') or [{}])[-1].get('status')=='inProgress':
                valid()
                if a.get('run'):check(hub.find(c)is signal,'STALE')
                result=await svc.control(c['native'],cmd,msg,expected=a.get('ownerTurn')or t['turns'][-1]['id'])
                if cmd=='stop':
                    if result=='confirmed':
                        import bridge35
                        if signal and hub.find(c)is signal:hub.end((bridge35.keyof(c['provider'],signal['cwd']),signal['tid']),signal,'interrupted')
                        c.update(cancellation='confirmed',interrupted=True,external=False,serviceTurn35=None)
                    else:c['cancellation']='requested'
                    n.save()
                return result
            if a.get('ownerTurn'):raise Problem('OWNER_OFFLINE')
    if task and getattr(task['control'],'queue393',False):
        if cmd=='steer':
            check(signal and signal['turn']==getattr(task['control'],'desktopTurn393',None),'NO_HOOK')
            return hub.push(c,cmd,msg,signal['run'],valid,task['control'])
    if signal and cmd in ('stop','steer') and (not task or cmd=='steer' and c['provider']=='agy'):
        return hub.push(c,cmd,msg,a.get('run'),valid,task['control'] if task else None)
    if cmd=='desktop' or not task and cmd in ('stop','steer'):
        check(not task,'BUSY')
        if remote and cmd=='desktop':spend(n);n.save()
        if a.get('ownerTurn') and cmd!='desktop':raise Problem('OWNER_OFFLINE')
        return await asyncio.to_thread(original,c,cmd,msg,work(n,c))
    if cmd=='stop':
        c['queueEpoch']=uid()
        return stop(n,cid)
    if cmd=='steer':return await steer(n,cid,msg)
    check(cmd in ('continue','queue') and task,'NOT_ACTIVE')
    old=task['control'];ref=c.get('native');revision=c['rev']
    if cmd=='continue':
        check(ref,'NOT_ACTIVE');c['queueEpoch']=uid()
        stop(n,cid)
    epoch=c.get('queueEpoch')
    async def after():
        current=task
        while current:
            await asyncio.shield(current['task'])
            valid()
            check(epoch==c.get('queueEpoch') and (not ref or c['native']==ref) and c.get('native') and not c['readonly'],'STALE')
            current=n.jobs.get(n.locks.get(cid))
            if cmd=='continue':
                check(old.cancellation=='confirmed','UNCONFIRMED')
                check(not current and old.closed and c['rev']==revision and c.get('interrupted'),'STALE')
                break
            check(not c.get('interrupted'),'STOPPED')
        if remote:
            sid=n.active()
            spend(n)
            return n.spawn(c,msg,c['model'],c.get('effort'),peer=sid,grant=version,incoming=a['id'],deadline=a['until'])
        return n.start_local(c['provider'],c['model'],c.get('effort'),msg,cid)
    if remote or cmd=='continue':return await after()
    ev=n.event('agent','排到下一轮','queued',way='local',chat=cid,note=msg[:4000])
    async def later():
        try:
            key=await after()
            n.finish(ev['id'],'done',next=key)
        except asyncio.CancelledError:
            n.finish(ev['id'],'interrupted',reason='STOPPED')
        except Exception as exc:n.finish(ev['id'],'interrupted',reason=str(exc)[:60])
        n.save()
    asyncio.create_task(later());n.save()
    return ev['id']
def scope(a):
    raw=a.get('cwd','').strip()
    if raw:
        p=Path(raw).expanduser()
        check(p.is_absolute() and p.is_dir(),'FOLDER')
        raw=str(p.resolve())
    mode=a.get('mode','')
    check(mode in (*MODES,''),'INVALID')
    return {**({'cwd':raw}if raw else {}),**({'mode':mode}if mode else {})}
async def remote_native(edge,req,rr):
    import json
    from desk import safe_error
    def valid():
        check(edge.link.permitted() and edge.version==req['grant'] and now()<req['until'] and rr['state']=='running','REVOKED')
    try:
        valid()
        grant=edge.link.saved()
        opts=grant.get('scope34',{})
        parent=opts.get('cwd')
        def inside(folder):
            if not parent:return True
            return bool(folder and Path(folder).is_absolute() and Path(folder).resolve().is_relative_to(Path(parent)))
        def allowed(src):
            p=src['provider']
            if p=='codex'and src.get('providerId')not in(None,'','openai'):p='route'
            return p in edge.services and inside(src.get('cwd'))
        action=req['action'];data=req.get('data',{})
        if action in ('operator317','team320'):
            import library392,pilot317
            def personal():
                valid()
                check(library392.mine(edge.link) and edge.link.ready,'REVOKED')
            personal()
            if action=='team320':
                check(data.get('grant')==edge.version and not edge.core.teams320.damaged,'REVOKED')
                result=await edge.core.teams320.worker.command(data,edge.link.pub,personal)
            elif data.get('cmd')=='mark':
                result=pilot317.mark(edge.core,data.get('cid'),edge)
            elif data.get('cmd')=='timeline':
                result=pilot317.web_events(edge)
            else:
                result=await edge.core.operator317.command(data,edge.link.pub,personal)
        elif action=='dsh312':
            import dsh312
            def permitted():
                valid()
                check(dsh312.access(edge.link),'REVOKED')
            permitted()
            edge.reads312.add(req['id'])
            result=await edge.core.dsh312.command(data,permitted,edge.link)
            permitted()
        elif action=='connect316':
            import library392,webread311
            valid()
            check(library392.mine(edge.link) and webread311.access(edge.link),'REVOKED')
            auto=edge.core.auto
            k=data.get('id')
            check(isinstance(k,str) and (k not in auto.routes or edge.link.pub in auto.peers396(auto.routes[k])),'REVOKED')
            bound=auto.command(dict(cmd='connect3151',id=k,url=data.get('url')))
            check(edge.link.pub in auto.peers396(bound),'REVOKED')
            result=dict(id=bound['id'])
        elif action=='webRead311':
            valid()
            result=edge.core.auto.reader311.command(data,edge.link.pub)
            edge.reads311.add(req['id'])
        elif action=='webHistory3102':
            import webhistory3102
            result=webhistory3102.history(edge.core.auto.jobs,data,edge.link.pub)
        elif action=='answer395':
            valid()
            check(decisions395.enabled(edge,data.get('cid')),'REVOKED')
            result=await approve(edge,data,req)
        elif action in ('open392','index392'):
            import library392
            result=await library392.fetch(edge,action,data,valid)
        elif action=='reference398':
            import references398
            result=await references398.fetch(edge,data,valid)
        elif action=='reading321':
            import reading321,references398
            def authorized321():
                valid()
                check(data.get('cid') in edge.access,'REVOKED')
            result,refs=await reading321.fetch(edge.core,data,authorized321)
            if refs:
                references398.remember(edge,data['cid'],refs)
                if 'refPage' in refs:result['refPage']=refs['refPage']
        elif action=='history':
            cid=data.get('cid')
            check(cid in edge.access,'REVOKED')
            result=await history(edge,dict(cid=cid,offset=data.get('offset',0)))
            valid();check(cid in edge.access,'REVOKED')
            import references398
            references398.remember(edge,cid,result)
        else:
            check(grant.get('browse34') and edge.services,'REVOKED')
            if action=='list':
                p=data['p'];check(p in edge.services or p=='codex' and 'route'in edge.services,'REVOKED')
                ls=await edge.list_old(p,data.get('origin','all'),data.get('cursor'),data.get('term',''))
                result=dict(rows=[dict(t,cwd='') for t in ls['rows'] if allowed(edge.sources[t['key']])],cursor=ls['cursor'])
            elif action=='attach':
                key=data['key'];src=edge.sources.get(key)
                check(src and allowed(src),'REVOKED')
                item=await edge.read_old(key)
                valid()
                check(allowed(src) and inside(item.get('cwd')),'REVOKED')
                current=next((c for c in edge.chats.values() if c.get('native')==src['id'] and c['provider']==item['provider']),None)
                if current:cid=current['id']
                else:cid=edge.import_preview(item['token'],attach=True,mode=opts.get('mode'))
                check(inside(edge.chats[cid].get('cwd')),'REVOKED')
                if grant.get('library392'):
                    import library392
                    library392.focus(edge,cid)
                else:edge.share(cid,'write')
                result=dict(cid=cid)
            else:raise Problem('INVALID')
        valid()
        raw=json.dumps(result,ensure_ascii=False,separators=(',',':'))
        check(len(raw)<=2000000,'RESPONSE_LIMIT')
        rr.update(state='done',reply=raw)
    except Exception as exc:
        rr.update(state='refused',reason=safe_error(exc))
    if req.get('action')in ('reading321','webRead311','dsh312','operator317','team320') or (req.get('action')=='reference398' and isinstance(req.get('data'),dict) and req['data'].get('bundle310')):
        edge.changed()
    else:edge.save()
