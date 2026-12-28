"""Small opaque WS forwarder, no account database and no message storage."""
import asyncio,contextlib,json,re,time,os
from pathlib import Path
from aiohttp import web,WSMsgType
WEB=Path(__file__).resolve().parent/'web'
MAX=42*1024*1024
HEADERS={'X-Content-Type-Options':'nosniff','Referrer-Policy':'no-referrer','Cache-Control':'no-store',
 'Content-Security-Policy':"default-src 'self'; font-src 'self' blob: data:; base-uri 'none'; frame-ancestors 'none'; object-src 'none'; form-action 'none'; img-src 'self' data: blob:; media-src 'self' blob:; connect-src 'self' wss: ws://127.0.0.1:*; style-src 'self' 'unsafe-inline'"}
def asset(r):
    name=r.match_info.get('name','') or 'index.html'
    if name=='viewer398.html':
        return web.FileResponse(WEB/name,headers={**HEADERS,'Content-Security-Policy':"default-src 'none'; sandbox allow-scripts; frame-ancestors 'self'; base-uri 'none'; form-action 'none'; connect-src 'none'; frame-src 'none'; object-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data: blob:; media-src data: blob:; font-src data:"})
    if name not in {'index.html','katex3111.js','katex3111.css','katex3111.txt','math3111.js','highlight3151.js','highlight3151.txt','dsh312.js','dsh312.css','updates314.js','reading321.js','reading321.css','team320.js','team320.css','pilot317.js','pilot317.css','updates314.css','official311.js','preview311.js','reader311.css','pdf311.js','worker311.js','pdf311.txt','assets311.txt','connect.html','materials.js','workspace.js','space.css','collab.css','collab.js','exchanges.js','style.css','desk.js','webjobs.js','always.js','mobile.js','app.webmanifest','flow.css','flow.js','reader39.css','reader39.js','reply395.js','reply395.css','compose396.js','compose396.css','markdown39.js','markdown39.txt','you.css','you.js','dmsans.woff2','han.woff2','dmsans.txt','notosanssc.txt','icon.svg','icon192.png','icon512.png','sw.js'}:raise web.HTTPNotFound()
    return web.FileResponse(WEB/name,headers=HEADERS)
class Hub:
    def __init__(self):
        self.rooms={}
        self.received=0
    async def relay(self,r):
        room=r.match_info['room'];sender=r.match_info['sender']
        if not re.fullmatch('[0-9a-f]{64}',room) or not re.fullmatch('[0-9a-f]{64}',sender):raise web.HTTPNotFound()
        expected=os.environ.get('FAM_ROOM','')
        if expected and expected!=room:raise web.HTTPNotFound()
        if sum(map(len,self.rooms.values()))>=160 or len(self.rooms.get(room,{}))>=20:raise web.HTTPServiceUnavailable()
        ws=web.WebSocketResponse(compress=False,max_msg_size=MAX,heartbeat=15,timeout=2)
        await ws.prepare(r)
        group=self.rooms.setdefault(room,{})
        old=group.get(sender);group[sender]=ws
        if old:await old.close()
        try:
            start=time.monotonic();count=0;vol=0
            async for msg in ws:
                if msg.type!=WSMsgType.TEXT:break
                if time.monotonic()-start>5:start=time.monotonic();count=0;vol=0
                count+=1;vol+=len(msg.data)
                if count>600 or vol>128*1024*1024:break
                target,_,blob=msg.data.partition('|')
                if not blob or (target=='*' and len(blob)>1500) or (target!='*' and not re.fullmatch('[0-9a-f]{64}',target)):break
                self.received+=1
                for addr,peer in list(group.items()):
                    if addr!=sender and target in ('*',addr) and not peer.closed:
                        with contextlib.suppress(ConnectionError,asyncio.TimeoutError):
                            await asyncio.wait_for(peer.send_str(sender+'|'+blob),6)
        finally:
            if group.get(sender) is ws:group.pop(sender,None)
            if not group:self.rooms.pop(room,None)
        return ws
    def app(self):
        app=web.Application(client_max_size=MAX)
        app.router.add_get('/mesh/{room}/{sender}',self.relay)
        app.router.add_get('/ready',lambda r:web.json_response({'fam':298}))
        app.router.add_get('/{name:.*}',asset)
        async def stop(app):
            await asyncio.gather(*(ws.close(code=1001) for g in list(self.rooms.values())for ws in list(g.values())),return_exceptions=True)
        app.on_shutdown.append(stop)
        return app
if __name__=='__main__':
    web.run_app(Hub().app(),host=os.environ.get('FAM_BIND','127.0.0.1'),port=int(os.environ.get('PORT','19840')),access_log=None)
