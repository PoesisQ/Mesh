"""Disposable host + paired mobile web client. Set MESH_TEST_KEY_FILE to
exercise the real paid OpenAI API with a synthetic read-only example."""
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
                    await phone.locator('#layer').get_by_text('让 GPT 总结',exact=True).click(timeout=55000)
                    await phone.locator('.prose39.summary317').wait_for(timeout=55000)
                    assert not await phone.locator('.summary317 a,.summary317 .file39').count()
                    assert '17' in await phone.locator('.summary317').inner_text()
                    assert key not in await phone.evaluate('JSON.stringify(state)')
                    print('Mobile → host → Responses API intent and summary OK',flush=True)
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
                await b.close()
        finally:
            await app.end()

if __name__=='__main__':
    asyncio.run(main())
