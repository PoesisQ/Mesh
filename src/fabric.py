"""One authoritative desk, one independent permission set per device."""
import asyncio,contextlib,hashlib,json,secrets,os,base64,re,time,socket,datetime,copy
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import getproxies,proxy_bypass
from ipaddress import ip_address
import aiohttp
from aiohttp import web,WSMsgType
from cryptography.hazmat.primitives.asymmetric import x25519
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from desk import Desk,check,Problem,safe_text,safe_error,now,uid,encode,b64,un64,sha,word
from native import run_turn,route_models,read_codex,read_agy
from desk import item,bounded
from wire import interfaces,address,folder_path,credential,replace_file,read_small,LIMIT
from switchboard import Hub
import transfers,library392,webread311,dsh312,managed316
from collections import OrderedDict
PORT=19840
WEEK=604800
def day():
    return datetime.date.today().toordinal()
def authorized(p):
    return bool(p and not p.get('blocked') and (p.get('permanent') is True or p.get('until',0)>now()))
def taskkey(k):
    check(word(k),'BAD_FILE')
    return 'queue-'+k+'.pack'
def token(d):return 'FAM3-'+base64.urlsafe_b64encode(encode(d)).decode().rstrip('=')
def untoken(t):
    check(isinstance(t,str) and t.startswith('FAM3-') and len(t)<1800,'INVITE')
    x=json.loads(base64.urlsafe_b64decode(t[5:]+'='*((5-len(t))%4)))
    if isinstance(x,dict) and x.get('v')==316:
        managed316.verify(x)
        return x
    check(set(x)=={'key','url','pin'} and word(x['key'],64) and x['url']!=managed316.URL,'INVITE')
    valid_url(x['url'],x['pin'])
    return x
def valid_url(url,pin):
    if url=='folder':check(pin=='','INVITE');return
    v=urlsplit(url)
    check(isinstance(url,str) and len(url)<340 and not (v.username or v.password or v.query or v.fragment or v.path) and v.hostname,'ADDRESS')
    if pin:check(v.scheme=='wss' and word(pin,64) and address(v.hostname) and v.port==PORT,'NOT_PRIVATE')
    elif v.scheme=='ws':check(v.hostname=='127.0.0.1' and v.port and 1024<=v.port<=65535,'ADDRESS')
    else:check(v.scheme=='wss' and (v.port is None or v.port==443),'ADDRESS')
def relay_proxy(url,pin=''):
    """Respect the user's HTTPS proxy only for public relay connections, never for a pinned peer."""
    target=urlsplit(url)
    host=(target.hostname or '').lower().rstrip('.')
    if pin or target.scheme not in ('wss','https') or not host or host.endswith(('.local','.localhost','.lan')):return None
    try:
        if not ip_address(host).is_global:return None
    except ValueError:
        if '.' not in host:return None
    try:
        chosen=getproxies().get('https')
        if not chosen or proxy_bypass(host):return None
        p=urlsplit(chosen)
        if p.scheme in ('http','https') and p.hostname and p.username is None and p.password is None and not (p.query or p.fragment or p.path.strip('/')):
            return chosen
    except (ValueError,OSError):pass
    return None
def wrap(cipher,data,aad):
    iv=secrets.token_bytes(12)
    return b64(iv+cipher.encrypt(iv,encode(data),aad.encode()))
def unwrap(cipher,s,aad):
    blob=un64(s)
    return json.loads(cipher.decrypt(blob[:12],blob[12:],aad.encode()))
def identity():return x25519.X25519PrivateKey.generate().private_bytes_raw().hex()
def setup(name,kind,url='',folder='',pin='',secret='',port=PORT):
    return dict(name=safe_text(name,30),kind=kind,url=url,folder=folder,pin=pin,key=secret or secrets.token_hex(32),
        private=identity(),peers={},port=port)
