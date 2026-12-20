"""FAM Pair: TLS-pinned direct link and an untrusted folder courier.

The acceptor manually compares a short authentication string. Every link
uses a new X25519 key pair, including after a process restart. Encrypted
application messages are directional, time bounded and replay checked.
"""
import asyncio,base64,contextlib,datetime,hashlib,hmac,ipaddress,json,os,re,secrets,ssl,subprocess,tempfile,time
from pathlib import Path
import aiohttp
from aiohttp import web
from cryptography import x509
from cryptography.hazmat.primitives import hashes,serialization
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives.asymmetric import ec,x25519
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.x509.oid import NameOID
from native import Problem,check
VERSION=298
PORT=19838
LIMIT=42*1024**2
FILE_MAX=16*1024**2
INVITE='FAM-Pair.famlink'
def uid():return secrets.token_hex(16)
def now():return int(time.time())
def encode(x):return json.dumps(x,sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(',',':')).encode('utf8')
def b64(x):return base64.b64encode(x).decode('ascii')
def un64(x):return base64.b64decode(x,validate=True)
def sha(x):return hashlib.sha256(x).hexdigest()
def word(x,n=32):return isinstance(x,str) and re.fullmatch('[a-f0-9]{'+str(n)+'}',x) is not None
def address(ip):
    a=ipaddress.IPv4Address(ip)
    return any(a in ipaddress.ip_network(r) for r in ('10.0.0.0/8','192.168.0.0/16','172.16.0.0/12','100.64.0.0/10','169.254.0.0/16'))
def interfaces():
    if os.name!='nt':return []
    command=r"""$ErrorActionPreference='Stop'
$rows=@(foreach ($net in Get-NetConnectionProfile) {
if ($net.NetworkCategory -eq 'Private' -or $net.NetworkCategory -eq 'DomainAuthenticated') {
foreach ($ip in Get-NetIPAddress -InterfaceIndex $net.InterfaceIndex -AddressFamily IPv4 -ErrorAction SilentlyContinue) {
if ($ip.AddressState -eq 'Preferred') {[pscustomobject]@{ip=$ip.IPAddress;name=$net.InterfaceAlias}}
}}});[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false); ConvertTo-Json -InputObject $rows -Compress"""
    p=subprocess.run([str(Path(os.environ['SystemRoot'])/'System32/WindowsPowerShell/v1.0/powershell.exe'),'-NoProfile','-NonInteractive','-Command',command],timeout=14,capture_output=True,creationflags=0x08000000)
    if p.returncode:return []
    return [x for x in json.loads(p.stdout.decode('utf-8-sig')) if address(x['ip']) and
        (not ipaddress.ip_address(x['ip']).is_link_local or re.search('USB4|Thunderbolt|雷电',x['name'],re.I))]
def credential(work,ip,export=False):
    private=ec.generate_private_key(ec.SECP256R1())
    utc=datetime.datetime.now(datetime.timezone.utc)
    subject=x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,'FAM Pair')])
    cert=(x509.CertificateBuilder().subject_name(subject).issuer_name(subject).serial_number(x509.random_serial_number())
          .public_key(private.public_key()).not_valid_before(utc-datetime.timedelta(minutes=3))
          .not_valid_after(utc+datetime.timedelta(days=365 if export else 1)).add_extension(
              x509.SubjectAlternativeName([x509.IPAddress(ipaddress.ip_address(ip))]),critical=False).sign(private,hashes.SHA256()))
    ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.minimum_version=ssl.TLSVersion.TLSv1_2
    with tempfile.TemporaryDirectory(dir=work)as tmp:
        key=Path(tmp)/'tls.key';pem=Path(tmp)/'tls.crt'
        key.write_bytes(private.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.NoEncryption()))
        pem.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
        ctx.load_cert_chain(str(pem),str(key))
    pin=cert.fingerprint(hashes.SHA256()).hex()
    if export:return ctx,pin,cert.public_bytes(serialization.Encoding.PEM).decode(),private.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.NoEncryption()).decode()
    return ctx,pin
