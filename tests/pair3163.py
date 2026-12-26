"""Two packaged workbenches, isolated profiles and a loopback-only pair."""
import asyncio
import sys
import tempfile
from pathlib import Path
from playwright.async_api import async_playwright
from ui_mesh import App


async def run(exe):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        folder=Path(tmp)
        one=App(folder/'left',exe)
        two=App(folder/'right',exe)
        try:
            await asyncio.gather(one.ready(),two.ready())
            await one.post('open',kind='local',name='desk A')
            await one.until(lambda s:s['live'])
            invite=await one.post('invite')
            await two.post('open',kind='join',name='desk B',invite=invite['join'])
            def proposed(s):
                return s['contacts'] and bool(s['contacts'][0]['code'])
            def paired(s):
                return s['contacts'][0]['state']=='paired' and s['contacts'][0]['peer'].get('mine316')
            left,right=await asyncio.gather(one.until(proposed),two.until(proposed))
            assert left['contacts'][0]['code']==right['contacts'][0]['code']
            async with async_playwright() as pw:
                browser=await pw.chromium.launch(channel='msedge',headless=True)
                pages=[]
                for app in (one,two):
                    page=await browser.new_page(reduced_motion='reduce')
                    page.set_default_timeout(10000)
                    await page.goto(app.url)
                    await page.wait_for_selector('.canvas36 .p4')
                    await page.evaluate("update(true)")
                    assert await page.evaluate("!!state.contacts[0]?.code")
                    await page.evaluate('device(state.contacts[0].id)')
                    role=page.get_by_label('我的设备 · 默认全开',exact=True)
                    assert await role.is_checked()
                    await role.uncheck(force=True)
                    await page.evaluate('refreshPanel()')
                    assert not await role.is_checked()
                    await role.check(force=True)
                    pages.append(page)
                for page in pages:
                    await page.get_by_role('button',name='核对码一致，连接',exact=True).click()
                await asyncio.gather(one.until(paired),two.until(paired))
                def verify(s):
                    c=s['contacts'][0]
                    assert c['mine316'] and c['permanent']
                    m=c['peer']
                    assert m['mine316'] and m['receive'] and m['dsh312'] and m['official311']
                    assert m['index392']['mode']=='control' and m['turns']>1000000
                verify(await one.post('state'));verify(await two.post('state'))
                print('Both directions, default checkbox and opt-out OK',flush=True)
                await two.post('retry')
                await asyncio.sleep(2)
                verify(await one.until(paired));verify(await two.until(paired))
                print('Reconnect restored personal grants OK',flush=True)
                await one.post('library392',to=left['contacts'][0]['id'],mode='read')
                after=await two.until(lambda s:(s['contacts'][0]['peer'].get('index392')or{}).get('mode')=='read')
                c=after['contacts'][0]
                assert not (c['peer']['mine316'] or c['peer']['dsh312'] or c['peer']['official311'] or c['peer']['turns'])
                assert c['mine316'] and (await one.post('state'))['contacts'][0]['peer']['mine316']
                print('One-way downgrade isolated OK',flush=True)
                await browser.close()
        finally:
            await asyncio.gather(one.end(),two.end())


if __name__=='__main__':asyncio.run(run(sys.argv[1]))