class Edge(Desk):
    """Only access, peer catalog, receipts and delegation state are per edge."""
    def __init__(self,core,link):
        self.core=core
        for name in ('data','chats','files','timeline','jobs','locks','streams','engines','model_errors','vault','root','lab','engine'):
            setattr(self,name,getattr(core,name))
        self.link=link;self.reset();self.sources={};self.preview=None
        self.until320={}
        p=link.saved()
        if p and not p.get('blocked'):
            self.seen=set(p.get('seen',[]));self.acked=set(p.get('acks',[]))
            self.until320=dict(p.get('until320',{}))
            self.receive=False
            self.received={k:(dict(v,state='interrupted',reason='RESTART') if v['state']=='running' else v)
                         for k,v in p.get('received',{}).items()}
            for task in p.get('outbox',[]):
                k=task['id']
                if task['until']>now():
                    task=dict(task)
                    if task.get('batch'):
                        try:
                            v=json.loads(self.vault.get(taskkey(k)))
                            check(task['batch']==sha(encode(v)),'BAD_FILE')
                            task['attachments']=v
                        except Exception:
                            self.finish(k,'interrupted',reason='BAD_FILE');continue
                    self.out[k]=task;self.finish(k,'queued',pair=link.session)
                else:self.finish(k,'refused',reason='EXPIRED')
        if authorized(p):
            if word(p.get('version')):self.version=p['version']
            self.access={k:v for k,v in p.get('access',{}).items() if k in self.chats}
            self.left=p['left'];self.receive=p['receive'];self.services=p['services']
    def reset(self):
        super().reset()
        self.opened392=OrderedDict()
        self.reads392=set();self.reads311=set();self.reads312=set()
        self.pages398={};self.errors398={}
    def queue_dsh(self,a):
        check(self.link.trusted and not self.link.ready,'OFFLINE')
        c=self.link.saved().get('lastCatalog',{})
        check(c.get('dsh312') and word(c.get('grant')) and c['grant']==a.get('grant'),'REVOKED')
        check(len(self.out)<24,'CAPACITY')
        text=safe_text(a.get('text'))
        key=dsh312.identifier(a['requestId'])
        check(not any(q.get('mail313')==key for q in self.timeline),'DUPLICATE')
        e=self.event('ask','上线后交给 DSH','queued',pair=self.link.session,way='out',note=text[:4000],mail313=key)
        self.out[e['id']]=dict(id=e['id'],until=now()+86400,op='native34',action='dsh312',grant=c['grant'],mail313=key,
            data=dict(mode='run313',source=safe_text(a.get('source'),160),sid=a.get('sid',''),text=text,requestId=key))
        self.save()
        return e['id']
    def queue_for_agent(self,p,model,effort,text,chat='',revision=0):
        check(self.link.trusted and not self.link.ready,'OFFLINE')
        cached=self.link.saved().get('lastCatalog',{})
        check(cached.get('turns') and word(cached.get('grant')),'NO_PAIR')
        options=cached.get('engines',{}).get(p,[])
        check(any(v['id']==model and (effort is None or effort in v.get('efforts',[])) for v in options),'MODEL_UNKNOWN')
        check(not chat or any(v['id']==chat and v['provider']==p and v['rev']==revision for v in cached['chats']),'STALE')
        check(len(self.out)<24,'CAPACITY')
        text=safe_text(text)
        e=self.event('ask','等对方上线后交给助手','queued',pair=self.link.session,way='out',note=text[:4000],model=model)
        self.out[e['id']]=dict(id=e['id'],until=now()+86400,op='ask',provider=p,model=model,effort=effort,chat=chat,rev=revision,grant=cached['grant'],text=text)
        self.save();return e['id']
    def event(self,*args,**kw):
        kw.update(device=self.link.name,peerId=self.link.pub)
        return super().event(*args,**kw)
    def changed(self,send=True):self.core.changed(send)
    def save(self):self.core.save()
    def policy(self,services,turns,receive):
        super().policy(services,turns,receive)
        for cid in self.access:
            if self.access[cid]=='write' and self.chats[cid]['provider'] not in services:self.access[cid]='read'
        self.save()
    def share(self,cid,level):
        check(level=='none' or self.link.permitted(),'REVOKED')
        if library392.role(self) and cid in self.chats:
            self.active()
            check(level in ('read','write','none'),'NOT_FOUND')
            if level=='write':check(library392.level(self,self.chats[cid])=='write','READ_ONLY')
            hidden=library392.denied(self)
            if level=='none':hidden.add(cid)
            else:hidden.discard(cid)
            self.link.saved()['hidden392']=sorted(hidden)
            self.opened392.pop(cid,None)
            if level=='none':
                self.reset_rights()
                for key in self.reads392:
                    r=self.received.get(key)
                    if r:
                        r.clear();r.update(id=key,state='refused',reason='REVOKED')
        super().share(cid,level)
        if level!='write':
            for j in self.jobs.values():
                if j.get('incoming') and j['peer']==self.link.session and j.get('cid')==cid:j['cancel'].set()
    def offline(self,fields,title):
        check(self.link.trusted and fields.get('op') in ('file','note') and len(self.out)<24,'OFFLINE')
        e=self.event(fields['op'],title,'queued',pair=self.link.session,way='out',note=fields.get('text',''))
        self.out[e['id']]=dict(id=e['id'],until=now()+WEEK,grant='',**fields)
        self.save();return e['id']
    def send_note(self,text):
        fields=dict(op='note',text=safe_text(text))
        if not self.link.ready or not self.remote.get('grant'):return self.offline(fields,'待发送消息')
        return self.enqueue(fields,'已发消息')
    def deliver_file(self,name,data):
        if self.link.ready and self.remote.get('grant'):return self.send_file(name,data)
        check(self.link.trusted and len(self.out)<24,'OFFLINE')
        f=self.add_file(name,data,offline=True)
        return self.offline(dict(op='file',file=f['id'],name=f['name'],sha=f['sha'],size=f['size']),f['name'])
    def export(self):
        for k,task in list(self.out.items()):
            if task.get('output') and (task['output'] not in self.access or not any(f['id']==task.get('file') for f in self.chats.get(task['output'],{}).get('outputs',[]))):
                self.out.pop(k);self.finish(k,'stopped',reason='REVOKED')
        transfers.prepare398(self)
        info=library392.prepare(self)
        packet=super().export()
        library392.decorate(self,packet['catalog'],info)
        import storage35
        transfers.export(self,packet)
        packet['catalog']['reading321']=True
        packet['catalog']['supportsRefs398']=True
        packet['catalog']['supportsPulse316']=True
        packet['catalog']['mine316']=library392.mine(self.link)
        if packet['catalog']['mine316'] and hasattr(self.core,'operator317'):
            import pilot317
            packet['catalog']['operator317']=dict(ready=self.core.operator317.available(True))
            teams=getattr(self.core,'teams320',None)
            if teams:
                op=packet['catalog']['operator317']
                if teams.damaged:op['teamIssue320']='TEAM_STORAGE'
                elif not self.core.operator317.cfg.get('share',True):op['teamIssue320']='TEAM_SHARE_OFF'
                elif not teams.prefs['remote']:op['teamIssue320']='TEAM_GROUP_OFF'
                else:op['team320']=True
            packet['catalog']['resume317']=pilot317.resume(self.core,self)
        packet['catalog']['pages310']=True
        if self.errors398:
            packet['catalog']['refErrors398']={k:r for k,(v,r) in self.errors398.items() if v==self.version}
        storage35.outgoing(self,packet)
        # An owner changing or removing an assistant never grants a queued task fresh authority.
        packet['catalog'].update(daily=self.link.saved().get('daily',0),expires=self.link.saved().get('until',0))
        for task in packet['asks']:
            if task['op'] in ('note','file') and task['until']>now():
                task['grant']=self.remote.get('grant')
        packet['asks']=[q for q in packet['asks'] if q.get('grant')]
        packet['catalog'].update(official311=webread311.access(self.link),dsh312=dsh312.access(self.link),pending312=(self.core.dsh312.badge() if dsh312.access(self.link) and hasattr(self.core,'dsh312') else 0),clientVersion311='Windows 3.21.0')
        if hasattr(self.core,'auto') and self.link.permitted():packet['catalog']['webRoutes']=self.core.auto.summary(self.link.pub)
        packet['catalog']['engines']={k:[x for x in v if x['id'] in self.link.saved()['models'].get(k,[])] for k,v in packet['catalog']['engines'].items()}
        packet['catalog']['browse34']=bool(self.link.saved().get('browse34') and self.link.permitted() and self.services)
        return packet
    def prune320(self):
        # Only acknowledgements for short-lived team RPCs can age out.
        # The envelope is already expired and cannot be executed again.
        # Keep the durable stage/launch receipt independently of this ID.
        t=now()
        for k,until in list(self.until320.items()):
            if until<t and k not in self.received:
                self.seen.discard(k)
                self.until320.pop(k,None)
    def accept(self,data):
        import storage35
        if self.until320:self.prune320()
        if isinstance(data.get('asks'),list) and len(data['asks'])<=10 and self.link.permitted() and not (self.core.loading or self.core.probing):
            data=storage35.incoming(self,data)
        else:
            data={**data,'asks':[v for v in data['asks'] if not isinstance(v,dict)or v.get('op')!='slice35']}
        # During cold start, defer valid requests until local model discovery completes.
        if (self.core.loading or self.core.probing) and self.link.permitted() and isinstance(data.get('asks'),list):
            data={**data,'asks':[a for a in data['asks'] if not isinstance(a,dict) or
                a.get('op') not in ('ask','dispatch','model') or a.get('grant')!=self.version]}
        old_cap=self.remote.get('supportsIndex392') if self.remote else 'new'
        if isinstance(data.get('asks'),list) and len(data['asks'])<=10:
            base={**data,'asks':[v for v in data['asks'] if not isinstance(v,dict) or v.get('op')!='part33']}
            super().accept(base)
            transfers.accept(self,data)
        else:super().accept(data)
        self.reads392.intersection_update(self.received)
        self.reads311.intersection_update(self.received);self.reads312.intersection_update(self.received)
        if library392.role(self) and old_cap!=self.remote.get('supportsIndex392'):
            if self.remote.get('supportsIndex392'):library392.unpin(self)
            self.changed()
    def receive_one(self,r,rr):
        if r.get('op') not in ('note','cancel'):check(self.link.permitted(),'REVOKED')
        if r.get('op')=='native34':
            import owner34
            payload=r.get('data')
            if (r.get('action')=='team320' or (r.get('action')=='operator317' and
                    isinstance(payload,dict) and payload.get('cmd')=='team320')):
                if type(r.get('until')) is int and r['until']<=now()+600:
                    self.until320[r['id']]=r['until']
            self.reads392.add(r['id'])
            asyncio.create_task(owner34.remote_native(self,r,rr));return
        if r.get('op')=='web34':
            check(r.get('grant')==self.version and r.get('until',0)>now() and hasattr(self.core,'auto'),'REVOKED')
            self.core.auto.remote(self,r,rr);return
        if r.get('op') in ('ask','model','dispatch'):
            check(r.get('model') in self.link.saved()['models'].get(r.get('provider'),[]),'MODEL_UNKNOWN')
        super().receive_one(r,rr)
