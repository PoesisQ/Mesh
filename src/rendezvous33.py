"""Short-lived handover. A transfer file carries routing metadata and a
public key. The network invitation stays on A until an authenticated, live B
requests it. Persist neither the human code nor the private session keys."""
import asyncio,hashlib,re,secrets,time
from urllib.parse import urlsplit
import aiohttp
from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey,X25519PublicKey
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from fabric import valid_url,relay_proxy,untoken,wrap,unwrap,sha
ALPHABET='ABCDEFGHJKLMNPQRSTUVWXYZ23456789'
def require(test):
    if not test:raise ValueError('LINK')
def key_for(code,salt):
    raw=re.sub(r'[\s-]','',code).upper()
    require(len(raw)==16 and all(c in ALPHABET for c in raw))
    return hashlib.scrypt(raw.encode(),salt=salt,n=2**14,r=8,p=1,dklen=32,maxmem=64*1024*1024)
def pub(key):return key.public_key().public_bytes_raw().hex()
def session(priv,peer,psk,head):
    shared=priv.exchange(X25519PublicKey.from_public_bytes(bytes.fromhex(peer)))
    return AESGCM(HKDF(algorithm=hashes.SHA256(),length=32,salt=psk,info=head.encode()).derive(shared))
def check(t):
    require(set(t)=={'host','room','endpoint','until','owner'})
    for k in ('host','room','owner'):require(re.fullmatch('[0-9a-f]{64}',t[k]))
    valid_url(t['endpoint'],'')
    require(t['endpoint'].startswith('wss://') and '.' in urlsplit(t['endpoint']).hostname)
    require(0<t['until']-time.time()<1900)
def create(s,room,seconds=1200):
    require(s['live'] and not s.get('pin') and s['kind'] in ('web','join'))
    code=''.join(secrets.choice(ALPHABET) for _ in range(16))
    priv=X25519PrivateKey.generate()
    t=dict(host=pub(priv),room=room,endpoint=s['endpoint'],until=int(time.time())+seconds,owner=s['selfId'])
    check(t)
    salt=secrets.token_bytes(16);psk=key_for(code,salt)
    payload=b'Kiwi33\n'+salt+wrap(AESGCM(psk),t,'FAM33-ticket').encode()
    return payload,' '.join(code[i:i+4]for i in range(0,16,4)),(priv,t,psk)
def parse(payload,code):
    require(90<len(payload)<1700 and payload.startswith(b'Kiwi33\n'))
    psk=key_for(code,payload[7:23])
    t=unwrap(AESGCM(psk),payload[23:].decode(),'FAM33-ticket')
    check(t)
    return t,psk
def validate_invite(t,value):
    x=untoken(value)
    require(x['url']==t['endpoint'] and not x['pin'] and sha(bytes.fromhex(x['key'])+b'room')==t['room'])
def connect(c,t,k):
    return c.ws_connect(t['endpoint']+'/mesh/'+t['room']+'/'+pub(k),max_msg_size=4096,heartbeat=20,compress=0,proxy=relay_proxy(t['endpoint']))
async def host(context,get_invite,notify,stop):
    key,t,psk=context
    check(t)
    used=None
    async with asyncio.timeout(max(0,t['until']-time.time())):
        while not stop.is_set():
            try:
                async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=15),trust_env=False)as c:
                    async with connect(c,t,key)as ws:
                        notify('ready')
                        while not stop.is_set():
                            try:msg=await ws.receive_str(timeout=1.5)
                            except asyncio.TimeoutError:continue
                            try:
                                other,raw=msg.split('|',1)
                                if not raw.startswith('K33.') or not re.fullmatch('[a-f0-9]{64}',other) or (used and other!=used):continue
                                head=t['host']+other
                                box=session(key,other,psk,head)
                                d=unwrap(box,raw[4:],head+'B')
                                if d=={'op':'ack'} and used==other:return True
                                if d!={'op':'request'}:continue
                            except Exception:continue
                            if stop.is_set()or time.time()>=t['until']:return False
                            value=get_invite(t)
                            validate_invite(t,value)
                            used=other
                            await ws.send_str(other+'|K33.'+wrap(box,{'invite':value},head+'A'))
                            notify('sent')
            except (aiohttp.ClientError,ConnectionError,asyncio.TimeoutError,TypeError):
                if not stop.is_set():
                    notify('retry');await asyncio.sleep(2)
    return False
async def fetch(parsed,timeout=36):
    t,psk=parsed
    check(t)
    k=X25519PrivateKey.generate();head=t['host']+pub(k)
    box=session(k,t['host'],psk,head)
    async with asyncio.timeout(min(timeout,t['until']-time.time())):
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=15),trust_env=False) as c:
            async with connect(c,t,k) as ws:
                while True:
                    await ws.send_str(t['host']+'|K33.'+wrap(box,{'op':'request'},head+'B'))
                    try:
                        async with asyncio.timeout(3):
                            while True:
                                msg=await ws.receive_str()
                                if msg.startswith(t['host']+'|K33.'):break
                    except asyncio.TimeoutError:continue
                    value=unwrap(box,msg.split('|K33.',1)[1],head+'A')['invite']
                    validate_invite(t,value)
                    await ws.send_str(t['host']+'|K33.'+wrap(box,{'op':'ack'},head+'B'))
                    return value
