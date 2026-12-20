"""Owner quotas are optional. Frame size is a transport characteristic only."""
import shutil
from native import check
from wire import uid,sha,word,now,encode,b64,un64
import json,hashlib,contextlib
MAX=(1<<53)-1
M=1024**2
def prefs(n,a=None):
    p=n.data.get('files35',dict(single=0,total=0,items=0))
    if a is not None:
        p={k:a[k] for k in ('single','total','items')}
        check(all(type(x)is int and 0<=x<=MAX for x in p.values()),'INVALID')
        n.data['files35']=p;n.save()
    return p
def single(n):
    return min(MAX,prefs(n)['single']*M or MAX)
def reserve(n,size,count=1,largest=None,exclude=None):
    p=prefs(n)
    check(size>=0 and (size if largest is None else largest)<=single(n),'FILE_LIMIT')
    if p['items'] or p['total']:
        files=[v for v in [*n.files.values(),*n.data.get('partial33',{}).values()] if v.get('id')!=exclude]
        check(not p['items'] or len(files)+count<=p['items'],'DISK_BUDGET')
        check(not p['total'] or sum(x['size']for x in files)+size<=p['total']*M,'DISK_BUDGET')
    check(shutil.disk_usage(n.root).free>size+28*count,'DISK_BUDGET')
def storage(n,size,files=()):
    if files:check(max(f['size']for f in files)<=single(n),'FILE_LIMIT')
    check(shutil.disk_usage(n.root).free>size+28,'DISK_BUDGET')
    if prefs(n)['total']:
        check(sum(x.stat().st_size for x in n.root.iterdir() if x.is_file())+size<=prefs(n)['total']*M,'DISK_BUDGET')
def chunked(n,info,content):
    import transfers
    if len(content)<=16*M:
        n.vault.put(info['id']+'.blob',content);return
    info['count']=0
    try:
        for i in range(0,len(content),transfers.BLOCK):
            n.vault.put(transfers.name(info['id'],info['count']),content[i:i+transfers.BLOCK])
            info['count']+=1
    except BaseException:
        transfers.clean(n.root,info);raise

# An authenticated delivery envelope travels in independently verified slices.
# Reassembly never makes remote text executable. It re-enters normal authorization.
B=2*M
def outgoing(edge,packet):
    packet['catalog']['slices35']=True
    for i,q in enumerate(packet['asks']):
        if not q.get('attachments') or sum(f['size'] for f in q['attachments'])<14*M:continue
        if not edge.remote.get('slices35'):
            if sum(f['size']for f in q['attachments'])>16*M:
                edge.out.pop(q['id'],None);edge.finish(q['id'],'refused',reason='NEED_UPGRADE')
                packet['asks'].pop(i);edge.save()
            break
        k=q['id']
        if not hasattr(edge,'parts35'):edge.parts35={}
        for prev in list(edge.parts35):
            if prev not in edge.out:edge.parts35.pop(prev)
        if k not in edge.parts35:
            data=encode(q);edge.parts35={k:(data,sha(data))}
        data,digest=edge.parts35[k]
        last=edge.receipts35.get(k,0) if hasattr(edge,'receipts35') else 0
        part=data[last*B:(last+1)*B]
        packet['asks'][i]=dict(id=k,op='slice35',grant=q['grant'],until=q['until'],size=len(data),sha=digest,offset=last,body=b64(part),partHash=sha(part))
        break
def incoming(edge,data):
    if not hasattr(edge,'assembly35'):edge.assembly35={};edge.receipts35={}
    for k in list(edge.assembly35):
        v=edge.assembly35[k]
        if v['until']<=now() or edge.version!=v['grant'] or k in data['acks']:
            edge.assembly35.pop(k)
            if edge.received.get(k,{}).get('state')=='slicing':edge.received.pop(k,None)
    for r in data['receipts']:
        k=r.get('id')
        if not word(k):continue
        if k not in edge.out:
            edge.receipts35.pop(k,None);getattr(edge,'parts35',{}).pop(k,None)
        elif r.get('state')=='slicing' and k in getattr(edge,'parts35',{}):
            x=r.get('offset')
            if type(x)is int and 0<=x*B<len(edge.parts35[k][0]) and x<=edge.receipts35.get(k,0)+1:
                if x!=edge.receipts35.get(k,0):edge.receipts35[k]=x;edge.changed()
    asks=[]
    for q in data['asks']:
        if not isinstance(q,dict) or q.get('op')!='slice35':
            asks.append(q);continue
        k=q.get('id')
        if not word(k) or k in edge.seen:continue
        try:
            check(edge.receive and edge.link.permitted() and q['grant']==edge.version,'REVOKED')
            check(now()<q['until']<=now()+604800+300 and type(q['size'])is int and 0<q['size']<=MAX and word(q['sha'],64),'INVALID')
            if k not in edge.assembly35:
                storage(edge,q['size'])
                check(len(edge.assembly35)<4,'CAPACITY')
                edge.assembly35[k]=dict(grant=q['grant'],until=q['until'],sha=q['sha'],size=q['size'],offset=0,raw=bytearray())
            buf=edge.assembly35[k]
            check(all(buf[x]==q[x]for x in ('grant','size','until','sha')),'BAD_FILE')
            if q['offset']==buf['offset']:
                part=un64(q['body'])
                check(len(part)==min(B,buf['size']-len(buf['raw'])) and sha(part)==q['partHash'],'BAD_FILE')
                buf['raw'].extend(part);buf['offset']+=1
            if len(buf['raw'])==buf['size']:
                check(sha(buf['raw'])==buf['sha'],'BAD_FILE')
                msg=json.loads(buf['raw'])
                check(msg.get('op') in ('dispatch','web34') and all(msg[x]==q[x]for x in ('grant','id','until')),'BAD_FILE')
                edge.assembly35.pop(k);edge.received.pop(k,None)
                asks.append(msg)
            else:
                edge.received[k]=dict(id=k,state='slicing',offset=buf['offset']);edge.changed()
        except Exception as err:
            from desk import safe_error
            edge.assembly35.pop(k,None);edge.seen.add(k)
            edge.received[k]=dict(id=k,state='refused',reason=safe_error(err));edge.save()
    return {**data,'asks':asks}
