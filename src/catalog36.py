"""Local catalogue. No transcript or persisted copy until a conversation is opened."""
import asyncio, datetime, os, tomllib, contextlib, hashlib, json
from pathlib import Path
import native, bridge35,history37,ownership37,projects394
from native import check, Problem

def stamp(value):
    if isinstance(value,(int,float)):return int(value)
    try:return int(datetime.datetime.fromisoformat(value).timestamp())
    except Exception:return 0

def key(row):
    return hashlib.sha256((row['origin']+'|'+row['id']).encode()).hexdigest()[:32]

def roots():
    cfg=bridge35.global_path('codex').with_name('config.toml')
    if not cfg.is_file():return []
    with cfg.open('rb') as f:items=tomllib.load(f).get('projects',{})
    return [x for x,item in items.items() if isinstance(item,dict) and item.get('trust_level')=='trusted' and Path(x).is_absolute()]

def pages(work,origin):
    if origin!='codex':return native.agy_chats(work,origin)
    out=[]
    with native.Pipe('codex',work) as q:
        for archive in (False,True):
            # State DB cwd follows desktop moves. Rolled logs may retain a prior cwd.
            # Keep full disk discovery for any ids not known to the state DB.
            state={};opts=dict(limit=100,archived=archive,modelProviders=[])
            if not archive:
                with contextlib.suppress(Problem):
                    cursors=set()
                    while True:
                        current=q.call('thread/list',dict(opts,useStateDbOnly=True),timeout=30)
                        for row in current['data']:state[row['id']]=row
                        cur=current.get('nextCursor')
                        if not cur or cur in cursors:break
                        cursors.add(cur);opts['cursor']=cur
                opts.pop('cursor',None)
            seen=set();added=set()
            def add(x):
                if x.get('id') in added:return
                if not native.permitted_id(x.get('id')):return
                added.add(x['id'])
                latest=state.get(x['id'])or{}
                if latest.get('cwd'):x=dict(x,cwd=latest['cwd'])
                src=ownership37.source(x)
                event=ownership37.probe(src,None if x.get("updatedAt",0)>datetime.datetime.now().timestamp()-86400 else 1048576) if not archive else None
                out.append(dict(source37=src,isolated37=event[1]if event and event[0]=='task_started'else '',id=x['id'],origin=origin,cwd=x.get('cwd')or'',archived=archive,
                    name=(x.get('name')or x.get('preview')or x['id'])[:90],updated=x.get('updatedAt'),
                    status=(x.get('status')or{}).get('type',''),providerId=x.get('modelProvider')))
            
            while True:
                data=q.call('thread/list',opts,timeout=45)
                for x in data['data']:add(x)
                cursor=data.get('nextCursor')
                if not cursor or cursor in seen:break
                seen.add(cursor);opts['cursor']=cursor
            for x in state.values():add(x)
    return projects394.decorate(out)

