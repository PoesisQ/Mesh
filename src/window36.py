"""Bound Windows UI Automation controls for independently launched conversations."""
import asyncio, os, sys, time, subprocess
from pathlib import Path
import bridge35
from native import check,Problem

class Windows:
    def __init__(self,n,exe=None):
        self.n=n;self.exe=exe or Path(sys.executable).with_name('Mesh-Window.exe')
        self.held=set();self.rows={};self.updated=0;self.lock=asyncio.Lock();self.stopping=set()
    async def call(self,*args):
        p=await asyncio.create_subprocess_exec(str(self.exe),*args,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        try:out,_=await asyncio.wait_for(p.communicate(),10)
        finally:
            if p.returncode is None:p.kill();await p.wait()
        return out.decode('ascii','replace').splitlines()
    def token(self,c):
        if c['provider']=='agy' and c.get('agy')!='desktop':return ''
        if not c.get('native') or time.monotonic()-self.updated>12:return ''
        return self.rows.get((bridge35.provider(c['provider']),c.get('native')),'')
    async def scan(self,force=False):
        if not self.exe.is_file():return
        async with self.lock:
            if not force and time.monotonic()-self.updated<2:return
            try:data=await self.call('list')
            except Exception:data=[]
            current={(p,t):val for p,t,val in (s.split() for s in data) if val!='idle'}
            self.updated=time.monotonic()
            if current!=self.rows:
                prior=self.rows;self.rows=current
                for c in self.n.chats.values():
                    k=bridge35.provider(c['provider']),c.get('native')
                    if k in prior and k not in current and not self.n.bridge.find(c) and not c.get('shared34'):
                        c['external']=False
                    if k in current and k not in prior:c.update(cancellation='',interrupted=False)
                self.n.changed()
    async def interrupt(self,c,token,valid):
        check(token and self.token(c)==token,'STALE')
        check(token not in self.stopping,'BUSY')
        signal=self.n.bridge.find(c)
        self.stopping.add(token)
        try:
            valid();c['cancellation']='requested';self.n.changed()
            result=await self.call('interrupt',c['native'],token)
            if not result or result[0]!='requested':
                c['cancellation']='';self.n.changed();raise Problem('WINDOW_STALE')
            if len(result)<2 or not result[1].startswith('confirmed '):return 'unconfirmed'
            check(self.n.bridge.find(c) in (signal,None),'STALE')
            if signal and self.n.bridge.find(c)is signal:
                self.n.bridge.end((bridge35.keyof(c['provider'],signal['cwd']),signal['tid']),signal,'interrupted')
            c.update(cancellation='confirmed',stopMs36=int(result[1].split()[1]),interrupted=True,external=False)
            self.rows.pop((bridge35.provider(c['provider']),c['native']),None)
            self.n.save()
            return 'confirmed'
        finally:self.stopping.discard(token)
