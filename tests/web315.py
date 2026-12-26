"""Official-site DOM fixtures, not network sends."""
import asyncio
from playwright.async_api import async_playwright
async def main():
 async with async_playwright()as pw:
  browser=await pw.chromium.launch(channel='msedge',headless=True)
  p=await browser.new_page()
  await p.route('**/*',lambda r:r.fulfill(status=200,content_type='text/html',body='<body></body>'))
  url='https://sample.invalid/app/check'
  await p.goto(url)
  await p.add_script_tag(path='web-control/site.js')
  for site in ['Gemini','ChatGPT']:
   opts={'id':'work','site':site,'url':url,'prompt':'Bound question','phase':'waiting','items':[]}
   def pair(text,answer):
    return f'<div data-message-author-role="user">{text}</div>'+ (f'<div data-message-author-role="assistant"><div class="markdown">{answer}</div></div>'if answer else '')
   async def check(rows,op='collect34'):
    await p.evaluate('s=>document.body.innerHTML=s',rows)
    return await p.evaluate('([op,p])=>kiwiSite34(op,p)',[op,opts])
   first=pair('first','old')
   base=await check(first,'baseline')
   opts['baseline']=base['baseline']
   queued=first+'<button aria-label="Remove from queue">X</button>'
   assert (await check(queued,'baseline'))['busy']
   now=first+pair(opts['prompt'],'')
   assert (await check(now))['idle315']
   active=await check(now+'<button aria-label="Stop generating">Stop</button>')
   assert not active['idle315'] and active['waiting']
   ready=first+pair(opts['prompt'],'my reply')
   blank=first+pair(opts['prompt'],' ')
   empty=await check(blank)
   assert empty.get('hollow3152') and empty.get('waiting') and empty.get('progress3152')
   assert active.get('progress3152') and not active.get('hollow3152')
   opts['probe3152']=True
   assert (await check(ready))['text']=='my reply'
   assert (await check(first+pair('other','reply'))).get('waiting')
   opts.pop('probe3152')
   other=pair('other','unrelated')
   assert (await check(ready+other))['text']=='my reply'
   assert (await check(pair('unrelated','old')+other)).get('waiting')
   assert (await check(first+pair('other','wrong')+pair('something','bad'))).get('waiting')
   # Collecting an answer and opening history must give the same formula, even
   # when a later question already exists. The display and accessible copies
   # are two representations of a single expression.
   rich=first+pair(opts['prompt'],r'''<p>Growth <span class="katex"><math><semantics>
      <mi>x</mi><annotation encoding="application/x-tex">\Delta E / E_{t-1}</annotation></semantics></math>
      <span aria-hidden="true">visual copy</span></span></p>
      <div data-latex="a^2+b^2" display="block">second copy</div>
      <details><summary>hidden</summary>unavailable</details>
      <div hidden data-latex="unpublished">excluded</div>
      <table><tr><th>Year</th><th>Value</th></tr><tr><td>2024</td><td>9</td></tr></table>
      <pre><code>print(7)</code></pre><button aria-label="View source details for citation from X: Data.csv">source</button>''')
   proof=await check(rich+other)
   answer=proof['text']
   assert answer.count(r'\(\Delta E / E_{t-1}\)')==1 and answer.count(r'\[a^2+b^2\]')==1
   assert not any(x in answer for x in ['visual copy','second copy','unpublished','unavailable','unrelated'])
   assert 'Data.csv' in answer and '| 2024 | 9 |' in answer and 'print(7)' in answer
   assert (await check(rich,'latest'))['text']==answer
   # The serialized history reader must work in a fresh isolated world too.
   await p.add_script_tag(path='web-control/history311.js')
   assert (await p.evaluate('()=>meshMarkup319().mathProse(document.querySelectorAll(".markdown")[1])'))==answer
   assert proof['digest']==(await check(rich,'baseline'))['baseline']
   print(site,'OK')
  await browser.close()
asyncio.run(main())
