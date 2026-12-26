"""Check real MV3 injection on offline site fixtures in a blank Edge profile."""
import asyncio
import json
import tempfile
from pathlib import Path

from playwright.async_api import async_playwright


async def exercise(root):
    ext = root / 'extension'
    ext.mkdir()
    source = Path('web-control')
    for name in ('site.js', 'history311.js'):
        (ext / name).write_bytes((source / name).read_bytes())
    runner = (source / 'runner.js').read_text('utf8')
    # Keep the actual isolated-world injection/reading paths. No native host,
    # background polling, identity from the running app, or provider requests.
    (ext / 'runner.js').write_text(runner.split('async function pump()')[0], 'utf8')
    sites = {'Gemini':'https://gemini.google.com/app/fixture319',
             'ChatGPT':'https://chatgpt.com/c/fixture319'}
    manifest = {'manifest_version':3,'name':'Markup test','version':'1',
                'background':{'service_worker':'runner.js'},
                'permissions':['scripting','storage'],
                'host_permissions':['https://chatgpt.com/*','https://gemini.google.com/*']}
    (ext / 'manifest.json').write_text(json.dumps(manifest),'utf8')
    async with async_playwright() as pw:
        context = await pw.chromium.launch_persistent_context(
            root/'isolated', channel='msedge', headless=True,
            args=['--disable-extensions-except='+str(ext),'--load-extension='+str(ext)])
        try:
            async def serve(route):
                if route.request.url not in sites.values():
                    await route.abort()
                    return
                await route.fulfill(status=200,content_type='text/html; charset=utf-8',body=r'''
                    <!doctype html><title>Offline sample</title>
                    <user-query data-message-author-role="user"><div class="query-text">sample</div></user-query>
                    <model-response data-message-author-role="assistant"><div class="markdown">
                    <p>Ratio <span class="katex"><math><semantics><mi>x</mi>
                    <annotation encoding="application/x-tex">\Delta V/V_{n-1}</annotation></semantics></math>
                    <span aria-hidden="true">visual</span></span></p><ol><li>Next</li></ol>
                    <div hidden data-latex="secret">ignored</div></div></model-response>
                    <script>globalThis.meshMarkup319=()=>{throw Error("page world")}</script>''')
            await context.route('**/*',serve)
            tab=await context.new_page()
            worker=next(iter(context.service_workers),None) or await context.wait_for_event('serviceworker')
            for site,url in sites.items():
                await tab.goto(url)
                for fresh in (True,False):
                    if not fresh:
                        await tab.reload()
                    result=await worker.evaluate("""async job=>{
                        const id=(await chrome.tabs.query({url:job.url}))[0].id;
                        const collect=()=>page(id,'collect34',{...job,phase:'waiting',prompt:'sample',baseline:'prior',items:[]});
                        const a=job.fresh?null:await collect();
                        const b=await inspect311(job);
                        return [b.messages?.at(-1)?.text||b.problem,(a||await collect()).text]
                    }""",dict(site=site,url=url,fresh=fresh))
                    assert result[0]==result[1] and r'\(\Delta V/V_{n-1}\)' in result[0],result
                    assert '1. Next' in result[0] and 'visual' not in result[0] and 'secret' not in result[0]
                print(site,'MV3 history first, receipt first, reload and formula OK')
        finally:
            await context.close()


if __name__=='__main__':
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        asyncio.run(exercise(Path(folder)))
