"""Only the authenticated local desktop can browse paths or make transfer media."""
import asyncio,os,time,sys,shutil,hashlib
from pathlib import Path
from native import check,Problem
import rendezvous33 as rv

def folder(path):
    check(isinstance(path,str) and '\0' not in path and len(path)<32000,'FOLDER')
    if os.name=='nt':
        check(len(path)>2 and path[0].isalpha() and path[1]==':' and path[2] in '\\/','FOLDER')
    p=Path(path)
    check(p.is_absolute() and p.is_dir(),'FOLDER')
    return p

def folders(path,with_files=False):
    if path=='':
        paths=[Path.home(),Path.home()/'Desktop',Path.home()/'Documents',Path.home()/'Downloads']
        labels=['个人文件夹','桌面','文档','下载']
        dirs=[[s,str(d)] for d,s in zip(paths,labels) if d.is_dir()]
        if os.name=='nt':
            import ctypes
            mask=ctypes.windll.kernel32.GetLogicalDrives()
            for i in range(26):
                v=chr(i+65)+':\\'
                if mask&(1<<i) and ctypes.windll.kernel32.GetDriveTypeW(v) in (2,3,6):dirs.append([v,v])
        else:dirs.append(['/','/'])
        return dict(here='',parent='',dirs=dirs)
    try:
        p=folder(path)
        with os.scandir(p) as items:
            dirs=sorted(([v.name,v.path] for v in items if v.is_dir(follow_symlinks=False)),key=lambda x:x[0].casefold())
        result=dict(here=str(p),parent=str(p.parent) if p!=p.parent else '',dirs=dirs)
        if with_files:
            with os.scandir(p) as items:
                result['files']=sorted(([v.name,v.path] for v in items if v.is_file(follow_symlinks=False)),key=lambda x:x[0].casefold())
        return result
    except OSError:raise Problem('FOLDER')

def save_media(path,ticket):
    base=Path(sys.executable).parent
    src=base/'Mesh-Connect.exe'
    check(src.is_file() and not src.is_symlink(),'INSTALL_ONLY')
    try:
        dest=folder(path)/('Mesh-B-'+os.urandom(3).hex().upper())
        dest.mkdir()
        program=dest/'Mesh-Connect.exe'
        with src.open('rb') as a,program.open('xb') as b:shutil.copyfileobj(a,b)
        def digest(file):
            with file.open('rb') as f:return hashlib.file_digest(f,'sha256').digest()
        check(digest(src)==digest(program),'BAD_FILE')
        with (dest/'Mesh.kiwi').open('xb') as out:out.write(ticket)
        return str(dest)
    except OSError:raise Problem('PACKET_WRITE')

class Transfer:
    def __init__(self,server):
        self.server=server
        self.stop=None
        self.info={}
        self.lock=asyncio.Lock()
    def reset(self):
        if self.stop:self.stop.set()
        self.stop=None
        self.info.clear()
    async def wait(self,ctx,event):
        n=self.server.n
        def status(stage):
            if self.stop is event:self.info['stage']=stage
        def invite(t):
            if event.is_set() or not n.live or n.pub!=t['owner']:raise ValueError()
            return n.invitations()['join']
        try:
            linked=await rv.host(ctx,invite,status,event)
            status('linked' if linked else 'ended')
        except Exception:status('ended')
        finally:
            if self.stop is event:self.info.pop('code',None)
    async def command(self,a):
        n=self.server.n
        action=a.get('cmd','state')
        if action=='state':return self.info.copy()
        if action=='cancel':self.reset();return True
        check(self.server.installed,'INSTALL_ONLY')
        async with self.lock:
            if action=='start':
                snap=n.snapshot()
                check(snap['live'] and snap['kind'] in ('web','join') and not snap['pin'],'NOT_RELAY')
                ticket,code,ctx=await asyncio.to_thread(rv.create,snap,n.provision()['room'])
                target=await asyncio.to_thread(save_media,a.get('path',''),ticket)
                self.reset();self.stop=asyncio.Event()
                self.info=dict(stage='preparing',path=target,code=code,until=ctx[1]['until'])
                self.server.task(self.wait(ctx,self.stop))
                return self.info.copy()
            check(action=='join','INVALID')
            f=Path(sys.executable).with_name('FAM.kiwi')
            try:
                if f.is_symlink() or not f.is_file() or f.stat().st_size>1700:raise ValueError()
                parsed=await asyncio.to_thread(rv.parse,f.read_bytes(),a['code'])
            except Exception:raise Problem('TICKET38')
            t=parsed[0]
            if n.conf:
                s=n.snapshot()
                check(s['selfId']!=t['owner'],'SELF38')
                check(s['endpoint']==t['endpoint'] and n.provision()['room']==t['room'],'CONFLICT38')
            else:
                try:value=await rv.fetch(parsed)
                except Exception:raise Problem('BRIDGE38')
                check(not n.conf,'CONFLICT38')
                await n.configure('join',a.get('name') or '电脑 B',value)
            return t['owner']
