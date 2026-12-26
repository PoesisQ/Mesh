"""Disposable host + paired mobile web client. Set MESH_TEST_KEY_FILE to
exercise the real paid OpenAI API with a synthetic read-only example.

--dispatch-only runs a separate local test with a synthetic intent and report.
It never reads MESH_TEST_KEY_FILE or starts a provider, browser extension or worker.
"""
import asyncio
import json
import os
import sys
import tempfile
from pathlib import Path
from playwright.async_api import async_playwright
from ui_mesh import App
from fabric import Node
from wire import now
from pilot317 import Operator


async def dispatch_only():
    from unittest.mock import Mock, patch
    from aiohttp import web
    from aiohttp.test_utils import TestServer, unused_port
    from main import Server
    from switchboard import asset
    from wire import uid
    import pilot317

    plan = dict.fromkeys(pilot317.FIELDS, '')
    plan.update(action='review_return',agent='Codex',partner='Gemini',target='salty')
    intent = (json.dumps(plan), 17)
    with tempfile.TemporaryDirectory() as tmp, patch.object(pilot317,'post',return_value=intent) as model:
        root = Path(tmp).resolve()
        project = root/'test-project'
        project.mkdir()
        node = Node(root, lab=True)
        host = Server(node)
        node.engines['codex'] = [dict(id='test',name='Fixture',efforts=['medium'])]
        node.start_local = Mock(side_effect=AssertionError('native execution is disabled'))
        host.jobs.submit = Mock(side_effect=AssertionError('web delivery is disabled'))
        node.operator317.configure(dict(key='sk-'+uid(),share=True))
        source = node.create('codex','海盐项目','test','medium')
        source.update(cwd=str(project),native=uid(),updated=now())
        url = 'https://gemini.google.com/app/'+uid()
        host.auto.bind(dict(profile=uid(),url=url,title='样本复核'))
        route = next(iter(host.auto.routes.values()))
        route['enabled'] = True
        node.save()
        # Expose only the desktop UI and API. Server.run() would also launch
        # discovery, browser wake-up and native delivery in the background.
        app = web.Application()
        app.router.add_post('/api',host.api)
        app.router.add_get('/{name:.*}',asset)
        try:
            async with TestServer(app,host='127.0.0.1') as local:
                host.origin = str(local.make_url('/')).rstrip('/')
                await node.configure('local','Studio',port=unused_port())
                for _ in range(100):
                    if node.live:
                        break
                    await asyncio.sleep(.1)
                assert node.live
                async with async_playwright() as pw:
                    browser = await pw.chromium.launch(channel='msedge',headless=True)
                    try:
                        await dispatch_pages(browser,host,source,route)
                    finally:
                        await browser.close()
                assert model.call_count == 2
                node.start_local.assert_not_called()
                host.jobs.submit.assert_not_called()
                assert not host.jobs.rows
        finally:
            await node.shutdown()
            await node.shared.close()
            await node.dsh312.close()
    print('PASS synthetic intent and report, paired mobile, owner permissions, polling, cancel and revoke', flush=True)


