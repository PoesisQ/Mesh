"""Discover a document graph without executing code. All reads stay in its folder."""
import io, json, os, re, secrets, stat, tempfile, threading, time, zipfile
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote
from collections import OrderedDict
from desk import check, Problem
import reader39, parcels
from wire import sha, b64

PAGES={'.html','.htm','.md','.markdown'}
IMAGES={'.png','.jpg','.jpeg','.gif','.webp','.bmp','.avif'}
CODE=PAGES|{'.svg','.css','.js','.mjs','.json','.xml','.webmanifest','.gltf'}
TEXT=CODE|{'.txt','.csv','.tsv','.vtt'}
EXTRA={'.woff','.woff2','.ttf','.otf','.mp4','.webm','.m4v','.mp3','.m4a','.wav','.ogg','.pdf','.ico','.glb','.bin'}
ALLOWED=IMAGES|TEXT|EXTRA
PROTECTED=re.compile(r'(^|/)(?:\.|auth\.|credentials?\.|secrets?[.-]|private[.-]|tokens?[.-]|cookies?[.-]|login data$|local state$|appdata/|node_modules/|__pycache__/)',re.I)
INVALID=re.compile(r'[<>:"|?*\x00-\x1f\x7f\u202a-\u202e\u2066-\u2069]')
RESERVED=re.compile(r'(?i)^(?:con|aux|prn|nul|com[0-9¹²³]|lpt[0-9¹²³])(?:\.|$)')
MIB=1024**2
SCAN_MAX=4096
PART=700*1024
def safe(name):
    return (type(name) is str and 0<len(name)<=1024 and not INVALID.search(name) and
            '\\' not in name and not PROTECTED.search(name) and not parcels.sensitive(name)
            and all(k and k==k.strip() and not k.endswith('.') and not RESERVED.match(k)
                    for k in name.split('/')))

def relative(src,raw):
    if not raw or not isinstance(raw,str):return
    raw=raw.strip()
    if raw.startswith(('#','?','//','/','\\')) or re.match(r'^[\w+.-]+:',raw):return
    value=unquote(re.split('[?#]',raw,maxsplit=1)[0]).replace('\\','/')
    if not value or value.startswith('/'):return
    path=src.split('/')[:-1]
    for k in value.split('/'):
        if k=='..':
            if not path:return
            path.pop()
        elif k not in ('','.'):path.append(k)
    name='/'.join(path)
    if safe(name):return name

CSS=re.compile(r'''(?i)(?:url\s*\(\s*|@import\s+)["']?([^"'\r\n)]+)''')
SCRIPT_REF=re.compile(r"""(?i)(?:\b(?:fetch|import|require|url|load|open)\s*\(\s*|\b(?:src|href|poster)\s*[:=]\s*|\bfrom\s+|(?:^|[\s,:\[=(])(?=[\x22'\x60][^'\x22\x60\r\n]*?/))[\x22'\x60]([^'\x22\x60\n\r]{1,600}?\.[a-z0-9]{1,12}(?:[?#][^'\x22\x60\r\n]*)?)[\x22'\x60]""")
VARIABLE=re.compile(r"""(?:['"\x60])([^'"\x60\r\n<>?*|:]{1,240}/[\w.-]*)(?:['"]\s*\+\s*[\w.$\[\](),]{1,90}\s*\+\s*['"]|\$\{[\w.$\[\](),]{1,90}\})([\w.-]*\.[a-zA-Z0-9]{2,8})(?=['"\x60?#])""")
def scripts(text):
    for m in VARIABLE.finditer(text):yield (m[1],m[2])
    for m in SCRIPT_REF.finditer(text):
        if '$'+'{' not in m[1]:yield m[1]

class Links(HTMLParser):
    def __init__(self):
        super().__init__();self.refs=[];self.tag=''
    def handle_starttag(self,tag,attrs):
        self.tag=tag
        for k,v in attrs:
            if not v:continue
            if k in ('src','poster','href','xlink:href','data-src','data-poster','data-background','data-original','background') or tag=='object' and k=='data':self.refs.append(v)
            elif k in ('srcset','data-srcset','imagesrcset'):
                self.refs.extend(t.strip().split()[0] for t in v.split(',') if t.strip())
            elif k=='style':self.refs.extend(CSS.findall(v))
            elif k.startswith('on'):self.refs.extend(scripts(v))
    def handle_endtag(self,tag):self.tag=''
    def handle_data(self,v):
        if self.tag=='script':self.refs.extend(scripts(v))
        elif self.tag=='style':self.refs.extend(CSS.findall(v))

