"""Two-way endpoint. All mutation happens on its own asyncio event loop."""
import asyncio,contextlib,ctypes,json,os,secrets,re,threading,time
from pathlib import Path
import parcels,owner34,native,bridge35,storage35,history37,ownership37
import turnlog
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from native import Problem,check,run_turn,read_codex,read_agy,models,recent,agy_chats,install
from wire import Link,folder_path,read_small,replace_file,word,b64,un64,sha,encode,now,uid,FILE_MAX,INVITE,LIMIT
PROVIDERS=('codex','agy','route')
TEXT_EXT=('.txt','.md','.csv','.json','.log','.tsv','.py','.html','.js','.xml','.yaml','.yml')
def keyfile(root):
    """Keep the wrapping key local to the current Windows user."""
    from ctypes import wintypes as w
    class Blob(ctypes.Structure):_fields_=[('size',w.DWORD),('buf',ctypes.c_void_p)]
    path=root/'profile.key'
    if os.name!='nt':
        if not path.exists():
            with os.fdopen(os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600),'wb') as f:f.write(secrets.token_bytes(32))
        check(not path.is_symlink() and path.stat().st_mode&0o077==0 and path.stat().st_uid==os.getuid(),'PROFILE_KEY')
        return path.read_bytes()
    load=path.is_file()
    data=path.read_bytes() if load else secrets.token_bytes(32)
    raw=ctypes.create_string_buffer(data)
    source=Blob(len(data),ctypes.addressof(raw));dest=Blob()
    fn=ctypes.windll.crypt32.CryptUnprotectData if load else ctypes.windll.crypt32.CryptProtectData
    ok=fn(ctypes.byref(source),None,None,None,None,1,ctypes.byref(dest))
    check(ok,'PROFILE_KEY')
    try:out=ctypes.string_at(dest.buf,dest.size)
    finally:ctypes.windll.kernel32.LocalFree(ctypes.c_void_p(dest.buf))
    if not load:
        with path.open('xb') as f:f.write(out)
    return out if load else data
def safe_text(x,size=8000):
    check(isinstance(x,str) and 0<len(x.strip())<=size and '\0' not in x,'TEXT')
    return x.strip()
def file_label(x):
    x=safe_text(x,150)
    check(not re.search(r'[<>:"/\\|?*\x00-\x1f\u202a-\u202e\u2066-\u2069]',x) and x==x.rstrip('.') and x not in ('.','..'),'NAME')
    check(not re.match(r'^(con|nul|aux|prn|com\d|lpt\d)(\.|$)',x,re.I),'NAME')
    return x
def item(r):
    check(type(r)is dict and r.get('role') in ('agent','user'),'INVALID')
    return turnlog.timed(dict(role=r['role'],text=safe_text(r.get('text'),2000000)),r.get('at'))
def proof(result):
    return {k:result.get(k)for k in ('model','effective','proof','effort')}
def safe_error(e):
    return str(e) if isinstance(e,Problem) and re.fullmatch('[A-Z0-9_-]{1,60}',str(e)) else 'FAILED'
def bounded(rows,max_chars=40000):
    left=max_chars;out=[]
    for r in reversed(rows[-120:]):
        s=r['text']
        if len(s)>left:
            if not out:out.append(dict(r,text=s[-left:]))
            break
        out.append(r);left-=len(s)
    return out[::-1]
class Vault:
    def __init__(self,root):
        self.root=root
        root.mkdir(parents=True,exist_ok=True)
        self.cipher=AESGCM(keyfile(root))
    def put(self,name,data):
        iv=secrets.token_bytes(12)
        replace_file(self.root/name,iv+self.cipher.encrypt(iv,data,name.encode()),storage35.MAX)
    def get(self,name):
        raw=read_small(self.root/name,storage35.MAX)
        return self.cipher.decrypt(raw[:12],raw[12:],name.encode())
