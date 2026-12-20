"""A running ACP request and its cancellation always use the same client.
After a confirmed cancel retain that client for a fast original-session continuation.
Idle eviction only reclaims the local child. It never deletes the native session.
"""
import contextlib,threading,time
from pathlib import Path
from native import Pipe
_lock=threading.Lock()
_idle={}
def discard(owner,thread):
    with _lock:item=_idle.pop((id(owner),thread),None)
    if item:
        item['timer'].cancel()
        threading.Thread(target=item['q'].close,daemon=True).start()
def drain(owner):
    with _lock:
        old=[_idle.pop(k) for k in list(_idle) if k[0]==id(owner)]
    for item in old:item['timer'].cancel();item['q'].close()
def detach(key,obj):
    with _lock:
        if _idle.get(key) is not obj:return
        _idle.pop(key)
    obj['q'].close()
@contextlib.contextmanager
def connection(work,thread,origin,control):
    root=getattr(control,'owner',None)
    root=getattr(root,'core',root)
    key=id(root),thread
    with _lock:old=_idle.pop(key,None) if root and thread else None
    if old:
        old['timer'].cancel()
        if old['q'].pipe.poll() is not None or old['origin']!=origin or old['work']!=work or old['revision']!=control.c['rev']-1:
            old['q'].close();old=None
    if old:
        q=old['q'];q.control=control
        control.activity('已沿用后台连接')
    else:
        q=Pipe('agy',work,control=control,origin=origin).__enter__()
    if control:control.acpPid37=q.pipe.pid
    try:
        yield q,old and old['cfg']
    finally:
        if root and control.cancellation=='confirmed' and getattr(control,'cfg37',None) and getattr(control,'thread',None) and q.pipe.poll() is None:
            key=id(root),control.thread
            item=dict(q=q,cfg=control.cfg37,revision=control.c['rev'],work=work,origin=origin)
            q.control=None
            timer=item['timer']=threading.Timer(300,detach,args=(key,item))
            timer.daemon=True
            with _lock:prev=_idle.pop(key,None);_idle[key]=item
            if prev:prev['timer'].cancel();prev['q'].close()
            timer.start()
        else:q.close()