def references(name,text):
    ext=Path(name).suffix.lower()
    if ext in ('.htm','.html','.svg','.xml'):
        parser=Links();parser.feed(text);parser.close();yield from parser.refs
    if ext in ('.md','.markdown'):
        yield from re.findall(r'!?\[[^\]\n]*\]\(\s*<?([^>\n)]+?)>?(?:\s+"[^"]*")?\)',text)
        yield from re.findall(r'(?m)^\s*\[[^\]\n]+\]:\s*<?([^>\s]+)',text)
    if ext=='.css':yield from CSS.findall(text)
    if ext in {'.js','.mjs','.json','.webmanifest','.gltf'}:yield from scripts(text)

def ident(s):
    check(s.st_nlink==1,'REF_LINK')
    return s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns

def raw(path,identity,offset=0,length=None):
    check(ident(reader39.verified_file(path))==identity,'REF_CHANGED')
    with path.open('rb') as f:
        check(ident(os.fstat(f.fileno()))==identity,'REF_CHANGED')
        f.seek(offset)
        data=f.read() if length is None else f.read(length)
        check(ident(os.fstat(f.fileno()))==identity,'REF_CHANGED')
    check(ident(reader39.verified_file(path))==identity,'REF_CHANGED')
    check(len(data)==min(length if length is not None else identity[2],identity[2]-offset),'REF_CHANGED')
    return data

def scaled(data,pixels):
    from PIL import Image,ImageOps
    with Image.open(io.BytesIO(data)) as im:
        check(im.width*im.height<=90_000_000,'FILE_LIMIT')
        if getattr(im,'is_animated',False) and pixels>260:return data
        im.thumbnail((pixels,pixels))
        thumb=ImageOps.exif_transpose(im)
        out=io.BytesIO()
        thumb.convert('RGBA' if 'A' in thumb.getbands() or 'transparency' in im.info else 'RGB').save(out,'WEBP',quality=82,method=2)
        return out.getvalue()

def directory(root,sub):
    cur=root
    for part in sub.split('/'):
        cur/=part
        st=cur.lstat()
        check(stat.S_ISDIR(st.st_mode) and not getattr(st,'st_file_attributes',0)&1024,'REF_LINK')
    check(cur.resolve(strict=True)==cur,'REF_LINK')
    return cur

