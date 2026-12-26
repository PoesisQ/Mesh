"""Follow lifecycle markers, never the user's I/O handles. No writes to native history."""
import os,re,time,asyncio,contextlib
from pathlib import Path
import bridge35,history37,native
from native import Problem,check
from wire import uid
marker=re.compile(rb'"type"\s*:\s*"event_msg"\s*,\s*"payload"\s*:\s*\{\s*"type"\s*:\s*"(task_started|task_complete|turn_aborted)"')
turnId=re.compile(rb'"turn_id"\s*:\s*"([a-zA-Z0-9_-]+)"')
def source(t):
    p=Path(history37.norm(t.get('path')))
    home=bridge35.global_path('codex').parent.resolve()
    if not p.is_absolute() or p.suffix!='.jsonl' or t['id'] not in p.stem:return
    p=p.resolve()
    if p.is_relative_to(home/'sessions') or p.is_relative_to(home/'archived_sessions'):return p
def latest(path,limit=None,*,observer=None):
    if not path:return
    # Only match lifecycle records. Never decode, return or store the intervening text.
    with path.open('rb')as f:
        pos=f.seek(0,2);floor=max(0,pos-limit) if limit else 0
        size=65536;extra=b''
        while pos>floor:
            left=max(pos-size,floor);f.seek(left)
            block=f.read(pos-left)+extra
            if b'event_msg'in block:
                last=None
                for x in marker.finditer(block):last=x
                if last:
                    line=block[last.end():last.end()+4096].split(b'\n',1)[0]
                    tid=turnId.search(line)
                    if tid:
                        if observer is not None:
                            stamp=re.search(rb'"started_at"\s*:\s*(\d+)',line)
                            observer.started=int(stamp[1]) if stamp and len(stamp[1])<16 else None
                        return last[1].decode(),tid[1].decode()
            pos=left;extra=block[:4096];size=1048576
def probe(path,limit=None):
    try:return latest(path,limit)
    except (ValueError,OSError):return None

def receipt_stamp(path):
    """The regular log always wins over a closed compressed snapshot."""
    if not path or path.suffix!='.jsonl':return
    try:
        src=path if path.exists() else path.with_name(path.name+'.zst')
        if not src.is_file() or src.resolve(strict=True)!=src:return
        st=src.stat()
        return src,st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns
    except (OSError,ValueError,RuntimeError):return

def receipt_marker(path):
    """Called on a reader thread for one known delivery, never during discovery.

    An inactive Codex thread can keep its .jsonl metadata after the actual
    file becomes .jsonl.zst. Inspect lifecycle headers with bounded memory.
    """
    stamp=receipt_stamp(path)
    if not stamp:return
    if stamp[0]==path:return probe(path)
    import io,zstandard
    found=None
    try:
        with stamp[0].open('rb') as stream:
            decoder=zstandard.ZstdDecompressor(max_window_size=134217728)
            with io.BufferedReader(decoder.stream_reader(stream,read_across_frames=True)) as reader:
                start=True
                while chunk:=reader.readline(65536):
                    if start and (hit:=marker.search(chunk[:4096])):
                        ident=turnId.search(chunk[hit.end():hit.end()+4096])
                        found=(hit[1].decode(),ident[1].decode()) if ident else None
                    start=chunk.endswith(b'\n')
        if start and stamp==receipt_stamp(path):return found
    except (OSError,ValueError,zstandard.ZstdError):return

class TurnMarker:
    """Read the current lifecycle marker, retaining an offset only on the same append-only rollout."""
    def __init__(self):
        self.file=None
        self.size=0
        self.event=None
        self.mtime=0
        self.started=None
    def read(self,path):
        if not path:return None
        try:
            st=path.stat()
            identity=(path,st.st_dev,st.st_ino)
            if (self.event and self.file==identity and st.st_ino and st.st_size>=self.size
                    and st.st_mtime_ns>=self.mtime):
                if st.st_size==self.size and st.st_mtime_ns==self.mtime:return self.event
                if st.st_size>self.size:
                    # Overlap the end of the previous read in case a marker was split.
                    found=latest(path,st.st_size-self.size+8192,observer=self)
                    if found or path.stat().st_size==st.st_size:
                        self.event=found or self.event
                        self.size,self.mtime=st.st_size,st.st_mtime_ns
                        return self.event
            self.event=latest(path,observer=self)
            self.file,self.size,self.mtime=identity,st.st_size,st.st_mtime_ns
            return self.event
        except (ValueError,OSError):
            self.event=None
            return None

def watch(path):
    event=probe(path)
    return event[1] if event and event[0]=='task_started' else ''
def origin(n):return getattr(n,'core',n)
def set_origin(n,c,token):
    if c['id'] in n.locks:return
    previous=c.get('isolated37')
    c['isolated37']=token
    if (token or previous) and not c.get('serviceTurn35') and not bridge35.handle(n,c):c['external']=bool(token)
def track(n,c,src):
    if c.get('native') and c.get('provider')!='agy':
        p=src.get('source37')
        if src.get('turn') and src.get('started316') and hasattr(origin(n),'starts316'):
            origin(n).starts316[c['native']]=(src['turn'],src['started316'])
        if p and hasattr(origin(n),'sources37'):origin(n).sources37[c['native']]=Path(p)
        set_origin(n,c,src.get('isolated37',''))
