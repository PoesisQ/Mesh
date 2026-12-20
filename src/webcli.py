"""Mesh-Core web …  Local JSON client for assistants. No browser, model or service credentials."""
import argparse, json, time, http.client, re, sys, os
from pathlib import Path
from native import check, Problem
from desk import safe_error
from storage35 import MAX as FILE_MAX
from wire import read_small, encode, uid, sha
from webjobs import packaged, verified
def request(home, data):
    marker=home/'running'
    check(marker.exists(),'START_FAM')
    m=re.fullmatch(r'(http://127\.0\.0\.1:([0-9]{3,5}))/#desk-([a-f0-9]{64})',read_small(marker,180).decode())
    check(m,'START_FAM')
    c=http.client.HTTPConnection('127.0.0.1',int(m[2]),timeout=35)
    try:
        c.request('POST','/api',encode(data),{'Origin':m[1],'Authorization':'Bearer '+m[3],'Content-Type':'application/json'})
        r=c.getresponse();check(r.status==200,'START_FAM')
        o=json.loads(r.read())
        if not o.get('ok'):raise Problem(o.get('error','FAILED'))
        return o['value']
    finally:c.close()
def files(paths):
    if not paths:return []
    total=0;result=[]
    for path in paths:
        p=Path(path).absolute()
        check(p.is_file() and p.stat().st_size+total<=FILE_MAX,'BATCH_LIMIT')
        data=read_small(p,FILE_MAX-total);total+=len(data);result.append(packaged(p.name,data))
    verified(result);return result
def export(data,folder):
    items=verified(data['files'])
    parent=Path(folder).absolute()
    check(parent.resolve()==parent and not parent.is_symlink(),'FOLDER')
    parent.mkdir(parents=True,exist_ok=True)
    root=parent/data['id']
    if not root.exists():root.mkdir(mode=0o700)
    check(root.resolve()==root and root.is_dir() and not root.is_symlink(),'FOLDER')
    result=[]
    for name,b in items:
        path=root/name
        check(path.resolve()==path and not path.is_symlink(),'BAD_FILE')
        if not path.exists():
            with path.open('xb') as fp:fp.write(b)
        check(path.stat().st_nlink==1 and sha(read_small(path,FILE_MAX))==sha(b),'ALREADY_EXISTS')
        result.append(str(path))
    return result
