"""Resumable device-to-device transfer. The relay only handles bounded encrypted frames."""
from hashlib import sha256
from contextlib import suppress
from wire import now,uid,word,b64,un64,sha,check,FILE_MAX
from desk import file_label,safe_error
BLOCK=2*1024*1024
PHONE398=512*1024
def unit398(edge):
    cap=edge.remote.get('block398')
    return cap if type(cap) is int and cap in (PHONE398,BLOCK) else 0

def prepare398(edge):
    # Negotiate the on-wire size independently of encrypted storage block size.
    unit=unit398(edge)
    if not unit:return
    for t in edge.out.values():
        if (t.get('op')=='file' and not t.get('offset') and not t.get('ref398') and t.get('file')
            and 'unit398' not in t and t['size']>unit):
            t.update(chunked=True,offset=0,unit398=unit)

import storage35
MAX=storage35.MAX
def name(key,idx):
    check(word(key) and type(idx)is int and 0<=idx*BLOCK<MAX,'BAD_FILE')
    return key+'-'+str(idx)+'.part33'
def clean(root,f):
    for i in range(f['count']):
        with suppress(OSError):(root/name(f['id'],i)).unlink()
def pieces(desk,f):
    for i in range(f['count']):yield desk.vault.get(name(f['id'],i))
def capacity(desk,size):
    storage35.reserve(desk,size)
def cleanup(n,who=None,all_items=False):
    pending=n.data.get('partial33',{})
    for k,f in list(pending.items()):
        if all_items or who==f['peerId'] or f['until']<=now():
            clean(n.root,f);del pending[k]
def can_deliver(edge,size):
    c=edge.link
    check(type(size)is int and FILE_MAX<size<=MAX,'FILE_LIMIT')
    check(c.trusted and len(edge.out)<24,'CAPACITY')
    cap=edge.remote if c.ready and edge.remote else c.saved().get('lastCatalog',{})
    check(type(cap.get('maxTransfer')) is int and cap['maxTransfer']>=size,'DESKTOP_ONLY')
    check(cap.get('receive') and word(cap.get('grant')),'NO_RECEIVE')
    return cap['grant']
def enqueue(edge,f,grant):
    check(edge.link.trusted and edge.link.edge is edge and edge.core.contacts.get(edge.link.pub) is edge.link,'OFFLINE')
    check(len(edge.out)<24,'CAPACITY')
    e=edge.event('file',f['name'],'waiting' if edge.link.ready else 'queued',pair=edge.link.session,
                 way='out',asset=f['id'],progress=0,total=f['size'])
    edge.out[e['id']]=dict(id=e['id'],op='file',grant=grant if edge.link.ready else '',until=now()+604800,file=f['id'],
                        sha=f['sha'],name=f['name'],size=f['size'],chunked=True,offset=0)
    edge.save();return e['id']
async def upload(edge,title,length,reader):
    grant=can_deliver(edge,length)
    capacity(edge,length)
    f=dict(id=uid(),name=file_label(title),size=length,device=edge.link.name,peerId=edge.link.pub,
           direction='out',pair=edge.link.session,at=now(),count=0)
    digest=sha256();to_read=length
    try:
        while to_read:
            block=await reader.readexactly(min(to_read,BLOCK));digest.update(block)
            edge.vault.put(name(f['id'],f['count']),block);f['count']+=1;to_read-=len(block)
        f['sha']=digest.hexdigest();capacity(edge,length)
        edge.files[f['id']]=f
        return enqueue(edge,f,grant)
    except BaseException:
        edge.files.pop(f['id'],None);clean(edge.root,f)
        for k,t in list(edge.out.items()):
            if t.get('file')==f['id']:edge.out.pop(k)
        raise
