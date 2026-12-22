"""Provider-owned Codex service shared by multiple native clients. No inbound connection outside loopback."""
import asyncio,contextlib,json,subprocess,secrets,hashlib,os,socket,sys,time
from pathlib import Path
import aiohttp
from native import check,Problem,install
@contextlib.asynccontextmanager
async def connect(url,token):
    async with aiohttp.ClientSession(trust_env=False)as session:
        async with session.ws_connect(url,headers={'Authorization':'Bearer '+token},max_msg_size=0)as ws:
            client=Client(ws)
            await client.call('initialize',dict(clientInfo=dict(name='fam_kiwi',title='FAM Kiwi',version='3.5'),capabilities=dict(experimentalApi=True)))
            await ws.send_json(dict(method='initialized'))
            yield client
class Client:
    def __init__(self,ws):self.ws=ws;self.seq=0;self.events=[]
    async def call(self,method,params):
        self.seq+=1
        await self.ws.send_json(dict(id=self.seq,method=method,params=params))
        async with asyncio.timeout(65):
            while True:
                x=await self.ws.receive_json()
                if 'method' in x:
                    if 'id'in x:
                        await self.ws.send_json(dict(id=x['id'],error=dict(code=-32601,message='Request belongs to original client')))
                    else:self.events.append(x)
                    continue
                if x.get('id')==self.seq:
                    if x.get('error'):raise Problem('RPC_'+str(x['error'].get('code')))
                    return x.get('result')or {}
    async def owns(self,tid):
        p={}
        while True:
            page=await self.call('thread/loaded/list',p)
            if tid in page['data']:return True
            if not page.get('nextCursor'):return False
            p={'cursor':page['nextCursor']}
    async def inspect(self,tid):
        import history37
        t=(await self.call('thread/read',dict(threadId=tid,includeTurns=False)))['thread']
        check(t['id']==tid,'WRONG_THREAD')
        turns=await self.call('thread/turns/list',history37.params(tid,72))
        t['turns']=turns['data'][::-1]
        if t['turns']:
            import decisions395
            with contextlib.suppress(Problem):
                last=(await self.call('thread/turns/list',dict(history37.params(tid,1),itemsView='full')))['data']
                if last and last[0].get('id')==t['turns'][-1].get('id'):
                    t['async395']=decisions395.last395(tid,last[0])
        return t
class Service:
    def __init__(self):
        self.loop=None;self.proc=None;self.token='';self.url='';self.lock=asyncio.Lock()
    @property
    def live(self):return self.proc and self.proc.returncode is None
    def client(self):
        check(self.live,'OWNER_OFFLINE')
        return connect(self.url,self.token)
    async def start(self,root):
        async with self.lock:
            if not self.live:
                self.loop=asyncio.get_running_loop()
                exe=install('codex');check(exe,'NO_AGENT')
                with socket.socket(socket.AF_INET,socket.SOCK_STREAM) as s:
                    s.bind(('127.0.0.1',0));port=s.getsockname()[1]
                self.token=secrets.token_hex(32);self.url='ws://127.0.0.1:'+str(port)
                digest=hashlib.sha256(self.token.encode()).hexdigest()
                env={k:v for k,v in os.environ.items() if not k.startswith(('CODEX_THREAD','CODEX_INTERNAL','CODEX_SHELL','CODEX_MANAGED','PYTHON','FAM_'))}
                self.proc=await asyncio.create_subprocess_exec(str(exe),'app-server','--listen',self.url,'--ws-auth','capability-token','--ws-token-sha256',digest,
                        env=env,cwd=str(root),creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0),
                        stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
                try:
                    for _ in range(110):
                        if not self.live:raise Problem('START_FAILED')
                        try:
                            async with self.client():break
                        except aiohttp.ClientConnectorError:await asyncio.sleep(.12)
                    else:raise Problem('TIMEOUT')
                except BaseException:
                    await self.close();raise
            return dict(url=self.url,token=self.token)
    async def close(self):
        if self.live:
            self.proc.terminate()
            with contextlib.suppress(asyncio.TimeoutError):await asyncio.wait_for(self.proc.wait(),6)
        self.token='';self.url=''
    async def control(self,tid,op,text='',model=None,effort=None,expected=None):
        if not self.live:return None
        async with self.client() as q:
            if not await q.owns(tid):return None
            thread=await q.inspect(tid)
            last=(thread.get('turns')or[{}])[-1]
            if op=='inspect':return thread
            if op=='settings':
                p=dict(threadId=tid,model=model)
                if effort:p['effort']=effort
                await q.call('thread/settings/update',p)
                return 'accepted'
            check(last.get('status')=='inProgress','NOT_ACTIVE')
            if expected:check(last['id']==expected,'STALE')
            if op=='steer':
                await q.call('turn/steer',dict(threadId=tid,expectedTurnId=last['id'],input=[dict(type='text',text=text)]))
            elif op=='stop':
                await q.call('turn/interrupt',dict(threadId=tid,turnId=last['id']))
                for _ in range(40):
                    turns=(await q.inspect(tid)).get('turns')or[]
                    state=next((t.get('status') for t in reversed(turns) if t.get('id')==last['id']),None)
                    if state=='interrupted':
                        final=await q.inspect(tid)
                        if final.get('status',{}).get('type')!='active' and any(t.get('id')==last['id'] and t.get('status')=='interrupted' for t in final.get('turns',[])):return 'confirmed'
                        await asyncio.sleep(.075);continue
                    if state!='inProgress':break
                    await asyncio.sleep(.075)
                return 'unconfirmed'
            else:raise Problem('UNSUPPORTED')
            return 'accepted'
