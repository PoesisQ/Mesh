"""Exercise the installed UI rendering with a private fixture in a disposable profile."""
import asyncio
import http.client
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from playwright.async_api import async_playwright


async def website(browser):
    p = await browser.new_page()
    await p.route('**/*', lambda r: r.fulfill(status=200, content_type='text/html', body='<!doctype html><body></body>'))
    for site, url in [('ChatGPT', 'https://chatgpt.com/c/fixture3162'), ('Gemini', 'https://gemini.google.com/app/fixture3162')]:
        await p.goto(url)
        await p.add_script_tag(path='web-control/history311.js')
        assert await p.evaluate("site=>readWeb311('read',site,location.href).needMarkup319",site)
        assert await p.evaluate("site=>readWeb311('read',site,location.href+'wrong').problem",site)=='SITE311'
        await p.add_script_tag(path='web-control/site.js')
        messages = await p.evaluate("""site => {
            const g=site==='ChatGPT',a=g?'div':'user-query',b=g?'div':'model-response';
            document.body.innerHTML='<'+a+' data-message-author-role="user" data-created-at="1797926400"><div class="query-text">hi</div></'+a+'>'+
             '<'+b+' data-message-author-role="assistant"><div class="markdown">answer <time datetime="2024-01-01T00:00:00Z">example</time></div></'+b+'>';
            return readWeb311('read',site,location.href).messages
        }""", site)
        assert messages[0].get('at') == '1797926400' and 'at' not in messages[1], site
        result=await p.evaluate(r"""async site=>{
            const a=document.querySelector('.markdown')
            a.innerHTML='<span class="katex"><math><semantics><mi>x</mi><annotation encoding="application/x-tex">\\Delta E/E_{t-1}</annotation></semantics></math><span aria-hidden="true">copy</span></span>'
            const payload={site,url:location.href,prompt:'hi',phase:'waiting',items:[],baseline:'old'}
            const collected=await kiwiSite34('collect34',payload)
            return [readWeb311('read',site,location.href).messages.at(-1).text,collected.text]
        }""",site)
        assert result==[r'\(\Delta E/E_{t-1}\)']*2, (site,result)
    await p.close()


