"""Optional five minute server expiry check with two throwaway networks."""
import asyncio
import os
import secrets
import time
from types import SimpleNamespace
import aiohttp
from fabric import setup, untoken
import managed316 as hosted

def fresh():
    conf=setup('TTL test','web',url=hosted.URL)
    hosted.configure(conf)
    return SimpleNamespace(conf=conf,pub=secrets.token_hex(32),live=True)

async def test():
    assert os.environ.get('MESH_HOSTED_TEST')=='yes'
    a,b=fresh(),fresh()
    # Same synthetic device ID in different spaces; no other devices addressed.
    b.pub=a.pub
    async with aiohttp.ClientSession() as client:
        async with hosted.socket(client,a.conf,a.pub) as sa, hosted.socket(client,b.conf,b.pub) as sb:
            for desk in (sa,sb):assert (await hosted.hello(desk))['alone']
            inv=await hosted.invitation(a)
            code=untoken(inv['join'])
            proof=hosted.digest('join:'+code['key'])
            async def expect_denied(room):
                candidate={'url':hosted.URL,'pin':'','managed':dict(space=room['managed']['space'],device=secrets.token_hex(32))}
                try:
                    async with hosted.socket(client,candidate,secrets.token_hex(32),proof):
                        raise AssertionError('unexpected admission')
                except aiohttp.WSServerHandshakeError as e:assert e.status==403
            await expect_denied(b.conf)
            await sa.send_str('@ping')
            await sb.send_str('@ping')
            for desk in (sa,sb):assert await desk.receive_str(timeout=6)=='@pong'
            print('Hosted cross-space invite rejected, independent sockets for matching ID.',flush=True)
        # Exercise the server deadline independently of the QR reader's clock check.
        await asyncio.sleep(max(303,code['until']-time.time()+4))
        await expect_denied(a.conf)
        print('Server refused unused expired invitation after five minutes.',flush=True)
if __name__=='__main__':asyncio.run(test())
