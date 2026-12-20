"""Authenticated local conversation file actions. Never registered as peer operations."""
import asyncio,ctypes,hashlib,os,re,secrets,stat,subprocess,time
from aiohttp import web
from switchboard import HEADERS
from urllib.parse import unquote
from pathlib import Path
from desk import check,Problem

ANDROID_DOWNLOAD='https://github.com/PoesisQ/Mesh/releases/latest/download/Mesh-Android.apk'

def installation(node):
    end=(node.conf or {}).get('url','')
    check(end.startswith('wss://') and not node.conf.get('pin'),'ADDRESS')
    slug=hashlib.sha256(('Kiwi-Android-39:'+node.provision()['room']).encode()).hexdigest()
    return 'https://'+end[6:].rstrip('/')+'/install/'+slug+'/Mesh-3.15.4.apk'

def decode(target):
    p=unquote(target).replace('\\','/')
    if p.lower().startswith('file:///'):p=p[8:]
    if re.match('^/[A-Za-z]:/',p):p=p[1:]
    return p


PICTURES={'.png','.jpg','.jpeg','.gif','.webp','.avif','.bmp'}
MEDIA={'.mp4':'video/mp4','.webm':'video/webm','.m4v':'video/mp4','.mov':'video/quicktime',
       '.mp3':'audio/mpeg','.wav':'audio/wav','.ogg':'audio/ogg','.m4a':'audio/mp4'}
# Common Markdown links, including paths with spaces, angle brackets, and balanced parentheses.
LINK=re.compile(r'''\]\(\s*(<[^>\r\n]+>|[^()\r\n]+(?:\([^()\r\n]*\)[^()\r\n]*)*)\)''')
BACKTICK=re.compile(r'(?<!\x60)\x60((?:file:///|/)?[a-zA-Z]:[\\/][^\x60\r\n]+)\x60(?!\x60)',re.I)
# A standalone path on its own line is also an explicit reference.
PLAIN=re.compile(r'^[ \t]*((?:file:///|/)?[a-zA-Z]:[\\/][^\x60<>"|\r\n]+\.[a-z0-9_]{1,16})[ \t]*\r?$',re.I|re.M)
def targets(rows):
    for row in rows:
        for pattern in (LINK,BACKTICK,PLAIN):
            for m in pattern.finditer(row.get('text','')):
                raw=m[1].strip()
                yield decode(raw.strip('<> '))
                if pattern==LINK and not raw.startswith('<'):
                    clean=re.sub(r"""\s+(?:"[^"]*"|'[^']*')$""","",raw)
                    if raw!=clean:yield decode(clean)

def check_disk(p):
    check(p.is_absolute() and not str(p).startswith('\\\\'),'REF_LOCAL_ONLY')
    if os.name=='nt':
        check(re.fullmatch('[a-zA-Z]:',p.drive),'REF_LOCAL_ONLY')
        drive=ctypes.windll.kernel32.GetDriveTypeW(str(p.anchor))
        check(drive not in (0,1),'REF_DRIVE')
        check(drive in (2,3,5,6),'REF_LOCAL_ONLY')
    for folder in reversed(p.parents):
        if folder==Path(p.anchor):continue
        attrs=folder.lstat()
        check(not stat.S_ISLNK(attrs.st_mode) and not (getattr(attrs,'st_file_attributes',0)&0x400),'REF_LINK')
    meta=p.lstat()
    check(not stat.S_ISLNK(meta.st_mode) and not (getattr(meta,'st_file_attributes',0)&0x400),'REF_LINK')
    check(stat.S_ISREG(meta.st_mode),'REF_FOLDER')
    check(p.resolve(strict=True)==p,'REF_LINK')
    return meta

def verified_file(p):
    try:return check_disk(p)
    except (FileNotFoundError,NotADirectoryError):raise Problem('REF_MISSING')
    except PermissionError:raise Problem('REF_PERMISSION')
    except OSError:raise Problem('REF_IO')

def reference(node,a,page=None):
    chat=node.chats.get(a.get('cid')) if page is None else page
    ref=a.get('target','')
    check(chat and isinstance(ref,str) and 0<len(ref)<=8192,'REF_CHAT')
    path=decode(ref)
    check(path and not path.startswith('/') and not re.search(r'[:\x00-\x1f]',re.sub(r'^[a-zA-Z]:/','',path)),'REF_LOCAL_ONLY')
    check(not a.get('to') and any(dest==path for dest in targets(chat.get('rows',[]))),'REF_UNLISTED')
    base=chat.get('cwd') or (node.root/'work'/chat['id'] if chat.get('id') else '')
    root=Path(base)
    has_root=bool(base) and not chat.get('needsFolder37') and root.is_absolute() and root.parent!=root
    inline=a.get('inline') is True
    manual=a.get('manual') is True and not inline
    p=Path(path)
    if not p.is_absolute():
        check(has_root,'REF_PROJECT')
        p=root/p
    check(not any(k.endswith(('.',' ')) and k!='..' for k in p.parts),'REF_LOCAL_ONLY')
    p=Path(os.path.normpath(p))
    in_project=has_root and p.is_relative_to(root)
    # Decide before touching an outside volume. Even existence checks are deferred until a click.
    if not manual:check(in_project,'REF_CLICK')
    check(manual or inline,'REF_CLICK')
    # Keep the desktop's private credential and application-data boundaries.
    check(not any(k.startswith('.') for k in (p.relative_to(root).parts if in_project else p.parts[1:])),'REF_PRIVATE')
    check(p.name.lower() not in {'auth.json','credentials.json','id_rsa','id_ed25519','profile.key'} and
          p.suffix.lower() not in {'.p12','.pfx','.key','.pem','.kdbx','.dpapi'},'REF_PRIVATE')
    check(not p.is_relative_to(node.root) or in_project,'REF_PRIVATE')
    check(not any(Path(k).is_reserved() for k in p.parts[1:]),'REF_LOCAL_ONLY')
    info=verified_file(p)
    if inline:check(info.st_size<=12*1024*1024 and p.suffix.lower() in PICTURES,'REF_CLICK')
    return p