def interactive(home,args):
    import webcli
    exe=install('codex');check(exe,'NO_AGENT')
    out=webcli.request(home,dict(op='shared34'))
    env=dict(os.environ,FAM_LOCAL_CODEX_SERVICE=out['token'])
    call=[str(exe),'--remote',out['url'],'--remote-auth-token-env','FAM_LOCAL_CODEX_SERVICE']
    if args:
        import re
        check(len(args)==1 and re.fullmatch(r'[a-zA-Z0-9_-]{8,100}',args[0]),'INVALID')
        call+=['resume',args[0]]
    return subprocess.call(call,env=env)
from native import Pipe
class WebSocketPipe(Pipe):
    """Same RPC methods as stdio. Share the server with an interactive Codex client."""
    def __init__(self,service,work,custom,control):
        super().__init__('codex',work,custom,control)
        self.service=service
    def sync(self,coro):
        return asyncio.run_coroutine_threadsafe(coro,self.service.loop).result(35)
    async def open(self):
        self.connection=self.service.client()
        client=await self.connection.__aenter__()
        self.n=client.seq;self.ws=client.ws
        self.pump=asyncio.create_task(self.producer())
    async def producer(self):
        try:
            async for m in self.ws:
                if m.type==aiohttp.WSMsgType.TEXT:self.events.put_nowait(json.loads(m.data))
        finally:
            with contextlib.suppress(Exception):self.events.put_nowait(None)
    def __enter__(self):
        self.sync(self.open());return self
    def send(self,obj):self.sync(self.ws.send_json(obj))
    async def end(self):
        await self.connection.__aexit__(None,None,None)
        with contextlib.suppress(asyncio.CancelledError):await self.pump
    def close(self):self.sync(self.end())

class External(Service):
    """A listener owned by another process. FAM never starts or terminates it."""
    def __init__(self,url,token):
        super().__init__()
        self.url=url;self.token=token
        self.loop=asyncio.get_running_loop()
    @property
    def live(self):return bool(self.token)
    async def close(self):self.token=''

class LocalClient(Client):
    def __init__(self,pipe):self.pipe=pipe
    async def call(self,method,params):
        return await asyncio.to_thread(self.pipe.call,method,params,12)

class Daemon(Service):
    """An already running Codex control socket. Never start/stop the user's daemon."""
    proxy36=True
    def __init__(self,n):
        super().__init__();self.n=n;self.pipe=None;self.loaded=set();self.busy={};self.ready=False
    @property
    def live(self):return self.ready
    def new(self):
        from native import Pipe
        return Pipe('codex',self.n.root/'discovery'/'codex',proxy=True)
    @contextlib.asynccontextmanager
    async def client(self):
        pipe=self.new()
        try:
            await asyncio.to_thread(pipe.__enter__)
            yield LocalClient(pipe)
        finally:await asyncio.to_thread(pipe.close)
    async def close(self):
        old=self.pipe;self.pipe=None
        self.ready=False;self.loaded=set();self.busy={}
        if old:await asyncio.to_thread(old.close)
    async def scan(self):
        if not self.pipe:
            self.pipe=self.new()
            await asyncio.to_thread(self.pipe.__enter__)
        cli=LocalClient(self.pipe);page={};ids=set()
        while True:
            result=await cli.call('thread/loaded/list',page);ids.update(result['data'])
            if not result.get('nextCursor'):break
            page={'cursor':result['nextCursor']}
        busy={}
        for tid in ids:
            try:
                info=(await cli.call('thread/read',dict(threadId=tid,includeTurns=False)))['thread']
                if info['id']==tid and info['status']['type']=='active':
                    busy[tid]=dict(id=tid,name=(info.get('name')or info.get('preview')or tid)[:90],cwd=info.get('cwd',''),providerId=info.get('modelProvider'),active=True,origin='codex')
            except Problem:pass
        self.busy=busy;self.loaded=ids;self.ready=True
    async def monitor(self):
        while True:
            try:await self.scan()
            except Exception:await self.close()
            await asyncio.sleep(2.2 if self.live else 24)
