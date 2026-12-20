"""Opt-in test. Uses two fresh hosted networks and temporary clients. No user profile."""
import asyncio, os, subprocess, secrets, tempfile, sys, hashlib, base64
from pathlib import Path
import aiohttp
from playwright.async_api import async_playwright
from ui_mesh import App

async def until(page, expression, timeout=25000):
    for _ in range(timeout//250):
        if await page.evaluate('()=>!!('+expression+')'):return
        await asyncio.sleep(.25)
    print('Pocket status:',await page.evaluate('()=>[typeof state!=="undefined"&&state?.live,typeof state!=="undefined"&&state?.fault,document.querySelector("main")?.innerText?.slice(0,60)]'),flush=True)
    raise RuntimeError('timeout: '+expression)

async def scan(p, app, root, jar):
    desk=await p.new_page(viewport={'width':1100,'height':770},reduced_motion='reduce')
    await desk.goto(app.url)
    await desk.locator('#settings').click()
    layer=desk.locator('#layer')
    await layer.get_by_role('button',name='添加设备',exact=True).click()
    async with desk.expect_response(lambda r:r.url.endswith('/api') and r.request.post_data_json.get('op')=='invite',timeout=34000) as event:
        await layer.get_by_role('button',name='手机扫码',exact=True).click()
    data=(await (await event.value).json())['value']
    png=root/'scan.png'
    await layer.locator('img.qr').screenshot(path=png)
    try:
        digest=subprocess.check_output(['java','-cp',os.pathsep.join([str(jar),str(root)]),'ReadCode39',str(png)]).decode()
        assert digest==hashlib.sha256(data['phone'].encode()).hexdigest()
    finally:png.unlink(missing_ok=True)
    await desk.close()
    return data

async def join(p, app, invitation):
    page=await p.new_page(viewport={'width':393,'height':851},is_mobile=True,has_touch=True)
    page.on('pageerror',lambda e:print('script error',e.name,flush=True))
    await page.goto(invitation['phone'],wait_until='domcontentloaded')
    await until(page,"typeof state!=='undefined'&&state?.managed316&&state.live&&state.contacts.some(c=>c.code&&c.online)",timeout=26000)
    peer=await page.evaluate("()=>state.contacts.find(c=>c.code&&c.online)")
    host=await app.until(lambda s:any(c['online'] and c['code'] for c in s['contacts']))
    phone,=[c for c in host['contacts'] if c['online'] and c['code']]
    assert phone['code'] and phone['code']==peer['code']
    await app.post('trust',to=phone['id'],code=phone['code'])
    await page.evaluate("a=>api(a)",dict(op='trust',to=peer['id'],code=peer['code']))
    await app.until(lambda s:s['contacts'][0]['state']=='paired')
    await app.post('grant',to=phone['id'],models={},turns=0,receive=True,hours=1)
    await until(page,"state.contacts[0]?.state==='paired'&&!!state.contacts[0]?.peer?.grant")
    return page,phone['id']

async def run(exe):
    assert os.environ.get('MESH_HOSTED_TEST')=='yes'
    jar=Path(os.environ['LOCALAPPDATA'])/'FAM/AndroidSDK/zxing.jar'
    assert hashlib.sha256(jar.read_bytes()).hexdigest()=='8d8064c1636fdaef7189dd9055c7d59950a8940a12f2293956446ec3c109fd82'
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        root=Path(tmp)
        subprocess.run(['javac','-cp',str(jar),'-d',tmp,'tests/ReadCode39.java'],check=True)
        a,b,c=[App(root/f,exe) for f in ('a','b','c')]
        try:
            await asyncio.gather(*(x.ready() for x in (a,b,c)))
            async with async_playwright() as pw:
                p=await pw.chromium.launch(channel='msedge',headless=True)
                try:
                    inv=await scan(p,a,root,jar)
                    print('Desktop -> visible QR verified with ZXing',flush=True)
                    q,mid=await join(p,a,inv)
                    print('A paired',flush=True)
                    try:await c.post('open',kind='join',name='Lab C',invite=inv['join'])
                    except ValueError as e:assert str(e)=='CODE_EXPIRED',e
                    else:raise AssertionError('invitation reused')
                    assert not (await c.post('state'))['kind']
                    await b.post('managed316',name='Lab B')
                    w,other=await join(p,b,await b.post('invite'))
                    assert mid!=other
                    print('Replay rejected. B paired',flush=True)
                    await q.reload(wait_until='domcontentloaded')
                    await until(q,"state?.contacts[0]?.state==='paired'&&state.contacts[0].peer?.grant")
                    payload=secrets.token_bytes(300023)
                    async with aiohttp.ClientSession() as client:
                        async with client.post(a.origin+'/send',params=dict(to=mid,name='scan-test.bin'),headers=a.head,data=payload) as r:
                            assert (await r.json())['ok']
                    await until(q,"state?.files?.some(x=>x.name==='scan-test.bin')",timeout=30000)
                    digest=await q.evaluate("""async()=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',
                        await api({op:'file',id:state.files.find(x=>x.name==='scan-test.bin').id}))))""")
                    assert bytes(digest)==hashlib.sha256(payload).digest()
                    await q.evaluate("()=>api({op:'note',to:state.contacts[0].id,text:'Isolated mobile 316'})")
                    await a.until(lambda s:'Isolated mobile 316' in str(s['history']))
                    assert await w.evaluate('state.files.length===0&&state.contacts.length===1')
                    assert 'Isolated mobile 316' not in str((await b.post('state'))['history'])
                    print('Reload, exact 300023 bytes, return message, no cross delivery',flush=True)
                    fresh=await a.post('invite')
                    await c.post('open',kind='join',name='Lab C',invite=fresh['join'])
                    first=await a.until(lambda s:any(k['online'] and k['code'] and k['id']!=mid for k in s['contacts']))
                    incoming=next(k for k in first['contacts'] if k['online'] and k['code'] and k['id']!=mid)
                    third=await c.until(lambda s:any(k['online'] and k['code'] for k in s['contacts']))
                    assert len(third['contacts'])==1
                    inviter=third['contacts'][0]
                    assert inviter['code']==incoming['code']
                    for x,k in ((a,incoming),(c,inviter)):await x.post('trust',to=k['id'],code=k['code'])
                    await c.until(lambda s:any(k['state']=='paired' for k in s['contacts']))
                    await a.post('block',to=mid)
                    await until(q,"!state.live&&state.fault==='PAIR_REMOVED'",timeout=15000)
                    await c.until(lambda s:any(k['state']=='paired' for k in s['contacts']))
                    assert len((await b.post('state'))['contacts'])==1
                    print('Second Windows instance joined; revoked phone disconnected; other network unaffected.',flush=True)
                    await a.post('block',to=incoming['id'])
                    await b.post('block',to=other)
                finally:await p.close()
        finally:await asyncio.gather(*(x.end() for x in (a,b,c)))
if __name__=='__main__':asyncio.run(run(sys.argv[1] if len(sys.argv)>1 else None))