def web_cli(home,argv):
    parser=argparse.ArgumentParser(prog='Mesh-Core web',description='把材料交给已登录官网，或带回已下载的原件。先在本机启动 Mesh。')
    parser.add_argument('--home',type=Path,default=home)
    cmds=parser.add_subparsers(dest='cmd',required=True)
    cmds.add_parser('routes',help='查看已连接的官网对话和执行状态')
    cmds.add_parser('stop',help='停止自动收发和后续处理').add_argument('id')
    s=cmds.add_parser('submit',help='向工作台提交。已配置的官网对话自动发送并回收')
    s.add_argument('--url',required=True);s.add_argument('--sender',choices=['Antigravity','Codex','FAM'],default='FAM')
    g=s.add_mutually_exclusive_group(required=True);g.add_argument('--prompt');g.add_argument('--prompt-file')
    s.add_argument('--file',action='append',default=[]);s.add_argument('--title',default='');s.add_argument('--latest-chat',default='',help='附上指定的本机 FAM 对话最后一条助手答复')
    s.add_argument('--model',default='');s.add_argument('--effort',default='')
    s.add_argument('--id',default='',help='32 位小写十六进制，重试使用同一个编号')
    b=cmds.add_parser('adopt',help='从工作台接管已送官网的一单，按网址精确匹配');b.add_argument('--url',required=True)
    b.add_argument('--case',default='');b.add_argument('--model',default='');b.add_argument('--effort',default='')
    cmds.add_parser('list',help='查看交接进度')
    targets=cmds.add_parser('targets',help='列出当前可用的设备与模型')
    targets.add_argument('--chats',action='store_true',help='同时列出可见对话标题和 FAM 编号')
    d=cmds.add_parser('deliver',help='明确指定接收方、模型和任务，投递一次已核对的回件')
    d.add_argument('id');d.add_argument('--peer',default='');d.add_argument('--chat',default='')
    d.add_argument('--provider',choices=['agy','codex','route'],required=True);d.add_argument('--model',required=True)
    d.add_argument('--effort',default=None);d.add_argument('--instruction',required=True)
    for name in ('status','result','wait','read','receive','watch','unwatch','posted','close','export'):
        t=cmds.add_parser(name);t.add_argument('id')
        if name in ('read','export'):t.add_argument('--out',required=name=='export',help='在这里按编号保存原件')
        if name=='wait':t.add_argument('--seconds',type=float,default=0,help='最多等待的秒数，默认等到收件或停止')
        if name=='watch':
            t.add_argument('--name',required=True,action='append');t.add_argument('--folder',default='')
            t.add_argument('--hours',type=int,default=168)
        if name=='receive':
            t.add_argument('--url',required=True);t.add_argument('--text',default='')
            t.add_argument('--file',action='append',default=[])
    for name in ('consult','consult-status'):
        h=cmds.add_parser(name,help='向本机独立助手投递一次，或按编号读取回执')
        h.add_argument('--chat',required=True);h.add_argument('--reference',required=True)
        if name=='consult':
            g=h.add_mutually_exclusive_group(required=True);g.add_argument('--prompt');g.add_argument('--prompt-file')
            h.add_argument('--file',action='append',default=[])
    a=parser.parse_args(argv)
    if a.cmd in ('consult','consult-status'):
        # A persistent Codex turn can request a peer review without waiting for
        # that same turn to finish or reserving the source thread as recipient.
        home=a.home.resolve()
        check(0<len(a.reference)<=200 and a.chat,'INVALID')
        key=sha(encode(['mesh-consult315',a.chat,a.reference]))[:32]
        state=request(home,dict(op='state'))
        latest=next((e for e in state['history'] if e.get('delivery')==key and e.get('chat')==a.chat),None)
        chat=next((c for c in state['me']['chats'] if c['id']==a.chat),None)
        if latest:
            return {k:latest[k] for k in ('state','id','chat','delivery','answer','reason','materials','at','proof','effective') if k in latest}
        check(chat,'NOT_FOUND')
        x=chat.get('execution') or {}
        if a.cmd=='consult-status':return dict(state='not_found',delivery=key)
        if chat.get('running') or x.get('external') or x.get('inbox395') or x.get('handoff37'):
            return dict(state='target_busy',sent=False,delivery=key,reason='目标正在执行。可换独立评审对话，或等该回合结束后用同一编号重试。')
        check(not chat.get('readonly') and x.get('linked'),'READ_ONLY')
        body=read_small(Path(a.prompt_file).absolute(),36000).decode('utf-8-sig') if a.prompt_file else a.prompt
        event=request(home,dict(op='dispatch',cid=a.chat,p=chat['provider'],model=chat['model'],effort=chat.get('effort'),
                  rev=chat['rev'],text=body,delivery=key,attachments=files(a.file)))
        return dict(id=event,delivery=key,chat=a.chat,state='submitted')

    def api(cmd,**kw):return request(a.home.resolve(),dict(op='webJob',cmd=cmd,**kw))
    if a.cmd=='routes':return request(a.home.resolve(),dict(op='automation',cmd='list'))['routes']
    if a.cmd=='stop':return request(a.home.resolve(),dict(op='automation',cmd='cancel',id=a.id))
    if a.cmd=='submit':
        text=read_small(Path(a.prompt_file).absolute(),36000).decode('utf-8-sig') if a.prompt_file else a.prompt
        return api('submit',id=a.id or uid(),url=a.url,model=a.model,effort=a.effort,title=a.title,chat=a.latest_chat,sender=a.sender,prompt=text,files=files(a.file))
    if a.cmd=='adopt':
        book=request(a.home.resolve(),{'op':'book'}) or {}
        found=[c for c in book.get('cases',[]) if c.get('phase')=='waiting' and c['site']['url']==a.url and (not a.case or a.case==c['id'])]
        check(len(found)==1,'NO_UNIQUE_CASE')
        c=found[0]
        parts=request(a.home.resolve(),{'op':'cache','id':c['id']})
        return api('submit',id=c['id'],case=c['id'],url=a.url,posted=True,prompt=c['prompt'],files=parts,title=c['title'],model=a.model,effort=a.effort)
    if a.cmd=='list':return api('list')
    if a.cmd=='targets':
        state=request(a.home.resolve(),dict(op='state'))
        def item(id,name,body):
            r=dict(peer=id,name=name,engines=body.get('engines',{}))
            if a.chats:r['chats']=[{k:x.get(k) for k in ('id','title','provider','model','access','readonly','running')}|dict(running=bool(x.get('running') or (x.get('execution') or {}).get('external'))) for x in body.get('chats',[])]
            return r
        return [item('',state['name'],state['me'])]+[item(x['id'],x['name'],x['peer'])for x in state['contacts'] if x.get('peer')]
    if a.cmd=='result':return api('result',id=a.id)
    if a.cmd in ('export','read'):
        data=api('out' if a.cmd=='export' else 'read',id=a.id)
        if a.out:data['saved']=export(data,a.out)
        data.pop('files')
        return data
    j=api('status',id=a.id)
    if a.cmd=='status':return j
    if a.cmd=='wait':
        end=time.monotonic()+a.seconds if a.seconds>0 else float('inf')
        while True:
            if j.get('filed') or j['phase']=='closed' or (j.get('problem') and j.get('problem')!='SEND_UNKNOWN') or (not j.get('auto') and j['phase'] in ('received','unknown')):return j
            if j.get('queue315',{}).get('blocker'):return dict(j,queued=True)
            if time.monotonic()>=end:return dict(j,timedOut=True)
            time.sleep(min(2,max(0,end-time.monotonic())));j=api('status',id=a.id)
    args=dict(id=a.id,rev=j['rev'])
    if a.cmd=='deliver':args.update(instruction=a.instruction,peer=a.peer,chat=a.chat,provider=a.provider,model=a.model,effort=a.effort)
    if a.cmd=='watch':
        args.update(names=a.name,folder=str(Path(a.folder).absolute()) if a.folder else '',hours=a.hours)
    if a.cmd=='receive':args.update(text=a.text,files=files(a.file),url=a.url)
    return api(a.cmd,**args)
def entry(home,argv):
    if argv[:1]==['mcp']:
        from webmcp import run
        return run(home,argv[1:])
    try:output=dict(ok=True,value=web_cli(home,argv))
    except Exception as e:
        output=dict(ok=False,error=safe_error(e) if not isinstance(e,ConnectionError) else 'START_FAM')
    sys.stdout.buffer.write(encode(output)+b'\n')
    return 0 if output['ok'] else 2
