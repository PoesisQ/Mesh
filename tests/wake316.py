"""Exercise cold Edge profiles and the Mesh MV3 worker with an isolated journal.

The fixture substitutes loopback for native messaging. It never mounts the user's
profile, registers a native host, navigates to a provider, or sends a prompt.
"""
import asyncio
import json
import tempfile
from pathlib import Path
from unittest.mock import Mock

from aiohttp import web
from playwright.async_api import async_playwright

from automation34 import Automation
from browserwake import BrowserWake, Target
from main import Node
from webjobs import Jobs
from wire import now, uid


async def exercise(root, channel):
    journal = root / 'journal'
    journal.mkdir()
    node = Node(journal)
    jobs = Jobs(node)
    auto = Automation(jobs)
    seen = asyncio.Queue()
    offers = asyncio.Queue()
    nonce = uid()

    async def receive(req):
        packet = await req.json()
        assert packet['cmd'] == 'poll'
        item = auto.browser(packet)
        await seen.put(packet['profile'])
        if item:
            await offers.put((packet['profile'], item['id'], item['phase']))
        return web.json_response(None)  # no navigation or click on a provider

    app = web.Application()
    app.router.add_post('/'+nonce, receive)
    server = web.AppRunner(app, access_log=None)
    await server.setup()
    await web.TCPSite(server, '127.0.0.1', 0).start()
    try:
        ext = root/'probe'
        ext.mkdir()
        src = Path('web-control')
        for name in ('site.js', 'history311.js'):
            (ext/name).write_bytes((src/name).read_bytes())
        (ext/'manifest.json').write_text(json.dumps({
            'manifest_version':3, 'name':'Mesh wake QA', 'version':'1',
            'background':{'service_worker':'runner.js'}, 'permissions':['storage','alarms'],
            'host_permissions':['http://127.0.0.1/*']}))
        runner = (src/'runner.js').read_text('utf8')
        transport = """async function rpc(cmd,args={}){
          return (await fetch('http://127.0.0.1:%d/%s',{method:'POST',
            body:JSON.stringify({cmd,profile:await identity,...args})})).json()
        }
        """ % (server.addresses[0][1], nonce)
        script = runner[:runner.index('async function rpc(')] + transport + runner[runner.index('async function page('):]
        (ext/'runner.js').write_text(script,'utf8')
        async with async_playwright() as pw:
            data = root/'isolated'
            async def context(name):
                return await pw.chromium.launch_persistent_context(
                    data, channel=channel, headless=True, args=[
                        '--profile-directory='+name, '--start-minimized',
                        '--disable-extensions-except='+str(ext), '--load-extension='+str(ext)])
            async def identity(name):
                ctx = await context(name)
                try:
                    return await asyncio.wait_for(seen.get(), 15)
                finally:
                    await ctx.close()
                    while not seen.empty():
                        seen.get_nowait()
            p = await identity('Profile 1')
            q = await identity('Default')
            assert p != q
            url = 'https://gemini.google.com/app/test-wake316'
            auto.bind(dict(profile=p, url=url))
            route = next(r for r in auto.routes.values() if r['url']==url)
            auto.command(dict(cmd='save', id=route['id'], cwd=str(journal), agents396=[]))
            target = Target('Edge', 'Profile 1', root/'msedge.exe', 'a'*64, 'QA')
            clock = [now()]
            starts = []
            def start(choice):
                starts.append(asyncio.create_task(context(choice.directory)))
                return Mock()
            wake = BrowserWake(auto, lambda:[target], start, lambda:clock[0])
            auto.wake = wake
            await wake.command(dict(cmd='set', profile=p, target=target.key))
            k = jobs.submit(dict(url=url, prompt=uid(), files=[]))['id']
            jobs.change(jobs.rows[k], 'waiting', baseline='b'*64)
            await wake.tick()
            assert not starts
            # Advance the offline timer only. The resumed heartbeat is real.
            auto.heartbeat[p] -= 45
            wake.started -= 30
            await wake.tick()
            clock[0] += 6
            await wake.tick()
            assert len(starts)==1
            ctx = await starts[0]
            try:
                assert await asyncio.wait_for(offers.get(), 15) == (p, k, 'waiting')
                await wake.tick()
                assert wake.state(p)=='online' and len(starts)==1
                assert jobs.rows[k]['phase']=='waiting' and all(t.url=='about:blank' for t in ctx.pages)
                print('PASS: two isolated browser profiles, MV3 poll, correct restored identity, original read-only job')
            finally:
                await ctx.close()
    finally:
        await server.cleanup()


if __name__=='__main__':
    import sys
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        asyncio.run(exercise(Path(d).resolve(), sys.argv[1] if len(sys.argv)>1 else 'msedge'))