class Contact:
    def __init__(self,node,pub,name,boot):
        self.needs_snapshot=False
        self.node=node;self.pub=pub;self.name=name;self.boot=boot;self.form='desktop'
        self.session=uid();self.inv={'until':(1<<53)-1}
        self.state='confirm';self.last=0;self.high=0;self.seq=0;self.sent=0
        self.seen=now();self.remoteTrust=False;self.verified=False;self.dirty=True;self.synced=False
        self.pulse=node.wake
        self.base316=None;self.rx316=None;self.resync316=False
        secret=node.private.exchange(x25519.X25519PublicKey.from_public_bytes(bytes.fromhex(pub)))
        key=hashlib.sha256(secret+node.seed).digest()
        self.code=' '.join(sha(key+b'check').upper()[i:i+4] for i in (0,4,8))
        def cipher(source):return AESGCM(hashlib.sha256(key+bytes.fromhex(source)).digest())
        self.tx=cipher(node.pub);self.rx=cipher(pub)
        self.edge=Edge(node,self)
    def saved(self):return self.node.conf['peers'].get(self.pub)
    @property
    def trusted(self):return bool(self.saved() and not self.saved().get('blocked'))
    @property
    def ready(self):return self.trusted and self.remoteTrust and self.verified and self.node.live and self.online
    @property
    def online(self):return self.last and now()-self.last<self.node.drop
    def permitted(self):return authorized(self.saved())
    def maintain(self):
        p=self.saved()
        if not self.trusted:return
        e=self.edge
        if not authorized(p):
            if p.get('expired') is not True:
                transfers.cleanup(self.node,self.pub)
                library392.clear(e)
                p.update(expired=True,models={},daily=0)
                e.reset_rights();e.services=[];e.access={};e.left=0;e.receive=False;self.node.save()
        elif p.get('daily',0) and day()>p.get('day',0):
            p['day']=day();e.left=p['daily'];self.node.save()
    def remember(self):
        p=self.saved()
        if self.trusted:
            a=self.edge
            outgoing=[]
            for v in a.out.values():
                if v.get('ref398') or not v.get('mail313') and v['op'] not in ('note','file','ask','dispatch','model','pull'):continue
                if v.get('attachments'):
                    if not v.get('batch'):
                        raw=encode(v['attachments'])
                        self.node.vault.put(taskkey(v['id']),raw);v['batch']=sha(raw)
                    outgoing.append({k:y for k,y in v.items() if k!='attachments'})
                else:outgoing.append(v)
            explicit={k:v for k,v in a.access.items() if k not in a.opened392}
            p.update(left=a.left,receive=a.receive,services=a.services,access=explicit,version=a.version,
               outbox=outgoing,acks=sorted(a.acked)[-512:],seen=list(a.seen),until320=dict(a.until320),
               received={k:v for k,v in a.received.items() if k not in a.reads392})
    def clear(self):
        self.needs_snapshot=False
        if self.trusted:
            library392.clear(self.edge)
            self.saved().update(models={},daily=0,permanent=False,until=0,lastCatalog={})
        self.edge.detached(self);self.edge.receive=False;self.synced=False
        self.session=uid();self.dirty=True
    def verify_code(self,code):
        check(not self.trusted and self.verified and self.online and self.code.replace(' ','')==str(code).replace(' ','').upper(),'CODE_MISMATCH')
    def approve(self,code,personal=False):
        self.verify_code(code)
        self.node.conf['peers'][self.pub]=dict(name=self.name,until=now()+86400*30,models={})
        self.edge.reset();self.synced=False
        if personal is True:library392.configure(self.node,self,'mine')
        else:self.node.save()
    def block(self):
        transfers.cleanup(self.node,self.pub)
        self.node.conf['peers'][self.pub]={'blocked':True}
        self.clear();self.node.save()
    def state_view(self):
        state=('offline' if not self.node.live or not self.online else 'blocked' if self.saved() and not self.trusted else
            'confirm' if not self.trusted else 'paired' if self.ready else 'pending')
        a=self.edge
        return dict(id=self.pub,form=self.form,name=(self.saved() or {}).get('name',self.name),state=state,last=self.last,code=self.code if self.verified and not self.trusted else '',
            online=bool(self.online and self.node.live),trusted=self.trusted,peer=a.remote if self.ready else {},
            offline=(self.saved() or {}).get('lastCatalog',{}) if self.trusted and not self.ready else {},
            queued=len(a.out),daily=(self.saved() or {}).get('daily',0),permanent=(self.saved() or {}).get('permanent',False),mine316=library392.mine(self),
            grant=dict(library392=library392.role(a),webRead311=webread311.access(self),dsh312=dsh312.access(self),hidden392=sorted(library392.denied(a)),scope34=(self.saved() or {}).get('scope34',{}),browse34=bool((self.saved()or{}).get('browse34')),services=a.services,turns=a.left,receive=a.receive,access=a.access,models=(self.saved() or {}).get('models',{}),until=(self.saved() or {}).get('until',0)))
    def reduce316(self,body):
        # Only the live fields of an otherwise identical authorized snapshot.
        # A complete replacement of those fields tolerates a missed update.
        data=body['data']
        cat=data['catalog']
        if (not self.edge.remote.get('supportsPulse316') or getattr(self.node,'folder',None) or
                data['asks'] or data['receipts'] or not cat['chats']):
            self.base316=None
            return
        stable=[];pulse=[]
        for row in cat['chats']:
            fixed=dict(row)
            pulse.append([row['id'],row['rev'],fixed.pop('progress316',None),fixed.pop('stream','')])
            stable.append(fixed)
        stamp=(self.boot,sha(encode(dict(data,catalog=dict(cat,chats=stable)))))
        base=self.base316
        if base and base[0]==stamp and now()-base[1]<30 and len(encode(pulse))<512*1024:
            del body['data']
            body.update(pulse316=pulse,grant316=cat['grant'],base316=base[2])
        else:
            self.base316=(stamp,now(),self.seq)
            body['base316']=self.seq
    def apply316(self,d):
        cat=self.edge.remote
        if not (self.rx316 and self.rx316==d.get('base316') and cat.get('grant')==d.get('grant316')):
            self.resync316=True;self.dirty=True;self.node.wake.set()
            return
        updates=d['pulse316']
        check(type(updates)is list and len(updates)==len(cat['chats']) and len(encode(updates))<512*1024,'CATALOG')
        rows=[]
        for row,p in zip(cat['chats'],updates):
            check(isinstance(p,list) and len(p)==4 and p[:2]==[row['id'],row['rev']]
                  and (p[2] is None or isinstance(p[2],dict)) and isinstance(p[3],str),'CATALOG')
            rows.append(dict(row,progress316=p[2],stream=p[3]))
        if rows!=cat['chats']:
            self.edge.remote=dict(cat,chats=rows);self.node.changed(False)
        self.edge.remoteAt=now()
    def packet(self,mode='sync'):
        self.seq+=1
        h=':'.join((self.node.pub,self.pub,self.node.boot,self.boot,str(self.seq)))
        body=dict(t=now(),trusted=self.trusted,type=mode)
        if self.ready and self.resync316:body['resync316']=True
        if self.ready and mode=='sync':
            body['data']=self.edge.export()
            data=body['data']
            # Keep encrypted frames below 32 MiB, even for a full attachment
            # and a large backlog of receipts. The next full sync restores rows.
            if any(q.get('size',0)>12*1024**2 or q.get('attachments') for q in data['asks']):
                while len(data['receipts'])>1 and len(encode(data['receipts']))>640*1024:data['receipts'].pop()
                if len(encode(data['catalog']))>1800*1024:
                    for chat in data['catalog']['chats']:
                        chat.update(rows=bounded(chat['rows'],4096),limited=True,stream='')
            self.reduce316(body)
        return h+'|'+wrap(self.tx,body,h)
    def read(self,raw):
        h,blob=raw.split('|',1)
        src,dst,boot,to,seq=h.split(':')
        check(src==self.pub and dst==self.node.pub and boot==self.boot and to==self.node.boot and seq.isdecimal() and len(seq)<17,'STALE')
        if int(seq)<=self.high:return
        d=unwrap(self.rx,blob,h)
        check(type(d['t']) is int and abs(now()-d['t'])<=self.node.fresh,'STALE')
        self.high=int(seq);self.verified=True
        if d['type']=='bye':
            self.last=0;self.synced=False;self.node.changed(False);return
        first=not self.online or self.remoteTrust!=d['trusted']
        if self.remoteTrust and not d['trusted']:self.clear()
        self.remoteTrust=d['trusted'] is True;self.last=now()
        if first:self.dirty=True;self.node.changed(False);self.node.wake.set()
        if first or (self.ready and d.get('resync316')):
            self.base316=None;self.dirty=True;self.node.wake.set()
        if self.ready and 'pulse316' in d:
            self.maintain()
            self.apply316(d)
        if self.ready and 'data' in d:
            self.maintain()
            self.edge.accept(d['data']);self.synced=True
            self.rx316=d.get('base316');self.resync316=False
            cat=self.edge.remote
            compact=dict(dsh312=cat.get("dsh312",False),grant=cat['grant'],slices35=cat.get('slices35',False),maxTransfer=cat.get('maxTransfer',0),receive=cat.get('receive',False),turns=cat.get('turns',0),engines=cat['engines'],chats=[{k:v.get(k) for k in ('id','rev','title','provider','model','effort')} for v in cat['chats'] if v.get('access')=='write'])
            if self.saved().get('lastCatalog')!=compact:
                self.saved()['lastCatalog']=compact;self.node.save()
            # Only a complete accepted catalog from this peer is evidence
            # of recovery. Announcements, duplicates and deltas are not.
            if self.needs_snapshot:
                self.needs_snapshot=False
                self.node.changed(False)