class Router:
    def __init__(self,n):
        self.n=n;self.local=Service();self.others={};self.daemon=Daemon(n)
        for url,secret in n.data.get('codexLinks35',{}).items():self.others[url]=External(url,secret)
    @property
    def live(self):return bool(self.local.live or self.others or self.daemon.live)
    @property
    def url(self):return self.local.url
    @property
    def token(self):return self.local.token
    def client(self):return self.local.client()
    async def start(self,root):return await self.local.start(root)
    async def close(self):
        for service in self.others.values():await service.close()
        await self.daemon.close();await self.local.close()
    async def manage(self,a):
        import re
        url=a.get('url','').strip()
        if url:
            check(re.fullmatch(r'ws://127\.0\.0\.1:[1-9]\d{0,4}',url) and int(url.split(':')[-1])<=65535 and url!=self.local.url,'ADDRESS')
            if a.get('forget'):
                x=self.others.pop(url,None)
                if x:await x.close()
                self.n.data.setdefault('codexLinks35',{}).pop(url,None)
            else:
                token=a.get('token','').strip()
                check(re.fullmatch(r'[!-~]{1,4096}',token),'NO_ACCESS')
                service=External(url,token)
                try:
                    async with asyncio.timeout(9):
                        async with service.client()as q:
                            check(isinstance((await q.call('thread/loaded/list',{}))['data'],list),'OWNER_OFFLINE')
                except Exception as exc:raise Problem('OWNER_OFFLINE')from exc
                self.others[url]=service
                self.n.data.setdefault('codexLinks35',{})[url]=token
            self.n.save()
        return list(self.others)
    async def owners(self,ids,fresh=False):
        answer={}
        if not ids:return answer
        async def poll(svc):
            try:
                async with asyncio.timeout(8):
                    async with svc.client() as q:
                        p={};out={}
                        while True:
                            page=await q.call('thread/loaded/list',p)
                            for tid in set(page['data'])&set(ids):
                                out[tid]=(svc,await q.inspect(tid))
                            if not page.get('nextCursor'):break
                            p={'cursor':page['nextCursor']}
                        if svc.live:return out
            except (Exception,):pass
            return {}
        pool=[self.local,*self.others.values()]
        if fresh or self.daemon.loaded.intersection(ids):pool.append(self.daemon)
        for data in await asyncio.gather(*(poll(s) for s in pool if s.live)):
            for tid,hit in data.items():answer.setdefault(tid,[]).append(hit)
        return answer
    def select(self,hits):
        busy=[item for item in hits if (item[1].get('turns')or[{}])[-1].get('status')=='inProgress']
        check(len(busy or hits)<=1,'AMBIGUOUS_OWNER')
        return (busy or hits or [(None,None)])[0]
    async def locate(self,tid):
        return self.select((await self.owners({tid},True)).get(tid,[]))
    async def control(self,tid,op,text='',model=None,effort=None,expected=None):
        svc,t=await self.locate(tid)
        if op=='inspect' or not svc:return t
        last=(t.get('turns')or[{}])[-1]
        return await svc.control(tid,op,text,model,effort,expected or last.get('id'))
async def refresh(n):
    """Read only attached threads, including those running in a separate local server."""
    import native
    from desk import bounded
    while True:
        await asyncio.sleep(1.6)
        if not n.shared.live:continue
        chats=[c for c in n.chats.values() if c.get('native') and c['provider']!='agy' and c['id'] not in n.locks]
        result=await n.shared.owners({c['native'] for c in chats})
        for c in chats:
            if c['id'] in n.locks:continue
            try:svc,t=n.shared.select(result.get(c['native'],[]))
            except Problem:continue
            if not t:
                if c.get('shared34'):
                    c.update(shared34=False,external=False,serviceTurn35=None);n.save()
                continue
            last=(t.get('turns')or[{}])[-1]
            live=last.get('status')=='inProgress'
            turn=last.get('id') if live else None
            rows=bounded(native.final_rows(t,True),180000)
            import turnlog
            rows=turnlog.hydrate(rows,c['rows'])
            if c['rows']!=rows and [(r['role'],r['text']) for r in rows]==[(r['role'],r['text']) for r in c['rows']]:
                c['rows']=rows;n.changed()
            if not c.get('model') and t.get('model'):c.update(model=t['model'],effort=t.get('reasoningEffort'))
            import decisions395
            changed='async395'in t and decisions395.sync395(c,t['async395'])
            if changed or c['rows']!=rows or c.get('external')!=live or not c.get('shared34') or c.get('serviceTurn35')!=turn:
                if live and not c.get('external'):c.update(interrupted=False,cancellation='')
                c.update(external=live,isolated37="",serviceTurn35=turn,shared34=True,rows=rows,rev=c['rev']+1,updated=int(time.time()));n.save()