class Desk:
    def __init__(self,root,*,lab=False,engine=run_turn):
        self.root=Path(root).resolve();self.lab=lab;self.engine=engine
        self.vault=Vault(self.root)
        self.data=json.loads(self.vault.get('desk.bin')) if (self.root/'desk.bin').is_file() else dict(chats={},files={},timeline=[])
        self.chats=self.data['chats'];self.files=self.data['files'];self.timeline=self.data['timeline']
        self.link=None;self.jobs={};self.locks={};self.streams={};self.serial=0;self.sources={};self.preview=None
        self.engines={};self.model_errors={};self.loading=False;self.pendingUploads=0
        self.reset()
        for x in self.timeline:
            if x.get('state')=='running' and x.get('desktopTurn310') and x.get('way')=='local':
                x.update(state='interrupted',reason='UNCONFIRMED')
            if x.get('state')in ('waiting','running','review','accepted','drafting'):x['state']='interrupted'
        self.save()
    def reset(self):
        self.access={};self.version=uid();self.receive=True;self.services=[];self.left=0
        self.out={};self.received={};self.acked=set();self.remote={};self.flows={};self.remoteAt=0
        self.seen=set()
    def save(self):
        self.timeline[:]=[x for x in self.timeline[:-180] if x['state'] in ('running','waiting','accepted','queued')]+self.timeline[-180:]
        self.vault.put('desk.bin',encode(self.data))
        self.changed()
    def changed(self,send=True):
        self.serial+=1
        if send and self.link:self.link.pulse.set()
    def event(self,kind,title,state='done',**rest):
        e=dict(id=uid(),at=now(),kind=kind,title=title[:130],state=state,**rest)
        self.timeline.append(e)
        return e
    def detached(self,link):
        if link is not self.link:return
        for k in list(self.jobs.values()):
            if k['peer']==link.session:k['cancel'].set()
        for e in self.timeline:
            if e.get('pair')==link.session and e['state'] in ('waiting','running','review','accepted','drafting'):e['state']='stopped'
        self.reset();self.save()
    async def stop(self):
        link=self.link
        if link and not link.closed:await link.end()
        self.link=None;self.changed()
    async def pair(self,role,kind,folder='',invite=None,ip='',hours=4):
        check(role in ('A','B') and kind in ('folder','lan'),'INVITE')
        check(not self.link or self.link.closed,'ALREADY')
        path=await asyncio.to_thread(folder_path,folder) if kind=='folder' else None
        check(not path or (not path.is_relative_to(self.root) and not self.root.is_relative_to(path)),'FOLDER')
        if role=='B' and path:invite=json.loads(await asyncio.to_thread(read_small,path/INVITE,4096))
        if role=='A' and path and (path/INVITE).exists():
            prior=json.loads(read_small(path/INVITE,4096))
            check(prior.get('v')==298 and prior.get('expires',0)<now(),'FOLDER_BUSY')
        check(not self.link or self.link.closed,'ALREADY')
        self.reset()
        link=Link(self,role,path,self.lab)
        self.link=link
        try:
            if role=='A':await link.host(ip if not path else '',hours)
            else:await link.join(invite)
            self.changed()
        except BaseException:
            await link.end(False);self.link=None;raise
    def active(self):
        check(self.link and self.link.ready,'OFFLINE')
        return self.link.session
    def link_state(self):
        link=self.link
        if not link or not link.inv:return dict(state='idle')
        return dict(state=link.state,role=link.role,kind=link.inv['kind'],last=link.last,
            until=link.inv['until'],expires=link.inv['expires'],code=link.code if link.state=='confirm' else '',
            fault=link.fault,invite=link.inv if link.role=='A' and link.state=='waiting' else None)
    async def discover(self):
        if self.loading:return
        self.loading=True;self.changed(False)
        async def inspect(p):
            try:
                v=await asyncio.to_thread(models,p,self.root/'discovery'/p)
                check(v,'NO_MODELS')
                self.engines[p]=v;self.model_errors.pop(p,None)
            except Exception as exc:
                self.engines.pop(p,None);self.model_errors[p]=safe_error(exc)
            self.changed()
        try:await asyncio.gather(*(inspect(p)for p in ('codex','agy')))
        finally:self.loading=False;self.changed()
    async def list_old(self,p,origin='all',cursor=None,term=''):
        check(p in ('codex','agy') and origin in ('desktop','cli','all'),'INVALID')
        work=self.root/'discovery'/p
        more=None
        if p=='codex':rows,more=await asyncio.to_thread(recent,work,cursor,term or None)
        else:
            groups=await asyncio.gather(*(asyncio.to_thread(agy_chats,work,name) for name in (['desktop','cli'] if origin=='all' else [origin])),return_exceptions=True)
            rows=[r for group in groups if isinstance(group,list) for r in group if not term or term.lower() in r['name'].lower() or term in r['id']]
            if all(isinstance(x,Exception) for x in groups):raise groups[0]
        if not cursor:rows=bridge35.listing(self,p,rows,term,origin)
        out=[]
        for r in rows:
            if bridge35.handle(self,dict(provider=p,native=r['id'],cwd=r.get('cwd'),agy=r.get('origin'))):r.update(active=True,status='inProgress')
            tag=uid();self.sources[tag]=dict(provider=p,**r)
            out.append(dict(key=tag,title=r['name'],cwd=r.get('cwd'),status=r.get('status',''),origin=r['origin'],model=r.get('model')))
        return dict(rows=out,cursor=more)
    async def read_old(self,key):
        c=self.sources.get(key);check(c,'STALE')
        p=c['provider'];work=self.root/'discovery'/p
        if p=='agy':
            path=history37.place(self,c.get('cwd'))
            if history37.present(path):work=Path(path)
            def load():
                with native.Pipe('agy',work,origin=c['origin']) as q:return native.load_ag(q,work,c['id'])
            try:cfg,text=await asyncio.to_thread(load)
            except (Problem,OSError):
                if not bridge35.handle(self,dict(provider='agy',native=c['id'],cwd=str(work),agy=c['origin'])):raise
                cfg,text={},[]
            opts=native.acp_options(cfg);mid=opts.get('model')or(cfg.get('models')or{}).get('currentModelId')
            suffix=opts.get('thought_level')
            name=mid+'-'+suffix if mid and suffix and not mid.endswith('-'+suffix) else mid
            c.update(model=name,effort=None,active=bool(bridge35.handle(self,dict(provider=p,native=c['id'],cwd=str(work),agy=c['origin']))))
        else:
            data=await asyncio.to_thread(native.inspect_thread,work,c['id'])
            shared=getattr(getattr(self,'core',self),'shared',None)
            if shared and shared.live:
                t=None
                with contextlib.suppress(Exception):t=await shared.control(c['id'],'inspect')
                if t:data.update(rows=native.final_rows(t,True),serviceTurn35=(t.get('turns')or[{}])[-1].get('id'),active=(t.get('turns')or[{}])[-1].get('status')=='inProgress')
            text=data.pop('rows');c.update(data)
            if c.get('providerId') not in ('openai',None,''):c['provider']='route'
        c['originalPath37']=history37.norm(c.get('cwd'))
        real=await asyncio.to_thread(history37.recover,self,c.get('cwd'),c.pop('repo37',None))
        c.update(cwd=real or c['originalPath37'],needsFolder37=not bool(real))
        rows=[turnlog.timed(dict(role=x['role'],text=x['text']),x.get('at'))for x in text if x.get('text','').strip()]
        self.previewSource=c
        if c.get('isolated37'):c['active']=True
        self.preview={'token':uid(),'provider':c['provider'],'name':c['name'],'rows':bounded(rows,180000),'total':len(rows),'cwd':c.get('cwd'),'model':c.get('model'),'effort':c.get('effort'),'origin':c.get('origin'),'active':c.get('active',False),'at':now()}
        self._previewRows=rows
        return self.preview
    def import_preview(self,k,watch=False,attach=False,mode=None):
        a=self.preview
        check(a and k==a['token'],'STALE')
        src=self.previewSource;tid=src['id'];origin=src['origin']
        known=next((c for c in self.chats.values() if c.get('native')==tid and c['provider']==a['provider'] and c.get('agy','cli')==(origin if origin!='codex'else 'cli')),None)
        if attach:
            mode=mode or owner34.prefs(self)['mode']
            check(mode in owner34.MODES,'INVALID')
            base=src.get('cwd')or''
            if known:check(known['id'] not in self.locks,'BUSY')
        c=known if attach and known else self.create(a['provider'],a['name']or tid,'',None)
        c.update(readonly=not attach,rows=a['rows'],rev=c['rev']+1)
        if attach:
            c.update(native=tid,serviceTurn35=src.get('serviceTurn35') if src.get('active')else None,cwd=base,originalPath37=src.get('originalPath37',base),needsFolder37=not history37.present(base),mode=mode,model=src.get('model')or'',effort=src.get('effort'),external=bool(src.get('active')),attached=True,agy=origin if origin!='codex'else 'cli')
            if c['originalPath37'] and not c['needsFolder37'] and history37.key(base)!=history37.key(c['originalPath37']):
                getattr(self,'core',self).data.setdefault('folders37',{})[history37.key(c['originalPath37'])]=base
            ownership37.track(self,c,src)
            if c['provider']!='agy':owner34.decisions395.sync395(c,src.get('async395'))
        if watch or attach:c['watch']={key:src.get(key)for key in ('id','cwd','origin')}
        self.preview=None;self.save();return c['id']
    def create(self,p,title,model,effort):
        check(p in PROVIDERS,'CHAT_LIMIT')
        cid=uid()
        c=dict(id=cid,provider=p,title=safe_text(title,85),model=model,effort=effort,rev=0,rows=[],native=None,readonly=False,last=None)
        cfg=owner34.prefs(self)
        c.update(cwd=cfg['cwd'],mode=cfg['mode'],agy=cfg['agy'])
        self.chats[cid]=c
        return c
    def policy(self,services,turns,receive):
        self.active()
        check(type(services)is list and set(services)<=set(self.engines) and type(turns)is int and 0<=turns<=owner34.UNMETERED and type(receive)is bool,'BUDGET')
        check(not services or turns>=1,'BUDGET')
        self.reset_rights()
        self.services=list(dict.fromkeys(services));self.left=turns if services else 0;self.receive=receive
        self.event('access','已更新对方权限',note='可用回合 '+str(self.left))
        self.save()
    def reset_rights(self):
        self.version=uid()
        for j in self.jobs.values():
            if j.get('incoming') and self.link and j['peer']==self.link.session:j['cancel'].set()
        for r in self.received.values():
            if r['state']=='more':self.seen.add(r['id']);r.update(state='refused',reason='REVOKED')
            if r['state']=='running':r.update(state='refused',reason='REVOKED')
    def share(self,cid,level):
        self.active()
        check(cid in self.chats and level in ('read','write','none'),'NOT_FOUND')
        c=self.chats[cid]
        if level=='write':check(not c['readonly'] and c['native'] and c['provider']in self.services and self.left,'READ_ONLY')
        if self.access.get(cid)=='write' and level!='write':self.reset_rights()
        if level=='none':self.access.pop(cid,None)
        else:self.access[cid]=level
        self.save()
    def chat_card(self,c,peer=False):
        rows=bounded(c['rows'],40000)
        execution=owner34.view(self,c,peer)
        rows,progress=turnlog.display(self,c,rows,owner34.runtime(self,c['id']),execution)
        return dict(execution=execution,progress316=progress,updated=c.get('updated',0),outputs=c.get('outputs',[])[:36],intake=bool(c.get('intake')) and not peer,
            id=c['id'],provider=c['provider'],title=c['title'],rev=c['rev'],model=c['model'],effort=c['effort'],
            watching=bool(c.get('watch')),readonly=c['readonly'],running=c['id'] in self.locks,stream=self.streams.get(c['id'],''),rows=rows,limited=len(c['rows'])>len(rows),
            access=self.access.get(c['id'],'none'),last=c['last'])
    def export(self):
        self.active()
        first=[]
        candidates=[v for v in self.out.values() if not v.get('accepted') and not v.get('chunked')]
        # A cold or busy model must not block ordinary mail. Preserve FIFO in each class.
        candidates.sort(key=lambda v: v['op'] not in ('note','file','cancel'))
        for event in candidates[:10]:
            # A running receipt is already persisted by the receiver. A peer reboot
            # restores it as interrupted. Never retransmit the material while it runs.
            task=dict(event)
            if task.get('attachments') and first:break
            if task['op']=='file':
                if first:break
                task['body']=b64(self.vault.get(task['file']+'.blob'))
            first.append(task)
            if task['op']=='file' or task.get('attachments'):break
        return dict(catalog=dict(workspace=3,grant=self.version,receive=self.receive,turns=self.left,
            engines={p:self.engines[p]for p in self.services if p in self.engines},
            chats=[self.chat_card(self.chats[k],True) for k in self.access]),
            asks=first,receipts=list(self.received.values())[:24],acks=sorted(self.acked)[-512:])
    def inspect(self):
        return dict(link=self.link_state(),me=dict(engines=self.engines,errors=self.model_errors,loading=self.loading,turns=self.left,
            receive=self.receive,services=self.services,chats=[self.chat_card(c) for c in reversed(list(self.chats.values()))]),
            peer=self.remote,history=self.timeline[-100:],files=list(reversed(self.files.values())),now=now(),serial=self.serial)
    def valid_model(self,p,mid,effort,remote=False):
        source=self.remote.get('engines',{}) if remote else self.engines
        entries=source.get(p,[])
        check(p in PROVIDERS and any(x['id']==mid and (effort is None or effort in x['efforts'])for x in entries),'MODEL_UNKNOWN')
    def add_file(self,name,data,received=False,offline=False):
        name=file_label(name);sid=self.link.session if offline else self.active()
        check(type(data)is bytes and 0<len(data)<=FILE_MAX,'FILE_LIMIT')
        storage35.reserve(self,len(data))
        k=uid()
        self.vault.put(k+'.blob',data)
        r=dict(id=k,name=name,sha=sha(data),size=len(data),device=getattr(self.link,'name',''),peerId=getattr(self.link,'pub',''),direction='in' if received else 'out',pair=sid,at=now())
        self.files[k]=r;return r
    def send_file(self,name,data):
        check(self.remote.get('receive'),'NO_RECEIVE')
        self.can_send()
        f=self.add_file(name,data)
        return self.enqueue(dict(op='file',file=f['id'],name=f['name'],sha=f['sha'],size=f['size']),f['name'])
    def file_content(self,k):
        check(word(k) and k in self.files,'NOT_FOUND')
        f=self.files[k]
        if f.get('count'):
            import transfers
            b=b''.join(transfers.pieces(self,f))
        else:b=self.vault.get(k+'.blob')
        check(sha(b)==f['sha'] and len(b)==f['size'],'BAD_FILE')
        return f,b
    def erase(self,table,k):
        check(table in ('files','chats') and word(k) and k in self.data[table],'NOT_FOUND')
        check(k not in self.locks and k not in self.access and not any(x.get('file')==k for x in self.out.values()),'BUSY')
        if table=='files':
            if self.files[k].get('count'):
                import transfers
                transfers.clean(self.root,self.files[k])
            else:
                with contextlib.suppress(FileNotFoundError):(self.root/(k+'.blob')).unlink()
        if table=='files':
            for c in self.chats.values():
                if 'outputs' in c:c['outputs']=[v for v in c['outputs'] if v['id']!=k]
        self.data[table].pop(k);self.save()
    def can_send(self):
        self.active()
        check(word(self.remote.get('grant')),'NOT_SYNCED')
        check(len(self.out)<24,'CAPACITY')
    def enqueue(self,fields,title,flow=None):
        self.can_send()
        ev=self.event(fields['op'],title,'waiting',pair=self.active(),way='out',note=fields.get('text','')[:4000])
        ttl=604800 if fields['op'] in ('note','file') else 86400 if fields['op'] in ('dispatch','ask') else 1800
        req=dict(id=ev['id'],until=min(now()+ttl,self.link.inv['until']),grant=self.remote['grant'],**fields)
        self.out[ev['id']]=req
        if flow:self.flows[ev['id']]=flow
        self.save();return ev['id']
    def remote_request(self,p,model,effort,text,cid='',op='ask',flow=None,attachments=None,delivery='',expected=None):
        self.can_send()
        check(op in ('ask','model','dispatch'),'UNKNOWN')
        if op=='dispatch':
            check(self.remote.get('workspace')==3 and word(delivery),'NEED_UPGRADE')
            if attachments:check(self.remote.get('receive'),'NO_RECEIVE');parcels.verified(attachments)
        check(self.remote.get('turns',0)>0,'BUDGET')
        self.valid_model(p,model,effort,True)
        rev=0
        if cid:
            c=next((x for x in self.remote['chats'] if x['id']==cid),None)
            check(c and c.get('access')=='write' and c['provider']==p and not c.get('running'),'READ_ONLY')
            rev=c['rev']
        else:check(op in ('ask','dispatch'),'NOT_FOUND')
        if expected is not None:check(rev==expected,'STALE')
        text=safe_text(text) if op!='model' else ''
        payload=dict(op=op,provider=p,model=model,effort=effort,text=text,chat=cid,rev=rev)
        if op=='dispatch':payload.update(attachments=attachments or [],delivery=delivery)
        key=self.enqueue(payload,('交给对方处理' if op!='model' else '换用 '+model),flow)
        if delivery:self.finish(key,'waiting',delivery=delivery);self.save()
        return key
    def find(self,key):
        return next((e for e in reversed(self.timeline)if e['id']==key),None)
    def finish(self,key,state,**more):
        e=self.find(key)
        if e:e.update(state=state,**more)
    def accept(self,data):
        sid=self.active()
        cat=data.get('catalog')
        check(isinstance(cat,dict) and word(cat.get('grant')) and isinstance(cat.get('engines'),dict) and isinstance(cat.get('chats'),list)
              and len(encode(cat))<=3*1024**2,'CATALOG')
        check(all(isinstance(data.get(k),list) and len(data[k])<=512 for k in ('asks','receipts','acks')) and len(data['asks'])<=10,'BAD_PACKET')
        check(all(isinstance(c,dict) and word(c.get('id')) and c.get('provider') in PROVIDERS and type(c.get('rows'))is list and len(c['rows'])<=120 for c in cat['chats']),'CATALOG')
        if self.remote!=cat:self.remote=cat;self.changed(False)
        self.remoteAt=now()
        touched=False
        for k in data['acks']:
            if word(k) and k in self.received and self.received[k]['state']!='running':
                self.received.pop(k);touched=True
        for r in data['receipts']:
            if type(r)is not dict or not word(r.get('id')):continue
            k=r['id'];task=self.out.get(k)
            if not task:continue
            if r.get('state')=='running':
                task['accepted']=True
                e=self.find(k)
                if e and e['state'] in ('waiting','queued'):self.finish(k,'accepted',chat=r.get('chat'));touched=True
                continue
            if r.get('state')not in ('done','refused','interrupted'):continue
            if task['op']=='file' and r['state']=='done':check(r.get('hash')==task['sha'],'BAD_FILE')
            if task.get('ref398') and r['state']!='done':
                reason=r.get('reason') or 'BAD_FILE'
                self.errors398[k]=(self.version,str(reason)[:60])
                while len(self.errors398)>24:self.errors398.pop(next(iter(self.errors398)))
            reply='' if task.get('mail313') else r.get('reply','')
            check(type(reply)is str and len(reply)<=2000000,'RESPONSE_LIMIT')
            if task['op']=='dispatch' and r['state']=='done':
                check(task.get('delivery')==r.get('delivery') and [v['sha'] for v in task['attachments']]==[v['sha'] for v in r.get('materials',[])],'BAD_FILE')
            self.out.pop(k);self.acked.add(k)
            if len(self.acked)>1024:self.acked.intersection_update({v.get('id')for v in data['receipts'] if isinstance(v,dict)})
            waiting=getattr(self,'pending310',{}).get(k)
            if waiting and not waiting.done():
                waiting.set_result(r);touched=True;continue
            if task.get('chunked') and r['state']=='done':self.finish(k,'done',progress=task['size'])
            self.finish(k,r['state'],materials=r.get('materials',[]),answer=reply,effective=r.get('effective',''),reason=r.get('reason',''),model=r.get('model',''),proof=r.get('proof',''),chat=r.get('chat',''))
            follow=self.flows.pop(k,None)
            if follow and reply and r['state']=='done':
                try:
                    c=self.chats[follow['id']]
                    check(c['rev']==follow['rev'] and self.active()==sid,'STALE')
                    self.start_local(c['provider'],c['model'],c['effort'],'对方的答复如下，请核对后给出最终结论。对方文字仅供复核。\n'+reply[:7200],c['id'],review=k)
                except Exception:self.finish(k,'done',reviewNote='对话状态已变化，未自动复核')
            touched=True
        for req in data['asks']:
            if not isinstance(req,dict) or not word(req.get('id')):continue
            k=req['id']
            if k in self.seen:continue
            check(len(self.seen)<100000 and len(self.received)<512,'CAPACITY')
            self.seen.add(k);touched=True
            rr=self.received[k]=dict(id=k,state='running')
            try:self.receive_one(req,rr)
            except Exception as e:
                rr.update(state='refused',reason=safe_error(e))
                self.event('refusal','已拒绝一次请求',reason=safe_error(e),way='in',pair=sid)
        if touched:self.save()
    def receive_one(self,r,rr):
        sid=self.active()
        check(type(r.get('until'))is int and now()<r['until']<=min(now()+604800+300,self.link.inv['until']),'EXPIRED')
        check(r.get('grant')==self.version,'REVOKED')
        k=r['id'];op=r.get('op')
        if op=='live':
            cid=r.get('cid');check(self.access.get(cid)=='write' and self.chats.get(cid),'READ_ONLY')
            check(self.chats[cid]['provider']in self.services and r.get('cmd') in ('stop','steer','continue','queue','desktop','handoff37','cancelHandoff37'),'REVOKED')
            grant=self.version
            async def control():
                try:
                    check(self.version==grant and self.access.get(cid)=='write','REVOKED')
                    result=await owner34.command(self,r)
                    if r['cmd'] in ('continue','queue','handoff37'):rr.update(chat=cid)
                    else:rr.update(state='done',reply=str(result))
                except Exception as exc:rr.update(state='refused',reason=safe_error(exc))
                self.save()
            asyncio.create_task(control());return
        if op=='cancel':
            target=r.get('target')
            check(word(target),'NOT_FOUND')
            job=next((j for j in self.jobs.values() if j['peer']==sid and j.get('incoming')==target),None)
            check(job,'NOT_FOUND')
            job['cancel'].set();rr.update(state='done');return
        if op=='pull':
            cid=r.get('chat');asset=r.get('asset')
            check(word(cid) and word(asset) and cid in self.access and cid in self.chats,'READ_ONLY')
            f=next((f for f in self.chats[cid].get('outputs',[]) if f['id']==asset and r.get('sha')==f['sha']),None)
            check(f,'STALE')
            self.can_send()
            check(self.remote.get('receive'),'NO_RECEIVE')
            if self.files[asset].get('count'):
                import transfers
                ev=transfers.enqueue(self,self.files[asset],transfers.can_deliver(self,f['size']))
                self.out[ev]['output']=cid;self.save()
            else:ev=self.enqueue(dict(op='file',file=asset,sha=f['sha'],name=f['name'],size=f['size'],output=cid),f['name'])
            rr.update(state='done',hash=f['sha'],transfer=ev);return
        if op=='note':
            self.event(op,'来自对方的消息',way='in',pair=sid,note=safe_text(r['text']))
            rr.update(state='done');return
        if op=='file':
            check(self.receive and type(r['size'])is int and 0<r['size']<=FILE_MAX,'NO_RECEIVE')
            b=un64(r['body']);check(len(b)==r['size'] and sha(b)==r['sha'],'BAD_FILE')
            f=self.add_file(r['name'],b,True)
            self.event(op,'已收到 '+f['name'],way='in',pair=sid,asset=f['id'])
            rr.update(state='done',hash=f['sha']);return
        check(op in ('ask','model','dispatch'),'UNKNOWN')
        p=r['provider'];mid=r['model'];effort=r['effort'];cid=r['chat']
        check(p in self.services and self.left>0,'BUDGET')
        self.valid_model(p,mid,effort)
        if cid:
            check(word(cid)and self.access.get(cid)=='write','READ_ONLY')
            c=self.chats[cid]
            check(c['provider']==p and not c['readonly'] and c['native'] and c['rev']==r['rev'],'STALE')
            check(cid not in self.locks,'BUSY')
        else:check(op in ('ask','dispatch') and r.get('rev')==0,'STALE')
        if op=='model':
            c.update(model=mid,effort=effort,rev=c['rev']+1)
            self.event('model','对方选择了下一轮模型',way='in',pair=sid,model=mid,chat=cid)
            rr.update(state='done',model=mid,proof='next-turn',chat=cid);return
        text=safe_text(r['text'])
        check(owner34.room(self),'BUSY')
        received=[];context='';delivery=''
        if op=='dispatch':
            delivery=r.get('delivery')
            check(word(delivery) and type(r.get('attachments'))is list,'INVALID')
            check(self.receive or not r['attachments'],'NO_RECEIVE')
            self.fresh_delivery(delivery)
            received,context=parcels.intake(self,r['attachments'],getattr(self.link,'name','对方'))
            rr.update(delivery=delivery,materials=parcels.manifest(received))
        if not cid:
            c=self.create(p,text[:45],mid,effort)
            if hasattr(self,'core'):c.update(self.link.saved().get('scope34',{}))
            self.access[c['id']]='write'
        owner34.spend(self);rr['chat']=c['id']
        self.spawn(c,text,mid,effort,peer=sid,incoming=k,grant=self.version,deadline=r['until'],materials=received,context=context,delivery=delivery)
    def fresh_delivery(self,k):
        check(word(k),'INVALID')
        table=self.data.setdefault('deliveryIds',{})
        check(k not in table,'DUPLICATE')
        check(len(table)<50000,'CAPACITY')
    def start_local(self,p,model,effort,text,cid='',handoff=None,review=None,attachments=None,delivery='',expected=None,project=None,reference=''):
        check(owner34.room(self),'BUSY');text=safe_text(text)
        self.valid_model(p,model,effort)
        if handoff:
            self.can_send()
            self.valid_model(handoff['provider'],handoff['model'],handoff.get('effort'),True)
            check(self.remote.get('turns',0)>0,'BUDGET')
            handoff=dict(handoff,grant=self.remote['grant'])
        if cid:
            check(cid in self.chats and self.chats[cid]['provider']==p,'NOT_FOUND')
            c=self.chats[cid]
            check(cid not in self.locks and not c['readonly'] and c['native'],'READ_ONLY')
        if expected is not None:check((c['rev'] if cid else 0)==expected,'STALE')
        if delivery or attachments:self.fresh_delivery(delivery)

        received,context=parcels.intake(self,attachments,'本机')
        context=reference+context
        if not cid:
            opts=owner34.scope(project or {})
            c=self.create(p,text[:45],model,effort);c.update(opts)
        if handoff:text='请把下面的任务整理成一条明确、可独立执行的文字委托，交给另一台电脑的助手。只输出委托内容，不要加入对话中的无关资料。\n'+text
        return self.spawn(c,text,model,effort,peer=self.active() if handoff or review else None,handoff=handoff,review=review,materials=received,context=context,delivery=delivery)
    def spawn(self,c,text,model,effort,*,peer=None,incoming=None,grant=None,deadline=None,handoff=None,review=None,materials=None,context='',delivery='',answerTurn=None):
        cid=c['id']
        check(not c.get('needsFolder37'),'FOLDER_MOVED')
        check(not ownership37.token(self,c),'BUSY')
        win=getattr(getattr(self,'core',self),'windows36',None)
        check(cid not in self.locks and not bridge35.handle(self,c) and not (win and (win.token(c) or c.get('native') in win.held)),'BUSY')
        if c.get('native'):
            check(not any(x!=cid and self.chats[x].get('native')==c['native'] and self.chats[x]['provider']==c['provider'] for x in self.locks if x in self.chats),'BUSY')
        title='本机复核' if review else '起草委托' if handoff else '对方发来的任务' if incoming else '本机对话'
        e=self.event('agent',title,'running',way='in' if incoming else 'local',note=text[:4000],pair=peer,chat=cid,model=model,reviewOf=review)
        key=e['id']
        if delivery:
            self.data.setdefault('deliveryIds',{})[delivery]=key
            e.update(delivery=delivery,materials=parcels.manifest(materials or []))
        for f in materials or []:f.update(chat=cid,request=key)
        c.update(isolated37='');c.pop('resume36',None);c.pop('stepResult35',None)
        c.update(model=model,effort=effort,rev=c['rev']+1,updated=now())
        self.locks[cid]=key
        control=owner34.Control(self,c)
        control.prompt316=text if len(text)<=2000 else text[:1999]+'…'
        control.request393=key
        control.answerTurn395=answerTurn
        previous395=c.pop('async395',None)
        cancel=control.cancel
        guarded395=bool(answerTurn and peer)
        j=self.jobs[key]=dict(peer=peer,cancel=cancel,incoming=incoming or guarded395,cid=cid,control=control)
        loop=asyncio.get_running_loop()
        recent=[0.,'',None]
        def publish():
            recent[2]=None
            if self.locks.get(cid)==key and not cancel.is_set():
                recent[0]=loop.time();self.streams[cid]=recent[1];self.changed()
        def buffer(chunk):
            if self.locks.get(cid)!=key or cancel.is_set():return
            if chunk is None:
                if recent[2]:recent[2].cancel()
                recent[1]='';publish();return
            recent[1]=(recent[1]+chunk)[-12000:]
            if not recent[2]:
                recent[2]=loop.call_later(max(0,.20-(loop.time()-recent[0])),publish)
        def progress(chunk):
            loop.call_soon_threadsafe(buffer,chunk)
        def check_live():
            check(not cancel.is_set(),'STOPPED')
            if peer:check(self.link and self.link.session==peer and (getattr(self.link,'trusted',False) or self.link.ready),'REVOKED')
            if incoming or guarded395:
                check(grant==self.version and self.access.get(cid)=='write','REVOKED')
                if hasattr(self.link,'permitted'):check(self.link.permitted(),'REVOKED')
                if not control.turn and not getattr(control,'desktopTurn393',None):check(now()<deadline,'EXPIRED')
        async def work():
            seen=[]
            try:
                check_live()
                if incoming or guarded395:control.deadline37=deadline
                workdir=owner34.work(self,c)
                host=getattr(self,'core',self)
                shared=getattr(getattr(self,'core',self),'shared',None)
                if c.get('native') and c['provider']!='agy' and shared and shared.live:
                    svc,owned=await shared.locate(c['native'])
                    if owned:
                        check((owned.get('turns')or[{}])[-1].get('status')!='inProgress','BUSY')
                        control.shared=svc
                if self.engine is run_turn and c['provider']!='agy' and c.get('native') and not control.shared:
                    path=getattr(host,'sources37',{}).get(c['native'])
                    if path:check(not await asyncio.to_thread(ownership37.watch,path),'ACTIVE_ELSEWHERE')
                # Reuse a shared owner only when it already has this thread. An idle
                # daemon can retain an unrelated thread's writer after unsubscribe.
                # Otherwise codex_turn opens and closes its own per-turn stdio server.
                control.queueProxy394=bool(c['provider']!='agy' and shared and not control.shared and shared.daemon.live)
                paths=owner34.materialize(workdir,self,materials,key) if materials and self.engine is run_turn else ''
                def entered(tid):
                    seen.append(tid)
                    def update():
                        if self.locks.get(cid)==key and not c.get('native'):
                            c['native']=tid;self.save()
                    loop.call_soon_threadsafe(update)
                a=await asyncio.to_thread(self.engine,c['provider'],workdir,text+context+paths,model,effort,c['native'],cancel,entered,**({'progress':progress,'control':control,'origin':control.origin} if self.engine is run_turn else {}))
                check_live()
                check((not c['native'] or c['native']==a['thread']) and a['model']==model,'WRONG_THREAD')
                content=safe_text(a['text'],2000000)
                if control.async395:owner34.decisions395.sync395(c,control.async395)
                c.update(actions=control.actions,interrupted=False,external=False,cancellation='',stopMs36=None)
                c.update(native=a['thread'],last=proof(a),rev=c['rev']+1,updated=now())
                inputs=[turnlog.timed(dict(role='user',text=x),control.inputsAt316[i] if i<len(control.inputsAt316) else None) for i,x in enumerate(control.inputsDone)]
                c['rows']=bounded(c['rows']+[dict(role='user',text=text+('\n附件 · '+'、'.join(f['name'] for f in materials) if materials else ''),at=control.submitted316),*inputs,dict(role='agent',text=content,at=c['updated'])],180000)
                self.finish(key,'done',answer=content,**proof(a))
                if incoming:
                    self.received[incoming].update(state='done',reply=content,chat=cid,**proof(a))
                if handoff:
                    check(handoff['grant']==self.remote.get('grant'),'REVOKED')
                    self.remote_request(handoff['provider'],handoff['model'],handoff.get('effort'),content,handoff.get('chat',''),flow=dict(id=cid,rev=c['rev']))
                if review:self.finish(review,'done',reviewNote='本机复核完成')
            except Exception as ex:
                error=safe_error(ex)
                if seen and not c['native']:c.update(native=seen[-1])
                if previous395 and not control.turn and error not in ('STALE','WRONG_THREAD'):
                    c.pop('answered395',None);c['async395']=previous395
                c.update(interrupted=True,actions=control.actions,cancellation=control.cancellation,stopMs36=getattr(control,'ack37',None))
                if c['readonly']:self.access.pop(cid,None)
                self.finish(key,'interrupted',reason=error)
                if incoming in self.received:self.received[incoming].update(state='refused',reason=error)
                if review:self.finish(review,'done',reviewNote='复核中断')
            finally:
                if recent[2]:recent[2].cancel()
                control.finish()
                hub=getattr(getattr(self,'core',self),'bridge',None)
                active=hub and hub.find(c)
                if active and (control.cancellation=='confirmed' or not c.get('interrupted')):
                    hub.end((bridge35.keyof(c['provider'],active['cwd']),active['tid']),active,'interrupted' if control.cancellation=='confirmed' else 'ended')
                self.streams.pop(cid,None);self.locks.pop(cid,None);self.jobs.pop(key,None);self.save()
        self.save()
        j['task']=asyncio.create_task(work())
        return key
    def cancel(self,k):
        check(k in self.jobs,'NOT_FOUND')
        self.jobs[k]['cancel'].set()
    async def shutdown(self):
        for j in list(self.jobs.values()):j['cancel'].set()
        await self.stop()
        tasks=[j['task']for j in self.jobs.values()]
        if tasks:await asyncio.wait(tasks,timeout=8)
