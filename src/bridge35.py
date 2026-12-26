"""In-process control through the native app's own project hooks.
Storage contains installation settings, never prompts or global app credentials.
"""
import asyncio, json, sys, os, subprocess, shlex, time, contextlib
from pathlib import Path
from native import check, Problem, permitted_id
from wire import uid,replace_file

AG=('PreInvocation','PostInvocation','Stop')
CO=('UserPromptSubmit','PreToolUse','PostToolUse','Stop','Interrupt')
NAME='FAM Kiwi 35'
def provider(p):return 'agy' if p=='agy' else 'codex'
def listing(n,p,rows,term='',origin='all'):
    hub=getattr(getattr(n,'core',n),'bridge',None)
    if not hub:return rows
    for (key,tid),s in list(hub.active.items()):
        if not key.startswith(p+'|') or (origin!='all' and origin!=s['origin']):continue
        item=next((row for row in rows if row['id']==tid and row['origin']==s['origin']),None)
        if not item:
            if term and term.lower() not in (tid+' '+s['cwd']).lower():continue
            item=dict(id=tid,origin=s['origin'],name=Path(s['cwd']).name+' · '+tid[:8])
            rows.append(item)
        item.update(cwd=s['cwd'],active=True,status='inProgress')
    return sorted(rows,key=lambda row:not row.get('active'))
def handle(n,c):
    hub=getattr(getattr(n,'core',n),'bridge',None)
    return hub.find(c) if hub else None
def keyof(p,work):return provider(p)+'|'+os.path.normcase(str(work))
def args(home,p):
    if getattr(sys,'frozen',False):
        exe=Path(sys.executable).with_name('Mesh-Hook.exe')
        # Preserve an existing approved hook command across a branding upgrade.
        legacy=exe.with_name('FAM-Hook.exe')
        if legacy.is_file() and not legacy.is_symlink():exe=legacy
        check(exe.is_file(),'HOOK_MISSING')
        cmd=[str(exe)]
    else:cmd=[sys.executable,'-I','-B',str(Path(__file__).with_name('hook35.py').resolve())]
    cmd+=[str(home),p]
    if os.name!='nt':return shlex.join(cmd)
    check(all(not set(x)&set('%!"&|<>^\r\n')for x in cmd),'FOLDER')
    return subprocess.list2cmdline(cmd)
def global_path(p):
    if p=='agy':return Path.home()/'.gemini'/'config'/'hooks.json'
    return Path(os.environ.get('CODEX_HOME') or Path.home()/'.codex')/'hooks.json'
