"""Per-paired-device, revocable access to the owner's native conversation index."""
import hashlib
from pathlib import Path
from desk import check,encode,bounded
from owner34 import UNMETERED

def role(edge):
    saved=edge.link.saved() or {}
    return saved.get('library392','') if edge.link.permitted() else ''

def mine(link):
    p=link.saved() if link and link.trusted and link.permitted() else None
    return bool(p and p.get('mine316') is True and p.get('library392')=='control' and not any((p.get('scope34') or {}).values()))

def unpin(edge):
    # Only derived permissions are transient. Explicit shares remain independent.
    for cid in edge.opened392:edge.access.pop(cid,None)
    edge.opened392.clear()

def clear(edge):
    unpin(edge)
    p=edge.link.saved()
    if p:
        p.pop('library392',None)
        p.pop('mine316',None)
        p.pop('dsh312',None)
        p.pop('webRead311',None)
        if hasattr(getattr(edge.core,'auto',None),'reader311'):edge.core.auto.reader311.revoke(edge.link)
        p.pop('hidden392',None)
        p['browse34']=False
    # In-flight native previews/history must not survive a downgrade.
    for k,r in list(edge.received.items()):
        if r.get('state')=='done' and 'reply' in r and k in edge.reads392:
            r.clear();r.update(id=k,state='refused',reason='REVOKED')
    edge.reads392.clear()
    edge.pages398.clear();edge.errors398.clear()
    if p and 'lastCatalog' in p and not edge.link.permitted():p['lastCatalog']={}

def sync_models(edge):
    if role(edge)!='control':return
    providers=('codex','agy','route') if mine(edge.link) else ('codex','agy')
    models={k:[m['id'] for m in edge.engines.get(k,[])] for k in providers if edge.engines.get(k)}
    edge.services=list(models)
    edge.link.saved()['models']=models
    for cid in edge.opened392:
        if cid in edge.chats:edge.access[cid]=level(edge,edge.chats[cid])

def configure(node,c,mode):
    check(c.trusted and mode in ('read','control','shared','mine'),'INVALID')
    e=c.edge
    if mode=='shared' and not role(e):return True
    personal=mode=='mine'
    hidden=denied(e)
    writers={k for k,v in e.access.items() if v=='write' and k not in e.opened392}
    if personal:mode='control'
    e.reset_rights()
    clear(e)
    e.services=[];e.left=UNMETERED if mode=='control' else 0
    for cid in list(e.access):e.access[cid]='read'
    p=c.saved()
    p.update(library392='' if mode=='shared' else mode,models={},daily=0,scope34={},
             browse34=mode=='control',expired=False,until=0,permanent=True)
    if personal:
        p.update(mine316=True,webRead311=True,dsh312=True)
        e.receive=True
    if hidden and mode!='shared':
        p['hidden392']=sorted(hidden)
        for cid in hidden:e.access.pop(cid,None)
    sync_models(e)
    if personal:
        for cid in writers-hidden:
            if cid in e.chats:e.access[cid]=level(e,e.chats[cid])
    e.event('access','已设为我的设备' if personal else {'control':'已开放对话与助手','read':'已开放对话阅读','shared':'仅保留逐段共享'}[mode])
    node.save()
    return True

def level(edge,c):
    return 'write' if (role(edge)=='control' and c.get('native') and not c.get('readonly') and c['provider'] in edge.services) else 'read'

def local_key(cid):
    return hashlib.sha256(('local:'+cid).encode()).hexdigest()[:32]

def denied(edge):
    return set((edge.link.saved() or {}).get('hidden392',()))

def focus(edge,cid):
    check(role(edge) and cid in edge.chats and cid not in denied(edge),'REVOKED')
    if cid not in edge.access or cid in edge.opened392:
        edge.access[cid]=level(edge,edge.chats[cid])
        edge.opened392[cid]=True
        edge.opened392.move_to_end(cid)

def index(node):
    idx=node.index36
    # Reuse the desktop resolver. Never send cwd, thread IDs, transcripts or local filenames here.
    tag=(idx.version,len(node.chats))
    if getattr(idx,'tag392',None)!=tag:
        idx.rows392=idx.list()['rows'];idx.tag392=tag
    items=[];linked=set()
    for v in idx.rows392:
        cid=v['cid'];c=node.chats.get(cid)
        if cid and not c:continue
        if c:linked.add(cid)
        items.append(dict(key=v['key'],cid=cid,p=c['provider'] if c else v['p'],origin=v['origin'],
            project=(v.get('project') or Path(v['path']).name)[:60],work394=Path(v['path']).name[:60],title=v['title'][:100],archived=v['archived'],
            active=bool(cid in node.locks or c.get('external')) if c else v['active'],
            at=max(v['at'],c.get('updated',0) if c else 0)))
    for cid,c in node.chats.items():
        if cid in linked:continue
        items.append(dict(key=local_key(cid),cid=cid,p=c['provider'],origin=c.get('agy','') if c['provider']=='agy' else 'codex',
            project=Path(c.get('cwd') or '').name[:60],title=c['title'][:100],archived=False,
            active=bool(cid in node.locks or c.get('external')),at=c.get('updated',0)))
    return sorted(items,key=lambda v:(not v['active'],v['archived'],-v['at']))