class Node(Desk):
    def __init__(self,root,*,lab=False,engine=run_turn):
        self.contacts={};self.wake=asyncio.Event();self.live=False;self.alone316=False;self.boot=uid()
        self.conf=None;self.worker=None;self.conn=None;self.runner=None;self.lan=None;self.hub=None
        self.error='';self.lastSend=0;self.lastAnn=0;self.recent={};self.lanDue=0
        self.packet_info=dict(count=0,at=0,code='')
        self.oplock=asyncio.Lock();self.probing=False;self.panels={};self.advert=None;self.nearUntil=0;self.found={};self.disableAdb=None
        super().__init__(root,lab=lab,engine=engine)
        self.conf=self.data.get('network')
        self._queued={v['id'] for s in (self.conf or {}).get('peers',{}).values() for v in s.get('outbox',[]) if v.get('batch')}
    def save(self):
        for c in self.contacts.values():c.remember()
        super().save()
        if hasattr(self,'_queued') and self.conf:
            keep={v['id'] for s in self.conf['peers'].values() for v in s.get('outbox',[]) if v.get('batch')}
            for key in self._queued-keep:
                with contextlib.suppress(OSError):(self.root/taskkey(key)).unlink()
            self._queued=keep
    def changed(self,send=True):
        super().changed(send)
        if send:
            for c in self.contacts.values():c.dirty=True
            self.wake.set()
    async def discover(self):
        if self.probing:return
        self.probing=True
        try:
            await super().discover()
            names=self.data.get('route',[])
            if names:
                try:self.engines['route']=await asyncio.to_thread(route_models,self.root/'discovery/route',names)
                except Exception as e:self.model_errors['route']=safe_error(e)
            for link in self.contacts.values():library392.sync_models(link.edge)
            self.changed()
        finally:self.probing=False
    async def set_route(self,names):
        check(not self.probing,'BUSY')
        if names:
            v=await asyncio.to_thread(route_models,self.root/'discovery/route',names)
            self.engines['route']=v;self.model_errors.pop('route',None)
        else:self.engines.pop('route',None)
        for c in self.contacts.values():
            if 'route' in c.edge.services:
                c.edge.services.remove('route');c.edge.reset_rights()
        self.data['route']=names;self.save()
    def erase(self,table,k):
        check(all(k not in c.edge.access and not any(x.get('file')==k for x in c.edge.out.values()) for c in self.contacts.values()),'BUSY')
        for p in (self.conf or {}).get('peers',{}).values():check(k not in p.get('access',{}),'BUSY')
        super().erase(table,k)
    async def watch_loop(self):
        while True:
            await asyncio.sleep(18)
            for link in list(self.contacts.values()):link.maintain()
            for k,c in list(self.chats.items()):
                if not c.get('watch') or k in self.locks or not (c.get('external') or any(k in link.edge.access and link.ready for link in self.contacts.values())):continue
                try:await self.watch_update(k)
                except Exception:pass
    async def watch_update(self,k):
        c=self.chats.get(k)
        check(c and c.get('watch'),'NOT_FOUND')
        a=c['watch'];p=c['provider']
        work=self.root/'discovery'/p
        import history37
        if p=='agy' and history37.present(a.get('cwd')):work=Path(a['cwd'])
        check(k not in self.locks,'BUSY')
        old=c['rev']
        found=None
        if p=='agy':
            if not c.get('model'):
                import native
                def read_with_model():
                    with native.Pipe('agy',work,origin=a.get('origin')or 'cli') as pipe:
                        cfg,lines=native.load_ag(pipe,work,a['id'])
                    opts=native.acp_options(cfg)
                    mid=opts.get('model')or(cfg.get('models')or{}).get('currentModelId')
                    level=opts.get('thought_level')
                    if mid and level and not mid.endswith('-'+level):mid+='-'+level
                    return mid,lines
                found,result=await asyncio.to_thread(read_with_model)
            else:result=await asyncio.to_thread(read_agy,work,a['id'],a.get('origin')or 'cli')
        else:
            from native import inspect_thread
            if getattr(self,'shared',None) and self.shared.live and await self.shared.control(a['id'],'inspect'):return True
            t=await asyncio.to_thread(inspect_thread,work,a['id'])
            result=t['rows'];found=t.get('model')
            if old==c['rev']:
                import ownership37
                c['external']=t['active']
                if k not in self.locks:
                    import decisions395
                    if decisions395.sync395(c,t.get('async395')):self.save()
                ownership37.track(self,c,t)
        check(old==c['rev'] and k not in self.locks,'STALE')
        import turnlog
        rows=turnlog.hydrate(bounded([item(x) for x in result]),c['rows'])
        check(c.get('watch')==a and rows,'STALE')
        if c['rows']!=rows and [(r['role'],r['text']) for r in rows]==[(r['role'],r['text']) for r in c['rows']]:
            c['rows']=rows;self.save()
        if c['rows']!=rows or (found and not c.get('model')):
            if found and not c.get('model'):c['model']=found
            c.update(rows=rows,rev=c['rev']+1,updated=now());self.save()
        return True
    def snapshot(self):
        m=super().inspect()
        m['managed316']=bool(self.conf and self.conf.get('managed'))
        pending=sum(1 for c in self.contacts.values() if c.needs_snapshot and c.ready)
        m.update(name=self.conf['name'] if self.conf else '我的电脑',kind=self.conf['kind'] if self.conf else '',
                 live=self.live,fault=self.error or ('PACKET' if pending else ''),packetInfo320=dict(self.packet_info,pending=pending),
                 selfId=getattr(self,'pub',''),contacts=[c.state_view() for c in self.contacts.values()],
                 route=self.data.get('route',[]),room=self.room[:8].upper() if self.conf and hasattr(self,'room') else '',
                 endpoint=self.conf.get('url','') if self.conf else '',pin=bool(self.conf and self.conf.get('pin')),usb=bool(self.disableAdb))
        return m
    def invitations(self):
        check(self.live and self.conf,'OFFLINE')
        conf=self.conf
        check(not conf.get('managed'),'INVITE_FAILED')
        join=token(dict(key=conf['key'],url=conf['url'],pin=conf['pin']))
        if self.hub:
            url='ws://127.0.0.1:'+str(conf['port'])
        elif conf['kind']!='folder' and not conf['pin']:url=conf['url']
        else:url=''
        phone='http'+url[2:]+'/#'+token(dict(key=conf['key'],url=url,pin='')) if url else ''
        return dict(join=join,phone=phone)
    def grant(self,addr,models,turns,receive,hours=24,daily=False,project=None,browse=False):
        import owner34
        scope=owner34.scope(project or {})
        c=self.contacts[addr]
        check(c.ready and type(models)is dict and type(hours)is int and 0<=hours<=8760 and type(daily)is bool,'BUDGET')
        for p,ids in models.items():
            check(type(ids)is list and ids,'MODEL_UNKNOWN')
            for mid in ids:self.valid_model(p,mid,None)
        if library392.role(c.edge):
            check(type(turns) is int and 0<=turns<=owner34.UNMETERED and type(receive) is bool and (not models or turns>0),'BUDGET')
            library392.clear(c.edge)
        c.edge.policy(list(models),turns,receive)
        transfers.cleanup(self,c.pub)
        c.saved().update(scope34=scope,browse34=bool(models and browse is True),models=models,until=now()+hours*3600 if hours else 0,permanent=hours==0,
            expired=False,daily=turns if daily and models else 0,day=day())
        self.save()

    async def start(self,conf):
        check(not self.worker,'ALREADY')
        kind=conf['kind'];check(kind in ('host','local','folder','web','join'),'INVITE')
        self.conf=conf;self.seed=bytes.fromhex(conf['key']);self.room=sha(self.seed+b'room')
        self.private=x25519.X25519PrivateKey.from_private_bytes(bytes.fromhex(conf['private']))
        self.pub=self.private.public_key().public_bytes_raw().hex()
        self.intro=AESGCM(hashlib.sha256(self.seed+b'welcome').digest())
        self.boot=uid();self.lastAnn=0;self.alone316=False;self.error='';self.recent={};self.contacts={}
        for addr,who in conf['peers'].items():
            if not who.get('blocked'):
                c=Contact(self,addr,who['name'],uid());c.seen=0;self.contacts[addr]=c
        for c in self.contacts.values():c.maintain()
        self.drop=65 if kind=='folder' else 18
        self.fresh=300 if kind=='folder' else 120
        self.folder=None
        try:
            if kind=='folder':
                self.folder=await asyncio.to_thread(folder_path,conf['folder'])
                check(not self.folder.is_relative_to(self.root) and not self.root.is_relative_to(self.folder),'FOLDER')
                conf.update(url='folder',pin='')
            if kind in ('host','local'):
                self.hub=Hub();self.runner=web.AppRunner(self.hub.app(),access_log=None,shutdown_timeout=.5)
                await self.runner.setup()
                self.dial='ws://127.0.0.1:'+str(conf['port'])
                await web.TCPSite(self.runner,'127.0.0.1',conf['port']).start()
                if kind=='host':
                    host=conf['ip']
                    check(host in [x['ip']for x in await asyncio.to_thread(interfaces)],'NOT_PRIVATE')
                    if 'cert' not in conf:
                        import ssl
                        sslctx,pin,pem,priv=credential(self.root,host,True)
                        conf.update(url='wss://'+host+':'+str(PORT),pin=pin,cert=pem,certkey=priv)
                    else:
                        import ssl,tempfile
                        sslctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
                        with tempfile.TemporaryDirectory(dir=self.root) as tmp:
                            crt=Path(tmp)/'leaf';key=Path(tmp)/'key'
                            crt.write_text(conf['cert'],'ascii');key.write_text(conf['certkey'],'ascii')
                            sslctx.load_cert_chain(str(crt),str(key))
                    self.lan=web.TCPSite(self.runner,host,PORT,ssl_context=sslctx)
                    await self.lan.start();self.lanDue=now()+25
                else:conf.update(url=self.dial,pin='')
            else:self.dial=conf['url']
            valid_url(conf['url'],conf['pin'])
            self.data['network']=conf;self.save()
            self.worker=asyncio.create_task(self.serve())
        except BaseException:
            if self.runner:await self.runner.cleanup()
            self.runner=self.hub=self.lan=None
            self.conf=self.data.get('network')
            raise
    async def configure(self,kind,name,invite='',url='',folder='',ip='',port=PORT):
        async with self.oplock:
            check(not self.jobs and not self.panels,'BUSY')
            if kind=='join':
                x=untoken(invite.strip())
                conf=setup(name,'folder' if x['url']=='folder' else 'join',url=x['url'],pin=x['pin'],secret=x['key'],folder=folder)
                if x.get('v')==316:
                    await managed316.redeem(conf,x)
            else:
                if kind=='web':
                    url=url.strip().rstrip('/')
                    if url.startswith('https://'):url='wss://'+url[8:]
                    valid_url(url,'');check(url!=managed316.URL and (url.startswith('wss://') or self.lab),'ADDRESS')
                conf=setup(name,kind,url=url,folder=folder,port=port);conf['ip']=ip
            prev=copy.deepcopy(self.conf)
            check(not self.jobs and not self.panels,'BUSY')
            await self.leave()
            try:
                await self.start(conf)
                transfers.cleanup(self,all_items=True)
                self.data.pop('reserved',None);self.save()
            except Exception:
                if prev:
                    with contextlib.suppress(Exception):await self.start(prev)
                raise
    def provision(self):
        # The server receives only the room selector, never the invitation or private key.
        if self.conf:key=self.conf['key']
        else:
            if 'reserved' not in self.data:self.data['reserved']=secrets.token_hex(32);self.save()
            key=self.data['reserved']
        return {'room':sha(bytes.fromhex(key)+b'room')}
    async def relocate(self,url,name):
        url=url.strip().rstrip('/')
        if url.startswith('https://'):url='wss://'+url[8:]
        valid_url(url,'');check(url!=managed316.URL and (url.startswith('wss://') or self.lab),'ADDRESS')
        async with self.oplock:
            check(not self.jobs and not self.panels,'BUSY')
            saved=self.conf;key=self.provision()['room']
            if saved:check(not saved.get('url')==url,'ALREADY')
            # Establish an actual relay socket before switching away from an existing network.
            try:
                async with aiohttp.ClientSession(trust_env=False,timeout=aiohttp.ClientTimeout(total=24)) as client:
                    async with client.get('http'+url[2:]+'/ready',proxy=relay_proxy(url),allow_redirects=False) as probe:
                        check(probe.status==200 and (await probe.json()).get('fam')==298,'NOT_RELAY')
                    async with asyncio.timeout(25):
                        async with client.ws_connect(url+'/mesh/'+key+'/'+secrets.token_hex(32),proxy=relay_proxy(url),compress=0) as ws:
                            check(not ws.closed,'NOT_RELAY')
            except Exception as e:raise Problem('NOT_RELAY') from e
            check(not self.jobs and not self.panels,'BUSY')
            await self.leave()
            old=copy.deepcopy(self.conf)
            if old:
                conf={k:copy.deepcopy(old[k]) for k in ('private','key','peers','name','port')}
                conf.update(kind='web',url=url,folder='',pin='')
            else:conf=setup(name,'web',url=url,secret=self.data['reserved'])
            try:
                await self.start(conf)
                async with asyncio.timeout(30):
                    while not self.live:await asyncio.sleep(.2)
            except BaseException:
                await self.leave()
                if old:await self.start(old)
                else:self.conf=None;self.data.pop('network',None);self.save()
                raise Problem('NOT_RELAY')
            self.data.pop('reserved',None);self.save()
            return True
    def panel(self,owner,targets,material):
        from panel import Round
        check(not self.panels,'BUSY')
        r=Round(self,owner,targets,material)
        self.panels[r.id]=r
        r.task=asyncio.create_task(r.run());return r.id
    async def leave(self,forget=False):
        if self.advert:self.advert.cancel();self.advert=None
        for panel in list(self.panels.values()):
            panel.cancel();panel.task.cancel()
            with contextlib.suppress(Exception,asyncio.CancelledError):await panel.task
        if self.disableAdb:
            with contextlib.suppress(Exception):await asyncio.to_thread(self.disableAdb)
            self.disableAdb=None
        if self.worker:
            if self.live:
                for c in list(self.contacts.values()):
                    if c.online:
                        with contextlib.suppress(Exception):await asyncio.wait_for(self.send(c.pub,c.packet('bye')),1)
            self.worker.cancel()
            with contextlib.suppress(asyncio.CancelledError,Exception):await self.worker
            self.worker=None
        if self.runner:await self.runner.cleanup()
        self.runner=self.hub=self.lan=self.conn=None
        self.live=False;self.save()
        old=self.contacts;self.contacts={}
        for c in old.values():
            c.edge.detached(c)
        if forget:transfers.cleanup(self,all_items=True)
        if forget:self.data.pop('network',None);self.data.pop('reserved',None);self.conf=None
        self.save()
    async def shutdown(self):
        await self.leave();await super().shutdown()
    def receive_frame(self,source,raw):
        check(word(source,64) and source!=self.pub,'SOURCE')
        if raw.startswith('!'):
            check(len(raw)<1500,'BAD_PACKET')
            msg=unwrap(self.intro,raw[1:],source)
            check(abs(now()-msg['t'])<self.fresh and word(msg['boot']),'STALE')
            name=safe_text(msg['name'],30);boot=msg['boot']
            c=self.contacts.get(source)
            if not c:
                check(len(self.contacts)<20,'CAPACITY')
                c=self.contacts[source]=Contact(self,source,name,boot)
                self.lastAnn=0;self.wake.set()
            elif c.boot!=boot:
                if msg['t']<getattr(c,'introduced',0) or c.online and msg['t']<c.last:return
                library392.unpin(c.edge)
                c.base316=c.rx316=None;c.resync316=False
                c.boot=boot;c.high=0;c.last=0;c.remoteTrust=False;c.verified=False;c.synced=False;c.edge.remote={}
                c.dirty=True;self.wake.set()
            c.introduced=msg['t'];c.seen=now();c.form='mobile' if msg.get('form')=='mobile' else 'desktop'
            if c.trusted and c.saved()['name']!=name:
                c.saved()['name']=name;c.name=name;self.save()
            if not c.online:c.dirty=True;self.wake.set()
        elif source in self.contacts:self.contacts[source].read(raw)
    async def send(self,to,raw):
        if self.folder:
            dest='all' if to=='*' else to
            p=self.folder/('fm-'+self.room[:10]+'-'+self.pub+'-'+dest+'.bin')
            await asyncio.to_thread(replace_file,p,raw.encode('ascii'))
        else:await self.conn.send_str(to+'|'+raw)
    def packet_failed(self,source,exc):
        # Keep an in-memory counter, never the packet, sender or message.
        self.packet_info.update(count=self.packet_info['count']+1,at=now(),code=safe_error(exc))
        c=self.contacts.get(source)
        if not c or not c.trusted or c.needs_snapshot:return
        c.needs_snapshot=True
        c.resync316=True
        c.dirty=True
        self.wake.set()
        self.changed(False)
    async def receive_ws(self):
        async for msg in self.conn:
            if msg.type!=WSMsgType.TEXT:break
            addr=None
            try:
                if self.conf.get('managed') and msg.data.startswith('@'):
                    if msg.data in ('@wake','@alone'):
                        self.alone316=msg.data=='@alone';self.lastAnn=0;self.wake.set()
                    continue
                addr,raw=msg.data.split('|',1)
                self.receive_frame(addr,raw)
            except Exception as exc:self.packet_failed(addr,exc)
    async def scan(self):
        def collect():
            out=[]
            for target in ('all',self.pub):
                for file in self.folder.glob('fm-'+self.room[:10]+'-*-'+target+'.bin'):
                    s=file.name.split('-')
                    if len(s)!=4 or not word(s[2],64) or s[2]==self.pub:continue
                    st=file.stat();stamp=(st.st_mtime_ns,st.st_size)
                    if self.recent.get(file)==stamp:continue
                    if len(out)>=42:break
                    out.append((file,s[2],stamp))
            return out
        for path,src,stamp in await asyncio.to_thread(collect):
            try:
                raw=await asyncio.to_thread(read_small,path,1600 if path.name.endswith('-all.bin') else LIMIT)
                self.receive_frame(src,raw.decode('ascii'))
                self.recent[path]=stamp
            except Exception as exc:self.packet_failed(src,exc);self.recent[path]=stamp

    async def loop(self):
        self.live=True;self.error='';self.lastAnn=0
        for c in self.contacts.values():
            c.dirty=True;c.base316=None;c.resync316=c.needs_snapshot or bool(c.rx316)
        self.changed()
        while True:
            self.wake.clear()
            if self.lan and now()>=self.lanDue:
                try:addrs=await asyncio.to_thread(interfaces)
                except Exception:addrs=[]
                if self.conf['ip'] not in [x['ip']for x in addrs]:
                    await self.lan.stop();self.lan=None;self.error='NOT_PRIVATE'
                    for g in list(self.hub.rooms.values()):
                        for ws in list(g.values()):await ws.close()
                    raise Problem('NOT_PRIVATE')
                self.lanDue=now()+25
            if self.folder:await self.scan()
            interval=20 if self.folder else 5
            if not self.alone316 and now()-self.lastAnn>=interval:
                announce=wrap(self.intro,dict(name=self.conf['name'],boot=self.boot,t=now()),self.pub)
                await self.send('*','!'+announce);self.lastAnn=now()
            transfers.cleanup(self)
            for c in list(self.contacts.values()):
                transfers.expire(c.edge)
                if not c.trusted and now()-c.seen>self.fresh and not c.online:
                    self.contacts.pop(c.pub,None);continue
                for k,v in list(c.edge.out.items()):
                    if v['until']<=now():
                        c.edge.out.pop(k);c.edge.flows.pop(k,None);c.edge.finish(k,'interrupted',reason='EXPIRED');self.save()
                c.maintain()
                if not self.alone316 and (c.dirty or now()-c.sent>=interval):
                    full=c.dirty or not c.synced or c.edge.out or c.edge.received or not c.online or now()-getattr(c,'full',0)>=60
                    if c.online or now()-c.seen<self.fresh:
                        c.dirty=False
                        await self.send(c.pub,c.packet('sync' if full else 'ping'))
                        c.sent=now()
                        if full:c.full=now()
            try:await asyncio.wait_for(self.wake.wait(),.5 if self.folder else 1)
            except asyncio.TimeoutError:pass
            if not self.folder:await asyncio.sleep(.012)
    async def serve(self):
        delay=.25
        while True:
            try:
                if self.folder:await self.loop()
                else:
                    async with aiohttp.ClientSession(trust_env=False,timeout=aiohttp.ClientTimeout(total=15)) as session:
                        ssl=aiohttp.Fingerprint(bytes.fromhex(self.conf['pin'])) if self.conf['pin'] and not self.hub else True
                        url=self.dial+'/mesh/'+self.room+'/'+self.pub
                        managed=self.conf.get('managed')
                        connect=(managed316.socket(session,self.conf,self.pub,ssl=ssl,max_msg_size=LIMIT,heartbeat=20)
                                 if managed else session.ws_connect(url,ssl=ssl,proxy=relay_proxy(self.dial,self.conf['pin']),max_msg_size=LIMIT,heartbeat=10,compress=0))
                        async with connect as ws:
                            self.alone316=bool(managed and (await managed316.hello(ws)).get('alone'))
                            self.conn=ws;delay=.35
                            if managed and managed.get('remove'):
                                for remote in managed['remove'][:]:
                                    with contextlib.suppress(Exception):
                                        await managed316.request(self,'remove',other=remote)
                                        managed['remove'].remove(remote);self.save()
                            tasks=[asyncio.create_task(coro())for coro in (self.loop,self.receive_ws)]
                            try:
                                done,_=await asyncio.wait(tasks,return_when=asyncio.FIRST_COMPLETED)
                                for task in done:task.result()
                            finally:
                                for t in tasks:t.cancel()
                                await asyncio.gather(*tasks,return_exceptions=True)
                            if managed and ws.close_code==4001:raise Problem('DUPLICATE316')
                            if managed and ws.close_code in (4003,4029):
                                raise Problem('PAIR_REMOVED' if ws.close_code==4003 else 'COMMUNITY_BUSY')
                        self.error='WAIT_LINK'
            except aiohttp.WSServerHandshakeError as e:
                self.error=('COMMUNITY_BUSY' if e.status==429 else 'PAIR_REMOVED' if e.status==403 else 'WAIT_LINK') if self.conf.get('managed') else 'WAIT_LINK'
            except Exception as e:
                self.error=safe_error(e) if isinstance(e,Problem) else 'PIN_FAILED' if isinstance(e,aiohttp.ServerFingerprintMismatch) else 'WAIT_LINK'
            finally:
                self.live=False;self.changed(False)
            if self.error in ('PAIR_REMOVED','DUPLICATE316'):return
            if self.conf.get('managed'):
                if self.error=='COMMUNITY_BUSY':delay=90
                await asyncio.sleep(delay+secrets.randbelow(900)/1000);delay=min(120,delay*2)
            else:
                await asyncio.sleep(delay+secrets.randbelow(200)/1000);delay=min(15,delay*2)

