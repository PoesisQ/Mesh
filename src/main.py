"""FAM desktop. Trusted controls are isolated from the device transport."""
import argparse,asyncio,contextlib,io,json,os,re,secrets,subprocess,sys,time,webbrowser
from pathlib import Path
import segno
from aiohttp import web
from wire import interfaces,FILE_MAX,replace_file,read_small,word,uid,encode,b64,now
from desk import safe_error,safe_text,Problem,check
from fabric import Node,PORT,untoken
import nearby,parcels,webjobs,workbook,resident,transfers
from switchboard import asset,HEADERS
import desktop38,reader39,dsh312,upgrade314,managed316
import pilot317
def qr(text):
    stream=io.BytesIO()
    segno.make(text,error='m',micro=False).save(stream,kind='png',scale=6,border=4)
    return 'data:image/png;base64,'+b64(stream.getvalue())
def android(port):
    import shutil
    adb=Path(os.getenv('LOCALAPPDATA','/'))/'FAM297-Tools/platform-tools/adb.exe'
    if not adb.is_file():adb=Path(shutil.which('adb') or '/missing')
    check(adb.is_absolute() and adb.is_file(),'NO_ADB')
    def call(*args):
        r=subprocess.run([str(adb),*args],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=10,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        check(not r.returncode,'USB')
        return r.stdout.decode('utf8','replace')
    lines=call('devices').splitlines()[1:]
    devices=[s.split()[0]for s in lines if s.strip().endswith('\tdevice') and len(s.split())==2 and re.fullmatch('[a-zA-Z0-9_.-]+',s.split()[0])]
    check(len(devices)==1,'USB')
    serial=devices[0];target='tcp:'+str(port)
    call('-s',serial,'reverse','--no-rebind',target,target)
    def remove():
        if any(row.split()[-2:]==[target,target]for row in call('-s',serial,'reverse','--list').splitlines()):
            call('-s',serial,'reverse','--remove',target)
    return remove
import window36,catalog36,owner34,host34,automation34,shared34,bridge35,storage35
def choose_home():
    if os.name=='nt':return Path(os.environ['LOCALAPPDATA'])/'FAM'/'Mesh'
    return Path.home()/'.local/share/fam/mesh'
class Server:
    def __init__(self,node):
        self.reader391=reader39.LocalFiles()
        self.transfer38=desktop38.Transfer(self);self.n=node;self.secret=secrets.token_hex(32);self.stop=asyncio.Event()
        self.origin='';self.stamp=uid();self.tasks=set();self.jobs=webjobs.Jobs(node);self.auto=automation34.Automation(self.jobs);node.auto=self.auto;node.shared=shared34.Router(node);node.bridge=bridge35.Bridge(node)
        self.installed=os.name=='nt' and getattr(sys,'frozen',False) and node.root==choose_home().resolve()
        if os.name=='nt':
            from browserwake import BrowserWake
            self.auto.wake=BrowserWake(self.auto)
        node.dsh312=dsh312.Manager(node);self.upgrades=upgrade314.Updater(self)
        node.operator317=pilot317.Operator(node)
        import dispatch318
        node.dispatch318=dispatch318.Dispatch(node)
        node.pending37={};node.sources37={};node.turnlogs={};node.starts316={}
        node.index36=catalog36.Index(node);node.windows36=window36.Windows(node)
        import teams320
        node.teams320=teams320.Teams(node)
    def task(self,c):
        t=asyncio.create_task(c);self.tasks.add(t);t.add_done_callback(self.tasks.discard)
    async def action(self,a):
        n=self.n;op=a['op'];who=a.get('to','')
        if op=='upgrade314':return await self.upgrades.command(a)
        if op=='operator317':
            data=a['data']
            if who:
                check(who in n.contacts and data.get('cmd') in ('plan','brief','mark','timeline','dispatch318','team320'),'REVOKED')
                return await pilot317.remote(n.contacts[who].edge,data)
            if data.get('cmd')=='mark':return pilot317.mark(n,data.get('cid'))
            return await n.operator317.command(data)
        if op=='browserWake':
            check(self.auto.wake and not who,'DESKTOP_ONLY')
            return await self.auto.wake.command(a)
        if op=='host312':return await n.dsh312.local(a)
        if op=='quotaSettings321':
            check(not who,'DESKTOP_ONLY')
            return n.dsh312.usage313.ledger.configure(a)
        if op=='dsh312':
            if not who:return await n.dsh312.command(a['data'])
            check(who in n.contacts,'NO_PAIR')
            return await dsh312.remote(n.contacts[who].edge,a['data'])
        if op=='grant312':
            c=n.contacts.get(who)
            check(c and c.trusted and c.permitted() and c.saved().get('library392')=='control' and type(a.get('enabled'))is bool,'REVOKED')
            c.saved()['dsh312']=a['enabled']
            if not a['enabled']:
                for k in c.edge.reads312:
                    r=c.edge.received.get(k)
                    if r is not None:r.clear();r.update(id=k,state='refused',reason='REVOKED')
            c.edge.changed();n.save();return True
        if op=='windows36':
            await n.windows36.scan(True);return len(n.windows36.rows)
        if op=='catalog36':
            if a.get('refresh') and not n.index36.running:await n.index36.scan()
            return n.index36.list()
        if op=='relink37':
            import history37
            return history37.relink(n,a['cid'],a['cwd'])
        if op=='open36':return await n.index36.open(a['key'])
        if op=='account36':
            if 'enable' in a:
                check(self.installed,'INSTALL_ONLY')
                return n.bridge.setup(a['enable'])
            return n.bridge.status()
        if op=='listeners35':return await n.shared.manage(a)
        if op=='files35':return storage35.prefs(n,a if 'single'in a else None)
        if op=='trust36':return await asyncio.to_thread(n.bridge.probe_codex,str(n.root))
        if op=='hookProbe35':return await asyncio.to_thread(n.bridge.probe_codex,a['cwd'])
        if op=='release35':return n.bridge.release(a['cid'],a['run'])
        if op=='step35':return n.bridge.event(a)
        if op=='hooks35':return n.bridge.install(a) if 'enable'in a else n.bridge.catalog()
        if op=='openNative':
            check(os.name=='nt' and getattr(sys,'frozen',False) and n.root==choose_home().resolve(),'INSTALL_ONLY')
            c=n.chats.get(a.get('cid'))
            if a.get('cid'):check(c and c['provider'] in ('codex','route') and c.get('native') and not c.get('readonly') and c['id'] not in n.locks,'NOT_FOUND')
            folder=owner34.work(n,c) if c else Path(a.get('folder') or owner34.prefs(n)['cwd'] or n.root/'work')
            if not folder.is_dir() and folder==n.root/'work':folder.mkdir(exist_ok=True)
            check(folder.is_dir() and folder.is_absolute(),'FOLDER')
            await n.shared.start(folder)
            subprocess.Popen([sys.executable,'shared']+([c['native']] if c else []),cwd=folder,creationflags=subprocess.CREATE_NEW_CONSOLE,env={**os.environ,'PYINSTALLER_RESET_ENVIRONMENT':'1'})
            return True
        if op=='shared34':return await n.shared.start(Path(owner34.prefs(n)['cwd'] or n.root))
        if op=='browser34':return self.auto.browser(a['packet'])
        if op=='automation':return self.auto.command(a)
        if op=='webJob':
            if a.get('cmd')=='submit':a.pop('_peer',None);a.pop('_grant',None)
            return self.jobs.call(a)
        if op=='state':
            marker=(n.data.get('appearance38'),n.serial,n.dsh312.badge(),n.live,n.loading,n.error,bool(n.disableAdb),n.boot,[(c.pub,bool(c.online),bool(c.verified),c.remoteTrust) for c in n.contacts.values()])
            import hashlib
            tag=hashlib.sha256(encode(marker)).hexdigest()[:24]
            if a.get('tag')==tag:return {'unchanged':True}
            return dict(n.snapshot(),operator317=n.operator317.available(),team320=not n.teams320.damaged,resume317=pilot317.resume(n),
                        pending312=n.dsh312.badge(),desktopVersion='3.21.1',browserWake=bool(self.auto.wake),appearance38=n.data.get('appearance38','system'),tag=tag,deskStamp=self.stamp)
        if op=='exit':self.stop.set();return True
        if op=='book':
            key='workbook.bin'
            if 'value' not in a:return json.loads(n.vault.get(key)) if (n.root/key).is_file() else None
            check(type(a['value'])is dict and len(encode(a['value']))<=3*1024**2,'CAPACITY')
            value=a['value']
            if 'base' in a:
                current=json.loads(n.vault.get(key)) if (n.root/key).is_file() else {}
                value=workbook.combine(a['base'],value,current)
            raw=encode(value);check(len(raw)<=3*1024**2,'CAPACITY')
            n.vault.put(key,raw);return True
        if op=='cache':
            check(word(a.get('id')),'INVALID')
            key='return-'+a['id']+'.pack'
            if a.get('forget'):
                (n.root/key).unlink(missing_ok=True);return True
            if 'value' in a:
                storage35.storage(n,len(encode(a['value'])))
                n.vault.put(key,encode(a['value']));return True
            return json.loads(n.vault.get(key)) if (n.root/key).exists() else []
        if op=='mailbox':return parcels.mailbox(n,a['cid'],a.get('enabled'),a.get('show'))
        if op=='publish':return parcels.publish(n,a['cid'],a['attachments'])
        if op=='dispatch' and not who:
            return n.start_local(a['p'],a['model'],a.get('effort'),a['text'],a.get('cid',''),attachments=a.get('attachments',[]),delivery=a.get('delivery',''),expected=a.get('rev'),project=a.get('project'))
        if op=='model' and not who:
            c=n.chats.get(a['cid']);check(c and not c['readonly'] and c['id'] not in n.locks and c['rev']==a['rev'],'STALE')
            n.valid_model(c['provider'],a['model'],a.get('effort'))
            c.update(model=a['model'],effort=a.get('effort'),rev=c['rev']+1)
            n.save();return True
        if op=='login':
            check(n.root==choose_home().resolve(),'INSTALL_ONLY')
            return await asyncio.to_thread(resident.manage,a.get('action','status'))
        if op=='apk39':
            address=reader39.installation(n) if a.get('source')=='relay' else reader39.ANDROID_DOWNLOAD
            return dict(url=address,qr=qr(address))
        if op=='roomKey':return n.provision()
        if op=='moveRelay':return await n.relocate(a.get('url',''),a.get('name','我的电脑'))
        if op=='interfaces':return await asyncio.to_thread(interfaces)
        if op=='folders38':return await asyncio.to_thread(desktop38.folders,a.get('path',''),a.get('files') is True)
        if op=='appearance38':
            check(a.get('mode') in ('light','dark','system'),'INVALID')
            n.data['appearance38']=a['mode'];n.save();return True
        if op=='packet38':return await self.transfer38.command(a)
        if op=='broadcast':return await nearby.broadcast(n)
        if op=='silence':
            if n.advert:n.advert.cancel();n.advert=None
            return True
        if op=='nearby':return await nearby.listen(n)
        if op=='open':
            if a['kind']=='nearby':
                found=n.found.get(a['near']);check(found,'INVITE')
                a['invite']=await asyncio.to_thread(nearby.reveal,found,a['pin'])
                inv=untoken(a['invite']);check(inv['url']=='wss://'+found['ip']+':'+str(PORT) and inv['pin'],'INVITE')
                a['kind']='join'
            await n.configure(a['kind'],a['name'],a.get('invite',''),a.get('url',''),a.get('folder',''),a.get('ip',''))
            return True
        if op=='leave':self.transfer38.reset();await n.leave(True);return True
        if op=='retry':
            if n.worker:await n.leave()
            if n.conf:await n.start(n.conf)
            return True
        if op=='managed316':
            if not n.conf:return await managed316.first(n,a.get('name'))
            check(n.conf.get('managed'),'ALREADY')
            return await managed316.wait_live(n)
        if op=='cancel316':
            check(n.conf and n.conf.get('managed') and word(a.get('claim'),64),'INVITE')
            return await managed316.request(n,'cancel',claim=a['claim'])
        if op=='invite':
            if n.conf and n.conf.get('managed') and self.transfer38.info.get('claim'):self.transfer38.reset()
            d=await managed316.invitation(n) if n.conf and n.conf.get('managed') else n.invitations()
            if d['phone']:d['qr']=qr(d['phone'])
            return d
        if op=='usb':
            if n.disableAdb:
                await asyncio.to_thread(n.disableAdb);n.disableAdb=None
            else:
                check(n.hub and n.live,'USB_MODE')
                n.disableAdb=await asyncio.to_thread(android,n.conf['port'])
            return bool(n.disableAdb)
        if op=='refresh':self.task(n.discover());return True
        if op=='route':await n.set_route(a['models']);return True
        if op=='reading321':
            import reading321
            data=a['data']
            if who:
                check(who in n.contacts,'NO_PAIR')
                return await reading321.remote(n.contacts[who].edge,data)
            result,refs=await reading321.fetch(n,data)
            if refs:
                result['refPage']=self.reader391.remember(data,refs,n.chats[data['cid']])['refPage']
            return result
        if op=='history34':
            result=await owner34.history(n,a)
            return self.reader391.remember(a,result,n.chats.get(a.get('cid')) or n.preview or {})
        if op=='owner':return owner34.configure(n,a) if 'mode'in a else owner34.prefs(n)
        if op=='mode':return owner34.claim(n,a['cid'],a['mode'])
        if op=='approve':return await owner34.approve(n,a)
        if op=='live':
            if who:
                conn=n.contacts.get(who);check(conn and conn.ready,'OFFLINE')
                return conn.edge.enqueue(dict(op='live',cid=a['cid'],cmd=a['cmd'],text=a.get('text',''),run=a.get('run',''),turn37=a.get('turn37',''),isolated37=a.get('isolated37',''),ownerTurn=a.get('ownerTurn',''),window36=a.get('window36','')),'会话控制')
            return await owner34.command(n,a)
        if op=='list' or op=='directory':
            result=await n.list_old(a['p'],a.get('origin','all'),a.get('cursor'),a.get('term',''))
            return result if op=='directory' else result['rows']
        if op=='preview':return await n.read_old(a['key'])
        if op=='import':return n.import_preview(a['key'],bool(a.get('watch')),a.get('attach') is True,a.get('mode'))
        if op=='sync':return await n.watch_update(a['id'])
        if op=='freeze':
            c=n.chats.get(a['id']);check(c and c.get('watch'),'NOT_FOUND')
            c.pop('watch');c['rev']+=1;n.save();return True
        if op=='erase':n.erase(a['table'],a['id']);return True
        if op=='panel':return n.panel(a['owner'],a['targets'],a['text'])
        if op=='cancel':
            if a['id'] in n.panels:n.panels[a['id']].cancel()
            else:n.cancel(a['id'])
            return True
        if op=='local' and not who:return n.start_local(a['p'],a['model'],a.get('effort'),a['text'],a.get('cid',''))
        check(who in n.contacts,'NO_PAIR')
        c=n.contacts[who];d=c.edge
        if op=='trust':
            if n.conf.get('managed'):
                c.verify_code(a['code'])
                await managed316.request(n,'confirm',other=who)
                check(n.contacts.get(who) is c,'STALE')
            c.approve(a['code'],a.get('mine316') is True);return True
        if op=='block':
            managed=n.conf.get('managed')
            c.block()
            if managed:
                pending=managed.setdefault('remove',[])
                if who not in pending:pending.append(who);n.save()
                try:
                    await managed316.request(n,'remove',other=who)
                    if who in pending:pending.remove(who);n.save()
                except Problem:raise Problem('REVOKE_PENDING')
            return True
        if op=='withdraw':
            check(c.trusted,'NO_PAIR')
            c.saved().update(models={},permanent=False,daily=0,until=0,expired=False)
            c.maintain()
            return True
        if op=='library392':
            import library392
            return library392.configure(n,c,a.get('mode'))
        if op=='resource310':
            import bundle310
            return await bundle310.ask(d,a['data'])
        if op=='native34':return d.enqueue(dict(op='native34',action=a['action'],data=a.get('data',{})),'原生对话')
        if op=='grant':
            cid=a.get('includeChat')
            if cid:
                q=n.chats.get(cid);level=a.get('level')
                check(q and level in ('read','write'),'NOT_FOUND')
                check(q['rev']==a.get('chatRev'),'STALE')
                if level=='write':
                    check(not q['readonly'] and q.get('native') and a['models'].get(q['provider']) and a['turns']>0,'READ_ONLY')
            n.grant(who,a['models'],a['turns'],a['receive'],a.get('hours',24),a.get('daily',False),a.get('project'),a.get('browse'))
            if cid:d.share(cid,level)
            return True
        if op=='share':d.share(a['cid'],a['level']);return True
        if op=='later313':return d.queue_dsh(a)
        if op=='later':return d.queue_for_agent(a['p'],a['model'],a.get('effort'),a['text'],a.get('cid',''),a.get('rev',0))
        if op=='note':return d.send_note(a['text'])
        if op=='pull':return d.enqueue(dict(op='pull',asset=a['asset'],chat=a['cid'],sha=a['sha']),'获取成果')
        if op=='dispatch':
            check(not a.get('grant') or a['grant']==d.remote.get('grant'),'REVOKED')
            return d.remote_request(a['p'],a['model'],a.get('effort'),a['text'],a.get('cid',''),op,attachments=a.get('attachments',[]),delivery=a['delivery'],expected=a.get('rev'))
        if op=='interrupt':
            check(a['id'] in d.out and d.out[a['id']]['op']in ('ask','dispatch'),'NOT_FOUND')
            return d.enqueue(dict(op='cancel',target=a['id']),'请求停止对方任务')
        if op=='discard':
            check(a['id'] in d.out and (d.out[a['id']]['op'] in ('note','file') or not c.ready and d.find(a['id'])['state']=='queued'),'NOT_FOUND')
            d.out.pop(a['id']);d.finish(a['id'],'stopped');d.save();return True
        if op in ('ask','model'):return d.remote_request(a['p'],a['model'],a.get('effort'),a.get('text',''),a.get('cid',''),op,expected=a.get('rev'))
        if op=='local':
            h=a['handoff'];check(type(h)is dict,'INVALID')
            return d.start_local(a['p'],a['model'],a.get('effort'),a['text'],a.get('cid',''),dict(provider=h['provider'],model=h['model'],effort=h.get('effort'),chat=h.get('chat','')))
        if op=='forward':
            f=n.files.get(a['id']);check(f,'NOT_FOUND')
            if f.get('count'):return transfers.enqueue(d,f,transfers.can_deliver(d,f['size']))
            f,data=n.file_content(a['id']);return d.deliver_file(f['name'],data)
        raise Problem('UNSUPPORTED')
    async def api(self,r):
        def reply(d):return web.json_response(d,headers=HEADERS)
        if (r.headers.get('Origin')!=self.origin or not secrets.compare_digest(r.headers.get('Authorization',''),'Bearer '+self.secret)
            or r.headers.get('Content-Encoding')):raise web.HTTPForbidden()
        try:
            if r.path=='/send':
                to=r.query['to'];check(to in self.n.contacts and r.content_length and r.content_length<=transfers.MAX,'FILE_LIMIT')
                if r.content_length>FILE_MAX:
                    v=await transfers.upload(self.n.contacts[to].edge,r.query['name'],r.content_length,r.content)
                    return reply(dict(ok=True,value=v))
                data=await r.read()
                return reply(dict(ok=True,value=self.n.contacts[to].edge.deliver_file(r.query['name'],data)))
            if r.path=='/file':
                meta=self.n.files.get(r.query['id'])
                if meta and meta.get('count'):
                    import hashlib
                    response=web.StreamResponse(headers=HEADERS)
                    response.content_type='application/octet-stream';response.content_length=meta['size']
                    digest=hashlib.sha256();size=0
                    await response.prepare(r)
                    try:
                        for i,buf in enumerate(transfers.pieces(self.n,meta)):
                            size+=len(buf);digest.update(buf)
                            if i==meta['count']-1:check(size==meta['size'] and digest.hexdigest()==meta['sha'],'BAD_FILE')
                            await response.write(buf)
                        await response.write_eof()
                    except Exception:
                        if r.transport:r.transport.close()
                    return response
                f,data=self.n.file_content(r.query['id'])
                return web.Response(body=data,headers=HEADERS,content_type='application/octet-stream')
            check(r.content_type=='application/json' and r.content_length and r.content_length<=storage35.MAX,'INVALID')
            data=await r.json()
            if r.path=='/reference39':
                p=await self.reader391.action(self.n,data)
                if not isinstance(p,Path):return reply(dict(ok=True,value=p))
                return await self.reader391.attachment(r,p)
            return reply(dict(ok=True,value=await self.action(data)))
        except Exception as e:
            msg=safe_error(e)
            if isinstance(e,OSError) and getattr(e,'winerror',0)==10048:msg='BUSY_PORT'
            return reply(dict(ok=False,error=msg))
    async def run(self,no_open=False):
        @web.middleware
        async def bound(r,handler):
            if r.remote!='127.0.0.1' or 'http://'+r.headers.get('Host','')!=self.origin:raise web.HTTPForbidden()
            return await handler(r)
        app=web.Application(middlewares=[bound],client_max_size=transfers.MAX+10,handler_args={'auto_decompress':False})
        for path in ('/api','/send','/file','/reference39'):app.router.add_post(path,self.api)
        root=Path(sys.executable).resolve().parent if getattr(sys,'frozen',False) else Path(__file__).resolve().parent.parent/'media'
        async def tutorial(req):
            path=root/'Mesh-Guide.mp4'
            if not path.is_file() or path.is_symlink():raise web.HTTPNotFound()
            return web.FileResponse(path,headers={**HEADERS,'Content-Type':'video/mp4'})
        app.router.add_get('/media391/{handle}',self.reader391.stream)
        app.router.add_get('/guide.mp4',tutorial)
        app.router.add_get('/{name:.*}',asset)
        runner=web.AppRunner(app,access_log=None,shutdown_timeout=.8)
        await runner.setup()
        await web.TCPSite(runner,'127.0.0.1',0).start()
        self.origin='http://127.0.0.1:'+str(runner.addresses[0][1])
        n=self.n
        marker=n.root/'running'
        try:
            if n.conf:
                try:await n.start(n.conf)
                except Exception as e:n.error=safe_error(e)
            import ownership37
            self.task(ownership37.monitor(n))
            import turnlog
            self.task(turnlog.monitor(n))
            self.task(turnlog.backfill(n))
            import decisions395
            self.task(decisions395.reconcile3102(n))
            async def recover313():
                await n.discover()
                n.dsh312.runs313.recover()
            self.task(recover313());self.task(n.watch_loop());self.task(parcels.ingest_loop(n));self.task(self.jobs.run());self.task(self.auto.run());self.task(shared34.refresh(n))
            self.task(n.dispatch318.run())
            self.task(n.teams320.run())
            if self.auto.wake:self.task(self.auto.wake.run())
            url=self.origin+'/#desk-'+self.secret
            replace_file(marker,url.encode())
            if self.installed:
                if n.data.get('auto36',True):n.bridge.setup(True)
                self.task(n.dsh312.usage313.monitor(n.dsh312))
                self.task(self.upgrades.run());self.task(n.shared.daemon.monitor());self.task(n.index36.loop())
            if not no_open:webbrowser.open(url)
            print('Mesh is running. Keep this window open. Exit from the workspace.',flush=True)
            await self.stop.wait()
        finally:
            self.transfer38.reset()
            with contextlib.suppress(OSError):marker.unlink()
            await runner.cleanup()
            for t in self.tasks:t.cancel()
            await n.shutdown();await n.shared.close();await n.dsh312.close()
            import headless37
            await asyncio.to_thread(headless37.drain,n)
def main():
    if len(sys.argv)>1 and sys.argv[1].startswith('chrome-extension://'):
        return host34.run(choose_home(),sys.argv[1])
    if sys.argv[1:]==['--install-browser']:
        host34.register(choose_home());return
    if sys.argv[1:2]==['shared']:raise SystemExit(shared34.interactive(choose_home(),sys.argv[2:]))
    if sys.argv[1:2]==['web']:
        import webcli
        raise SystemExit(webcli.entry(choose_home(),sys.argv[2:]))
    args=argparse.ArgumentParser()
    args.add_argument('--relay',action='store_true')
    args.add_argument('--no-open',action='store_true')
    args.add_argument('--home',type=Path,default=choose_home())
    a=args.parse_args()
    if a.relay:
        from switchboard import Hub
        web.run_app(Hub().app(),host='127.0.0.1',port=19842,access_log=None)
        return
    path=a.home.resolve();path.mkdir(parents=True,exist_ok=True,mode=0o700)
    with (path/'single.lock').open('a+b') as lock:
        try:
            lock.seek(0)
            if os.name=='nt':
                import msvcrt
                msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
            else:
                import fcntl
                fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except OSError:
            if not a.no_open:
                u=read_small(path/'running',180).decode()
                if re.fullmatch('http://127[.]0[.]0[.]1:[0-9]{3,5}/#desk-[a-f0-9]{64}',u):webbrowser.open(u)
            return
        if os.name=='nt' and getattr(sys,'frozen',False) and path==choose_home().resolve():
            with contextlib.suppress(OSError):host34.register(path)
        import winloop319
        try:winloop319.run(Server(Node(path)).run(a.no_open))
        except KeyboardInterrupt:pass
if __name__=='__main__':main()
