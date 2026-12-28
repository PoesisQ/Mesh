"""Native Codex history. UI pages omit tool transcripts and model internals."""
import os,contextlib,subprocess,shutil
from pathlib import Path
from urllib.parse import urlsplit,unquote
from native import check,Problem,final_rows

def norm(raw):
    raw=str(raw or '')
    if raw.startswith('file:///'):
        raw=unquote(urlsplit(raw).path)
        if os.name=='nt':raw=raw.lstrip('/')
    if os.name=='nt':raw=raw.removeprefix('\\\\?\\')
    return os.path.normpath(raw) if raw else ''
def key(raw):return os.path.normcase(norm(raw))
def present(raw):
    try:
        p=Path(norm(raw))
        return p.is_absolute() and p.is_dir()
    except (OSError,ValueError):return False
def place(n,origin):
    raw=norm(origin);core=getattr(n,'core',n)
    alt=core.data.get('folders37',{}).get(key(raw))
    if alt and present(alt):return str(Path(alt).resolve())
    return raw
def git_matches(directory,repo):
    exe=shutil.which('git')
    if not repo or not exe:return False
    try:
        # Read only the local remote name, never call a remote or run a project command.
        out=subprocess.run([exe,'-C',directory,'config','--local','--no-includes','--get','remote.origin.url'],
            capture_output=True,timeout=4,stdin=subprocess.DEVNULL,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        return out.returncode==0 and out.stdout.decode('utf8').strip()==repo
    except (OSError,UnicodeError,subprocess.TimeoutExpired):return False
def recover(n,origin,repo):
    new=place(n,origin)
    if present(new):return str(Path(new).resolve())
    old=Path(norm(origin))
    if not old.is_absolute() or len(old.parts)<2:return ''
    known=set()
    ix=getattr(getattr(n,'core',n),'index36',None)
    if ix:
        source=list(ix.roots)+[r.get('cwd') for group in ix.groups.values() for r in group]
        known.update(key(x) for x in source if x)
    candidates=set()
    if os.name=='nt' and repo:
        import ctypes,string
        for d in string.ascii_uppercase:
            drive=d+':\\'
            if ctypes.windll.kernel32.GetDriveTypeW(drive)==3:
                candidates.add(key(Path(drive,*old.parts[1:])))
    candidates.update(x for x in known if Path(x).parts[1:]==Path(key(old)).parts[1:])
    found={str(Path(x).resolve()) for x in candidates if present(x) and (git_matches(x,repo) if repo else x in known and len(old.parts)>2)}
    return found.pop() if len(found)==1 else ''
def bind(c,origin,dest):
    c.update(originalPath37=norm(origin),cwd=dest or norm(origin),needsFolder37=not bool(dest))
    if c.get('watch'):c['watch']['cwd']=c['cwd']
def relink(n,cid,directory):
    c=n.chats.get(cid);check(c and c.get('native'),'NOT_FOUND')
    old=c.get('originalPath37',c.get('cwd',''))
    path=norm(directory);check(present(path),'FOLDER')
    real=str(Path(path).resolve())
    related=[t for t in n.chats.values() if t is c or (old and key(t.get('originalPath37',t.get('cwd')))==key(old))]
    check(all(t['id'] not in n.locks and not n.bridge.find(t) and not t.get('external')for t in related),'BUSY')
    if old:n.data.setdefault('folders37',{})[key(old)]=real
    for t in related:
        bind(t,old,real);t['rev']+=1
    n.save();return True

def params(tid,count,cursor=None):
    return dict(threadId=tid,sortDirection='desc',limit=count,itemsView='summary',**({'cursor':cursor} if cursor else {}))
def meta(q,tid):
    t=q.call('thread/read',dict(threadId=tid,includeTurns=False),timeout=70)['thread']
    check(t['id']==tid,'WRONG_THREAD')
    return t
def page(q,tid,count=64,cursor=None):
    return q.call('thread/turns/list',params(tid,count,cursor),timeout=55)
def read(q,tid,need=120):
    t=meta(q,tid);pages=[];count=0;cursor=None;seen=set();last={}
    while True:
        try:p=page(q,tid,64,cursor)
        except Problem as exc:
            if cursor or str(exc) not in ('RPC_-32601','RPC_-32602'):raise
            t=q.call('thread/read',dict(threadId=tid,includeTurns=True),timeout=75)['thread']
            check(t['id']==tid,'WRONG_THREAD')
            p=dict(data=t.get('turns',[])[::-1])
        turns=p['data']
        if turns and not cursor:last=turns[0]
        chunk=final_rows(dict(turns=turns[::-1]),True)
        pages.append(chunk);count+=len(chunk)
        cursor=p.get('nextCursor')
        if not cursor or (need is not None and count>=need):break
        check(cursor not in seen,'STALE')
        seen.add(cursor)
    import ownership37,decisions395
    pending=None
    rows=[r for chunk in reversed(pages) for r in chunk]
    if last and need is not None and need>1:
        # Summary mode strips agentMessage.questions. Fetch the last turn
        # only, and project the structured fields without tool transcripts.
        with contextlib.suppress(Problem):
            full=q.call('thread/turns/list',dict(params(tid,1),itemsView='full'),timeout=25)['data']
            if full and full[0].get('id')==last.get('id'):
                pending=decisions395.last395(tid,full[0])
    path=ownership37.source(t);token=ownership37.watch(path)
    status=(t.get('status')or{}).get('type','')
    return dict(id=tid,cwd=norm(t.get('cwd')),status=status,active=status=='active' or last.get('status')=='inProgress',
        async395=pending,source37=path,isolated37=token,turn=last.get('id'),started316=last.get('startedAt'),model=t.get('model'),effort=t.get('reasoningEffort'),providerId=t.get('modelProvider'),
        repo37=(t.get('gitInfo')or{}).get('originUrl'),more37=bool(cursor),rows=rows)
def live(q,tid):
    t=meta(q,tid)
    t['turns']=page(q,tid,1)['data']
    return t
