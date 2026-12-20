"""Managed Mesh transport. Local endpoint identity, single-use sealed invitations."""
import asyncio
import hashlib
import secrets
import time
import aiohttp
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from native import Problem, check
from wire import word

URL = 'wss://kiwi-mesh.meshdesk.workers.dev'


def digest(value):
    return hashlib.sha256(value.encode('ascii')).hexdigest()


def configure(conf):
    token = secrets.token_hex(32)
    conf['managed'] = {'space': digest('mesh316:' + token), 'device': token, 'root': True}


def verify(config):
    check(set(config) == {'url', 'key', 'pin', 'space', 'v', 'until'}
          and config['v'] == 316 and config['url'] == URL and config['pin'] == ''
          and word(config['space'], 64) and word(config['key'], 64)
          and type(config['until']) is int, 'INVITE')
    check(config['until'] >= int(time.time()) - 30, 'CODE_EXPIRED')


def endpoint(conf, pub, action):
    m = conf['managed']
    check(conf['url'] == URL and not conf.get('pin') and word(m['space'], 64)
          and word(m['device'], 64) and word(pub, 64), 'ADDRESS')
    return URL + '/v1/' + m['space'] + '/' + action + '/' + pub


def socket(client, conf, pub, ticket='', **params):
    from fabric import relay_proxy
    protocols = ['mesh316', 'd' + conf['managed']['device']]
    if ticket:
        protocols.append('j' + ticket)
    return client.ws_connect(endpoint(conf, pub, 'attach'), protocols=protocols,
                             proxy=relay_proxy(URL), compress=0, **params)


async def hello(ws):
    raw = await ws.receive_str(timeout=14)
    check(ws.protocol == 'mesh316' and raw.startswith('@') and len(raw) < 1600, 'NOT_RELAY')
    import json
    info = json.loads(raw[1:])
    check(info.get('ready') is True, 'NOT_RELAY')
    return info


async def request(node, op, **params):
    from fabric import relay_proxy
    conf = node.conf
    path = 'https:' + endpoint(conf, node.pub, op)[4:]
    headers = {'Authorization': 'Bearer ' + conf['managed']['device']}
    try:
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=18)) as client:
            async with client.post(path, json=params, headers=headers, allow_redirects=False,
                                   proxy=relay_proxy(URL)) as response:
                check(response.status != 429, 'COMMUNITY_BUSY')
                check(response.status != 409, 'MESH_FULL')
                check(response.status == 200, 'INVITE_FAILED')
                data = await response.json()
                check(conf is node.conf, 'STALE')
                return data
    except (aiohttp.ClientError, TimeoutError) as exc:
        raise Problem('WAIT_LINK') from exc


async def invitation(node):
    from fabric import wrap, token
    check(node.live and node.conf.get('managed'), 'OFFLINE')
    # The relay only sees an encrypted envelope and a verifier. The opening
    # key is carried by the QR fragment and never sent to the relay.
    secret = secrets.token_hex(32)
    space = node.conf['managed']['space']
    box = wrap(AESGCM(bytes.fromhex(secret)), node.conf['key'], 'Mesh316:' + space)
    claim = digest('ticket:' + digest('join:' + secret))
    result = await request(node, 'invite', claim=claim, box=box)
    code = token(dict(v=316, key=secret, pin='', url=URL, space=space, until=result['until']))
    return dict(join=code, phone='https:' + URL[4:] + '/#' + code,
                until=result['until'], claim=claim)


async def redeem(conf, cfg):
    from fabric import unwrap
    from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey
    verify(cfg)
    pub = X25519PrivateKey.from_private_bytes(bytes.fromhex(conf['private'])).public_key().public_bytes_raw().hex()
    conf['managed'] = dict(space=cfg['space'], device=secrets.token_hex(32))
    # A retry can only retrieve the same envelope for the same device.
    for retry in range(2):
        try:
            async with asyncio.timeout(24), aiohttp.ClientSession() as client:
                async with socket(client, conf, pub, digest('join:' + cfg['key'])) as ws:
                    frame = await hello(ws)
                    key = unwrap(AESGCM(bytes.fromhex(cfg['key'])), frame['box'], 'Mesh316:' + cfg['space'])
                    check(word(key, 64), 'INVITE')
                    conf['key'] = key
                    return
        except aiohttp.WSServerHandshakeError as exc:
            raise Problem('COMMUNITY_BUSY' if exc.status == 429 else 'CODE_EXPIRED') from exc
        except (TimeoutError, aiohttp.ClientError, ConnectionError) as exc:
            if retry:
                raise Problem('WAIT_LINK') from exc
            await asyncio.sleep(0.5)


async def first(node, name):
    from fabric import setup
    async with node.oplock:
        # Never replace a pre-existing local, LAN or personal relay network.
        check(not node.conf and not node.worker, 'ALREADY')
        conf = setup(name or '我的电脑', 'web', url=URL)
        configure(conf)
        await node.start(conf)
        return await wait_live(node)


async def wait_live(node):
    check(node.conf and node.conf.get('managed'), 'NOT_RELAY')
    for _ in range(180):
        if node.live:
            return True
        if node.error in ('COMMUNITY_BUSY', 'PAIR_REMOVED'):
            raise Problem(node.error)
        await asyncio.sleep(0.1)
    raise Problem('WAIT_LINK')