def entries(edge):
    hidden=denied(edge)
    return [v for v in index(edge.core) if v['cid'] not in hidden]

def page(edge,start=0,all_rows=None):
    check(role(edge),'REVOKED')
    check(type(start)is int and start>=0,'INVALID')
    rows=entries(edge) if all_rows is None else all_rows
    end=min(start+600,len(rows))
    idx=edge.core.index36
    return dict(mode=role(edge),rows=rows[start:end],total=len(rows),more=end if end<len(rows) else 0,
                loading=not idx.version and idx.running,errors=list(idx.errors),version=idx.version)

def prepare(edge):
    if not role(edge):return None
    if role(edge)=='control':
        # Start observing active native conversations on personal devices before
        # the user opens one. Explicit shares, exclusions and reader pins win.
        if mine(edge.link):
            hidden=denied(edge)
            active=[cid for cid,c in edge.chats.items() if cid not in hidden and (c.get('external') or cid in edge.locks)]
            for cid in active[-6:]:
                if cid not in edge.access:
                    focus(edge,cid)
                    edge.opened392.move_to_end(cid,last=False)
        for cid,c in list(edge.chats.items()):
            q=c.get('async395')
            if q and q.get('id')!=c.get('answered395') and cid not in denied(edge) and level(edge,c)=='write':
                focus(edge,cid)
        for cid,key in list(edge.locks.items()):
            ctl=(edge.jobs.get(key)or{}).get('control')
            if ctl and getattr(ctl,'waiting',None) and cid in edge.chats and cid not in denied(edge) and level(edge,edge.chats[cid])=='write':
                focus(edge,cid)
    rows=entries(edge)
    # Older phones have no native index renderer. Expose real linked conversations
    # only, with bounded history. Never advertise an empty placeholder conversation.
    if edge.remote and not edge.remote.get('supportsIndex392'):
        for v in rows:
            if v['cid']:focus(edge,v['cid'])
        return None
    return page(edge,all_rows=rows)

def decorate(edge,catalog,info):
    catalog['supportsIndex392']=True
    if info is not None:catalog['index392']=info
    if not role(edge):return
    cards=catalog['chats']
    import references398
    for card in cards:
        if references398.allowed(edge,card['id']):card['direct398']=True
    # Preserve the active conversation's full window. Other messages can be opened
    # from history. Keep compatibility with the transport's 3 MiB catalogue envelope.
    if info is not None:
        selected=set(list(edge.opened392)[-4:])
        cards[:]=[c for c in cards if c['id'] not in edge.opened392 or c['id'] in selected or c['running']
                  or c['execution'].get('external') or c['execution'].get('inbox395')]
    if len(encode(catalog))>1900000:
        limit=max(128,400000//max(1,len(cards)))
        for c in cards:
            compact=bounded(c['rows'],limit)
            if c.get('progress316'):
                p=c['progress316']
                c['progress316']=dict(p,steps=p.get('steps',[])[-2:])
            c.update(limited=c['limited'] or c['rows']!=compact,rows=compact,stream=c['stream'][-limit:])
    if len(encode(catalog))>2750000 and info is not None:
        while len(encode(catalog))>2750000:
            discard=next((c for c in cards if c['id'] in edge.opened392 and c['id']!=next(reversed(edge.opened392),None)),None)
            if not discard:break
            cards.remove(discard)

async def fetch(edge,action,data,valid):
    check(role(edge),'REVOKED')
    if action=='index392':return page(edge,data.get('start',0))
    key=data.get('key')
    check(isinstance(key,str) and len(key)==32,'INVALID')
    record=next((v for v in entries(edge) if v['key']==key),None)
    check(record,'STALE')
    cid=record['cid']
    if not cid or (key!=local_key(cid) and not edge.chats[cid].get('rows')):
        cid=await edge.core.index36.open(key)
    valid()
    focus(edge,cid)
    return dict(cid=cid)