async def dispatch_pages(browser,host,source,route):
    errors = []
    pc = await browser.new_page(viewport=dict(width=1180,height=810),reduced_motion='reduce')
    phone = await browser.new_page(viewport=dict(width=390,height=844),is_mobile=True,has_touch=True,
                                   reduced_motion='reduce')
    async def local_only(request):
        if request.request.url.startswith('http://127.0.0.1:'):
            await request.continue_()
        else:
            errors.append('non-local request')
            await request.abort()
    for page in (pc,phone):
        page.set_default_timeout(16000)
        page.on('pageerror',lambda e:errors.append(e.name))
        await page.route('**/*',local_only)
    await pc.goto(host.origin+'/#desk-'+host.secret)
    await phone.goto(host.n.invitations()['phone'])
    await phone.wait_for_function("()=>typeof state!=='undefined'&&state?.contacts.some(c=>c.code)")
    who = await phone.evaluate("()=>state.contacts.find(c=>c.code)")
    peer = next(iter(host.n.contacts.values()))
    assert peer.code == who['code']
    await host.action(dict(op='trust',to=peer.pub,code=peer.code,mine316=True))
    await phone.evaluate("a=>api(a)",dict(op='trust',to=who['id'],code=who['code']))
    await phone.wait_for_function("()=>peers()[0]?.peer.operator317?.ready")
    async def remote(action='list',**kw):
        return await asyncio.wait_for(phone.evaluate(
            "data=>api({op:'operator317',to:peers()[0].id,data}).catch(e=>({error:e.message}))",
            dict(cmd='dispatch318',action=action,**kw)), 18)
    assert not (await remote())['rules']

    await pc.locator('.ask317').click()
    await pc.locator('#layer').get_by_text('助手设置',exact=True).click()
    await pc.locator('#layer').get_by_text('自动评审权限',exact=True).click()
    grant = pc.locator('.grants318')
    for index,title in enumerate(('海盐项目','样本复核')):
        await grant.locator('select').nth(index).click()
        await pc.locator('.opt38').filter(has_text=title).click()
    await grant.get_by_label('别名', exact=True).fill('salty')
    await grant.locator('textarea').fill('复核样本数')
    await grant.locator('.choice38').filter(has_text='其他设备').click()
    await grant.locator('.choice38').filter(has_text='运行中').click()
    await grant.get_by_role('button',name='添加授权',exact=True).click()
    await grant.locator('.grant318').get_by_text('salty → Gemini',exact=True).wait_for()
    listing = await remote()
    assert not listing['chats'] and not listing['routes']
    rule, = listing['rules']
    assert rule['cid']==source['id'] and rule['route']==route['id']
    assert rule['remote'] and rule['live'] and rule['focus']=='复核样本数'
    assert (await remote('remove',id=rule['id']))['error']=='REVOKED'

    await phone.locator('.ask317').click()
    layer = phone.locator('#layer')
    async def submit():
        await layer.locator('.pilot317 textarea').fill('把salty这轮成果交给Gemini审，审完交回Codex继续做')
        await layer.get_by_role('button',name='提问',exact=True).click()
        await layer.get_by_role('button',name='停止交接',exact=True).wait_for()
        assert not await layer.get_by_text('选择已有对话',exact=True).count()
    await submit()
    await layer.get_by_role('button',name='停止交接',exact=True).click()
    await layer.get_by_text('已停止交接',exact=True).wait_for()
    await submit()
    dispatcher = host.n.dispatch318
    job, = [j for j in dispatcher.jobs.values() if j['phase']=='waiting']
    assert job['peer']==peer.pub and job['rule']==rule['id']
    # A fixture only. No web submission, assistant request or model traffic.
    dispatcher.change(job,'done','合成测试回执',names=['报告.md','样本.csv'],checked=True,
                      review='样本应为 23 份。',result='已复算样本总数。')
    await layer.get_by_text('合成测试回执',exact=True).wait_for()
    await phone.locator('#close').click()
    await phone.locator('.ask317').click()
    await layer.get_by_role('button',name='自动评审',exact=True).click()
    card = layer.locator('.grant318').filter(has_text='合成测试回执')
    for title,value in [('2 份成果','样本.csv'),('评审意见','样本应为 23 份。'),('Codex 后续进展','已复算样本总数。')]:
        await card.locator('summary').filter(has_text=title).click()
        await card.get_by_text(value).wait_for()
    for title in ('查看原对话','查看官网对话'):
        await card.get_by_role('button',name=title,exact=True).wait_for()
    assert not await card.get_by_role('button',name='停止交接').count()
    assert await phone.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
    # Use a paired device to start and stop an explicitly authorized loop.
    # No desktop or browser delivery worker runs in this fixture.
    prompt='让salty和Gemini持续来回评审、研究、再评审，直到我叫停。'
    async def ask_loop(text):
        await layer.locator('.pilot317 textarea').fill(text)
        await layer.get_by_role('button',name='提问',exact=True).click()
    await ask_loop(prompt)
    await layer.get_by_text('这条连接只允许单轮',exact=False).wait_for()
    assert await layer.locator('.pilot317 textarea').input_value()==prompt
    await grant.locator('.grant318 .choice38').filter(has_text='允许持续评审').click()
    await grant.locator('.grant318').get_by_text('可以说「让salty',exact=False).wait_for()
    await ask_loop(prompt)
    stop=layer.get_by_role('button',name='停止持续评审',exact=True)
    await stop.wait_for()
    current,=[j for j in dispatcher.heads() if j.get('series319')]
    dispatcher.change(current,'following','临时测试',names=['报告.md','样本.csv'],checked=True,review='检查计量单位。')
    dispatcher.advance(current,source,'已核对原表，样本共 23 份。')
    await layer.get_by_text('第 2 轮 · 等 Codex 完成本轮',exact=True).wait_for()
    await layer.locator('.history319 summary').click()
    await layer.get_by_text('已核对原表，样本共 23 份。',exact=True).wait_for()
    await layer.get_by_role('button',name='查看逐轮记录',exact=True).click()
    record=layer.locator('.record319')
    await record.get_by_text('第 1 轮',exact=True).wait_for()
    await record.locator('summary').click()
    await record.get_by_text('样本.csv',exact=False).wait_for()
    await record.get_by_text('检查计量单位。',exact=True).wait_for()
    await record.get_by_text('已核对原表，样本共 23 份。',exact=True).wait_for()
    assert await phone.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
    await layer.get_by_role('button',name='返回进度',exact=True).click()
    await stop.wait_for()
    for number in range(2,9):
        active=dispatcher.head(current)
        dispatcher.change(active,'following','新的材料',names=['样本.csv'],checked=True,review=f'核对第 {number} 版。')
        dispatcher.advance(active,source,f'第 {number} 版已复算。')
    await layer.get_by_text('第 9 轮 · 等 Codex 完成本轮',exact=True).wait_for()
    await layer.get_by_role('button',name='查看逐轮记录',exact=True).click()
    await record.get_by_text('第 8 版已复算。',exact=True).wait_for()
    await record.get_by_label('输入轮次').fill('1')
    await record.get_by_role('button',name='跳转').click()
    await record.get_by_text('检查计量单位。',exact=True).wait_for()
    assert await record.get_by_role('button',name='上一轮').is_disabled()
    await record.get_by_role('button',name='下一轮').click()
    await record.get_by_text('第 2 版已复算。',exact=True).wait_for()
    assert await phone.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
    await layer.get_by_role('button',name='返回进度',exact=True).click()
    assert await phone.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
    await stop.click()
    await layer.get_by_text('已停止持续评审。原研究继续',exact=False).wait_for()
    await ask_loop(prompt)
    await stop.wait_for()
    await ask_loop('停止salty的持续评审')
    await layer.get_by_text('已停止持续评审。原研究继续',exact=False).wait_for()
    assert not [j for j in dispatcher.heads() if j['phase']=='waiting']
    await grant.get_by_role('button',name='撤销',exact=True).click()
    await grant.locator('.grant318').wait_for(state='detached')
    after = await remote()
    assert not after['rules'] and not after['jobs']
    await layer.get_by_role('button',name='自动评审',exact=True).click()
    await layer.get_by_text('还没有自动评审记录。',exact=True).wait_for()
    assert not await layer.locator('.grant318').count()
    assert not errors, errors

