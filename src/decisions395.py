"""Answer native server requests on their original pipe. No response goes into chat text."""
from threading import RLock
import time,json
from wire import uid
from native import check,Problem

INPUT='item/tool/requestUserInput'
ACP='session/request_permission'
PERM='item/permissions/requestApproval'
FILE='item/fileChange/requestApproval'
EXEC='item/commandExecution/requestApproval'
MCP='mcpServer/elicitation/request'
METHODS={INPUT,ACP,PERM,FILE,EXEC,MCP,'execCommandApproval','applyPatchApproval'}

def preview(method,p):
    def dump(x):return json.dumps(x,ensure_ascii=False,indent=2) if not isinstance(x,str) else x
    if method==INPUT:
        return dict(kind='questions',questions=p['questions'],summary='等待你回答',blocking=p.get('isBlocking',True))
    if method==MCP:
        schema=p.get('requestedSchema') or {}
        fields=[]
        for k,spec in schema.get('properties',{}).items():
            if spec.get('type') not in ('string','number','boolean','integer'):continue
            opts=spec.get('enum') or ([True,False]if spec.get('type')=='boolean' else [])
            fields.append(dict(id=k,question=spec.get('title') or k,header=spec.get('description') or '',isSecret=spec.get('format')=='password',
                 optional=k not in schema.get('required',[]),options=[dict(label=str(v),description='')for v in opts]))
        return dict(kind='form',summary=str(p.get('serverName',''))+' · '+str(p.get('message','')),questions=fields,url=p.get('url',''),
                    unsupported=bool(len(fields)!=len(schema.get('properties',{}))))
    item=p.get('toolCall') or {}
    detail=[]
    for value in [p.get('command'),item.get('title'),p.get('reason'),p.get('cwd'),p.get('grantRoot'),
                  p.get('permissions'),p.get('additionalPermissions'),p.get('networkApprovalContext'),item.get('locations'),item.get('rawInput')]:
        if value and dump(value)not in detail:detail.append(dump(value))
    if p.get('fileChanges'):detail.extend(list(p['fileChanges']))
    cap='修改文件' if method in (FILE,'applyPatchApproval') else '申请权限' if method in (PERM,ACP) else '执行命令'
    data=dict(kind='permission',title=cap,summary='\n'.join(detail)or cap)
    if method==ACP:
        data.update(options=[dict(label=x.get('name') or x.get('kind'),kind=x.get('kind'),value=x['optionId'])for x in p.get('options',[])])
    if method==EXEC and p.get('availableDecisions'):
        data['decisions']=[v for v in p['availableDecisions'] if isinstance(v,str)]
    return data

def result(method,p,reply):
    allow=reply.get('allow') is True
    if method==INPUT:
        if reply.get('skip')is True:return dict(answers={})
        answers=reply.get('answers')
        check(type(answers)is list and len(answers)==len(p['questions']),'INVALID')
        check(all(type(a)is str and a.strip()for a in answers),'INVALID')
        return dict(answers={q['id']:dict(answers=[a]) for q,a in zip(p['questions'],answers)})
    if method==MCP:
        if not allow:return dict(action='decline',content=None)
        fields=preview(method,p);check(not fields['unsupported'],'INVALID')
        if p.get('mode')=='url':return dict(action='accept',content=None)
        schema=p.get('requestedSchema')or {}
        values=reply.get('answers',[]);check(len(fields['questions'])==len(values),'INVALID')
        body={}
        for q,v in zip(fields['questions'],values):
            k=q['id'];spec=schema['properties'][k]
            if not v and q.get('optional'):continue
            check(isinstance(v,str)and v.strip(),'INVALID')
            kind=spec.get('type')
            if kind=='boolean':
                check(v in ['True','False'],'INVALID')
                v=v=='True'
            if kind in ('integer','number'):
                import math
                try:v=int(v) if kind=='integer' else float(v)
                except (ValueError,OverflowError):raise Problem('INVALID')
                check(math.isfinite(v)and spec.get('minimum',v)<=v<=spec.get('maximum',v),'INVALID')
            if 'enum'in spec:check(v in spec['enum'],'INVALID')
            body[k]=v
        return dict(action='accept',content=body)
    if method==ACP:
        choice=next((v for v in p.get('options',[]) if (v.get('optionId')==reply.get('option') if 'option'in reply else allow and v.get('kind')=='allow_once')),None)
        if 'option'in reply:check(choice,'INVALID')
        return dict(outcome=dict(outcome='selected',optionId=choice['optionId']) if choice else dict(outcome='cancelled'))
    check(type(reply.get('allow'))is bool,'INVALID')
    if method==PERM:return dict(permissions=p.get('permissions',{})if allow else {},scope='turn')
    if method in ('execCommandApproval','applyPatchApproval'):return dict(decision='approved' if allow else 'denied')
    decision='accept' if allow else 'decline'
    if method==EXEC and p.get('availableDecisions'):
        if not allow and decision not in p['availableDecisions']:decision='cancel'
        check(decision in p['availableDecisions'],'INVALID')
    return dict(decision=decision)