def token(n,c):
    return getattr(origin(n),'pending37',{}).get(c['id'])
async def monitor(n):
    cursors={}
    while True:
        seen=set()
        for c in list(n.chats.values()):
            if not c.get('native') or c.get('provider')=='agy' or c['id'] in n.locks or c.get('serviceTurn35') or c.get('shared34'):continue
            path=n.sources37.get(c['native'])
            if not path:continue
            s=n.bridge.find(c)
            seen.add(path)
            if path not in cursors:cursors[path]=TurnMarker()
            state=await asyncio.to_thread(cursors[path].read,path)
            if not state or c['id'] in n.locks or c.get('serviceTurn35'):continue
            event,turn=state
            if s and s['turn']==turn and event!='task_started' and n.bridge.find(c)is s:
                n.bridge.end((bridge35.keyof('codex',s['cwd']),s['tid']),s,'interrupted' if event=='turn_aborted' else 'ended')
            val=turn if event=='task_started' else ''
            if val and cursors[path].started and hasattr(n,'starts316'):
                mark=(turn,cursors[path].started)
                if n.starts316.get(c['native'])!=mark:
                    n.starts316[c['native']]=mark
                    n.changed()
            if val!=c.get('isolated37',''):
                set_origin(n,c,val);n.changed()
                if not val and c.get('watch') and not token(n,c):
                    with contextlib.suppress(Exception):await n.watch_update(c['id'])
        for path in cursors.keys()-seen:del cursors[path]
        await asyncio.sleep(1.4)
async def handoff(n,c,a,valid,msg,signal):
    """Transfer only after the exact external turn ends. A Stop request alone is not a receipt."""
    import owner34
    host=origin(n);cid=c['id'];tid=c['native'];remote=host is not n
    ident=a.get('isolated37')or''
    check(not token(n,c) and cid not in n.locks and not c.get('needsFolder37'),'BUSY')
    check(c.get('model'),'MODEL_UNKNOWN')
    expectedModel=(c['model'],c.get('effort'),c.get('mode'),c.get('cwd'))
    expectedGrant=n.version
    ref=uid()
    if signal:
        check(a.get('run')==signal['run'],'STALE')
        if c['provider']!='agy':ident=signal['turn']
    else:check(c['provider']!='agy' and ident and ident==c.get('isolated37'),'STALE')
    host.pending37[cid]=ref
    def current():
        valid()
        check((c['model'],c.get('effort'),c.get('mode'),c.get('cwd'))==expectedModel,'STALE')
        if remote:check(n.version==expectedGrant and n.link.permitted(),'REVOKED')
        check(host.pending37.get(cid)==ref and cid not in host.locks and host.chats.get(cid)is c and c['native']==tid and not c.get('readonly'),'STALE')
        check(host.bridge.find(c) in (None,signal),'STALE')
    try:
        if signal:host.bridge.push(c,'stop','',signal['run'],current)
        c['handoffState37']='waiting';n.changed()
        deadline=time.monotonic()+3600
        while True:
            await asyncio.sleep(.25)
            current()
            check(time.monotonic()<deadline,'TIMEOUT')
            if signal and signal.get('closed37') in ('detached','superseded','revoked'):raise Problem('STALE')
            if c['provider']=='agy':
                if signal.get('closed37') not in ('ended','interrupted','stopped'):continue
                await asyncio.sleep(.65);current()
                rows=await asyncio.to_thread(native.read_agy,owner34.work(n,c),tid,c.get('agy','cli'))
                check(rows,'UNCONFIRMED')
                break
            path=host.sources37.get(tid)
            if not path:
                r=await asyncio.to_thread(native.inspect_thread,n.root/'discovery'/'codex',tid,1)
                path=r.get('source37')
                check(path,'UNCONFIRMED')
                host.sources37[tid]=path
            state=await asyncio.to_thread(probe,path)
            if not state:continue
            if state[1]!=ident:
                if state[0]=='task_started':raise Problem('STALE')
                continue
            if state[0]=='task_started':continue
            await asyncio.sleep(.45)
            check(state==await asyncio.to_thread(probe,path),'STALE')
            if signal and host.bridge.find(c)is signal:
                host.bridge.end((bridge35.keyof('codex',signal['cwd']),tid),signal,'interrupted' if state[0]=='turn_aborted' else 'ended')
            break
        current()
        check(not host.bridge.find(c) and not c.get('serviceTurn35'),'BUSY')
        if remote:owner34.spend(n)
        set_origin(n,c,'');c.update(handoffState37='started',external=False)
        host.pending37.pop(cid,None)
        if remote:return n.spawn(c,msg,c['model'],c.get('effort'),peer=n.active(),grant=n.version,incoming=a['id'],deadline=a['until'])
        return n.start_local(c['provider'],c['model'],c.get('effort'),msg,cid)
    except BaseException:
        c['handoffState37']='cancelled';raise
    finally:
        if host.pending37.get(cid)==ref:host.pending37.pop(cid,None)
        n.changed()