async def main():
    errors=[]
    Path('reports').mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        root=Path(tmp)
        node=Node(root)
        c=node.create('codex','海盐计划 317','test','medium')
        c.update(updated=now(),rows=[dict(role='agent',text='样本共 23 份，已核对 17 份，还差 6 份。',at=now())])
        node.save()
        live=os.environ.get('MESH_TEST_KEY_FILE')
        if live:
            key=Path(live).read_text(encoding='utf-8-sig').strip()
            Operator(node).configure(dict(key=key,share=True))
        app=App(root,sys.argv[1] if len(sys.argv)>1 else None)
        try:
            await app.ready()
            await app.post('open',kind='local',name='Studio')
            await app.until(lambda s:s['live'] and not s['me']['loading'])
            invitation=await app.post('invite')
            async with async_playwright() as pw:
                b=await pw.chromium.launch(channel='msedge',headless=True)
                pc=await b.new_page(viewport={'width':1180,'height':810},reduced_motion='reduce')
                phone=await b.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,reduced_motion='reduce')
                for page in (phone,pc):
                    page.set_default_timeout(19000)
                    page.on('pageerror',lambda e:errors.append(e.name))
                    page.on('response',lambda r:errors.append(str(r.status)) if r.status>=400 else None)
                await pc.goto(app.url)
                await pc.locator('.ask317').click()
                await pc.locator('#layer').get_by_text('助手设置',exact=True).click()
                await pc.locator('#layer input[type=password]').wait_for()
                assert not await pc.locator('#layer input[type=password]').input_value()
                await pc.locator('#close').click()
                await pc.evaluate("id=>enterThread('',id)",c['id'])
                await app.until(lambda s:s['resume317'] and s['resume317']['cid']==c['id'])
                await phone.goto(invitation['phone'])
                await phone.wait_for_function("()=>typeof state!=='undefined'&&state?.contacts.some(c=>c.code)")
                who=await phone.evaluate("()=>state.contacts.find(c=>c.code)")
                peer=(await app.until(lambda s:s['contacts'] and s['contacts'][0]['code']))['contacts'][0]
                assert peer['code']==who['code']
                await app.post('trust',to=peer['id'],code=peer['code'],mine316=True)
                await phone.evaluate("a=>api(a)",dict(op='trust',to=who['id'],code=who['code']))
                await phone.wait_for_function("()=>peers()[0]?.peer.operator317")
                await phone.locator('.homeAlerts395').get_by_text('海盐计划 317',exact=True).click()
                await phone.wait_for_selector('#main .messages3')
                await app.until(lambda s:s['resume317'] and not s['resume317']['here'])
                print('Shared reading position roundtrip OK',flush=True)
                await phone.locator('#main').get_by_role('button',name='问 Mesh',exact=True).click()
                await phone.locator('#layer').get_by_text('协作时间线',exact=True).click()
                await phone.locator('.event317').first.wait_for()
                await phone.screenshot(path='reports/timeline317.png')
                await phone.locator('#close').click()
                await phone.locator('.threadTools').get_by_text('问 Mesh',exact=True).click()
                if live:
                    await phone.locator('.pilot317 textarea').fill('请总结这段对话')
                    await phone.locator('#layer').get_by_text('提问',exact=True).click()
                    await phone.locator('#layer').get_by_text('让 GPT 总结',exact=True).click(timeout=3500)
                    await phone.locator('.prose39.summary317').wait_for(timeout=55000)
                    assert not await phone.locator('.summary317 a,.summary317 .file39').count()
                    assert '17' in await phone.locator('.summary317').inner_text()
                    assert key not in await phone.evaluate('JSON.stringify(state)')
                    print('Mobile local intent → host → Responses API summary OK',flush=True)
                await phone.screenshot(path='reports/phone317.png')
                await phone.locator('#close').click()
                await phone.evaluate("viewTo('home')")
                await pc.evaluate("viewTo('home')")
                for page in (phone,pc):
                    for w in ([320,390] if page==phone else [768,960,1200]):
                        await page.set_viewport_size(dict(width=w,height=844))
                        await page.wait_for_timeout(220)
                        assert await page.evaluate('document.documentElement.scrollWidth<=innerWidth+1'),w
                        await page.screenshot(path='reports/host317-'+str(w)+'.png')
                    await page.evaluate("theme38('dark')")
                    await page.wait_for_timeout(450)
                    colours=await page.evaluate("""()=>['body','.map36','#tabs'].map(
                        k=>getComputedStyle(document.querySelector(k)).backgroundColor)""")
                    assert colours[:2]==['rgb(17, 17, 17)','rgb(25, 25, 25)'],colours
                    await page.screenshot(path='reports/host317-dark-'+str(w)+'.png')
                    await page.locator('.ask317').click()
                    await page.locator('.pilot317 .shortcuts317').wait_for()
                    assert bool(await page.locator('.pilot317 textarea').count())==bool(live)
                    await page.screenshot(path='reports/assistant317-dark-'+str(w)+'.png')
                    await page.locator('#close').click()
                await app.post('library392',to=peer['id'],mode='read')
                await phone.wait_for_function("()=>peers()[0]?.peer.index392?.mode==='read'")
                assert not await phone.evaluate("!!peers()[0].peer.operator317||!!peers()[0].peer.resume317")
                assert not errors,errors
                print('Mobile layout, local settings, timeline and revocation OK',flush=True)
                # Close the paired pages before the browser process tears down its sockets.
                await phone.close()
                await pc.close()
                await app.until(lambda s:not s['contacts'] or s['contacts'][0]['state']!='paired')
                await b.close()
        finally:
            await app.end()

if __name__=='__main__':
    asyncio.run(dispatch_only() if sys.argv[1:]==['--dispatch-only'] else main())
