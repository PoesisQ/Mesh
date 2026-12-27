"""Resolve a team seat on the device which actually owns the conversation.

Public choices contain opaque references and fingerprints, never local paths,
browser profiles, account data or an executable model request.
"""
from pathlib import Path

import dispatch318
import dsh312
import library392
import owner34
import review397
import webread311
from native import check, Problem
from team_intent320 import APPS, WEB, NATIVE, KEYS, compact
from wire import encode, sha


def digest(*fields):
    return sha(encode(fields))[:32]


def view(app, ref, title, pin, new=False, project='', **extras):
    return dict(app=app, ref=ref, title=title[:120], project=project[:64],
                pin=digest('seat',app,ref,pin), new=new, **extras)


def personal(node, peer, grant=None):
    if not peer:return None
    link=node.contacts.get(peer)
    check(library392.mine(link) and (grant is None or link.edge.version==grant),'REVOKED')
    return link


def can_native(link, c):
    if c.get('readonly') or not c.get('native') or c.get('needsFolder37') or not c.get('model'):return False
    if not link:return True
    e=link.edge
    return (c['id'] not in library392.denied(e) and c['provider'] in e.services and
            e.access.get(c['id'],library392.level(e,c))=='write' and
            c['model'] in (link.saved().get('models') or {}).get(c['provider'],[]))


def native_view(c):
    app='Antigravity' if c['provider']=='agy' else 'Codex'
    pin=[c['native'],c['provider'],c.get('agy',''),c.get('cwd',''),c['model'],c.get('effort')]
    return view(app,'n:'+c['id'],c['title'],pin,project=Path(c.get('cwd') or '').name, model=c['model'])


def web_view(r,new=False):
    site=r['site']
    label='新对话' if new else r.get('title') or site
    return view(site,('f:' if new else 'w:')+r['id'],label,
                [r['profile'],r['url'],r['epoch']],new)


def can_web(auto,r,link):
    if not r or not r.get('enabled'):return False
    if not r.get('newOnly397') and auto.route(r['url']) is not r:return False
    return not link or webread311.access(link) and link.pub in auto.readers316(r)


def dsh_view(key,label,s=None):
    ident=s['id'] if s else ''
    return view('DSH',('d:' if s else 's:')+digest(key,ident),
                s['title'] if s else '新对话',[key,ident,(s or {}).get('cwd','')],
                not s,project=label)


def old_claim(node, ref):
    disp=getattr(node,'dispatch318',None)
    if not disp:return False
    for j in disp.heads():
        if j['phase'] in dispatch318.FINAL:continue
        rule=disp.rules.get(j['rule']) or {}
        if ref in ('n:'+j['cid'],'w:'+rule.get('route','')):return True
    for row in node.auto.jobs.rows.values():
        cfg=row.get('review397') or {}
        if not cfg or row.get('filed') or row.get('end397') or row.get('next397') or row['phase']=='closed':continue
        if ref in ('n:'+cfg.get('chat',''),'w:'+row.get('auto','')):return True
    if ref.startswith('d:'):
        import rounds313
        for v in node.dsh312.runs313.rows.values():
            if v['state'] in rounds313.LIVE and 'd:'+digest(v['source'],v['sid'])==ref:return True
    return False


def available_model(n,app,link):
    p=KEYS[app]
    engines=n.engines.get(p,[])
    if link:
        allowed=(link.saved().get('models') or {}).get(p,())
        engines=[x for x in engines if p in link.edge.services and x['id'] in allowed]
    if not engines:return None
    m=engines[0]
    return view(app,'a:'+p,'新对话',[m['id'],m.get('default')],True,model=m['id'])


