"""Three isolated clients, native code under test. Synthetic data only."""
import asyncio,os,json,time,sys,subprocess,contextlib
from pathlib import Path
from playwright.async_api import async_playwright
async def wait(predicate,timeout):
    end=time.monotonic()+timeout
    while time.monotonic()<end:
        if predicate():return
        await asyncio.sleep(.2)
    raise TimeoutError('Mesh did not start')
from wire import uid,sha
from urllib.parse import urlsplit
import aiohttp
class App:
    def __init__(self,folder,exe):
        self.root=folder
        cmd=[exe] if exe else [sys.executable,'-B','src/main.py']
        self.proc=subprocess.Popen([*cmd,'--no-open','--home',str(folder)],creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0),stdout=subprocess.DEVNULL)
    async def ready(self):
        f=self.root/'running'
        await wait(f.is_file,55)
        self.url=f.read_text('utf8')
        self.origin=self.url.split('/#')[0]
        self.head={'Authorization':'Bearer '+self.url.split('#desk-')[1],'Origin':self.origin}
    async def post(self,op,**kwargs):
        async with aiohttp.ClientSession() as c:
            async with c.post(self.origin+'/api',headers=self.head,json=dict(op=op,**kwargs))as r:
                resp=await r.json()
                if not resp.get('ok'):raise ValueError(resp['error'])
                return resp['value']
    async def until(self,predicate,timeout=25):
        end=time.monotonic()+timeout
        while time.monotonic()<end:
            data=await self.post('state')
            if predicate(data):return data
            await asyncio.sleep(.2)
        raise RuntimeError('timeout, states '+str([c['state']for c in data['contacts']])+' '+data.get('fault',''))
    async def end(self):
        with contextlib.suppress(Exception):await self.post('exit')
        try:await asyncio.to_thread(self.proc.wait,12)
        except subprocess.TimeoutExpired:self.proc.terminate()
def role(pg,name):return pg.get_by_role('button',name=name,exact=True).last
async def click(pg,name):await role(pg,name).click(timeout=6000)
async def visible(pg,s):await pg.get_by_text(s,exact=False).first.wait_for(timeout=17000)
