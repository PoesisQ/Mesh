"""Windows packaged app settings in a disposable Mesh home. No jobs or browser launch."""
import asyncio
import subprocess
import sys
import tempfile
from pathlib import Path

from playwright.async_api import async_playwright

from webcli import request
from wire import uid


async def check(root):
    core = subprocess.Popen([sys.argv[1], '--home', str(root), '--no-open'],
                            creationflags=subprocess.CREATE_NO_WINDOW, stdout=subprocess.DEVNULL)
    try:
        for _ in range(240):
            if (root/'running').exists():
                break
            await asyncio.sleep(.1)
        key = uid()
        request(root, dict(op='browser34', packet=dict(profile=key, cmd='bind',
                 title='Mesh QA', url='https://gemini.google.com/app/test316')))
        route = request(root, dict(op='automation', cmd='list'))['routes'][0]
        request(root, dict(op='automation', cmd='save', id=route['id'], cwd=str(root), agents396=[]))
        def info():
            return request(root, dict(op='browserWake'))
        data = info()
        assert data['profiles'][0]['target']==''
        # Only set a preference in the disposable journal. No queue is created.
        option = next(x for x in data['choices'] if x['label'].startswith('Edge'))
        async with async_playwright() as pw:
            b = await pw.chromium.launch(channel='msedge', headless=True)
            p = await b.new_page(viewport={'width':1090,'height':790}, reduced_motion='reduce')
            p.set_default_timeout(8000)
            errors = []
            p.on('pageerror', lambda e:errors.append(e.message[:90]))
            await p.goto((root/'running').read_text())
            layer = p.locator('#layer')
            for target in [option['key'], '']:
                await p.locator('#settings').click()
                await layer.get_by_text('自动唤醒浏览器', exact=True).click()
                field = layer.locator('[data-wake]')
                assert await field.input_value() != target
                await field.click()
                await layer.locator('.opt38').filter(has_text=option['label'] if target else '不自动打开').first.click()
                assert await field.input_value() == target
                await layer.get_by_text('保存', exact=True).click()
                for _ in range(40):
                    if info()['profiles'][0]['target']==target:
                        break
                    await asyncio.sleep(.1)
                assert info()['profiles'][0]['target']==target
                assert not await layer.get_by_text('重新唤醒', exact=True).is_visible()
                await p.locator('#close').click()
            await b.close()
            assert not errors, errors
            print('PASS: desktop settings, picker, opt-in, reopen, disable')
    finally:
        if (root/'running').exists():
            request(root, dict(op='exit'))
        await asyncio.to_thread(core.wait, 30)


if __name__=='__main__':
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        asyncio.run(check(Path(tmp).resolve()))