class Graph:
    def __init__(self,path,limit,allow=None):
        self.base=path.parent
        self.entry=path.name
        check(safe(self.entry) and path.suffix.lower() in PAGES,'REF_FORMAT')
        self.files={};self.missing=set();self.excluded=set()
        self.cache=OrderedDict();self.time=time.monotonic()
        todo=[(self.entry,self.entry)];seen=set();patterns=set();total=0;self.limit=limit
        while todo:
            name,doc=todo.pop(0)
            ext=Path(name).suffix.lower()
            if ext in PAGES:doc=name
            scope=(name,doc if ext in {'.js','.mjs'} else '')
            if scope in seen:continue
            seen.add(scope);check(len(seen)<=SCAN_MAX,'PAGE_LIMIT310')
            if not safe(name) or ext not in ALLOWED or allow is not None and name not in allow:
                self.excluded.add(name);continue
            try:signature=ident(reader39.verified_file(self.base/name))
            except (Problem,OSError):
                self.missing.add(name);continue
            if signature[2]>limit:
                self.excluded.add(name);continue
            self.files[name]=signature
            if ext not in CODE:continue
            if signature[2]>8*MIB or total+signature[2]>32*MIB:
                self.excluded.add(name+' (未展开)');continue
            data=self.read(name);total+=len(data)
            text=data.decode('utf-8-sig','replace')
            # Browser fetch(), window.open and image src resolve against the host document,
            # even when the script lives in a subdirectory. Module imports resolve against JS.
            if ext in {'.js','.mjs'}:
                refs=[(doc,r) for r in ( (m[1],m[2]) for m in VARIABLE.finditer(text) )]
                for match in SCRIPT_REF.finditer(text):
                    if '${' in match[1]:continue
                    prefix=match[0][:match.start(1)-match.start()]
                    origin=name if re.match(r'(?i)\s*(?:import|from|require|url)\b',prefix) else doc
                    refs.append((origin,match[1]))
            else:
                refs=((name,r) for r in references(name,text))
            for origin,ref in refs:
                if type(ref) is tuple:
                    fake=relative(origin,ref[0]+'XXX'+ref[1])
                    if not fake or '/' not in fake or fake in patterns or Path(fake).suffix.lower() not in IMAGES|{'.svg','.mp4','.webm','.woff','.woff2'}:continue
                    patterns.add(fake);check(len(patterns)<=96,'PAGE_LIMIT310')
                    sub,pattern=fake.rsplit('/',1)
                    if not safe(sub):continue
                    try:
                        if allow is not None:
                            candidates=(p[len(sub)+1:] for p in allow if p.startswith(sub+'/') and '/' not in p[len(sub)+1:])
                        else:
                            candidates=(f.name for f in directory(self.base,sub).iterdir())
                        rx=re.compile(re.escape(pattern).replace('XXX',r'[\w -]+'),re.I)
                        found=[]
                        for i,k in enumerate(candidates):
                            if i>=20000:raise Problem('PAGE_LIMIT310')
                            if rx.fullmatch(k) and safe(k):found.append(sub+'/'+k)
                        if not found:self.missing.add(fake.replace('XXX','…'))
                        todo.extend((item,doc) for item in sorted(found))
                    except OSError:self.missing.add(fake.replace('XXX','…'))
                    except Problem as e:
                        if str(e)=='PAGE_LIMIT310':raise
                        self.excluded.add(fake.replace('XXX','…'))
                else:
                    child=relative(origin,ref)
                    if child and Path(child).suffix:todo.append((child,doc))
                    elif ref.startswith(('../','/','file:')):self.excluded.add('页外路径')
                check(len(todo)<=SCAN_MAX*8,'PAGE_LIMIT310')
        check(self.entry in self.files,'REF_MISSING')
        self.digest=sha(self.read(self.entry))
    def read(self,name,*args):
        check(name in self.files,'REF_UNLISTED')
        return raw(self.base/name,self.files[name],*args)
    def manifest(self):
        return dict(entry=self.entry,sha=self.digest,files=[dict(path=k,size=v[2]) for k,v in self.files.items()],
                    missing=sorted(self.missing),excluded=sorted(self.excluded),size=sum(v[2] for v in self.files.values()))
    def part(self,name,level,offset,amount):
        check(name in self.files and level in ('thumb','view','raw') and type(offset)is int and offset>=0,'REF_UNLISTED')
        size=self.files[name][2];mime=''
        if level!='raw' and Path(name).suffix.lower() in IMAGES and size<=64*MIB:
            key=(name,level)
            check(ident(reader39.verified_file(self.base/name))==self.files[name],'REF_CHANGED')
            data=self.cache.get(key)
            if data is None:
                try:data=scaled(self.read(name),220 if level=='thumb' else 1440)
                except (OSError,ValueError):data=None
                if data is not None and len(data)<=2*MIB:
                    while self.cache and sum(map(len,self.cache.values()))+len(data)>8*MIB:self.cache.popitem(last=False)
                    self.cache[key]=data
            if data is not None:
                size=len(data);chunk=data[offset:offset+amount]
                if data[:4]==b'RIFF':mime='image/webp'
            else:chunk=self.read(name,offset,amount)
        else:chunk=self.read(name,offset,amount)
        check(offset<=size,'INVALID')
        return dict(path=name,offset=offset,size=size,mime=mime,sha=sha(chunk),body=b64(chunk)),len(chunk)
    def archive(self):
        check(sum(v[2] for v in self.files.values())<=self.limit,'FILE_LIMIT')
        with tempfile.TemporaryDirectory(prefix='Mesh-Page-') as folder:
            # Keep the archive available through an ongoing transfer. Move it into a
            # separate private temporary folder only after the last entry verified.
            return self._build_archive(Path(folder).resolve())
    def _build_archive(self,folder):
        path=folder/(Path(self.entry).stem[:64]+'-offline.zip')
        with zipfile.ZipFile(path,'x',allowZip64=True) as out:
            for name,sig in self.files.items():
                with out.open(name,'w',force_zip64=sig[2]>=2**31) as dest:
                    for i in range(0,max(1,sig[2]),4*MIB):dest.write(self.read(name,i,4*MIB))
            if not any(k.casefold()=='mesh-index.json' for k in self.files):
                out.writestr('Mesh-Index.json',json.dumps(self.manifest(),ensure_ascii=False,indent=2).encode())
        check(path.stat().st_size<=self.limit,'FILE_LIMIT')
        temp=tempfile.TemporaryDirectory(prefix='Mesh-Page-')
        dest=Path(temp.name).resolve()/path.name
        path.rename(dest)
        timer=threading.Timer(1900,temp.cleanup);timer.daemon=True;timer.start()
        return dest

