"""Mesh native connector for DeepSeek Harness. Each local host owns its own loopback session.
Neither the host URL, credential nor general RPC are exported to Mesh peers.
"""
import asyncio, asyncio.subprocess, contextlib, json, os, re, shutil, subprocess, time, uuid
from pathlib import Path, PurePosixPath
from urllib.parse import parse_qs,urlsplit
import aiohttp
from native import Problem, check

# Distro discovery reads Windows metadata only. The Linux side is started on demand.
# No path, argument or source supplied by a paired device ever reaches this launcher.
WSL_CHILD=r"""
import glob, os, sys, json, shutil, subprocess, select, signal, time
home=os.path.expanduser('~')
def local(v):
    return isinstance(v,str) and v.startswith(home+'/') and os.path.realpath(v).startswith(home+'/')
configured={}
try:
    with open(home+'/.config/dsh-suite/config.json') as file:configured=json.load(file).get('dsh',{})
except (OSError,ValueError,AttributeError):pass
cwd=configured.get('cwd')
if not local(cwd) or not os.path.isdir(cwd):cwd=home
bins=sorted(glob.glob(home+'/.nvm/versions/node/v*/bin'),key=lambda s:tuple(int(i)for i in s.split('/v')[-1].split('/')[0].split('.')if i.isdigit()),reverse=True)
os.environ['PATH']=':'.join(bins+[home+'/.local/bin','/usr/local/bin','/usr/bin','/bin'])
cmd=configured.get('command')
paths=sorted(glob.glob(home+'/.local/share/dsh-runtime-*/node_modules/.bin/dsh'),reverse=True)
if local(cmd) and os.path.basename(cmd)=='dsh': paths.insert(0,cmd)
paths += [shutil.which('dsh')]
cmd=next((s for s in paths if s and os.path.isfile(s) and os.access(s,os.X_OK)),None)
if not cmd:print('MESH_NO_DSH',flush=True);sys.exit(2)
print('MESH_DIR='+json.dumps(cwd),flush=True)
if os.getenv('HTTPS_PROXY') or os.getenv('https_proxy'):
    os.environ.setdefault('NODE_USE_ENV_PROXY','1')
    for key in ('NO_PROXY','no_proxy'):os.environ[key]=os.environ.get(key,'')+',localhost,127.0.0.1,::1'
p=subprocess.Popen([cmd,'web','--host','127.0.0.1','--port','0','--no-open'],cwd=cwd,stdin=subprocess.DEVNULL,start_new_session=True)
try:
    while p.poll() is None:
        if select.select([0],[],[],1)[0] and not os.read(0,10):break
finally:
    if p.poll() is None:
        os.killpg(p.pid,signal.SIGTERM)
        try:p.wait(4)
        except subprocess.TimeoutExpired:os.killpg(p.pid,signal.SIGKILL)
"""
def sources():
    if os.name!='nt':
        p=shutil.which('dsh')
        return {'linux':('Linux', [p], Path.home())} if p else {}
    import winreg
    def keys(h,path):
        with contextlib.suppress(OSError):
            with winreg.OpenKey(h,path) as parent:
                for i in range(winreg.QueryInfoKey(parent)[0]):
                    with contextlib.suppress(OSError):
                        with winreg.OpenKey(parent,winreg.EnumKey(parent,i)) as item:
                            yield lambda name:winreg.QueryValueEx(item,name)[0]
    out={}
    roots=[Path(os.environ[k])/'DeepSeek Harness' for k in ('ProgramFiles','ProgramW6432') if os.environ.get(k)]
    roots+=[Path(os.environ['LOCALAPPDATA'])/'Programs'/name for name in ('DeepSeek Harness','deepseek-harness','dsh-desktop')]
    for hive in (winreg.HKEY_CURRENT_USER,winreg.HKEY_LOCAL_MACHINE):
        for get in keys(hive,r'Software\Microsoft\Windows\CurrentVersion\Uninstall'):
            with contextlib.suppress(OSError):
                if not str(get('DisplayName')).lower().startswith('deepseek harness'):continue
                with contextlib.suppress(OSError):roots.insert(0,Path(str(get('DisplayIcon')).split(',')[0].strip('"')).parent)
                with contextlib.suppress(OSError):roots.insert(0,Path(get('InstallLocation')))
    # Avoid workspace shadowing: resolve from absolute PATH entries only.
    for base in os.getenv('PATH','').split(os.pathsep):
        p=Path(base.strip('"'))/'dsh.cmd'
        if p.is_absolute() and p.is_file() and p.parent.name=='bin' and len(p.parents)>4:roots.append(p.parents[4])
    for root in roots:
        exe=desktop_command(root)
        if exe:
            out['windows']=('Windows · 官方桌面',exe,Path.home());break
    wsl=Path(os.environ['SystemRoot'])/'System32/wsl.exe'
    if wsl.is_file():
        for get in keys(winreg.HKEY_CURRENT_USER,r'Software\Microsoft\Windows\CurrentVersion\Lxss'):
            with contextlib.suppress(OSError):
                name=get('DistributionName')
                if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._ -]*',name) or name.lower().startswith(('docker-desktop','podman','rancher-desktop')):continue
                out['wsl:'+name]=('WSL · '+name,[str(wsl),'-d',name,'--cd','~','--exec','/usr/bin/python3','-I','-B','-u','-c',WSL_CHILD],Path.home())
    return out

