"""Explicit, short-lived device discovery on a selected private interface."""
import asyncio,base64,contextlib,hashlib,json,secrets,socket,time
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from wire import now,sha,encode,word,b64,un64,interfaces,check,Problem
GROUP='239.255.98.38'
PORT=19841
ALPHABET='23456789ABCDEFGHJKMNPQRSTUVWXYZ'
def cipher(pin,salt):
    pin=pin.upper().replace(' ','')
    check(len(pin)==12 and all(k in ALPHABET for k in pin),'CODE_MISMATCH')
    return AESGCM(hashlib.scrypt(pin.encode(),salt=salt,n=2**14,r=8,p=1,dklen=32))
def invite(name,ip,text):
    pin=''.join(secrets.choice(ALPHABET)for _ in range(12))
    salt=secrets.token_bytes(20);iv=secrets.token_bytes(12)
    meta=dict(v='fam3',ip=ip,name=name,until=now()+300,salt=salt.hex())
    msg=dict(meta,body=b64(iv+cipher(pin,salt).encrypt(iv,text.encode(),encode(meta))))
    return ' '.join(pin[j:j+4]for j in (0,4,8)),encode(msg)
def parse(raw,source):
    check(100<len(raw)<=1480,'INVITE')
    d=json.loads(raw)
    check(set(d)=={'v','ip','name','until','salt','body'} and d['ip']==source and d['v']=='fam3','INVITE')
    check(type(d['until'])is int and now()<d['until']<=now()+350 and word(d['salt'],40),'EXPIRED')
    check(isinstance(d['name'],str) and 0<len(d['name'])<=30 and isinstance(d['body'],str),'INVITE')
    return d
def reveal(msg,pin):
    d=msg.copy();check(d['until']>now(),'EXPIRED')
    try:
        data=un64(d.pop('body'))
        return cipher(pin,bytes.fromhex(d['salt'])).decrypt(data[:12],data[12:],encode(d)).decode()
    except Exception:raise Problem('CODE_MISMATCH') from None
async def publish(n,ip,data):
    with socket.socket(socket.AF_INET,socket.SOCK_DGRAM,socket.IPPROTO_UDP) as s:
        s.setsockopt(socket.IPPROTO_IP,socket.IP_MULTICAST_TTL,1)
        s.setsockopt(socket.IPPROTO_IP,socket.IP_MULTICAST_IF,socket.inet_aton(ip))
        s.bind((ip,0));s.setblocking(False)
        while n.lan and n.live and now()<n.nearUntil:
            await asyncio.get_running_loop().sock_sendto(s,data,(GROUP,PORT))
            await asyncio.sleep(1.0)
async def broadcast(n):
    check(n.lan and n.live,'NOT_PRIVATE')
    if n.advert:n.advert.cancel()
    ip=n.conf['ip']
    pin,msg=await asyncio.to_thread(invite,n.conf['name'],ip,n.invitations()['join'])
    n.nearUntil=now()+300
    n.advert=asyncio.create_task(publish(n,ip,msg))
    return pin
async def listen(n):
    addrs=[i['ip'] for i in await asyncio.to_thread(interfaces)]
    check(addrs,'NOT_PRIVATE')
    n.found={}
    async def wait(ip):
        with socket.socket(socket.AF_INET,socket.SOCK_DGRAM,socket.IPPROTO_UDP) as s:
            s.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
            s.bind((ip,PORT));s.setblocking(False)
            s.setsockopt(socket.IPPROTO_IP,socket.IP_ADD_MEMBERSHIP,socket.inet_aton(GROUP)+socket.inet_aton(ip))
            end=time.monotonic()+3.3
            while time.monotonic()<end and len(n.found)<14:
                try:msg,src=await asyncio.wait_for(asyncio.get_running_loop().sock_recvfrom(s,1536),max(end-time.monotonic(),.01))
                except asyncio.TimeoutError:return
                with contextlib.suppress(Exception):
                    val=parse(msg,src[0]);n.found[val['salt']]=val
    await asyncio.gather(*(wait(ip)for ip in addrs[:5]),return_exceptions=True)
    return [dict(id=k,name=d['name'])for k,d in n.found.items()]