def enabled(edge,cid):
    import library392
    return (edge.link.ready and library392.role(edge)=='control' and cid not in library392.denied(edge)
            and edge.access.get(cid)=='write' and edge.chats[cid]['provider'] in edge.services)

class Inbox:
    def __init__(self,ctl):
        self.ctl=ctl
        self.lock=RLock()
        self.pending={}
    def add(self,pipe,m):
        method=m['method'];p=m.get('params') or {}
        # Do not handle a request observed on another thread of a shared server.
        expected=getattr(self.ctl,'thread',None)or self.ctl.c.get('native')
        target=p.get('threadId')or p.get('sessionId')
        if expected and target and expected!=target:return False
        if p.get('turnId') and self.ctl.turn and method!=ACP and p['turnId']!=self.ctl.turn:return False
        if method not in (INPUT,MCP) and self.ctl.mode=='owner':
            try:
                answer=result(method,p,dict(allow=True))
                if method!=ACP or answer['outcome']['outcome']=='selected':
                    pipe.send(dict(id=m['id'],result=answer));return True
            except Problem:pass
        with self.lock:
            rpc=(id(pipe),m['id'])
            if rpc in self.pending:return True
            item=preview(method,p)
            item.update(id=uid(),method=method)
            self.pending[rpc]=dict(item=item,params=p,answer=None)
        self.ctl.notify()
        return True
    def waiting(self):
        with self.lock:
            if self.ctl.is_set() or self.ctl.closed:return
            return next((e['item']for e in self.pending.values()if e['answer']is None),None)
    def answer(self,reply):
        with self.lock:
            check(not self.ctl.is_set() and not self.ctl.closed,'STALE')
            e=next((e for e in self.pending.values()if e['item']['id']==reply.get('key')),None)
            check(e and e['answer']is None,'STALE')
            e['answer']=result(e['item']['method'],e['params'],reply)
            if e['item']['method']==ACP:
                opt=next((o for o in e['item']['options']if o['value']==reply.get('option')),None)
                self.ctl.denied395=bool(opt and opt.get('kind','').startswith('reject') or reply.get('allow') is False)
        self.ctl.notify()
        return True
    def flush(self,pipe):
        ready=[]
        with self.lock:
            for rpc,e in list(self.pending.items()):
                if rpc[0]==id(pipe)and e['answer']is not None:
                    self.pending.pop(rpc)
                    ready.append((rpc[1],e['answer']))
        for rid,reply in ready:
            if not self.ctl.is_set() and not self.ctl.closed:pipe.send(dict(id=rid,result=reply))
    def resolved(self,pipe,p):
        with self.lock:
            removed=self.pending.pop((id(pipe),p.get('requestId')),None)
        if removed:self.ctl.notify()
    def close(self):
        with self.lock:self.pending.clear()

