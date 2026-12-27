"""Updates only originate on this computer's authenticated local UI."""
import http.client, urllib.error
import asyncio, base64, contextlib, hashlib, json, os, re, shutil, subprocess, time, urllib.request, tempfile
from pathlib import Path
from cryptography.hazmat.primitives import hashes,serialization
from cryptography.hazmat.primitives.asymmetric import padding
from native import check

VERSION='3.20.1'
INTERVAL=6*3600
CHUNK=20*1024**2
def version(s):
    if not isinstance(s,str) or not re.fullmatch(r'(0|[1-9]\d{0,3})(\.(0|[1-9]\d{0,3})){2}',s):raise ValueError('version')
    return tuple(map(int,s.split('.')))
def signed(blob,public=None):
    if len(blob)>16384:raise ValueError('large')
    envelope=json.loads(blob)
    raw,sig=[base64.b64decode(envelope[k],validate=True)for k in ('payload','signature')]
    if public is None:public=base64.b64decode(Path(__file__).with_name('mesh-release.pub').read_bytes(),validate=True)
    serialization.load_der_public_key(public).verify(sig,raw,padding.PKCS1v15(),hashes.SHA256())
    d=json.loads(raw)
    version(d['version'])
    part=d['windows']
    if (d['format']!=1 or type(part['size']) is not int or not 0<part['size']<=8*CHUNK or
        not re.fullmatch('[a-f0-9]{64}',part['sha256'])):raise ValueError('metadata')
    return dict(version=d['version'],note=str(d.get('note',''))[:220],**{k:part[k] for k in ('sha256','size')})
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args):return None
def read(url,size):
    for delay in (.8,2,0):
        try:return read_once(url,size)
        except (OSError,http.client.IncompleteRead) as exc:
            if not delay or isinstance(exc,urllib.error.HTTPError) and exc.code not in (408,429,500,502,503,504):raise
            time.sleep(delay)
def read_once(url,size):
    request=urllib.request.Request(url,headers={'User-Agent':'Mesh/Windows','Accept-Encoding':'identity'})
    with urllib.request.build_opener(NoRedirect).open(request,timeout=28) as response:
        if response.status!=200:raise OSError()
        data=response.read(size+1)
        if len(data)>size:raise ValueError('size')
        return data
def channel(n):
    from reader39 import installation
    url=installation(n).rsplit('/',1)[0]
    if not re.fullmatch(r'https://[A-Za-z0-9.-]+(?::\d+)?/install/[a-f0-9]{64}',url):raise ValueError('endpoint')
    return url
def checked(path,d):
    if not path.is_file() or path.is_symlink() or path.stat().st_size!=d['size']:return False
    with path.open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()==d['sha256']