def syncfile(n,p,work,enable,user=False):
    check(p in ('agy','codex')and work.is_dir()and work.is_absolute()and work.resolve()==work,'FOLDER')
    cfg=global_path(p) if user else work/('.agents' if p=='agy'else '.codex')/'hooks.json'
    check(cfg.resolve()==cfg and not cfg.is_symlink()and not cfg.parent.is_symlink(),'FOLDER')
    old=cfg.read_bytes() if cfg.is_file() else None
    if old is not None:check(cfg.stat().st_nlink==1,'FOLDER')
    try:d=json.loads(old.decode('utf-8-sig')) if old is not None else {}
    except (UnicodeError,ValueError):raise Problem('HOOK_CONFIG')
    check(isinstance(d,dict),'HOOK_CONFIG')
    cmd=args(n.root,p)
    reg=n.data.setdefault('global36' if user else 'hook35',{});k=p if user else keyof(p,work)
    prior=reg.get(k,{})
    # A versioned Windows update must not switch a live desktop's approved
    # observer mid-turn. Reuse only an existing, registered command to this profile.
    if user and enable and os.name=='nt' and getattr(sys,'frozen',False) and prior.get('cmd'):
        line=prior['cmd']
        tail=' '+subprocess.list2cmdline([str(n.root),p])
        if line.endswith(tail) and json.dumps(line,ensure_ascii=False) in json.dumps(d,ensure_ascii=False):
            exe=Path(line[:-len(tail)].strip('"'))
            if (exe.name in ('Mesh-Hook.exe','FAM-Hook.exe') and exe.is_absolute()
                and exe.is_file() and not exe.is_symlink() and exe.resolve()==exe
                and subprocess.list2cmdline([str(exe),str(n.root),p])==line):
                cmd=line
    known={cmd,prior.get('cmd')} - {None,''}
    if p=='agy':
        if NAME in d:
            check(any(d[NAME]=={t:[dict(type='command',command=line,timeout=6)] for t in AG} for line in known),'HOOK_CONFLICT')
            del d[NAME]
        if enable:d[NAME]={t:[dict(type='command',command=cmd,timeout=6)] for t in AG}
    else:
        hooks=d.setdefault('hooks',{});check(isinstance(hooks,dict),'HOOK_CONFIG')
        for t in CO:
            a=hooks.get(t,[]);check(isinstance(a,list),'HOOK_CONFIG')
            def group(command):return dict(hooks=[dict(type='command',command=command,timeout=3)])
            a=[item for item in a if not any(item==group(line) for line in known)]
            if enable:a.append(group(cmd))
            if a:hooks[t]=a
            else:hooks.pop(t,None)
        if not hooks:d.pop('hooks',None)
    raw=(json.dumps(d,indent=2,ensure_ascii=False)+'\n').encode()
    if old!=raw:
        if enable:cfg.parent.mkdir(parents=True,exist_ok=True)
        check((cfg.read_bytes() if cfg.is_file()else None)==old,'STALE')
        if not d and prior.get('created') and old:cfg.unlink()
        elif enable or old is not None:replace_file(cfg,raw,max(1048576,len(raw)))
    if enable:reg[k]=dict(cwd=str(work),p=p,cmd=cmd,created=prior.get('created',old is None))
    else:reg.pop(k,None)
    n.save()
    return True

