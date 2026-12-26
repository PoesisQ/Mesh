"""Edge DOM regression for the hidden Gemini tray. No accounts or network sends."""
import asyncio
import base64
import hashlib
from playwright.async_api import async_playwright

URL='https://sample.invalid/app/receipt'
BODY=b'Table and receipt for a synthetic submission'
ITEM=dict(name='R2-Evidence.md',size=len(BODY),sha=hashlib.sha256(BODY).hexdigest())
HTML="""<input-area-v2><div id="form" class="simplified-file-uploader">
<rich-textarea><div contenteditable="true" class="ql-editor"></div></rich-textarea>
<uploader><input type="file" multiple></uploader>
<button id="send" aria-label="Send">Send</button>
</div></input-area-v2>"""
SETUP="""
([html,kind])=>{
 document.body.innerHTML=html;window.uploads=0;window.submits=0;
 const box=document.querySelector('#form'),input=document.querySelector('input');
 const editor=document.querySelector('.ql-editor');
 const storage=window.store={};
 window.chrome.storage={local:{
  async get(k){return Object.fromEntries([k].flat().map(v=>[v,storage[v]]))},
  async set(p){Object.assign(storage,p)},
  async remove(k){delete storage[k]}
 }};
 Object.defineProperty(document,'hidden',{configurable:true,value:true});
 window.meshTime=1000000;
 Date.now=()=>window.meshTime;
 const draw=()=>{
    box.classList.add('with-file-preview');
    const tray=document.createElement('div');
    tray.className='attachment-preview-wrapper';
    tray.innerHTML='<!-- pending view -->';
    if(kind==='partial')tray.innerHTML='<button aria-label="close other">x</button>';
    box.append(tray)
 };
 input.onchange=()=>{
    uploads++;if(input.files[0].name!=='R2-Evidence.md')throw Error('wrong file');
    input.value='';
    if(kind!=='absent')draw();
    if(kind==='quota')box.insertAdjacentHTML('beforeend','<div role="alert">could not be uploaded</div>')
 };
 if(kind==='prior')draw();
 document.querySelector('#send').onclick=()=>{submits++;editor.textContent='';box.querySelector('.attachment-preview-wrapper')?.remove()};
}
"""
async def main():
    async with async_playwright() as pw:
        browser=await pw.chromium.launch(channel='msedge',headless=True)
        async def scenario(kind):
            page=await browser.new_page()
            try:
                await page.route('**/*',lambda r:r.fulfill(status=200,content_type='text/html',body='<body></body>'))
                await page.goto(URL)
                await page.add_script_tag(path='web-control/site.js')
                await page.evaluate(SETUP,[HTML,kind])
                job=dict(id='test',prompt='核对本轮核对码',url=URL,site='Gemini',proof319=kind!='ordinary',
                         items=[ITEM],rev=1,phase='ready',stageKey='prepared.test',baseline='')
                if kind=='legacy':del job['proof319']
                async def run(op,**kw):
                    return await page.evaluate('([op,j])=>kiwiSite34(op,j)',[op,{**job,**kw}])
                o=await run('prepare',files=[dict(name=ITEM['name'],body=base64.b64encode(BODY).decode())])
                assert not o['ok'],(kind,o)
                if kind=='prior':
                    assert await page.evaluate('uploads===0 && submits===0')
                    return
                assert await page.evaluate('uploads===1'),(kind,o)
                assert not (await run('verify'))['ok']
                await page.evaluate('meshTime+=15000')
                v=await run('verify')
                if kind in ('sealed','changed','user','late'):
                    assert v['ok'],(kind,v)
                    if kind=='user':await page.locator('.ql-editor').click()
                    if kind=='late':await page.evaluate("""document.querySelector('.attachment-preview-wrapper').innerHTML='<button aria-label="close other">x</button>'""")
                    if kind=='changed':job['items']=[dict(ITEM,sha='0'*64)]
                    click=await run('send',baseline='1'*64)
                    assert click['ok']==(kind=='sealed'),(kind,click)
                    assert await page.evaluate('submits')==int(kind=='sealed')
                    assert not (await run('send',baseline='1'*64))['ok']
                else:
                    assert not v['ok'],(kind,v)
                    if kind=='absent':
                        assert '重新附加' in v['error'] and await page.evaluate("!store['prepared.test']")
                    else:assert await page.evaluate("!!store['prepared.test']")
                    assert await page.evaluate('submits===0')
                assert await page.evaluate('uploads===1')
            finally:await page.close()
        for group in [('sealed','late','ordinary','user','legacy'),('prior','absent','partial','changed','quota')]:
            await asyncio.gather(*(scenario(kind) for kind in group))
            print(*group,'OK')
        await browser.close()

if __name__=='__main__':asyncio.run(main())