class Index:
    def __init__(self,n):
        self.n=n;self.groups={};self.roots=[];self.errors={};self.running=False;self.lock=asyncio.Lock()
        self.scanlock=asyncio.Lock();self.seen={};self.version=0
    async def scan(self):
        async with self.scanlock:
            self.running=True
            async def one(origin):
                try:
                    data=await asyncio.to_thread(roots) if origin=='folders' else await asyncio.to_thread(pages,self.n.root/'discovery'/origin,origin)
                    if origin=='folders':self.roots=data
                    else:
                        self.groups[origin]=data
                        if origin=='codex' and hasattr(self.n,'sources37'):
                            for r in data:
                                if r.get('source37'):self.n.sources37[r['id']]=r['source37']
                    self.errors.pop(origin,None)
                except Exception as e:self.errors[origin]=str(e) if isinstance(e,Problem) else type(e).__name__
            try:await asyncio.gather(*(one(o) for o in ['folders','codex','cli','desktop']))
            finally:
                self.running=False;self.version+=1
                for contact in self.n.contacts.values():
                    if contact.ready and (contact.saved() or {}).get('library392'):
                        contact.dirty=True;self.n.wake.set()
    async def loop(self):
        while True:
            await self.scan()
            await asyncio.sleep(26)
    def list(self):
        n=self.n;items={};projects={}
        def folder(path):
            path=history37.norm(path)
            if not path:return ''
            ident=os.path.normcase(path)
            projects.setdefault(ident,dict(path=path,name=Path(path).name or path,count=0,active=0))
            return ident
        for path in self.roots:folder(path)
        known={(c.get('agy','cli') if c['provider']=='agy' else 'codex',c.get('native')):c for c in n.chats.values() if c.get('native') and not c.get('readonly')}
        for p,origins in [('codex',('codex',)),('agy',('desktop','cli'))]:
            rows=[dict(r) for origin in origins for r in self.groups.get(origin,[])]
            if p=='codex':
                for tid,raw in n.shared.daemon.busy.items():
                    existing=next((r for r in rows if r['id']==tid),None)
                    if existing:existing['active']=True
                    else:rows.append(dict(raw))
            for r in bridge35.listing(n,p,rows):
                ident=key(r)
                if ident in items:continue
                c=known.get((r['origin'],r['id']))
                r['provider']=p
                if not r.get('cwd') and c:r['cwd']=c.get('cwd')
                shown=history37.place(n,r.get('cwd'))
                logical=r.get('group394','')
                group=''
                if not r.get('archived'):
                    if logical:
                        group='project-'+logical
                        projects.setdefault(group,dict(group394=logical,name=r['name394'],roots=r['roots394'],path=r['roots394'][0],count=0,active=0))
                    else:group=folder(shown)
                if n.windows36.token(dict(provider=p,native=r['id'],agy=r['origin'])):r['active']=True
                active=bool(r.get('active') or (not c and r.get('isolated37')) or r.get('status')=='active' or c and (c['id'] in n.locks or c.get('external') or c.get('isolated37')))
                if group:
                    projects[group]['count']+=1
                    if active:projects[group]['active']+=1
                items[ident]=r
                r['_view']=dict(key=ident,p=p,origin=r['origin'],title=' '.join(r['name'].split()),path=shown,original395=history37.norm(r.get("cwd")),group394=logical,project=r.get("name394") or Path(shown).name,
                    active=active,cid=c['id'] if c else '',at=stamp(r.get('updated')),archived=bool(r.get('archived')))
        self.seen=items
        linked={os.path.normcase(path) for v in projects.values() for path in v.get('roots',[])}
        visible=[v for k,v in projects.items() if k not in linked or v['count']]
        return dict(loading=self.running,version=self.version,errors=self.errors,projects=visible,
            rows=sorted([r['_view'] for r in items.values()],key=lambda r:(not r['active'],r['archived'],-r['at'])))
    async def open(self,ident):
        async with self.lock:
            n=self.n;self.list()
            row=self.seen.get(ident);check(row,'STALE')
            r=dict(row);v=r.pop('_view')
            if v['cid']:
                old=n.chats[v['cid']]
                if old.get('needsFolder37') and history37.present(history37.place(n,old.get('cwd'))):
                    history37.bind(old,old.get('cwd'),history37.place(n,old.get('cwd')));n.save()
                if old.get('watch') and not old.get('rows') and v['cid'] not in n.locks:await self.history(v['cid'])
                return v['cid']
            p=r['provider'];cwd=Path(r.get('cwd') or '')
            valid=history37.present(r.get('cwd'))
            signal=n.bridge.find(dict(provider=p,cwd=str(cwd),native=r['id'],agy=r['origin']))
            if signal or n.windows36.token(dict(provider=p,native=r['id'],agy=r['origin'])):
                if p=='codex' and r.get('providerId') not in ('openai',None,''):p='route'
                c=n.create(p,r['name'],'',None)
                c.update(native=r['id'],attached=True,external=bool(signal),needsFolder37=not valid,cwd=str(cwd.resolve()) if valid else r.get('cwd',''),agy=r['origin'] if p=='agy' else 'cli',
                         watch={k:r.get(k) for k in ('cwd','origin','id')})
                ownership37.track(n,c,r)
                n.save()
                task=asyncio.create_task(self.history(c['id']))
                n.bridge.refresh.add(task);task.add_done_callback(n.bridge.refresh.discard)
                return c['id']
            n.sources[ident]=r
            try:
                preview=await n.read_old(ident)
                return n.import_preview(preview['token'],attach=True)
            finally:n.sources.pop(ident,None)
    async def history(self,cid):
        with contextlib.suppress(Exception):
            await self.n.watch_update(cid)