def desktop_command(root):
    binary=root/'DeepSeek Harness.exe'
    launcher=root/'resources/runtime/cli/bin/dsh.cmd'
    if not root.is_absolute() or not binary.is_file() or not launcher.is_file():return
    # Same entry point/flags as the bundled dsh.cmd, no shell quoting of install paths.
    return [str(binary),'--expose-internals',str(root/'resources/app.asar/dsh/node_modules/@deepseek-ai/dsh-desktop-host/lib/cli.js')]

def access(link):
    if not link or not (link.trusted and link.permitted()):return False
    grant=link.saved() or {}
    # Folder- or mode-restricted owners must not escape into an unscoped Linux agent.
    return (grant.get('library392')=='control' and not any((grant.get('scope34')or{}).values())
            and grant.get('dsh312',True) is True)
def failure(error):
    code=str(error.get('code','')).lower()
    msg=(code+' '+str(error.get('message',''))).lower()
    for needles,label in [(('writer','locked','occupied','in use','another process'),'DSH_BUSY'),
                          (('unauthorized','login','credential','authentication','api key'),'DSH_LOGIN'),
                          (('missing-model','no-model','model-','no provider'),'DSH_MODEL'),
                          (('not-found','not found','no such'),'DSH_GONE'),
                          (('directory','cwd','workspace'),'FOLDER'),
                          (('not pending','settled','pending-','not-pending'),'DSH_STALE'),
                          (('fork-unavailable',),'DSH_FORK'),(('invalid','bad-request'),'DSH_FORMAT')]:
        if any(s in msg for s in needles):return Problem(label)
    return Problem('DSH_REFUSED')
def textonly(v):
    if isinstance(v,str):return v
    if isinstance(v,list):
        return '\n'.join(textonly(x) for x in v if isinstance(x,(dict,str)) and (not isinstance(x,dict) or x.get('type')not in ('reasoning','thinking','tool-call')))
    if isinstance(v,dict):
        if v.get('type') in ('image','file'):return '〔附件〕'
        return textonly(v.get('text',v.get('content',v.get('message',''))))
    return ''

def messages(data):
    rows=[];partial=[]
    for r in data.get('records',data.get('events',[])):
        e=r.get('event',r);k=e.get('type');d=e.get('data')or{}
        role='';t=''
        if k=='assistant/chunk':
            part=d.get('chunk') or {}
            if part.get('type') in ('text','text-delta','text_delta'):partial.append(textonly(part.get('delta',part.get('text',''))))
        if k in ('user/message','assistant/message'):
            if k=='user/message' and (d.get('source')or{}).get('kind') not in (None,'user','human'):continue
            partial.clear();role=k.split('/')[0];t=textonly(d)
        elif k=='tool/call':role='tool';t=str(d.get('name')or '调用工具')+'\n'+json.dumps(d.get('arguments',{}),ensure_ascii=False)
        elif k=='tool/result':role='result';t=textonly(d)
        elif k in ('agent/error','step/error','turn/error','error','llm/error','session/error'):
            role='error';t=textonly(d.get('error',d))or '任务失败，请在 DSH 查看详情'
        elif k=='turn/end' and (d['reason'].get('kind') if isinstance(d.get('reason'),dict)else d.get('reason'))in ('error','cancelled','canceled','aborted','interrupted'):
            role='error';t='本轮失败，请检查 DSH 登录和模型配置。' if 'error'in str(d['reason']) else '本轮已停止'
        if t.strip():rows.append(dict(seq=e.get('seq'),time=e.get('time'),role=role,text=t))
    if partial:rows.append(dict(role='assistant',text=''.join(partial),draft=True))
    return rows