def reveal(p):
    check(os.name=='nt','REF_LOCAL_ONLY')
    subprocess.Popen([str(Path(os.environ['SystemRoot'])/'explorer.exe'),'/select,',str(p)],shell=False)
    return True

class LocalFiles:
    """Opaque loopback URLs for native media range requests. No file paths or owner tokens in URLs."""
    def __init__(self):
        self.streams={}
        self.pages={}
    def remember(self,a,data,chat):
        while len(self.pages)>=10:self.pages.pop(next(iter(self.pages)))
        token=secrets.token_hex(24)
        self.pages[token]=(time.monotonic(),a.get('cid'),dict(id=a.get('cid'),cwd=chat.get('cwd'),needsFolder37=chat.get('needsFolder37'),rows=data['rows']))
        return dict(data,refPage=token)
    async def action(self,n,a):
        if a.get('release'):
            self.streams.pop(a['release'],None)
            return True
        page=None
        if a.get('refPage'):
            record=self.pages.get(a['refPage'])
            check(record and record[1]==a.get('cid') and time.monotonic()-record[0]<3600,'REF_CHAT')
            page=record[2]
        p=await asyncio.to_thread(reference,n,a,page)
        if a.get('bundle310'):
            import bundle310,storage35
            return await asyncio.to_thread(bundle310.serve,p,a,('local',id(n)),storage35.MAX)
        if a.get('mode'):
            check(a.get('manual') is True and not a.get('inline'),'REF_CLICK')
            if a['mode']=='reveal':return await asyncio.to_thread(reveal,p)
            meta=await asyncio.to_thread(verified_file,p)
            if a['mode']=='info':return dict(name=p.name,size=meta.st_size)
            check(a['mode']=='play' and p.suffix.lower() in MEDIA,'REF_FORMAT')
            now=time.monotonic()
            self.streams={k:v for k,v in self.streams.items() if now-v[0]<3600}
            while len(self.streams)>=24:self.streams.pop(next(iter(self.streams)))
            key=secrets.token_hex(32)
            self.streams[key]=(now,p,(meta.st_dev,meta.st_ino,meta.st_size,meta.st_mtime_ns))
            return dict(key=key,size=meta.st_size,mime=MEDIA[p.suffix.lower()])
        return p

    async def attachment(self,r,p):
        # Serve exactly this file. FileResponse may negotiate a different .gz/.br sibling.
        meta=await asyncio.to_thread(verified_file,p)
        identity=(meta.st_dev,meta.st_ino,meta.st_size,meta.st_mtime_ns)
        return await self.send(r,p,identity)

    async def stream(self,r):
        key=r.match_info['handle']
        session=self.streams.get(key)
        if r.headers.get('Sec-Fetch-Site','same-origin')!='same-origin' or not session or time.monotonic()-session[0]>3600:
            raise web.HTTPNotFound()
        _,p,identity=session
        try:return await self.send(r,p,identity,key)
        except (OSError,Problem):raise web.HTTPGone()

    async def send(self,r,p,identity,key=None):
        try:
            meta=await asyncio.to_thread(verified_file,p)
            check(identity==(meta.st_dev,meta.st_ino,meta.st_size,meta.st_mtime_ns),'REF_CHANGED')
            f=await asyncio.to_thread(p.open,'rb')
        except (FileNotFoundError,NotADirectoryError):raise Problem('REF_MISSING')
        except PermissionError:raise Problem('REF_PERMISSION')
        except OSError:raise Problem('REF_IO')
        with f:
            meta=os.fstat(f.fileno())
            check(identity==(meta.st_dev,meta.st_ino,meta.st_size,meta.st_mtime_ns),'REF_CHANGED')
            if key:
                if self.streams.get(key) is None:raise web.HTTPGone()
                self.streams[key]=(time.monotonic(),p,identity)
            size=meta.st_size
            start,end=0,size
            headers={**HEADERS,'Cross-Origin-Resource-Policy':'same-origin','X-Content-Type-Options':'nosniff'}
            if key:headers.update({'Content-Type':MEDIA[p.suffix.lower()],'Accept-Ranges':'bytes'})
            else:headers.update({'Content-Type':'application/octet-stream','Content-Disposition':'attachment'})
            partial=bool(key) and 'Range' in r.headers
            if partial:
                try:
                    part=r.http_range
                    start=part.start or 0
                    start=max(size+start,0) if start<0 else start
                    end=min(part.stop if part.stop is not None else size,size)
                    if start>=end:raise ValueError()
                except (ValueError,OverflowError):raise web.HTTPRequestRangeNotSatisfiable(headers={'Content-Range':f'bytes */{size}'})
                headers['Content-Range']=f'bytes {start}-{end-1}/{size}'
            resp=web.StreamResponse(status=206 if partial else 200,headers=headers)
            resp.content_length=end-start
            await resp.prepare(r)
            if r.method!='HEAD':
                f.seek(start)
                left=end-start
                try:
                    while left:
                        chunk=await asyncio.to_thread(f.read,min(262144,left))
                        if not chunk:
                            if r.transport:r.transport.close()
                            return resp
                        await resp.write(chunk);left-=len(chunk)
                except OSError:
                    if r.transport:r.transport.close()
                    return resp
            await resp.write_eof()
            return resp
