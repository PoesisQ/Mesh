"""Paired reader test with a real loopback owner and an isolated mobile profile."""
import asyncio
import os
import sys
import json
import tempfile
from pathlib import Path
from unittest.mock import Mock, patch
from aiohttp import web
from aiohttp.test_utils import TestServer, unused_port
from playwright.async_api import async_playwright
from fabric import Node
from main import Server
from switchboard import asset
import library392
import reading321
from wire import uid,encode


async def run(directory=None):
    with tempfile.TemporaryDirectory() as folder:
        n=Node(Path(folder).resolve(),lab=True)
        host=Server(n)
        n.engines={'codex':[dict(id='test',name='fixture',efforts=[])]}
        n.start_local=Mock(side_effect=AssertionError('no delivery'))
        host.jobs.submit=Mock(side_effect=AssertionError('no external sends'))
        c=n.create('codex','数字系统设计复习','test',None)
        if os.environ.get('MESH_READER_NATIVE_ID'):
            tid=os.environ['MESH_READER_NATIVE_ID']
            rows=json.loads(Path(os.environ['MESH_READER_FIXTURE']).read_text('utf8'))['rows']
            (n.root/'discovery'/'codex').mkdir(parents=True)
            c.update(native=tid,rows=rows[-2:],readonly=True)
        else:
            rows=[]
            for i in range(1,30):
                rows.extend([dict(role='user',text='继续。',at=1798400000+i),
                             dict(role='agent',text=f'# 第 {i} 讲 组合逻辑\n\n'+('逻辑电路与寄存器。\n\n'*(8000 if i==5 else 790))+'本讲完。',at=1798400100+i)])
            c.update(rows=rows)
        n.changed()
        app=web.Application()
        app.router.add_post('/api',host.api)
        app.router.add_get('/{name:.*}',asset)
        try:
            async with TestServer(app,host='127.0.0.1') as local:
                host.origin=str(local.make_url('/')).rstrip('/')
                await n.configure('local','书房电脑',port=unused_port())
                async with asyncio.timeout(12):
                    while not n.live:await asyncio.sleep(.05)
                async with async_playwright() as pw:
                    browser=await pw.chromium.launch(channel='msedge',headless=True)
                    try:await exercise(browser,host,directory,c['id'],rows)
                    finally:await browser.close()
                n.start_local.assert_not_called()
                host.jobs.submit.assert_not_called()
        finally:
            await n.shutdown()
            await n.shared.close()
            await n.dsh312.close()