def export(edge,packet):
    packet['catalog']['maxTransfer']=storage35.single(edge)
    packet['catalog']['block398']=BLOCK
    if len(packet['asks'])>=10 or any(x['op']=='file' or x.get('attachments') for x in packet['asks']):return
    for task in list(edge.out.values()):
        if not task.get('chunked'):continue
        k=task['id']
        # Offline direct files have no live grant. Bind once when the same
        # paired device first accepts transfer, before splitting into part33.
        # Never renew a revoked grant or a conversation/agent capability.
        if task.get('grant')=='' and task.get('op')=='file' and not task.get('ref398') and not task.get('output'):
            if (not edge.link.ready or task['until']<=now() or task.get('offset')!=0
                or not word(edge.remote.get('grant')) or not edge.remote.get('receive')):continue
            limit=edge.remote.get('maxTransfer')
            if type(limit)is not int or limit<task['size']:
                edge.out.pop(k);edge.finish(k,'refused',reason='FILE_LIMIT');edge.save();return
            task['grant']=edge.remote['grant']
            edge.save()
        # A catalogue refresh is not a request to resend a frame already in flight.
        import time
        stamp=(k,task['offset'],edge.version,edge.remote.get('grant'),edge.remote.get('receive'))
        cache=getattr(edge,'_sent398',None)
        if cache and cache[0]==stamp and time.monotonic()-cache[1]<12:return
        edge._sent398=(stamp,time.monotonic())
        if task.get('ref398'):
            import references398
            wire=references398.packet(edge,task)
            if wire:packet['asks'].append(wire)
            return
        if not edge.remote.get('grant'):return
        if task['grant']!=edge.remote['grant'] or not edge.remote.get('receive'):
            # A final receipt may be in flight after a restart. Reconcile with the
            # receiver using metadata only, without reauthorizing unsent bytes.
            packet['asks'].append(dict(task,op='part33',body='',statusOnly=True));return
        if not edge.remote.get('maxTransfer'):
            edge.out.pop(k);edge.finish(k,'refused',reason='DESKTOP_ONLY');edge.save();return
        try:
            unit=task.get('unit398',BLOCK)
            start=unit*task['offset']
            if task['size']<=FILE_MAX:
                part=edge.vault.get(task['file']+'.blob')[start:start+unit]
            else:
                block,at=divmod(start,BLOCK)
                part=edge.vault.get(name(task['file'],block))[at:at+unit]
            packet['asks'].append(dict(task,op='part33',body=b64(part),partHash=sha(part)))
        except Exception:
            edge.out.pop(k);edge.finish(k,'refused',reason='BAD_FILE');edge.save()
        return
def receive(edge,q):
    k=q['id'];partial=edge.data.setdefault('partial33',{})
    if k in edge.seen:return
    check(len(edge.seen)<100000 and len(edge.received)<512,'CAPACITY')
    reply=dict(id=k)
    owner=edge.link.pub
    if k in partial and partial[k]['peerId']!=owner:return
    try:
        check(edge.link.permitted() and q.get('grant')==edge.version and edge.receive and not q.get('statusOnly'),'REVOKED')
        check(type(q.get('until')) is int and now()<q['until']<=now()+604800+300,'EXPIRED')
        size,idx=q['size'],q['offset']
        threshold=BLOCK if q.get('unit398')==BLOCK else FILE_MAX
        check(word(q['sha'],64) and type(size)is int and threshold<size<=storage35.single(edge) and type(idx)is int and 0<=idx*BLOCK<size,'BAD_FILE')
        label=file_label(q['name'])
        f=partial.get(k)
        if not f:
            capacity(edge,size)
            check(sum(v['peerId']==owner for v in partial.values())<4,'CAPACITY')
            f=partial[k]=dict(id=uid(),name=label,sha=q['sha'],size=size,peerId=owner,device=edge.link.name,
                count=0,at=now(),direction='in',pair=edge.link.session,until=q['until'],grant=q['grant'])
        check((f['name'],f['sha'],f['size'],f['grant'])==(label,q['sha'],size,q['grant']),'BAD_FILE')
        if idx==f['count']:
            data=un64(q['body'])
            check(len(data)==min(BLOCK,size-idx*BLOCK) and sha(data)==q.get('partHash'),'BAD_FILE')
            edge.vault.put(name(f['id'],idx),data);f['count']+=1
        if f['count']*BLOCK<size:reply.update(state='more',offset=f['count'])
        else:
            digest=sha256()
            for b in pieces(edge,f):digest.update(b)
            check(digest.hexdigest()==f['sha'],'BAD_FILE')
            f.pop('grant');f.pop('until');partial.pop(k)
            edge.files[f['id']]=f
            edge.event('file','已收到 '+label,way='in',pair=edge.link.session,asset=f['id'])
            reply.update(state='done',hash=f['sha'])
    except Exception as err:
        if k in partial:clean(edge.root,partial.pop(k))
        reply.update(state='refused',reason=safe_error(err))
    if reply['state']!='more':edge.seen.add(k)
    edge.received[k]=reply;edge.save()
def accept(edge,data):
    pending=edge.data.get('partial33',{})
    for k in data['acks']:
        if word(k) and k in pending and pending[k]['peerId']==edge.link.pub:
            clean(edge.root,pending.pop(k));edge.seen.add(k);edge.save()
    for r in data['receipts']:
        if not isinstance(r,dict) or r.get('state')!='more' or not word(r.get('id')):continue
        k=r['id'];q=edge.out.get(k);idx=r.get('offset')
        unit=q.get('unit398',BLOCK) if q else BLOCK
        if q and q.get('chunked') and type(idx)is int and 0<=idx*unit<q['size'] and idx<=q['offset']+1:
            if idx!=q['offset']:
                q['offset']=idx;edge.finish(k,'waiting',progress=idx*unit);edge.save()
        elif not q and k not in edge.acked:edge.acked.add(k);edge.save()
    for r in data['asks']:
        if isinstance(r,dict) and r.get('op')=='part33' and word(r.get('id')):receive(edge,r)
def expire(edge):
    for k,reply in list(edge.received.items()):
        if reply.get('state')=='more' and k not in edge.data.get('partial33',{}):
            edge.seen.add(k);reply.update(state='refused',reason='EXPIRED');edge.save()