def read_small(path,limit=LIMIT):
    check(path.resolve()==path and path.is_file() and not path.is_symlink() and path.stat().st_size<=limit,'BAD_PACKET')
    with path.open('rb') as f:
        actual=os.fstat(f.fileno()).st_size
        check(actual<=limit,'BAD_PACKET')
        b=f.read(actual+1)
        check(len(b)==actual,'BAD_PACKET')
    check(0<len(b)<=limit,'BAD_PACKET')
    return b
def replace_file(path,data,limit=LIMIT):
    check(path.parent.is_dir() and path.resolve()==path and not path.is_symlink() and len(data)<=limit,'FOLDER')
    tmp=path.with_name('.fam-'+uid()+'.tmp')
    try:
        with tmp.open('xb')as f:f.write(data);f.flush();os.fsync(f.fileno())
        os.replace(tmp,path)
    finally:
        with contextlib.suppress(OSError):tmp.unlink()
def folder_path(s):
    check(isinstance(s,str) and len(s)<1024 and Path(s).is_absolute(),'FOLDER')
    p=Path(s).resolve(strict=True)
    check(p.is_dir() and p!=p.parent,'FOLDER')
    return p
def unpack_invite(value,lab=False):
    check(isinstance(value,dict) and set(value)=={'v','sid','host','pub','pin','expires','until','port','kind'},'INVITE')
    i=value
    check(i['v']==VERSION and word(i['sid']) and word(i['pub'],64),'INVITE')
    check(type(i['expires'])is int and type(i['until'])is int and now()<i['expires']<=now()+1000 and i['expires']<=i['until']<=now()+8*3600+60,'EXPIRED')
    if i['kind']=='lan':
        check((lab and i['host']=='127.0.0.1' or address(i['host'])) and word(i['pin'],64) and i['port']==PORT,'NOT_PRIVATE')
    else:check(i['kind']=='folder' and i['pin']==i['host']=='' and i['port']==0,'INVITE')
    return i