async def exercise(browser,host,directory,cid,rows):
    n=host.n
    desktop=await browser.new_page(viewport=dict(width=1180,height=842),color_scheme='dark',reduced_motion='reduce')
    phone=await browser.new_page(viewport=dict(width=390,height=844),is_mobile=True,has_touch=True,reduced_motion='reduce')
    errors=[]
    async def local(r):
        if r.request.url.startswith('http://127.0.0.1:'):await r.continue_()
        else:await r.abort()
    async def snap(p,tag):
        if directory:await p.screenshot(path=str(directory/(tag+'.png')))
    for p in (desktop,phone):
        p.set_default_timeout(17000)
        p.on('pageerror',lambda e:errors.append(str(e)[:160]))
        await p.route('**/*',local)
    await desktop.goto(host.origin+'/#desk-'+host.secret)
    # Observe the real transport so we can sever it without changing the
    # peer or replacing the state/reader APIs.
    await phone.add_init_script("""window.WebSocket=class extends WebSocket{
        constructor(...args){super(...args);window.socket321=this}
    }""")
    await phone.goto(n.invitations()['phone'])
    await phone.wait_for_function("()=>typeof state!=='undefined'&&state?.contacts.some(c=>c.code)")
    who=await phone.evaluate("()=>state.contacts.find(c=>c.code)")
    contact,=n.contacts.values()
    assert contact.code==who['code']
    await host.action(dict(op='trust',to=contact.pub,code=contact.code,mine316=True))
    await phone.evaluate("a=>api(a)",dict(op='trust',to=who['id'],code=who['code']))
    await phone.wait_for_function("()=>peers()[0]?.peer.reading321")
    library392.focus(contact.edge,cid)
    n.changed()
    async def opened(p):
        try:
            await p.wait_for_function("cid=>allThreads().some(t=>t.cid===cid)||remoteRows392().some(r=>r.cid===cid)",arg=cid)
            await p.evaluate("async cid=>{const t=allThreads().find(t=>t.cid===cid)||await fetch392(remoteRows392().find(r=>r.cid===cid));enterThread(t.id,t.cid)}",cid)
        except Exception:
            print('open failed',errors,await p.evaluate("()=>[state?.contacts.map(c=>[c.state,c.peer?.index392?.rows.length]),state?.fault]"))
            raise
        try:await p.wait_for_function("()=>!!document.querySelector('[data-line321]')&&!threadKey.reader321.busy")
        except Exception:
            print('failure',errors,await p.evaluate("()=>[threadKey?.reader321?.groups.length,document.querySelector('.note321')?.innerText]"))
            raise
    import quotas321,time
    now=int(time.time())
    ledger=n.dsh312.usage313.ledger
    if os.environ.get('MESH_READER_NATIVE_ID'):
        ledger.backfill(quotas321.recent(now),now)
        await n.dsh312.command(dict(mode='usage313'))
    else:
        ledger.backfill([(now-9000,300,83,now+20000),(now-1600,300,72,now+20000)],now)
        n.dsh312.cache={'mock':None}
        async def sample(*args):return dict(codex={},agy={},dsh={})
        n.dsh312.usage313.query=sample
    for p,tag in [(desktop,'desktop'),(phone,'phone')]:
        await opened(p)
        assert await p.evaluate('threadKey.reader321.index.length')==len(rows)
        await p.locator('.contents321').click()
        await snap(p,tag+'-toc')
        await p.locator('.toc321').nth(4).click()
        await p.wait_for_function('()=>threadKey.reader321.active===4&&!threadKey.reader321.busy')
        await snap(p,tag+'-read')
        await p.evaluate('threadKey.reader321.list.scrollTop=6200')
        await p.wait_for_timeout(350)
        mark=await p.evaluate('cursor321(threadKey.reader321.list)')
        assert await p.locator('.ticks321').first.evaluate("""el=>{
            let a=el.children;
            const gap=a[1].getBoundingClientRect().top-a[0].getBoundingClientRect().top;
            return a.length>20&&gap>=6&&gap<=12
        }""")
        if tag=='phone':
            await p.evaluate("""()=>{
              window.prior321=threadKey.reader321;
              window.page321=prior321.list.firstElementChild;
              window.startSeq321=prior321.seq;
              document.dispatchEvent(new Event('visibilitychange'));
              window.dispatchEvent(new Event('pageshow'))
            }""")
            await p.wait_for_timeout(1050)
            assert await p.evaluate("()=>prior321===threadKey.reader321&&page321.isConnected&&startSeq321===prior321.seq&&Math.abs(prior321.list.scrollTop-6200)<3")
            await p.evaluate("""async()=>{
              const old=socket321;
              const down=new Promise(resolve=>old.addEventListener('close',()=>resolve(),{once:true}));
              old.close();await down;await update();
              if(!state.contacts.some(c=>c.held321&&!c.peer.grant)||!page321.isConnected||peers().length)
                throw Error('offline reader lost or still authorized')
            }""")
            await p.wait_for_function("()=>peers().length>0&&!!getThread(threadKey.id,threadKey.cid)")
            assert await p.evaluate("()=>page321.isConnected&&prior321===threadKey.reader321&&Math.abs(prior321.list.scrollTop-6200)<3")
            print('socket drop + recovery verified',flush=True)
            await p.reload()
            await p.wait_for_function("()=>typeof threadKey!=='undefined'&&threadKey?.reader321?.showing&&!threadKey.reader321.busy")
            await p.wait_for_timeout(350)
            assert await p.evaluate("Math.abs(threadKey.reader321.list.scrollTop-6200)<8")
            print('phone warm + cold resume verified',flush=True)
        await p.evaluate('update(true)')
        assert await p.evaluate('Math.abs(threadKey.reader321.list.scrollTop-6200)<3')
        await p.evaluate('viewTo("home")')
        await p.wait_for_timeout(450)
        await p.reload()
        await p.wait_for_function('()=>typeof state!=="undefined"&&state?.me')
        await opened(p)
        restored=await p.evaluate('cursor321(threadKey.reader321.list)')
        print(tag,'resume',mark['row']==restored['row'],round(mark['offset']-restored['offset']),flush=True)
        assert mark['row']==restored['row'] and abs(mark['offset']-restored['offset'])<8
        await p.locator('.rail321').press('Home')
        await p.wait_for_function('()=>threadKey.reader321.active===0&&!threadKey.reader321.busy')
        await p.locator('.rail321').press('End')
        await p.wait_for_function('()=>threadKey.reader321.active===threadKey.reader321.groups.length-1&&!threadKey.reader321.busy')
        box=await p.locator('.ticks321').bounding_box()
        assert box
        x=box['x']+4
        if tag=='desktop':
            await p.mouse.move(x,box['y']+1)
            await p.mouse.down()
            await p.mouse.move(x+50,box['y']+box['height']*.5,steps=6)
            await p.mouse.up()
        else:await p.touchscreen.tap(x,box['y']+box['height']*.5)
        await p.wait_for_function('()=>threadKey.reader321.active===Math.floor(threadKey.reader321.groups.length/2)&&!threadKey.reader321.busy')
        await p.evaluate('''async()=>{
          const r=threadKey.reader321;
          r.list.scrollTop=185;
          const start=r.lo, before=cursor321(r.list);
          await r.neighbor(-1);
          const after=cursor321(r.list);
          if(r.lo>=start||after.row!==before.row||Math.abs(after.offset-before.offset)>3)throw Error('scroll moved after prepend');
          const end=r.hi;
          await r.neighbor(1);
          if(r.hi<=end)throw Error('append failure')
        }''')
        out={}
        for i in range(len(rows)//2):
            block=await p.evaluate('''async i=>{
                const r=threadKey.reader321;
                await r.jump(i);
                return [...r.list.querySelectorAll('[data-line321]')].map(n=>[n.line321,n.text39])
            }''',i)
            out.update(block)
        assert len(out)==len(rows),(len(out),len(rows))
        assert all(out[i]==r['text'] for i,r in enumerate(rows))
        print(tag,'verified',len(out),sum(map(len,out.values())),flush=True)
        await p.evaluate("()=>usage313()")
        await p.locator('.switch321 button').last.click()
        await p.locator('.plot321').wait_for()
        await snap(p,tag+'-quota')
        await p.locator('.ranges321 button').first.click()
        await p.wait_for_timeout(550)
        await p.evaluate('close()')
    # Cached website pages retain a selected older turn after the modal closes.
    import webread311
    from wire import now
    key=uid()
    website=dict(site="Gemini",id=key,title="历史练习",profile=uid(),url="https://gemini.google.com/app/123456789",online=False)
    host.auto.reader311.rows[key]=website
    msgs=[dict(role='user' if i%2==0 else 'assistant',text=f'问题 {i} '+('练习步骤。'*32 if i!=15 else '波🌊'*80000)) for i in range(60)]
    n.vault.put(webread311.fname(key),encode(dict(id=key,url=website['url'],messages=msgs,at=now(),partial=False,busy=False)))
    for j in range(2):
        await desktop.evaluate('v=>readChat311(v)',website)
        await desktop.wait_for_function("()=>document.querySelector('.webFeed3102 [data-line321]')")
        if not j:await desktop.get_by_text('查看前面的消息',exact=True).click()
        await desktop.wait_for_function("()=>document.querySelectorAll('.webFeed3102 [data-line321]').length===60")
        if not j:
            await desktop.evaluate("()=>{document.querySelector('.webFeed3102').scrollTop=1800}")
        await desktop.wait_for_timeout(500)
        assert abs(await desktop.locator('.webFeed3102').evaluate("n=>n.scrollTop")-1800)<4
        await desktop.evaluate('close()')
    print('website resume verified')
    await host.action(dict(op='block',to=contact.pub))
    await phone.wait_for_function("()=>!document.querySelector('[data-line321]')&&!state.contacts.some(c=>c.held321||c.peer.grant)")
    print('explicit revocation cleared reader',flush=True)
    assert not errors,errors
    assert sum(v.get('kind')=='native34' for v in n.timeline)<3
    print('PASS reading321')


if __name__=='__main__':
    asyncio.run(run(Path(sys.argv[1]) if len(sys.argv)>1 else None))