class Endpoints:
    def __init__(self,node):
        self.n=node

    async def choices(self,app,peer='',include=True):
        check(app in APPS,'INVALID')
        n=self.n
        link=personal(n,peer)
        if app in NATIVE:
            items=[]
            new=available_model(n,app,link)
            if new:items.append(new)
            if include:
                linked=set()
                for c in n.chats.values():
                    if can_native(link,c) and (c['provider']=='agy')==(app=='Antigravity'):
                        row=native_view(c)
                        linked.add(row['ref'])
                        items.append(row)
                index=getattr(n,'index36',None)
                if index and (not link or link.saved().get('browse34')):
                    for r in (library392.index(n) if not link else library392.entries(link.edge)):
                        if r['cid'] or r['archived'] or (r['p']=='agy')!=(app=='Antigravity'):continue
                        item=index.seen.get(r['key'])
                        if not item:continue
                        p='route' if r['p']=='codex' and item.get('providerId') not in ('openai',None,'') else r['p']
                        if link and p not in link.edge.services:continue
                        row=view(app,'i:'+r['key'],r['title'],[item['id'],item.get('origin'),item.get('cwd')],project=r['project'])
                        if row['ref'] not in linked:items.append(row)
            return items
        if app in WEB:
            routes=[r for r in n.auto.routes.values() if r['site']==app and can_web(n.auto,r,link)]
            by_profile={}
            for r in routes:
                key=(r['profile'],review397.home(app,r['url']))
                if key not in by_profile or r.get('newOnly397'):by_profile[key]=r
            items=[web_view(r,True) for r in by_profile.values()]
            if len(items)>1:
                for row,r in zip(items,by_profile.values()):
                    row['project']='沿用 '+(r.get('title') or app)[:56]
            if include:items.extend(web_view(r) for r in routes if not r.get('newOnly397'))
            return items
        check(not link or dsh312.access(link),'REVOKED')
        m=n.dsh312
        src=await m.command(dict(mode='sources'))
        items=[]
        for d in src['sources']:
            key=d['key']
            items.append(dsh_view(key,d['label']))
            if include:
                try:rows=(await m.command(dict(mode='list',source=key)))['items']
                except Problem:
                    if len(src['sources'])==1:raise
                    continue
                items.extend(dsh_view(key,d['label'],r) for r in rows)
        return items

    async def resolve(self,spec,peer,valid):
        """Address by exact host + provider + pinned ref, or a unique literal name."""
        app=spec['app']
        ref=spec.get('ref','')
        query=compact(spec.get('match',''))
        if ref.startswith(('w:','f:')):
            route=self.n.auto.routes.get(ref[2:])
            check(route and route['site']==app and can_web(self.n.auto,route,personal(self.n,peer)),'REVOKED')
            check(not route.get('newOnly397') or ref.startswith('f:'),'REVOKED')
            items=[web_view(route,ref.startswith('f:'))]
        elif ref.startswith('n:'):
            c=self.n.chats.get(ref[2:])
            check(c and can_native(personal(self.n,peer),c),'REVOKED')
            items=[native_view(c)]
        else:
            items=await self.choices(app,peer,include=bool(query or ref and not ref.startswith(('a:','s:'))))
        valid()
        if ref:
            match=[r for r in items if r['ref']==ref and r['app']==app]
            check(match,'REVOKED')
        elif query:
            rows=[r for r in items if not r['new']]
            match=([r for r in rows if compact(r['title'])==query] or
                   [r for r in rows if query in compact(r['title']) or query==compact(r['project'])])
            check(match,'TEAM_TITLE')
        else:
            match=[r for r in items if r['new']]
            check(match,'TEAM_UNAVAILABLE')
        check(len(match)==1,'TEAM_AMBIGUOUS')
        r=match[0]
        check(not spec.get('pin') or spec['pin']==r['pin'],'TEAM_CHANGED')
        if r['ref'].startswith('i:'):
            valid()
            cid=await self.n.index36.open(r['ref'][2:])
            valid()
            c=self.n.chats.get(cid)
            check(c and can_native(personal(self.n,peer),c),'REVOKED')
            r=native_view(c)
            check(r['app']==app,'STALE')
        return r

    async def dsh_address(self,ref,valid):
        m=self.n.dsh312
        if not m.cache:await m.command(dict(mode='sources'))
        for key,info in m.cache.items():
            if ref=='s:'+digest(key,''):return key,'',info[0]
            if not ref.startswith('d:'):continue
            rows=await m.command(dict(mode='list',source=key))
            valid()
            for item in rows['items']:
                if ref=='d:'+digest(key,item['id']):return key,item['id'],info[0]
        raise Problem('DSH_GONE')
