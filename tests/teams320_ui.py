"""Two local browser contexts, real QR protocol and backend, no third-party traffic.

Exercise owner UI, guest device permissions, natural-language launch and progress,
including a deliberately unfinished draft. The optional output path is for screenshots.
"""
import asyncio
import sys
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
import webjobs
from wire import uid,encode,sha


async def exercise(browser, host, directory, other):
    n = host.n
    errors = []
    desktop = await browser.new_page(viewport=dict(width=1180,height=842),color_scheme='dark',
                                     reduced_motion='reduce')
    phone = await browser.new_page(viewport=dict(width=390,height=844),is_mobile=True,has_touch=True,
                                   reduced_motion='reduce')
    async def local(r):
        if r.request.url.startswith('http://127.0.0.1:'):
            await r.continue_()
        else:
            errors.append('external request')
            await r.abort()
    async def snap(page, label):
        if directory:
            directory.mkdir(parents=True, exist_ok=True)
            await page.screenshot(path=str(directory/(label+'.png')))
    for p in (desktop, phone):
        p.set_default_timeout(8500)
        p.on('pageerror',lambda e:errors.append(str(e)[:120]))
        await p.route('**/*',local)
    try:
        await desktop.goto(host.origin+'/#desk-'+host.secret)
        styled=await desktop.evaluate(r"""()=>{
          const node=readable('**采纳建议。**理由如下。\n\n'+'\x60**原样。**示例\x60');
          return [node.querySelector('strong')?.textContent,node.querySelector('code')?.textContent]
        }""")
        assert styled==['采纳建议。','**原样。**示例'],styled
        await phone.goto(n.invitations()['phone'])
        await phone.wait_for_function("()=>typeof state!=='undefined'&&state?.contacts.some(c=>c.code)")
        who = await phone.evaluate("()=>state.contacts.find(c=>c.code)")
        contact, = n.contacts.values()
        assert contact.code == who['code']
        await host.action(dict(op='trust',to=contact.pub,code=contact.code,mine316=True))
        await phone.evaluate("a=>api(a)",dict(op='trust',to=who['id'],code=who['code']))
        await phone.wait_for_function("()=>peers()[0]?.peer.operator317?.team320")
        # A second desktop starts with the original one-sided grant.
        await other.configure('join','书房电脑',invite=n.invitations()['join'])
        async with asyncio.timeout(15):
            while not (other.pub in n.contacts and n.pub in other.contacts and
                       n.contacts[other.pub].verified and other.contacts[n.pub].verified and
                       n.contacts[other.pub].online and other.contacts[n.pub].online):
                await asyncio.sleep(.05)
        one,two=n.contacts[other.pub],other.contacts[n.pub]
        assert one.code==two.code
        one.approve(one.code,True)
        two.approve(two.code,False)
        async with asyncio.timeout(15):
            while not any(d.get('issue')=='TEAM_PAIR' for d in n.teams320.devices()):
                await asyncio.sleep(.05)
        pc = desktop.locator('#layer')
        mobile = phone.locator('#layer')
        def button(p,x):
            return p.get_by_role('button',name=x,exact=True)
        await desktop.locator('.ask317').click()
        await button(pc,'协作组').click()
        await button(pc,'新建协作组').click()
        await pc.get_by_label('组名',exact=True).fill('潮汐')
        await pc.locator('textarea').fill('比较数据缺失与真实停运的差异')
        lead=pc.locator('.teamSeat320').first
        machine=lead.get_by_label('设备',exact=True)
        await machine.click()
        # A queued scroll from focusing the lower textarea must not dismiss
        # this menu. A genuine movement of its anchor still dismisses it.
        await machine.evaluate("""x=>{
            let box=x.parentElement;
            while(box&&!(box.scrollHeight>box.clientHeight+40&&/(scroll|auto)/.test(getComputedStyle(box).overflowY)))box=box.parentElement;
            if(!box)throw Error('missing scrolling panel');
            box.dispatchEvent(new Event('scroll'));
            if(!x.hasAttribute('data-shown'))throw Error('stale scroll dismissed menu');
            box.scrollTop+=18;
        }""")
        await desktop.locator('.opt38').filter(has_text='书房电脑 · 待授权').wait_for(state='hidden')
        await machine.click()
        await desktop.locator('.opt38').filter(has_text='书房电脑 · 待授权').click()
        await lead.get_by_text('查看「对话权限」',exact=False).wait_for()
        assert not await lead.get_by_text('需要更新',exact=False).count()
        await snap(desktop,'team-access')
        await button(lead,'重试').click()
        await button(lead,'重试').wait_for()
        assert not n.teams320.jobs
        library392.configure(other,two,'mine')
        async with asyncio.timeout(15):
            while not any(d['host']==other.pub and d['capable'] for d in n.teams320.devices()):
                await asyncio.sleep(.05)
        await button(lead,'重试').click()
        await lead.get_by_label('选择对话',exact=True).wait_for(state='attached')
        assert await machine.input_value()==other.pub
        assert await pc.get_by_label('组名',exact=True).input_value()=='潮汐'
        assert await pc.locator('textarea').input_value()=='比较数据缺失与真实停运的差异'
        await machine.click()
        await desktop.locator('.opt38').filter(has_text='Studio').click()
        await lead.get_by_label('选择对话',exact=True).wait_for(state='attached')
        await button(pc,'添加成员').click()
        seats = pc.locator('.teamSeat320')
        await seats.last.locator('select').nth(1).click()
        await desktop.locator('.opt38').filter(has_text='ChatGPT').click()
        await seats.last.locator('select').nth(2).wait_for(state='attached')
        assert await seats.count()==3
        await seats.last.get_by_text('上移',exact=True).click()
        await snap(desktop,'team-config')
        await button(pc,'保存协作组').click()
        await pc.locator('summary').filter(has_text='潮汐').wait_for()
        group, = n.teams320.groups.values()
        assert [x['app'] for x in group['seats']]==['Codex','ChatGPT','Gemini']
        await button(pc,'权限').click()
        assert await pc.locator('input[type=checkbox]').count()==6
        await button(pc,'保存权限').click()
        await phone.locator('.ask317').click()
        await button(mobile,'协作组').click()
        await mobile.locator('summary').filter(has_text='潮汐').click()
        assert not await button(mobile,'移除').count()
        await snap(phone,'team-mobile-list')
        await phone.evaluate('()=>back()')
        field = mobile.locator('.pilot317 textarea')
        await field.fill('让潮汐持续评审，直到我叫停')
        await button(mobile,'提问').click()
        await button(mobile,'停止后续协作').wait_for()
        j, = n.teams320.jobs.values()
        assert j['total']==0 and j['owner']==contact.pub and j['state']=='draft'
        n.teams320.stage_data(j,j['steps'][0])
        assert await field.input_value()==''
        assert await mobile.locator('.teamMember320').count()==3
        await snap(phone,'team-mobile-run')
        await button(mobile,'查看每轮回复').click()
        await mobile.get_by_text('第 1 轮',exact=True).last.wait_for()
        await button(pc,'停止后续协作').wait_for()
        await snap(desktop,'team-desktop')
        await button(pc,'停止后续协作').click()
        await mobile.locator('.teamCaption320 b').filter(has_text='已停止').wait_for()
        assert j['state']=='stopped'
        await phone.evaluate('()=>back()')
        await field.fill('让五个端联审两轮：核对设备断线恢复策略')
        await button(mobile,'提问').click()
        await button(mobile,'停止后续协作').wait_for()
        assert await mobile.locator('.teamMember320').count()==5
        await snap(phone,'team-mobile-five')
        await field.fill('停止这次协作')
        await button(mobile,'提问').click()
        await mobile.locator('.teamCaption320 b').filter(has_text='已停止').wait_for()
        assert len(n.teams320.jobs)==2 and all(j['state']=='stopped' for j in n.teams320.jobs.values())
        # A stored synthetic receipt, not a provider invocation. Force two
        # authenticated chunks on the phone and open it in the regular reader.
        st=j['steps'][0]
        raw=encode(dict(text='**已核对三行**',files=[
            webjobs.packaged('sample.csv',b'index,value\n1,13\n2,21\n3,38\n'+b'4,45\n'*84000)]))
        n.teams320.worker.write(st['id'],'out',raw)
        n.teams320.update(j,st,state='done',files=1,result=sha(raw),storage='out')
        await phone.evaluate("id=>team320.inspect(peers()[0].id,id)",j['id'])
        await mobile.locator('.item3').filter(has_text='查看回复').click()
        await mobile.get_by_text('已核对三行',exact=True).wait_for()
        await button(mobile,'查看本次材料').click()
        await mobile.locator('.teamPrompt320').wait_for()
        assert '用户课题' in await mobile.locator('.teamPrompt320').inner_text()
        await snap(phone,'team-mobile-material')
        await phone.evaluate('()=>back()')
        await mobile.locator('.item3').filter(has_text='sample.csv').click()
        await mobile.get_by_text('原件已核对',exact=False).wait_for(timeout=18000)
        assert (await mobile.locator('pre').inner_text()).startswith('index,value')
        assert await button(mobile,'保存到设备').is_visible()
        assert not errors,errors
    except Exception:
        print('Errors',errors,flush=True)
        for p,key in [(desktop,'desktop'),(phone,'mobile')]:
            await snap(p,'error-'+key)
            print(key,(await p.locator('#layer').inner_text())[-400:],flush=True)
        raise
    finally:
        # Stop polling and close test sockets before the browser process exits.
        for p in (phone,desktop):
            if not p.is_closed():
                await p.goto('about:blank')
                await p.context.close()