async def exercise(url):
    errors = []
    Path('reports').mkdir(exist_ok=True)
    async with async_playwright() as pw:
        b = await pw.chromium.launch(channel='msedge', headless=True)
        await website(b)
        for width, height in [(1180, 840), (390, 844), (320, 696)]:
            p = await b.new_page(viewport=dict(width=width, height=height), is_mobile=width<500,
                                 has_touch=width<500, reduced_motion='reduce',
                                 color_scheme='dark' if width==390 else 'light')
            p.set_default_timeout(10000)
            p.on('pageerror', lambda e: errors.append(e.message[:90]))
            await p.goto(url)
            await p.wait_for_selector('.canvas36 .p4')
            await p.evaluate("""() => {
                clearInterval(timer);window.realApi=api;api=async a=>a.op==='state'?{unchanged:true}:realApi(a);
                let now=Math.floor(Date.now()/1000),id='a'.repeat(32);
                const p=window.sample={id,provider:'codex',title:'研究各国能源转型路径',model:'m',effort:'max',running:true,
                    execution:{linked:true,actions:[],inFlight:true,turn37:'turn'},rows:[
                      {role:'user',text:'从哪几年开始比较？',at:now-86400},
                      {role:'agent',text:'先对齐各国有连续数据的年份。',at:now-86380}],
                    progress316:{startedAt:now-4100,lastAt:now-30,activityAt:now-30,activity:'查找资料',count:12,
                     prompt:{text:'对比各国不同的转型路径。',at:now-4100},
                     steps:[{text:'正在核对样本范围。',at:now-4100},
                        {text:'已对齐四种能源的单位，正在逐国检查统计口径。',at:now-70}]}};
                state.me.chats=[p];state.contacts=[];book.stars=[];enterThread('',id)
            }""")
            await p.wait_for_selector('.live316')
            assert await p.locator('.who39 time').count() == 3
            assert '昨天' in await p.locator('.who39 time').first.inner_text()
            assert await p.evaluate("recentAnswer(getThread('',sample.id))===sample.rows[1].text")
            assert await p.evaluate("activity316(sample).includes('四种能源')")
            assert await p.evaluate("messageTime316(null)===null && messageTime316('invalid')===null")
            assert await p.evaluate("Array.from(document.querySelectorAll('.cap316,.messages3,.who39')).every(x=>x.scrollWidth<=x.clientWidth+1)"),width
            await p.screenshot(path='reports/progress3162-%d.png'%width)
            await p.locator('.live316 summary').click()
            await p.evaluate("sample.progress316.steps.push({text:'正在复核差异',at:sample.progress316.lastAt+1});threadScreen()")
            assert await p.locator('.live316[open] .step316').count()==3
            assert '12 次操作' in await p.locator('.live316[open] .age316').inner_text()
            await p.evaluate("sample.progress316.observedAt=sample.progress316.lastAt+30;sample.progress316.count++;threadScreen()")
            assert '13 次操作' in await p.locator('.live316[open] .age316').inner_text()
            assert '刚刚' in await p.locator('.live316[open] .age316').inner_text()
            await p.evaluate("""() => {
                sample.rows=Array.from({length:35},(_,i)=>({role:'agent',text:'第 '+i+' 条记录'}));
                threadScreen();const list=document.querySelector('.messages3');list.scrollTop=123;
                sample.progress316.count++;threadScreen()
            }""")
            assert abs(await p.locator('.messages3').evaluate('x=>x.scrollTop')-123)<2
            await p.locator('.jump316').click()
            assert await p.evaluate("document.querySelector('.live316').getBoundingClientRect().bottom<=document.querySelector('.messages3').getBoundingClientRect().bottom")
            await p.evaluate("""() => {
              const list=document.querySelector('.messages3');list.scrollTop=list.scrollHeight;threadScreen();
              document.querySelector('.messages3 .utterance').style.paddingTop='600px'
            }""")
            await p.wait_for_timeout(240)
            assert await p.locator('.messages3').evaluate('x=>x.scrollHeight-x.clientHeight-x.scrollTop<3')
            await p.evaluate("sample.execution.writerWait394=true;threadScreen()")
            assert await p.locator('.live316').count()==0
            assert await p.locator('.notice394').count()==1
            await p.evaluate("""() => {
               sample.running=false;sample.execution={external:true};sample.progress316.prompt=null;threadScreen()
            }""")
            assert await p.locator('.live316').count()==1
            await p.evaluate("sample.execution={};sample.progress316.endedAt=sample.progress316.lastAt+4;threadScreen()")
            assert await p.locator('.progress316 + .utterance').count()==1
            await p.close()
            print(width, 'OK')
        await b.close()
    assert not errors, errors


async def main():
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        args=sys.argv[1:] or [sys.executable,'-B','src/main.py']
        proc=subprocess.Popen(args+['--no-open','--home',d],stdout=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW)
        marker=Path(d)/'running'
        try:
            for _ in range(160):
                if marker.is_file():break
                await asyncio.sleep(.18)
            await exercise(marker.read_text())
        finally:
            if marker.exists():
                origin,token=marker.read_text().split('/#desk-')
                c=http.client.HTTPConnection('127.0.0.1',int(origin.split(':')[-1]),timeout=12)
                c.request('POST','/api',b'{"op":"exit"}',{'Origin':origin,'Authorization':'Bearer '+token,'Content-Type':'application/json'})
                c.getresponse().read();c.close()
            try:proc.wait(15)
            except subprocess.TimeoutExpired:proc.terminate()

if __name__=='__main__':asyncio.run(main())