def download(base,d,folder,progress,get=read):
    if version(d['version'])<=version(VERSION):raise ValueError('older release')
    folder.mkdir(exist_ok=True,parents=True)
    name=folder/('Mesh-'+d['version']+'-'+d['sha256'][:16]+'.exe')
    if checked(name,d):return name
    if shutil.disk_usage(folder).free<d['size']+128*1024**2:raise OSError('space')
    fd,tmp_path=tempfile.mkstemp(prefix='fetch-',suffix='.part',dir=folder)
    os.close(fd)
    tmp=Path(tmp_path)
    try:
        total=0
        with tmp.open('wb')as f:
            for i in range((d['size']+CHUNK-1)//CHUNK):
                size=min(CHUNK,d['size']-total)
                data=get(base+'/win314-'+str(i)+'.bin',size)
                if len(data)!=size:raise ValueError('short')
                f.write(data);total+=len(data);progress(total)
        if not checked(tmp,d):raise ValueError('hash')
        os.replace(tmp,name)
        return name
    finally:
        with contextlib.suppress(OSError):tmp.unlink()
def busy(server):
    n=server.n
    teams=getattr(n,'teams320',None)
    if teams and not teams.damaged and (teams.starters or teams.worker.ongoing or
                any(not t.done() for t in teams.tasks.values())):return True
    if getattr(getattr(n,'operator317',None),'busy',None):return True
    if n.jobs or n.pendingUploads or n.panels or server.auto.progress:return True
    if server.transfer38.lock.locked():return True
    if any(x.get('running') or (x.get('execution')or{}).get('inFlight') for x in n.chats.values()):return True
    if any(x.get('phase')in ('ready','sending')for x in server.jobs.rows.values()):return True
    if any(not t.done()for t in n.dsh312.runs313.tasks.values()):return True
    if any(h.running or h.pending or any(h.queues.values()) for h in n.dsh312.hosts.values()):return True
    # A disconnected peer's encrypted outbox is restored on launch. Only
    # an in-progress delivery to an online device can delay an update.
    return any(c.ready and (c.edge.out or any(item.get('state')=='running' for item in c.edge.received.values())) for c in n.contacts.values())
def launch(exe,flag):
    return subprocess.Popen([str(exe),flag],cwd=exe.parent,creationflags=subprocess.CREATE_NO_WINDOW,
        env={**os.environ,'PYINSTALLER_RESET_ENVIRONMENT':'1'},stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)

def window_open():
    """The installed window owns this mutex. Only that window may close itself."""
    if os.name!='nt':return True
    import ctypes
    kernel=ctypes.WinDLL('kernel32',use_last_error=True)
    kernel.OpenMutexW.restype=ctypes.c_void_p
    handle=kernel.OpenMutexW(0x100000,False,r'Local\FAM.Kiwi.39')
    if not handle:return ctypes.get_last_error()!=2
    kernel.CloseHandle(ctypes.c_void_p(handle))
    return True

class Updater:
    def __init__(self,server):
        self.s=server;self.n=server.n;self.info=None;self.origin=None;self.state='idle'
        self.progress=0;self.last=0;self.task=None;self.exe=None
        self.idle_since=None
    def active(self):return self.task is not None and not self.task.done()
    def scheduled(self):
        return bool(self.info and self.n.data.get('install316')==[self.info['version'],self.info['sha256']])
    def schedule(self,enabled):
        self.idle_since=None
        if enabled:self.n.data['install316']=[self.info['version'],self.info['sha256']]
        else:self.n.data.pop('install316',None)
        self.n.save()
    def result(self):
        phase=self.state
        if phase=='staged' and self.scheduled():phase='deferred' if busy(self.s) else 'idleReady'
        return dict(current=VERSION,phase=phase,auto=self.n.data.get('check314',True),last=self.last,
            release=self.info,received=self.progress,installed=self.s.installed)
    async def check(self):
        self.state='checking';self.info=None;self.progress=0;self.exe=None
        try:
            self.origin=channel(self.n)
            raw=await asyncio.to_thread(read,self.origin+'/stable314.bin',16384)
            self.info=signed(raw);self.last=int(time.time())
            self.state='available' if version(self.info['version'])>version(VERSION) else 'current'
            if self.n.data.get('install316'):
                if self.state=='available' and self.scheduled():await self.stage()
                else:self.schedule(False)
        except OSError:self.state='offline'
        except Exception:self.state='invalid'
    async def stage(self):
        self.progress=0;self.state='downloading'
        try:
            folder=self.n.root/'updates314'
            self.exe=await asyncio.to_thread(download,self.origin,self.info,folder,lambda v:setattr(self,'progress',v))
            self.state='verifying'
            if not checked(self.exe,self.info):raise ValueError('hash')
            p=launch(self.exe,'--stage314')
            if await asyncio.to_thread(p.wait,90)!=0:raise OSError('stage')
            self.state='staged'
        except OSError as exc:self.state='space' if str(exc)=='space' else 'retry'
        except Exception:self.state='invalid'
        if self.state!='staged' and self.scheduled():self.schedule(False)
    async def background(self):
        if self.state!='staged' or not self.scheduled() or self.active() or busy(self.s) or window_open():
            self.idle_since=None
            return
        if self.idle_since is None:self.idle_since=time.monotonic()
        elif time.monotonic()-self.idle_since>=12:
            self.idle_since=None
            await self.command(dict(cmd='resume',version=self.info['version'],background=True))
    async def run(self):
        await asyncio.sleep(8)
        while True:
            if (self.s.installed and (self.n.data.get('check314',True) or self.n.data.get('install316')) and self.n.conf and not self.active()
                and self.state in ('idle','current','offline','invalid','available') and
                time.time()-self.last>=INTERVAL):
                self.task=asyncio.create_task(self.check())
            if self.state=='staged' and self.scheduled():
                with contextlib.suppress(Exception):await self.background()
            await asyncio.sleep(5 if self.n.data.get('install316') else 30)
    async def command(self,a):
        cmd=a.get('cmd','status')
        if cmd=='auto':
            check(type(a.get('value')) is bool,'INVALID')
            self.n.data['check314']=a['value'];self.n.save()
        elif cmd=='check' and not self.active() and self.state!='switching' and not self.scheduled():
            self.state='checking';self.task=asyncio.create_task(self.check())
        elif cmd in ('schedule','unschedule'):
            check(self.s.installed and self.info and self.info['version']==a.get('version') and self.state=='staged','STALE')
            self.schedule(cmd=='schedule')
        elif cmd=='install':
            check(self.s.installed and self.info and self.info['version']==a.get('version') and
                  self.origin==channel(self.n) and not self.active() and self.state in ('available','space','retry'),'STALE')
            if a.get('value') is True:self.schedule(True)
            self.state='downloading';self.task=asyncio.create_task(self.stage())
        elif cmd in ('commit','resume'):
            check(self.s.installed and self.state=='staged' and self.info['version']==a.get('version')
                and self.origin==channel(self.n) and not self.active(),'STALE')
            for h in list(self.n.dsh312.hosts.values()):
                if h.ready.is_set():
                    try:await asyncio.wait_for(h.sessions(),6)
                    except Exception:return dict(self.result(),phase='deferred' if self.scheduled() else 'busy')
            check(self.state=='staged' and self.info['version']==a.get('version') and self.origin==channel(self.n),'STALE')
            if cmd=='resume' and (not self.scheduled() or a.get('background') and window_open()):return self.result()
            if busy(self.s):return dict(self.result(),phase='deferred' if self.scheduled() else 'busy')
            if not checked(self.exe,self.info):
                self.state='invalid'
                if self.scheduled():self.schedule(False)
                return self.result()
            if self.scheduled():self.schedule(False)
            try:launch(self.exe,'--activate314')
            except OSError:self.state='retry';return self.result()
            self.state='switching'
            self.s.stop.set()
        return self.result()