def models(result):
    out=[]
    for group in result.get('groups',[]):
        for m in group.get('models',[]):
            opts=(m.get('reasoning') or {}).get('efforts',[])
            out.append(dict(provider=group['id'],group=group.get('name',group['id']),model=m['id'],name=m.get('name',m['id']),
                            efforts=[dict(id=o['id'],name=o.get('name',o['id'])) for o in opts]))
    return out

def summary(item):
    v=item.get('projections',{}).get('values',{})
    return dict(id=item['sessionId'],title=v.get('title') or '新对话',cwd=item.get('cwd')or'',running=bool(item.get('running')),
                when=item.get('updatedAt'),preset=item.get('agentPreset'),blank=bool(item.get('blank')))
def identifier(s):
    check(isinstance(s,str) and re.fullmatch('[a-zA-Z0-9_-]{1,160}',s),'INVALID')
    return s

class Host:
    def __init__(self,key,source,env=None):
        self.key=key;self.label,self.cmd,self.home=source
        self.env=env;self.linux=key!='windows';self.cwd=str(self.home)
        self.files={};self.timers={};self.lock=asyncio.Lock();self.process=None;self.http=None;self.listener=None;self.drain=None;self.launch_url=None;self.busy=0
        self.changed=lambda:None;self.pending={};self.queues={};self.jobs={};self.client='';self.modern=False
        self.running=set();self.ready=asyncio.Event();self.epoch=0;self.blocked=set()
    async def close(self):
        for key in list(self.files):self.drop(key)
        for task in (self.listener,self.drain):
            if task:
                task.cancel()
                with contextlib.suppress(asyncio.CancelledError,Exception):await task
        self.listener=self.drain=None
        if self.http:await self.http.close()
        self.http=None;self.launch_url=None;self.blocked.clear(); self.pending.clear();self.queues.clear();self.jobs.clear();self.ready.clear()
        p=self.process;self.process=None
        if p and p.returncode is None:
            with contextlib.suppress(ProcessLookupError,OSError):
                p.stdin.close()
                if not self.key.startswith('wsl:'):p.terminate()
                try:await asyncio.wait_for(p.wait(),6)
                except asyncio.TimeoutError:p.kill();await p.wait()
    async def start(self):
        async with self.lock:
            if self.process and self.process.returncode is None and self.http:
                if not self.ready.is_set():
                    try:await asyncio.wait_for(self.ready.wait(),5)
                    except asyncio.TimeoutError:raise Problem('DSH_EVENTS')
                return
            await self.close()
            try:await asyncio.wait_for(self.launch(),48)
            except BaseException:
                await self.close()
                raise
    async def consume(self):
        while await self.process.stdout.read(8192):pass
    async def launch(self):
        cmd=list(self.cmd);env=(self.env or os.environ).copy()
        if not self.linux:env['ELECTRON_RUN_AS_NODE']='1'
        if not self.key.startswith('wsl:'):cmd+=['web','--host','127.0.0.1','--port','0','--no-open']
        self.process=await asyncio.create_subprocess_exec(*cmd,env=env,cwd=self.home,stdin=-1,stdout=-1,stderr=-2,
                                                         creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        for _ in range(128):
            line=await self.process.stdout.readline()
            if not line:raise Problem('DSH_START')
            s=re.sub(r'\x1b\[[0-9;]*m','',line.decode('utf-8','replace')).strip()
            if s=='MESH_NO_DSH':raise Problem('DSH_MISSING')
            if s.startswith('MESH_DIR='):self.cwd=json.loads(s[9:])
            m=re.search(r'\bdsh web:\s*(http://127\.0\.0\.1:\d+)(\S*)',s)
            if m:break
        else:raise Problem('DSH_START')
        self.drain=asyncio.create_task(self.consume())
        self.base=m[1]
        token=parse_qs(urlsplit(m[0].split('http://',1)[1]).query).get('token',[None])[0]
        self.modern=bool(token)
        self.launch_url=self.base+'/'
        if token:
            from urllib.parse import urlencode
            self.launch_url+='?'+urlencode({'token':token})
        check(self.modern or self.linux,'DSH_AUTH')
        self.http=aiohttp.ClientSession(cookie_jar=aiohttp.CookieJar(unsafe=True),trust_env=False,
                    headers={'Origin':self.base},timeout=aiohttp.ClientTimeout(total=24))
        if self.modern:
            async with self.http.get(self.base+'/connect',params={'token':token,'interactions':'answer'},allow_redirects=False)as res:
                check(res.status in (302,303) and res.cookies,'DSH_AUTH')
        self.listener=asyncio.create_task(self.listen())
        try:await asyncio.wait_for(self.ready.wait(),10)
        except asyncio.TimeoutError:raise Problem('DSH_EVENTS')
    async def send(self,endpoint,body):
        async with self.http.post(self.base+'/api/'+endpoint,json=body,allow_redirects=False) as res:
            if res.status==404:raise Problem('DSH_UNSUPPORTED')
            if res.status in (401,403):raise Problem('DSH_AUTH')
            check(res.status==200,'DSH_GATEWAY')
            return await res.json(content_type=None)
    async def rpc(self,op,fields=None):
        fields=fields or {}
        if self.modern:
            method=op if '/'in op or op=='$events/result' else 'session/'+op
            args=fields if '/'in op else {'_request' if op=='list' else 'request':fields}
            payload=dict(args=args)
        else:
            method='session.'+op;payload=fields
        packet=dict(type='client-request',method=method,rpcId=str(uuid.uuid4()),payload=payload)
        reply=await self.send(method,packet)
        check(reply.get('rpcId')==packet['rpcId'] and reply.get('type')=='server-response','DSH_FORMAT')
        r=reply['result']
        if not r.get('ok'):
            error=failure(r.get('error')or{})
            if str(error)=='DSH_BUSY' and fields.get('sessionId'):self.blocked.add(fields['sessionId'])
            raise error
        if op=='prompt':self.blocked.discard(fields['sessionId'])
        return r.get('value')
    async def listen(self):
        while self.process and self.process.returncode is None:
            try:
                async with self.http.ws_connect(self.base+('/api/remote.mux' if self.modern else '/api/events.mux'),heartbeat=20,max_msg_size=33554432) as ws:
                    if self.modern:
                        await ws.send_json(dict(type='open',streamId='mesh',endpoint='$events',payload={'args':{}}))
                    else:self.ready.set()
                    async for line in ws:
                        if line.type!=aiohttp.WSMsgType.TEXT:break
                        node=line.json()
                        old=tuple(self.pending)
                        if self.modern:
                            if node.get('type')!='item':break
                            await self.frame(node['value'])
                        elif node.get('type')=='server-request':self.legacy(node)
                        if old!=tuple(self.pending):self.changed()
            except Exception:pass
            finally:
                self.ready.clear();self.client='';self.pending.clear();self.epoch+=1;self.changed()
            await asyncio.sleep(1.5)
    async def frame(self,node):
        kind=node.get('type');eid=node.get('eventId')
        if kind=='ready':self.client=node['clientId'];self.ready.set();return
        if kind=='cancel':self.pending.pop(eid,None);return
        if kind!='waterfall':return
        if node['event'] not in ('approval/request','user-questions/request'):
            await self.rpc('$events/result',dict(clientId=self.client,eventId=eid,outcome=dict(kind='next')))
            return
        r=node['request'];sid=node['agentId']
        self.pending[eid]=dict(sessionId=sid,id=eid,kind='ask' if node['event']=='user-questions/request' else 'approve',
                               tool=r.get('toolName'),detail=r.get('reason') or r.get('displayReason'),questions=r.get('questions',[]),callId=r.get('callId'))
    def legacy(self,node):
        v=node.get('payload')or{};k=v.get('type');sid=v.get('sessionId');eid=node['rpcId']
        if k in ('approval/requested','question/requested'):
            self.pending[eid]=dict(sessionId=sid,id=eid,kind='ask' if k.startswith('question') else 'approve',
                                   approvalId=v.get('approvalId'),tool=v.get('toolName'),detail=v.get('reason') or v.get('displayReason'),questions=v.get('questions',[]))
        elif k in ('approval/resolved','question/resolved'):
            for i,t in list(self.pending.items()):
                if t['sessionId']==sid and ((k.startswith('approval')and t.get('approvalId')==v.get('approvalId'))or
                                           (k.startswith('question')and t['kind']=='ask' and v.get('questionRpcId',i)==i)):self.pending.pop(i,None)
        elif k=='session/queue':self.queues[sid]=v.get('items',v.get('queue',[]))
        elif k=='session/jobs':self.jobs[sid]=v.get('jobs',[])
    async def respond(self,sid,a):
        eid=a.get('id');q=self.pending.get(eid)
        check(q and q['sessionId']==sid and not q.get('sending'),'DSH_STALE')
        if q['kind']=='ask':
            ans=a.get('answers');check(isinstance(ans,list) and len(ans)==len(q['questions']) and ans,'INVALID')
            for v,question in zip(ans,q['questions']):
                labels=[i['label']for i in question.get('options',[])]
                choice=v.get('selected');extra=v.get('custom','')
                check(isinstance(extra,str) and (not extra or question.get('allowCustom',True)) and isinstance(choice,list) and
                      v['id']==question['id'] and all(x in labels for x in choice) and
                      (choice or extra.strip()) and (question.get('multiSelect') or len(choice)+bool(extra)==1),'INVALID')
            value=dict(answers=ans)
            old=dict(sessionId=sid,answer=value)
        else:
            check(type(a.get('allow')) is bool,'INVALID')
            value='allowed-once' if a['allow'] else 'rejected'
            old=dict(sessionId=sid,approvalId=q.get('approvalId'),outcome=value)
        q['sending']=True
        try:
            if self.modern:
                await self.rpc('$events/result',dict(clientId=self.client,eventId=eid,outcome=dict(kind='result',value=value)))
            else:
                result=await self.send('respond',dict(type='client-response',rpcId=eid,result=dict(ok=True,value=old)))
                check(result.get('accepted') is True,'DSH_STALE')
            self.pending.pop(eid,None);self.changed()
        finally:q.pop('sending',None)
        return dict(accepted=True)

    def chunk(self,a):
        import tempfile,base64
        key=(identifier(a.get('sid')),identifier(a.get('file')))
        name=a['name'];total=a['total'];start=a['start']
        check(isinstance(name,str)and name.strip() and name not in ('.','..')and not re.search(r'[\\/\x00-\x1f:]',name),'DSH_UPLOAD')
        check(type(total)is int and total>0 and type(start)is int and start>=0,'DSH_UPLOAD')
        check(isinstance(a['body'],str)and len(a['body'])<=524288,'DSH_UPLOAD')
        data=base64.b64decode(a['body'],validate=True)
        check(data and start+len(data)<=total,'DSH_UPLOAD')
        if not start and key not in self.files:
            check(shutil.disk_usage(tempfile.gettempdir()).free>total+32*1024**2,'DISK_BUDGET')
            self.files[key]=(name,total,tempfile.TemporaryFile())
        check(key in self.files,'DSH_UPLOAD')
        n,t,f=self.files[key];check(t==total and n==name and f.tell()==start,'DSH_UPLOAD')
        f.write(data)
        if key in self.timers:self.timers.pop(key).cancel()
        self.timers[key]=asyncio.get_running_loop().call_later(900,self.drop,key)
        return dict(received=f.tell())
    def drop(self,key):
        if key in self.timers:self.timers.pop(key).cancel()
        if key in self.files:self.files.pop(key)[2].close()
    async def attachment(self,sid,ref,valid):
        import base64,mimetypes
        key=(sid,identifier(ref));check(key in self.files,'DSH_UPLOAD')
        name,total,f=self.files[key];check(f.tell()==total,'DSH_UPLOAD')
        self.files.pop(key);self.timers.pop(key).cancel();f.seek(0)
        try:
            if self.modern:
                async with self.http.post(self.base+'/api/session/uploadFileBinary',params=dict(sessionId=sid,name=name),
                                          data=getattr(f,'file',f),allow_redirects=False,timeout=aiohttp.ClientTimeout(total=None,sock_read=70)) as resp:
                    check(resp.status==200,'DSH_UPLOAD')
                    result=await resp.json(content_type=None)
                    check(result.get('ok') and result['value']['file']['bytes']==total,'DSH_UPLOAD')
                    return dict(type='file',receiptId=result['value']['receiptId'])
            mime=mimetypes.guess_type(name)[0]
            if mime in ('image/png','image/jpeg','image/gif','image/webp'):
                return dict(type='image',name=name,mediaType=mime,data=base64.b64encode(f.read()).decode())
            # Old DSH only admits image and text blocks. Keep binary bytes in a
            # unique folder in the actual Linux working directory, never overwrite.
            info=next((x for x in await self.sessions() if x['id']==sid),None)
            check(info and PurePosixPath(info['cwd']).is_absolute() and self.key.startswith('wsl:'),'DSH_FILE')
            valid()
            code="""import json,sys,os,tempfile,shutil
folder=tempfile.mkdtemp(prefix='.mesh-in-',dir=os.getcwd())
path=os.path.join(folder,json.loads(sys.stdin.buffer.readline()))
with open(path,'xb') as dest:shutil.copyfileobj(sys.stdin.buffer,dest)
print(json.dumps([path,os.stat(path).st_size]))
"""
            p=await asyncio.create_subprocess_exec(*self.cmd[:3],'--cd',info['cwd'],'--exec','/usr/bin/python3','-I','-B','-c',code,
                                                   stdin=-1,stdout=-1,stderr=-3,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            try:
                p.stdin.write((json.dumps(name)+'\n').encode())
                while piece:=f.read(262144):
                    valid();p.stdin.write(piece);await p.stdin.drain()
                p.stdin.close()
                line=await asyncio.wait_for(p.stdout.readline(),30)
                check(await p.wait()==0 and line,'DSH_UPLOAD')
                path,count=json.loads(line);check(total==count,'DSH_UPLOAD')
                return dict(type='text',text='\n附件（原件保存在本项目）：'+path)
            finally:
                if p.returncode is None:p.kill();await p.wait()
        finally:f.close()

    async def sessions(self):
        results=(await self.rpc('list'))['items']
        self.running={s['sessionId']for s in results if s.get('running')}
        return [dict(summary(s),pending=sum(q['sessionId']==s['sessionId'] for q in self.pending.values()))for s in results]

    async def options(self,sid):
        if self.modern:
            raw=await self.rpc('models/catalog')
            v=(await self.rpc('projections',dict(sessionId=sid)))['values']
            m=v.get('modelSelection') or {}
            current=m.get('next') or m.get('lastUsed') or raw.get('default')
        else:
            raw=await self.rpc('models',dict(sessionId=sid))
            current=raw.get('current')
        return dict(current=current,models=models(raw),configured=bool(raw.get('routable',raw.get('routableProviders'))))

    async def history(self,sid,a):
        from reading321 import paragraph
        if a.get('part321'):return paragraph(self,sid,a)
        before=a.get('before')
        check(before is None or type(before)is int and before>=0,'INVALID')
        page=dict(maxMessages=30)
        if before is not None:page['beforeSeq']=before
        if self.modern:
            state=await self.rpc('state',dict(sessionId=sid))
            pending=[x for x in self.pending.values() if x['sessionId']==sid]
            status=dict(running=state['running'],blocked=sid in self.blocked,active=state.get('active'),queue=state.get('queue')or[],pending=pending,waiting=bool(state.get('pendingInput')))
            if before is None and a.get('cursor')==state.get('cursor') and 'cursor'in a and not state['running']:
                return dict(unchanged=True,**status)
            data,projected=await asyncio.gather(self.rpc('events',dict(address=dict(kind='session',sessionId=sid),**page)),
                                                self.rpc('projections',dict(sessionId=sid)))
            v=projected.get('values',{})
        else:
            info=next((r for r in await self.sessions() if r['id']==sid),None)
            check(info,'DSH_GONE')
            status=dict(running=info['running'],when=info['when'],queue=self.queues.get(sid,[]),pending=[x for x in self.pending.values() if x['sessionId']==sid])
            # Legacy updatedAt is the prompt timestamp. It does not advance when
            # the reply finishes. Always sample the live tail before deduping.
            data=await self.rpc('history',dict(sessionId=sid,**page))
            v=data.get('projections',{}).get('values',{})
        records=data.get('records',data.get('events',[]))
        seqs=[x.get('event',x).get('seq')for x in records if isinstance(x.get('event',x).get('seq'),int)]
        first=min(seqs,default=0)
        rows=messages(data)
        # Keep the live wire payload small. Any omitted earlier rows have a cursor.
        length=0
        for i in range(len(rows)-1,-1,-1):
            length+=len(rows[i]['text'])
            if length>260000:
                if i==len(rows)-1:
                    if not a.get('chunks321'):rows[i]['text']=rows[i]['text'][:259950]+'\n〔本条过长，仅显示开头〕'
                    i-=1
                first=rows[i+1].get('seq')or first
                rows=rows[i+1:];data['hasMore']=True
                break
        more=first if data.get('hasMore') and first and (before is None or first<before) else None
        if before is None and not self.modern and not status['running'] and a.get('cursor')==max(seqs,default=-1):
            return dict(unchanged=True,**status)
        return dict(rows=paragraph(self,sid,a,rows),more=more,usage=v.get('tokenUsage'),permissions=v.get('permissions'),
                    model=v.get('modelSelection'),title=v.get('title'),jobs=self.jobs.get(sid,[]),
                    cursor=data.get('cursor',max(seqs,default=-1)),**status)

    async def action(self,a,valid):
        mode=a['mode']
        valid()
        if mode=='list':
            items=await self.sessions()
            return dict(items=items,cwd=self.cwd,modern=self.modern)
        if mode=='create':
            cwd=a.get('cwd','').strip() or self.cwd
            check('\0'not in cwd and (PurePosixPath(cwd).is_absolute() if self.linux else Path(cwd).is_absolute() and Path(cwd).is_dir()),'FOLDER')
            if not self.linux:check(not cwd.startswith(('\\\\','//')),'FOLDER')
            return await self.rpc('create',dict(cwd=cwd))
        sid=identifier(a.get('sid'))
        if mode=='chunk':return self.chunk(a)
        if mode=='read':
            result=await self.history(sid,a)
            if a.get('estimate') and result.get('usage'):
                from usage313 import estimate
                with contextlib.suppress(Exception):
                    opt=await self.options(sid)
                    result['estimate']=estimate(result['usage'],opt.get('current'))
            return result
        if mode=='models':return await self.options(sid)
        if mode=='answer':return await self.respond(sid,a)
        if mode=='cancel':
            v=await self.rpc('cancel',dict(sessionId=sid))
            check(v and v.get('accepted',True),'NOT_ACTIVE')
            return v
        if mode=='rename':
            title=a['title'].strip();check(title,'INVALID')
            return await self.rpc('rename',dict(sessionId=sid,title=title))
        if mode=='fork':return await self.rpc('fork',dict(sessionId=sid))
        if mode=='select':
            opt=await self.options(sid)
            m=next((m for m in opt['models'] if m['provider']==a.get('provider') and m['model']==a.get('model')),None)
            check(m,'DSH_MODEL')
            fields=dict(sessionId=sid,model=m['model'],provider=m['provider'])
            if a.get('effort'):
                check(a['effort'] in [x['id']for x in m['efforts']],'DSH_MODEL')
                fields.update(reasoningEffort=a['effort'])
            valid()
            return await self.rpc('selectModel',fields)
        if mode=='queue':
            kind=a['action']
            check(kind in ('remove','steer','edit'),'INVALID')
            act=dict(kind=kind)
            if kind=='edit':
                check(a.get('text','').strip(),'INVALID')
                act['content']=[dict(type='text',text=a['text'])]
            return await self.rpc('updateQueue',dict(sessionId=sid,itemId=identifier(a.get('item')),action=act))
        if mode=='prompt':
            text=a['text'];check(isinstance(text,str) and text.strip() and a.get('delivery') in ('queue','steer'),'INVALID')
            data=dict(sessionId=sid,mode=a['delivery'],content=[dict(type='text',text=text)])
            for ref in a.get('refs',[]):
                valid()
                data['content'].append(await self.attachment(sid,ref,valid))
            valid()
            if self.modern:data.update(requestId=identifier(a['requestId']))
            result=await self.rpc('prompt',data)
            check(result and result.get('accepted') is True,'DSH_REFUSED')
            return dict(accepted=True,command=result.get('command'))
        raise Problem('INVALID')

class Manager:
    def __init__(self,n=None,discovery=sources):
        self.hosts={};self.discovery=discovery;self.n=n;self.cache={};self.mutex=asyncio.Lock();self.tasks={}
        from usage313 import Usage
        from rounds313 import Runs
        self.usage313=Usage(n)
        self.runs313=Runs(self) if hasattr(n,'vault') else None
    def badge(self):
        return sum(len(h.pending)for h in self.hosts.values())
    async def close(self):
        if self.runs313:await self.runs313.close()
        await asyncio.gather(*(x.close()for x in self.hosts.values()),return_exceptions=True)
        self.hosts.clear()
    async def local(self,a):
        # Only callable from the desktop owner endpoint. Never pass a launch URL to a peer.
        key=a.get('source')
        async with self.mutex:
            host=self.hosts.get(key)
            check(host and host.ready.is_set(),'DSH_OFFLINE')
            if a.get('action')=='open':
                import webbrowser
                check(host.launch_url and await asyncio.to_thread(webbrowser.open,host.launch_url),'DSH_OFFLINE')
            elif a.get('action')=='release':
                check(not host.busy and not host.pending and not host.files,'DSH_RUNNING')
                if self.runs313:check(not any(self.runs313.rows[k]['source']==key for k in self.runs313.tasks),'DSH_RUNNING')
                check(not any(s['running']for s in await host.sessions()),'DSH_RUNNING')
                check(not host.pending and not any(host.queues.values()),'DSH_RUNNING')
                await host.close();self.hosts.pop(key,None)
                self.tasks={k:v for k,v in self.tasks.items()if k[0]!=key}
            else:raise Problem('INVALID')
            return True

    async def command(self,a,valid=lambda:None,link=None):
        active=None
        valid()
        if isinstance(a,dict) and a.get('mode')=='quota321':
            import library392
            check(link is None or library392.mine(link),'REVOKED')
            return self.usage313.ledger.digest(a,int(time.time()))
        if isinstance(a,dict) and a.get('mode') in ('usage313','run313','runs313','status313','stop313'):
            if not self.cache:self.cache=await asyncio.to_thread(self.discovery)
            valid()
            if a['mode']=='usage313':return await self.usage313.query(self,a)
            return await self.runs313.command(a,link,valid)
        check(isinstance(a,dict) and a.get('mode') in ('sources','list','create','read','models','answer','cancel','rename','fork','select','queue','prompt','chunk'),'INVALID')
        try:
            async with self.mutex:
                if a.get('mode')=='sources' or not self.cache:
                    self.cache=await asyncio.to_thread(self.discovery)
                if a.get('mode')=='sources':
                    return dict(sources=[dict(key=k,label=v[0],open=bool(k in self.hosts and self.hosts[k].ready.is_set()),
                                            pending=len(self.hosts[k].pending) if k in self.hosts else 0)for k,v in self.cache.items()])
                key=a.get('source')
                check(key in self.cache,'DSH_MISSING')
                if key not in self.hosts:self.hosts[key]=Host(key,self.cache[key])
                h=self.hosts[key]
                if self.n:h.changed=self.n.changed
                h.busy+=1;active=h
            valid();await h.start();valid()
            # A duplicate tap or a repeated transport request must not start a second turn,
            # especially on the legacy API which lacks a caller supplied request id.
            if a['mode'] in ('create','prompt','fork','answer','queue','cancel','select','rename'):
                ident=(key,identifier(a.get('requestId')))
                t=time.monotonic()
                self.tasks={k:v for k,v in self.tasks.items() if v[0]>t-3600 or not v[1].done()}
                if ident not in self.tasks:
                    self.tasks[ident]=(t,asyncio.create_task(h.action(a,valid)),dict(a))
                _,task,original=self.tasks[ident]
                check(original==a,'INVALID')
                val=await asyncio.shield(task)
            else:val=await h.action(a,valid)
            valid()
            return val
        except Problem:raise
        except (aiohttp.ClientError,asyncio.TimeoutError,OSError):raise Problem('DSH_OFFLINE') from None
        except (KeyError,ValueError,TypeError,AttributeError):raise Problem('DSH_FORMAT') from None
        finally:
            if active:active.busy-=1

async def remote(edge,data):
    """Use transient receipts, not a conversation entry for each read/refresh."""
    from wire import uid,now
    edge.can_send()
    check(edge.remote.get('dsh312'),'REVOKED')
    key=uid()
    pending=vars(edge).setdefault('pending310',{})
    fut=pending[key]=asyncio.get_running_loop().create_future()
    grant=edge.remote['grant']
    edge.out[key]=dict(id=key,op='native34',action='dsh312',grant=grant,until=now()+100,data=data)
    edge.changed()
    try:
        reply=await asyncio.wait_for(fut,100)
        check(edge.link.ready and grant==edge.remote.get('grant') and edge.remote.get('dsh312'),'REVOKED')
        check(reply.get('state')=='done',reply.get('reason') or 'DSH_REFUSED')
        return json.loads(reply['reply'])
    except asyncio.TimeoutError:raise Problem('TIMEOUT')
    finally:
        pending.pop(key,None);edge.out.pop(key,None)