class Link:
    def __init__(self,desk,role,folder=None,lab=False):
        self.desk=desk;self.role=role;self.folder=folder;self.lab=lab
        self.private=x25519.X25519PrivateKey.generate()
        self.pub=self.private.public_key().public_bytes_raw().hex()
        self.remote=None;self.keys={};self.code=''
        self.inv=None;self.seq=0;self.high=-1
        self.state='waiting';self.last=0;self.fault='';self.closed=False
        self.runner=None;self.client=None;self.loop=None;self.pulse=asyncio.Event()
        self.revoked=False;self.lastWritten=0;self.lastRead=None;self.guardAt=0;self.errors=0
    @property
    def other(self):return 'B' if self.role=='A' else 'A'
    @property
    def ready(self):return not self.closed and self.state=='paired' and now()<self.inv['until']
    @property
    def session(self):return self.inv['sid']
    def derive(self,pub):
        check(word(pub,64) and pub!=self.pub,'WRONG_PEER')
        shared=self.private.exchange(x25519.X25519PublicKey.from_public_bytes(bytes.fromhex(pub)))
        actors=[self.pub,pub] if self.role=='A' else [pub,self.pub]
        key=HKDF(algorithm=hashes.SHA256(),length=96,salt=bytes.fromhex(self.session),
                 info=encode(['FAM Pair v298',self.inv,actors])).derive(shared)
        sas=hmac.new(key[64:],b'FAM pair check',hashlib.sha256).hexdigest().upper()[:12]
        return {'A':AESGCM(key[:32]),'B':AESGCM(key[32:64])},' '.join(sas[j:j+4]for j in (0,4,8))
    async def host(self,ip='',hours=4):
        check(self.role=='A' and hours in [1,2,4,8])
        pin=''
        if self.folder is None:
            check((self.lab and ip=='127.0.0.1') or (not self.lab and ip in [i['ip']for i in await asyncio.to_thread(interfaces)]),'NOT_PRIVATE')
            context,pin=credential(self.desk.root,ip)
            server=web.Application(client_max_size=LIMIT,handler_args={'auto_decompress':False})
            server.router.add_post('/pair/v1',self.handle)
            self.runner=web.AppRunner(server,access_log=None,shutdown_timeout=.6)
            await self.runner.setup()
            try:await web.TCPSite(self.runner,ip,PORT,ssl_context=context).start()
            except OSError:await self.runner.cleanup();raise Problem('BUSY_PORT')
            self.guardAt=now()+15
        self.inv=dict(v=VERSION,sid=uid(),host=ip,pub=self.pub,pin=pin,port=PORT if pin else 0,expires=now()+900,until=now()+hours*3600,kind='lan' if pin else 'folder')
        if self.folder:
            await asyncio.to_thread(replace_file,self.folder/INVITE,encode(self.inv))
        self.loop=asyncio.create_task(self.pump())
        return self.inv
    async def join(self,invite):
        self.inv=unpack_invite(invite,self.lab)
        check(self.role=='B' and (self.folder is None)==(invite['kind']=='lan'),'FOLDER')
        self.remote=invite['pub'];self.keys,self.code=self.derive(self.remote)
        self.state='confirm'
        if self.folder is None:
            self.client=aiohttp.ClientSession(trust_env=False,auto_decompress=False,timeout=aiohttp.ClientTimeout(total=12),connector=aiohttp.TCPConnector(limit=1))
        self.loop=asyncio.create_task(self.pump())
    def approve(self,code):
        check(self.role=='A' and not self.closed and self.state=='confirm' and now()<self.inv['expires'],'EXPIRED')
        check(hmac.compare_digest(str(code).upper().replace(' ',''),self.code.replace(' ','')),'CODE_MISMATCH')
        self.state='paired';self.pulse.set()
    def frame(self):
        check(self.remote is not None,'NO_PAIR')
        self.seq+=1
        head=dict(v=VERSION,sid=self.session,src=self.role,pub=self.pub,seq=self.seq,t=now())
        typ='stop' if self.revoked else ('data' if self.ready else 'hello')
        body=dict(type=typ)
        if typ=='data':body.update(self.desk.export())
        iv=secrets.token_bytes(12)
        blob=self.keys[self.role].encrypt(iv,encode(body),encode(head))
        out=encode([head,b64(iv+blob)])
        check(len(out)<=LIMIT,'CAPACITY')
        return out
    def accept(self,raw):
        check(not self.closed and len(raw)<=LIMIT and now()<self.inv['until'],'EXPIRED')
        h,y=json.loads(raw)
        check(type(h)is dict and set(h)=={'v','sid','src','pub','seq','t'} and h['v']==VERSION and h['sid']==self.session and h['src']==self.other,'WRONG_LINK')
        check(type(h['seq'])is int and 0<h['seq']<2**62 and type(h['t'])is int and h['t']<=now()+90 and h['t']>=self.inv['expires']-1000,'STALE')
        if self.remote:check(self.remote==h['pub'],'WRONG_PEER')
        if not self.ready:check(now()<self.inv['expires'],'EXPIRED')
        keys,code=(self.keys,self.code) if self.remote else self.derive(h['pub'])
        blob=un64(y)
        data=json.loads(keys[self.other].decrypt(blob[:12],blob[12:],encode(h)))
        check(isinstance(data,dict) and data.get('type')in ['hello','data','stop'],'BAD_PACKET')
        if h['seq']<=self.high:return
        if self.remote is None:
            check(self.role=='A' and data['type']=='hello','BAD_PACKET')
            self.remote=h['pub'];self.keys=keys;self.code=code;self.state='confirm';self.pulse.set()
        if data['type']=='stop':
            self.state='stopped';self.revoked=True;self.desk.detached(self)
        elif data['type']=='data':
            if self.role=='B' and self.state=='confirm':
                self.state='paired';self.pulse.set()
            check(self.ready,'NO_PAIR')
            self.desk.accept(data)
        elif self.ready and self.role=='A':self.pulse.set()
        self.high=h['seq'];self.last=h['t'];self.fault=''
    async def handle(self,req):
        try:
            check(self.inv and not self.closed and req.remote and (self.lab or address(req.remote)))
            check(req.headers.get('Host')==self.inv['host']+':'+str(PORT) and req.query_string=='' and not req.headers.get('Origin') and req.content_type=='application/octet-stream' and not req.headers.get('Content-Encoding') and req.content_length and req.content_length<LIMIT)
            raw=await req.read()
            if not self.revoked:self.accept(raw)
            return web.Response(body=self.frame(),headers={'Cache-Control':'no-store'})
        except Exception:raise web.HTTPForbidden() from None
    def path(self,role):
        return self.folder/('FAM-'+self.session+'-'+role+'.pack')
    async def push(self):
        if self.remote is None:return
        if self.folder:
            raw=self.frame()
            await asyncio.to_thread(replace_file,self.path(self.role),raw)
            self.lastWritten=now()
        elif self.role=='B':
            fp=aiohttp.Fingerprint(bytes.fromhex(self.inv['pin']))
            async with self.client.post('https://'+self.inv['host']+':'+str(PORT)+'/pair/v1',data=self.frame(),ssl=fp,allow_redirects=False) as resp:
                check(resp.status==200 and resp.content_length and resp.content_length<=LIMIT,'NO_REPLY')
                raw=await resp.read()
                if not self.closed and not self.revoked:self.accept(raw)
    async def pump(self):
        while not self.closed:
            if self.revoked or now()>=self.inv['until'] or (self.state!='paired' and now()>=self.inv['expires']):
                await self.end(False);return
            try:
                if self.folder:
                    p=self.path(self.other)
                    try:stat=await asyncio.to_thread(p.stat)
                    except FileNotFoundError:stat=None
                    if stat and self.lastRead!=(stat.st_mtime_ns,stat.st_size):
                        self.accept(await asyncio.to_thread(read_small,p))
                        self.lastRead=(stat.st_mtime_ns,stat.st_size)
                    if not self.revoked and (self.pulse.is_set() or not self.lastWritten or now()-self.lastWritten>=15):
                        self.pulse.clear();await self.push()
                elif self.role=='B':
                    self.pulse.clear();await self.push()
                else:
                    self.pulse.clear()
                    if not self.lab and now()>=self.guardAt:
                        try:current=await asyncio.to_thread(interfaces)
                        except Exception:current=[]
                        if self.inv['host'] not in [x['ip'] for x in current]:
                            self.fault='NOT_PRIVATE';await self.end(False);return
                        self.guardAt=now()+15
                self.errors=0
                if self.role=='B' and not self.folder:self.fault=''
            except (OSError,asyncio.TimeoutError,aiohttp.ClientError):
                self.fault='WAIT_LINK';self.errors+=1
            except Exception:
                self.fault='PACKET';self.errors+=1
            delay=min(12,1+2*self.errors) if self.errors else (.65 if self.folder else 1.35)
            try:await asyncio.wait_for(self.pulse.wait(),delay)
            except asyncio.TimeoutError:pass
    async def end(self,notify=True):
        if self.closed:return
        self.revoked=True;self.state='stopped';self.desk.detached(self)
        if self.loop and self.loop!=asyncio.current_task():
            self.loop.cancel()
            with contextlib.suppress(asyncio.CancelledError,Exception):await self.loop
        if self.remote and notify:
            with contextlib.suppress(Exception):
                if self.folder or self.client:await asyncio.wait_for(self.push(),3)
                elif self.runner:await asyncio.sleep(1.9)
        if self.role=='A' and self.folder and self.inv:
            with contextlib.suppress(Exception):
                path=self.folder/INVITE
                if read_small(path,4096)==encode(self.inv):path.unlink()
        self.closed=True
        if self.client:await self.client.close()
        if self.runner:await self.runner.cleanup()
        self.private=None;self.keys={}