_sessions=OrderedDict()
_lock=threading.RLock()
def serve(path,data,scope,limit):
    r=data.get('bundle310');check(type(r)is dict and data.get('manual') is True,'REF_CLICK')
    mode=r.get('mode');bind=(scope,data.get('cid'),data.get('refPage'),path,limit)
    stamp=time.monotonic()
    if mode=='index':
        g=Graph(path,limit)
        check(g.digest==r.get('sha'),'REF_CHANGED')
        key=secrets.token_hex(20)
        with _lock:
            while len(_sessions)>=16:_sessions.popitem(last=False)
            _sessions[key]=(bind,g,threading.Lock())
        return dict(ticket=key,**g.manifest())
    key=r.get('ticket')
    with _lock:
        slot=_sessions.get(key)
        check(slot and slot[0]==bind and stamp-slot[1].time<3600,'REF_CHAT')
        if mode=='close':
            del _sessions[key];return True
        _sessions.move_to_end(key)
    _,g,guard=slot
    with guard:
        g.time=stamp
        check(ident(reader39.verified_file(path))==g.files[g.entry],'REF_CHANGED')
        if mode=='zip':return g.archive()
        if mode=='review':
            check(sum(v[2] for v in g.files.values())<=min(limit,512*MIB),'FILE_LIMIT')
            from delivery310 import render
            g.review=render({name:g.read(name) for name in g.files},g.manifest())
            return [dict(path=name,size=len(d),sha=sha(d)) for name,d in g.review.items()]
        if mode=='material':
            name=r.get('path');off=r.get('offset',0)
            review=getattr(g,'review',{})
            check(name in review and type(off)is int and 0<=off<len(review[name]),'REF_UNLISTED')
            data=review[name][off:off+PART]
            return dict(body=b64(data),sha=sha(data))
        check(mode=='get','INVALID')
        requests=r.get('items')
        check(type(requests)is list and 1<=len(requests)<=12,'INVALID')
        out=[];remaining=PART
        for q in requests:
            item,n=g.part(q['path'],q.get('level','raw'),q.get('offset',0),remaining)
            out.append(item);remaining-=n
            if remaining<32*1024:break
        return out

async def ask(edge,data):
    """Transient receipt for the active preview, never a task or chat."""
    import asyncio
    from wire import uid,now
    edge.can_send()
    check(edge.remote.get('pages310') and data.get('bundle310'),'REF_OLD')
    key=uid()
    pending=vars(edge).setdefault('pending310',{})
    waiting=pending[key]=asyncio.get_running_loop().create_future()
    grant=edge.remote['grant']
    edge.out[key]=dict(id=key,op='native34',action='reference398',grant=grant,until=now()+180,data=data)
    edge.changed()
    try:
        reply=await asyncio.wait_for(waiting,180)
        check(edge.link.ready and grant==edge.remote.get('grant'),'REVOKED')
        check(reply.get('state')=='done',reply.get('reason') or 'REF_IO')
        return json.loads(reply['reply'])
    except asyncio.TimeoutError:raise Problem('TIMEOUT')
    finally:
        pending.pop(key,None);edge.out.pop(key,None)