# New Codex builds also emit structured questions as ordinary agentMessage
# items. No request ID exists on this path. Never infer them from text.
def _replies395(item):
    """Only native user reply envelopes carry question identity; never parse assistant prose."""
    if item.get('type')!='userMessage':return
    start,end='<send_user_message_question_reply>','</send_user_message_question_reply>'
    for part in item.get('content') or ():
        if not isinstance(part,dict) or part.get('type')!='text':continue
        raw=part.get('text')
        if not isinstance(raw,str):continue
        raw=raw.strip()
        if not (raw.startswith(start) and raw.endswith(end)):continue
        try:answers=json.loads(raw[len(start):-len(end)])
        except (ValueError,RecursionError):continue
        if not isinstance(answers,list):continue
        for a in answers:
            if not isinstance(a,dict) or 'answer' not in a or a['answer'] is None:continue
            key=a.get('questionItemId')
            if isinstance(key,str):
                try:key=json.loads(key)
                except (ValueError,RecursionError):continue
            if not (isinstance(key,list) and len(key)==3 and key[0]=='request_user_input_async'
                    and isinstance(key[1],str) and key[1] and type(key[2]) is int and key[2]>=0):continue
            yield key[1],key[2]

def questions395(thread,turn,items):
    import hashlib
    if not thread or not turn:return None
    pending={}
    for msg in items:
        if msg.get('type')=='userMessage':
            for key in _replies395(msg):pending.pop(key,None)
            continue
        if msg.get('type')!='agentMessage':continue
        for idx,q in enumerate(msg.get('questions') or []):
            if not isinstance(q,dict) or not isinstance(q.get('title'),str) or not q['title'].strip():continue
            opts=[dict(label=s,description='')for s in q.get('options')or []if isinstance(s,str)]
            field=dict(question=q['title'],options=opts,isOther=True)
            key=(msg.get('id') or json.dumps(field,ensure_ascii=False),idx)
            pending[key]=field
    fields=list(pending.values())
    if not fields:return None
    token=hashlib.sha256(json.dumps([thread,turn,fields],ensure_ascii=False).encode()).hexdigest()[:32]
    return dict(kind='questions',method='agentMessage/questions',id=token,questions=fields,sourceTurn=turn,blocking=False)

def sync395(c,item):
    if item and item['id']==c.get('answered395'):item=None
    if c.get('async395')==item:return False
    c['async395']=item
    return True

def last395(thread,t):
    if not t or t.get('status')not in ('completed','inProgress'):return None
    return questions395(thread,t.get('id'),t.get('items')or [])

def message395(item,reply):
    from desk import safe_text
    fields=item['questions']
    values=reply.get('answers')
    check(type(values) is list and len(values)==len(fields) and all(type(v)is str and v.strip()for v in values),'INVALID')
    return safe_text('\n'.join(q['question']+'\n我的回答：'+a.strip()for q,a in zip(fields,values)))


def snapshot3102(work,thread):
    import history37, native, ownership37
    with native.Pipe('codex',work) as pipe:
        latest=pipe.call('thread/turns/list',dict(history37.params(thread,1),itemsView='full'),timeout=30)['data']
        check(latest and latest[0].get('id') and isinstance(latest[0].get('items'),list),'UNCONFIRMED')
        path=ownership37.source(history37.meta(pipe,thread))
        return last395(thread,latest[0]),path

async def reconcile3102(n):
    """Recheck saved async questions even on an idle desk with no connected peers."""
    import asyncio
    stamps={}
    while True:
        for cid,c in list(n.chats.items()):
            item=c.get('async395')
            native=c.get('native')
            if (not item or not native or item.get('method')!='agentMessage/questions' or
                    c.get('provider')=='agy' or cid in n.locks):
                stamps.pop(cid,None)
                continue
            try:
                def stamp(path):
                    try:
                        s=path.stat() if path else None
                        return (s.st_ino,s.st_size,s.st_mtime_ns) if s else None
                    except OSError:return None
                now=time.monotonic()
                prev=stamps.get(cid)
                if prev and prev[0]==item['id'] and now-prev[1]<90 and stamp(prev[2])==prev[3]:continue
                pending,path=await asyncio.to_thread(snapshot3102,n.root/'discovery'/c['provider'],native)
                if (n.chats.get(cid) is c and c.get('native')==native and cid not in n.locks and
                        c.get('async395')==item):
                    if sync395(c,pending):n.save()
                    stamps[cid]=(item['id'],now,path,stamp(path))
            except (Problem,OSError,ValueError,KeyError,TypeError):
                # Failed reads never count as an answer.
                stamps[cid]=(item['id'],time.monotonic()-75,None,None)
        await asyncio.sleep(4)