class Bridge:
    def __init__(self,n):
        self.n=n
        self.active={}
        self.audit=[]
        self.refresh=set()
        self.issues={}
    def setup(self,enable):
        check(type(enable)is bool,'INVALID')
        n=self.n
        n.data['auto36']=enable
        self.issues.clear()
        for p in ['codex','agy']:
            try:
                if enable or p in n.data.get('global36',{}):
                    syncfile(n,p,Path.home().resolve(),enable,True)
                if enable:
                    for row in list(n.data.get('hook35',{}).values()):
                        if row['p']==p and Path(row['cwd']).is_dir():syncfile(n,p,Path(row['cwd']),False)
            except Exception as ex:self.issues[p]=str(ex) if isinstance(ex,Problem) else type(ex).__name__
        if not enable:
            for k,s in list(self.active.items()):
                if k[0] not in n.data.get('hook35',{}):self.end(k,s,'detached')
        n.save();return self.status()
    def status(self):
        return dict(enabled=self.n.data.get('auto36',False),registered=list(self.n.data.get('global36',{})),issues=self.issues,excluded=list(self.n.data.get('disabled35',{})))
    def install(self,a):
        p=a['p'];folder=a.get('cwd','')
        check(folder and Path(folder).is_absolute() and type(a.get('enable'))is bool,'FOLDER')
        root=Path(folder).resolve(strict=True)
        if p not in self.n.data.get('global36',{}):syncfile(self.n,p,root,a['enable'])
        opted=self.n.data.setdefault('disabled35',{})
        if not a['enable']:opted[keyof(p,root)]=True
        else:opted.pop(keyof(p,root),None)
        self.n.save()
        if not a['enable']:
            for k,s in list(self.active.items()):
                if k[0]==keyof(p,root):self.end(k,s,'detached')
        return True
    def catalog(self):
        return [dict(p=r['p'],cwd=r['cwd']) for r in self.n.data.get('hook35',{}).values()]
    def probe_codex(self,folder):
        import native
        work=Path(folder).resolve(strict=True)
        install=self.n.data.get('hook35',{}).get(keyof('codex',work))
        install=install or self.n.data.get('global36',{}).get('codex')
        check(install and install['p']=='codex','NO_HOOK')
        with native.Pipe('codex',work) as server:
            entries=server.call('hooks/list',dict(cwds=[str(work)]))['data']
        def has_cmd(el):
            if type(el)is dict:return any(has_cmd(v) for v in el.values())
            if type(el)is list:return any(has_cmd(v) for v in el)
            return el==install['cmd']
        rows=[h for row in entries for h in row['hooks'] if has_cmd(h)]
        return dict(found=len(rows),expected=len(CO),enabled=sum(h.get('enabled') is True for h in rows),
                    trusted=sum(h.get('enabled') and h.get('trustStatus') in ('trusted','managed') for h in rows))
    def release(self,cid,run):
        c=self.n.chats.get(cid)
        check(c and cid not in self.n.locks,'BUSY')
        s=self.find(c)
        check(s and s['run']==run,'STALE')
        self.end((keyof(c['provider'],s['cwd']),s['tid']),s,'detached')
        return True
    def find(self,c):
        if not c.get('native') or not c.get('cwd'):return
        s=self.active.get((keyof(c['provider'],c['cwd']),c['native']))
        if s and (c['provider']!='agy' or s['origin']==c.get('agy','cli')):return s
    def view(self,c):
        s=self.find(c)
        return dict(signal35=s['run'] if s else '',pending35=len(s['items']) if s else 0,
                    stage35=s['stage'] if s else c.get('stepResult35',''),step35=s['step'] if s else None,
                    events35=list(s['events']) if s else c.get('events35',[]))
    def event(self,a):
        p=a.get('provider');topic=a.get('topic');tid=a.get('tid')
        check(p in ('agy','codex') and topic in (AG if p=='agy' else CO) and permitted_id(tid))
        folder=Path(a.get('cwd')or'.')
        if not folder.is_absolute():return {}
        k=(keyof(p,folder.resolve()),tid)
        if self.n.data.get('disabled35',{}).get(k[0]):return {}
        if k[0] not in self.n.data.get('hook35',{}) and p not in self.n.data.get('global36',{}):return {}
        s=self.active.get(k)
        step=a.get('step')
        if p=='agy':
            if topic!='Stop' and type(step)is not int:return {}
            turn=None
            start=topic=='PreInvocation'and step==0
        else:
            turn=a.get('turn')
            if not permitted_id(turn):return {}
            start=topic=='UserPromptSubmit'
            if s and s['turn']!=turn and not start:return {}
        if start or not s and topic not in ('Stop','Interrupt'):
            if s:
                # A canceled desktop request can end before PostInvocation and
                # never emit Stop. Every new start owns a fresh queue.
                self.end(k,s,'superseded')
            self.active[k]=s=dict(run=uid(),tid=tid,cwd=str(folder.resolve()),turn=turn,origin=a['origin'],step=step,stage='live',items=[],last=None,events=[])
        if not s:return {}
        if start:
            if p=='agy':
                import headless37
                headless37.discard(self.n,tid)
            for c in self.n.chats.values():
                if self.find(c)is s:
                    c.pop('resume36',None);c.update(interrupted=False,cancellation='',stopMs36=None)
        if p=='agy' and s['origin']!=a['origin']:return {}
        if p=='agy' and topic!='Stop' and (step<s['step'] or s['last']==(topic,step)):return {}
        s.update(step=step,last=(topic,step))
        s['events'].append(topic);del s['events'][:-32]
        self.audit.append((topic,step,s['run']));del self.audit[:-80]
        if s['stage']=='handed' and topic in ('PreInvocation','PostToolUse'):s['stage']='continued'
        self.n.changed()
        if topic=='Interrupt' or p=='agy' and topic=='Stop':
            self.end(k,s,'stopped' if s['stage']=='stopping'or topic=='Interrupt' else 'ended')
            return {}
        if topic=='UserPromptSubmit':return {}
        if p=='codex' and s['stage']=='stopping':return self.stop_codex(k,s,topic)
        valid=[]
        for item in s['items']:
            try:
                item['valid']()
                check(self.find(item['c']) is s and not item['c'].get('readonly'),'STALE')
                valid.append(item)
            except Exception:s['stage']='revoked'
        s['items'].clear()
        if not valid:
            if topic=='Stop':self.end(k,s,'ended')
            return {}
        if any(t['cmd']=='stop'for t in valid):
            s['stage']='stopping'
            if p=='agy':return dict(terminationBehavior='terminate')
            return self.stop_codex(k,s,topic)
        # Record a steer only at the point this hook can actually include it.
        # A failed checkpoint must not suppress other independent inputs.
        messages=[]
        for item in valid:
            if item['cmd']=='steer' and item.get('accepted318') is not None:
                try:
                    if item['accepted318']() is False:continue
                except Exception:
                    continue
            messages.append(item['text'])
            if item['control']:item['control'].inputsDone.append(item['text'])
        if not messages:
            s['stage']='revoked'
            if topic=='Stop':self.end(k,s,'ended')
            return {}
        s['stage']='handed'
        if p=='agy':
            answer=dict(injectSteps=[dict(userMessage=t)for t in messages])
            if topic=='PostInvocation':answer['terminationBehavior']='force_continue'
            return answer
        context='Mesh · 用户在执行时补充的消息\n'+'\n'.join(messages)
        if topic=='Stop':
            self.end(k,s,'continuation')
            return dict(decision='block',reason=context)
        return dict(hookSpecificOutput=dict(hookEventName=topic,additionalContext=context))
    def stop_codex(self,k,s,topic):
        # The native PostToolUse 'continue' flag only replaces the result.
        # Keep this turn's stop in force until the native Stop / Interrupt.
        if topic=='Stop':
            self.end(k,s,'stopped')
            return {}
        reason='用户已通过 Mesh 停止本回合。立即结束，停止所有后续工具调用，不再执行未完成的步骤。只回复已停止。'
        if topic=='PreToolUse':
            s['events'].append('denied')
            return dict(hookSpecificOutput=dict(hookEventName=topic,permissionDecision='deny',permissionDecisionReason=reason))
        if topic=='PostToolUse':
            return dict(decision='block',reason=reason,hookSpecificOutput=dict(hookEventName=topic,additionalContext=reason))
        return {}
    def push(self,c,cmd,text,run,valid,ctl=None,accepted318=None):
        s=self.find(c)
        check(s,'NO_HOOK')
        check(run and s['run']==run,'STALE')
        check(s['stage']!='stopping' and not any(r['cmd']=='stop' for r in s['items']),'STOPPED')
        if cmd=='stop':s['items'].clear()
        item=dict(cmd=cmd,text=text,valid=valid,c=c,control=ctl)
        if accepted318 is not None:item['accepted318']=accepted318
        s['items'].append(item)
        s['stage']='queued';self.n.changed()
        return 'pending-step'
    def end(self,k,s,why):
        s['closed37']=why
        for cid,c in list(self.n.chats.items()):
            if self.find(c)is not s:continue
            c['events35']=list(s['events'])
            c['stepResult35']='missed' if s['items'] else ('applied' if why=='ended' and s['stage'] in ('handed','continued') else why)
            if cid not in self.n.locks:
                c['external']=False
                if c.get('watch') and hasattr(self.n,'watch_update'):
                    task=asyncio.create_task(self.readback(cid,why))
                    self.refresh.add(task);task.add_done_callback(self.refresh.discard)
        self.active.pop(k,None)
        self.n.changed()
    async def readback(self,cid,why):
        # A Stop hook can append one last assistant answer to the original turn.
        for delay in ([1,4,10,20] if why=='continuation' else [1,4]):
            await asyncio.sleep(delay)
            c=self.n.chats.get(cid)
            if not c or self.find(c) or cid in self.n.locks:return
            with contextlib.suppress(Exception):
                await self.n.watch_update(cid)
                if why!='continuation' and not c.get('external'):return