async def run(directory):
    with tempfile.TemporaryDirectory() as folder, patch('pilot317.post',side_effect=AssertionError('GPT call')):
        n=Node(Path(folder).resolve(),lab=True)
        host=Server(n)
        n.engines={k:[dict(id='test',name='fixture',efforts=[])] for k in ['codex','agy']}
        extra=Path(folder)/'other'
        extra.mkdir()
        other=Node(extra.resolve(),lab=True)
        Server(other)
        other.engines=n.engines.copy()
        other.start_local=Mock(side_effect=AssertionError('remote native call'))
        n.start_local=Mock(side_effect=AssertionError('native call'))
        host.jobs.submit=Mock(side_effect=AssertionError('browser send'))
        for app,url in [('Gemini','https://gemini.google.com/app'),('ChatGPT','https://chatgpt.com')]:
            host.auto.bind(dict(profile=uid(),url=url,title=app))
        async def sources(q):
            assert q['mode']=='sources'
            return dict(sources=[dict(key='linux',label='DSH')])
        n.dsh312.command=sources
        # The team runner is intentionally not started. Test only the controls and persisted queue.
        app=web.Application()
        app.router.add_post('/api',host.api)
        app.router.add_get('/{name:.*}',asset)
        try:
            async with TestServer(app,host='127.0.0.1') as local:
                host.origin=str(local.make_url('/')).rstrip('/')
                await n.configure('local','Studio',port=unused_port())
                for _ in range(100):
                    if n.live:break
                    await asyncio.sleep(.1)
                assert n.live
                async with async_playwright() as pw:
                    browser=await pw.chromium.launch(channel='msedge',headless=True)
                    try:await exercise(browser,host,directory,other)
                    finally:await browser.close()
                n.start_local.assert_not_called()
                other.start_local.assert_not_called()
                host.jobs.submit.assert_not_called()
        finally:
            await other.shutdown()
            await other.shared.close()
            await other.dsh312.close()
            await n.shutdown()
            await n.shared.close()
            await n.dsh312.close()
    print('PASS 320 paired phone and desktop, grant retry, group, five, stop, no external requests')


if __name__=='__main__':
    asyncio.run(run(Path(sys.argv[1]) if len(sys.argv)>1 else None))
