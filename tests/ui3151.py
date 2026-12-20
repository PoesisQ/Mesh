"""Exercise the actual desktop bundle against a separate encrypted workbench."""
import asyncio,os,time,sys,subprocess,json
from pathlib import Path
for d in ('.runtime','reports'):Path(d).mkdir(exist_ok=True)
from playwright.async_api import async_playwright
import http.client
async def main():
 root=Path('.runtime/lab3151').resolve()
 root.mkdir(exist_ok=True)
 args=[sys.executable,'-B','src/main.py'] if not sys.argv[1:] else [sys.argv[1]]
 proc=subprocess.Popen(args+['--no-open','--home',str(root)],stdout=subprocess.DEVNULL,stderr=open('.runtime/test3151.err','wb'),creationflags=subprocess.CREATE_NO_WINDOW)
 marker=root/'running'
 try:
  for _ in range(100):
   if marker.is_file():break
   await asyncio.sleep(.18)
  path=marker.read_text()
  async with async_playwright() as pw:
   b=await pw.chromium.launch(channel='msedge',headless=True)
   p=await b.new_page(viewport={'width':1250,'height':860},reduced_motion='reduce')
   p.set_default_timeout(12000)
   errors=[]
   p.on('pageerror',lambda e:errors.append(e.message[:108]))
   await p.goto(path)
   layer=p.locator('#layer')
   async def click(s):await layer.get_by_role('button',name=s,exact=True).first.click()
   async def tab(name):
    if await layer.is_visible():await p.locator('#close').click()
    await p.locator('button[data-view="'+name+'"]').click()
   await p.wait_for_selector('.canvas36 .p4')
   await p.wait_for_timeout(1600)
   await p.evaluate('document.fonts.ready')
   assert not errors,errors
   report=Path('reports');report.mkdir(exist_ok=True)
   await tab('work')
   await p.evaluate("""() => {
     window.restore3151=api;
     const url='https://chatgpt.com/c/fixture3151-chatgpt', id='a'.repeat(32),nid='b'.repeat(32);
     const first={id,title:'交互设计评审',site:'ChatGPT',url,online:true,enabled:true,fresh397:true};
     const routes=[first,{...first,site:'Gemini',url:'https://gemini.google.com/app/fixture3151',id:'f'.repeat(32),title:'独立复核'}];
     const rows=[first,...Array.from({length:28},(_,n)=>({...first,url:'https://chatgpt.com/c/case3151-'+n,id:String(n).padStart(32,'0'),title:'设计讨论 '+n}))];
     const extra={...first,id:'c'.repeat(32),url:'https://chatgpt.com/c/extra3151-15',title:'来自链接的对话'};
     const live={id:nid,title:'原生研究',provider:'codex',execution:{linked:true},rows:[{role:'agent',text:'已有答复'}]};
     state.me.chats=[live];state.me.engines.codex=['test'];state.contacts=[];
     const w={id:'saved',site:'ChatGPT',existing:true,url,name:'原来的别名'};
     book.web=[w];book.cases=[{id:'legacy',site:w,title:'以前的交接',phase:'waiting',prompt:'原问题',itemsOut:[],at:1780000000}];
     book.links=[{a:first.title,b:live.title,fromKey:'official315/self/'+id,toKey:'self/'+nid}];
     api=async (a,...args)=>{
       if(a.op==='state')return {unchanged:true};
       if(a.op==='book'||a.op==='cache')return null;
       if(a.op==='automation'&&a.cmd==='list')return {routes};
       if(a.op==='automation'&&a.cmd==='web311'){
         if(a.mode==='index'||a.mode==='refresh'){const r=a.site==='ChatGPT'?rows:[routes[1]];return {rows:r,total:r.length,online:1}}
         if(a.mode==='lookup')return a.url===url?first:extra;
         if(a.mode==='read')return {ticket:'test'};
         if(a.mode==='check')return {waiting:false};
         if(a.mode==='page')return {...(a.id===id?first:extra),messages:[{role:'assistant',text:'匹配测试回复'}],count:1,changed:1780000000}
       }
       if(a.op==='webJob'&&a.cmd==='history3102')return [{id:'legacy',route:'',site:'ChatGPT',phase:'waiting',url}];
       if(a.op==='automation'||a.op==='webJob')throw Error('Test must not post');
       return restore3151(a,...args)
     };
     webCache315.clear();time36=0;routes36=routes;render();route313(book.links[0])
   }""")
   await layer.locator('.terminal313').first.wait_for()
   assert await layer.locator('.terminal313').count()==2,errors
   assert await p.evaluate("match3151(bookends313(),'saved').official315.id==='a'.repeat(32)")
   assert not await p.locator('main').get_by_text('以前的交接').count()
   await layer.get_by_role('button',name='打开',exact=True).first.click()
   await layer.get_by_text('匹配测试回复',exact=False).first.wait_for()
   await tab('work')
   await p.evaluate("ticket('legacy')")
   assert '未在运行' in await layer.inner_text()
   await click('查看官网对话，选择回复')
   await click('选这条回复')
   assert await layer.locator('textarea').first.input_value()=='匹配测试回复'
   await tab('work')
   await p.evaluate("pairWeb315(true,allThreads()[0])")
   sel=layer.locator('.pair313 select').nth(1)
   await sel.click()
   search=p.locator('.find315 input')
   assert await p.locator('.opt38:visible').count()==32,await p.locator('.find315 small').inner_text()
   await search.fill('原来的别名')
   assert await p.locator('.opt38:visible').count()==1
   await search.fill('https://chatgpt.com/c/case3151-27/?utm_source=old#anchor')
   assert await p.locator('.opt38:visible').count()==1
   await search.press('Enter')
   assert (await sel.input_value()).endswith('27')
   await click('设置评审轮数和材料')
   assert '设计讨论 27' in await layer.inner_text()
   assert await layer.get_by_label('让助手修改后自动交回复审').is_checked()
   await tab('work')
   await p.evaluate("pairWeb315(false,allThreads()[0])")
   await sel.click()
   await search.fill('https://chatgpt.com/c/extra3151-15')
   await search.press('Enter')
   await layer.get_by_text('已选中 来自链接的对话',exact=True).wait_for()
   assert (await sel.input_value()).endswith('c'*32)
   assert not errors,errors
   print('PASS duplicate URL / both directions / records / search / review / unlisted link',flush=True)
   await tab('work')
   await p.evaluate("review(null,[])")
   await layer.locator('.pair313 select').last.click()
   await search.fill('设计讨论 27')
   assert await p.locator('.opt38:visible').count()==1
   await search.press('Enter')
   await click('下一步')
   assert '设计讨论 27' in await layer.inner_text()
   await tab('work')
   await p.evaluate("linkEditor(null,'ChatGPT','Codex')")
   await layer.locator('.pair313 select').nth(1).click()
   await search.fill('https://chatgpt.com/c/fixture3151-chatgpt#trial')
   assert await p.locator('.opt38:visible').count()==1
   await search.press('Enter')
   await click('连接')
   await layer.locator('.terminal313 button').first.wait_for()
   assert await layer.get_by_text('发给 ChatGPT',exact=True).count()==1
   assert await p.evaluate('book.links.length')==1
   await layer.get_by_role('button',name='让 ChatGPT 评审，交回 Codex 修改').click()
   assert (await sel.input_value()).endswith('a'*32)
   await tab('work')
   await p.evaluate("pairWeb315(false,allThreads()[0])")
   await sel.click()
   await search.fill('设计')
   await p.locator('.options38').screenshot(path=report/'picker3151.png')
   await p.keyboard.press('Escape')
   await tab('work')
   await p.evaluate("route313(book.links[0])")
   await layer.locator('.terminal313 button').first.wait_for()
   await layer.screenshot(path=report/'pair3151.png')
   await tab('work')
   print('PASS file picker / link editor / two-way saved route / review preset',flush=True)
   code="if let Some((black, white)) = view.tint {\n    if (black, white) != (0, 0xffffff) {\n        pix.tint(black, white)?;\n    }\n}\n"
   await p.evaluate("""s=>panel('代码预览',d=>{d.append(readable(s))})""",'~~~rust\n'+code+'~~~')
   assert await layer.locator('.code39 pre').text_content()==code
   for mode,width in [('light',1140),('dark',1140),('dark',393)]:
    await p.set_viewport_size({'width':width,'height':805})
    await p.evaluate('x=>apply38(x)',mode)
    await p.wait_for_timeout(320)
    colors=await layer.locator('code span').evaluate_all("els=>[...new Set(els.map(e=>getComputedStyle(e).color))]")
    assert len(colors)>=3,colors
    assert await p.evaluate("document.body.scrollWidth<=innerWidth")
    await layer.locator('.code39').screenshot(path=report/f'rust3151-{mode}-{width}.png')
   assert await p.evaluate("""()=>!!text3102('~~~\\nif let Some(x) = f() { return 42; }\\n~~~').querySelector('.hljs-keyword')""")
   await p.evaluate("""async()=>{panel('源码',()=>{});await preview311(body,new Blob(['let a = "<img src=x onerror=alert(1)>";']),'test.rs')}""")
   assert await layer.locator('.hljs-string').count()==1 and not await layer.locator('img').count()
   assert not errors,errors
   print('PASS rust / site markdown / source preview / text integrity / mobile / both themes',flush=True)
   await b.close()
 except Exception as e:
  print('ERROR',type(e).__name__,str(e)[:245],locals().get('errors',[])[:4],flush=True)
  raise
 finally:
  if marker.exists():
   origin,token=marker.read_text().split('/#desk-')
   c=http.client.HTTPConnection('127.0.0.1',int(origin.split(':')[-1]),timeout=12)
   c.request('POST','/api',b'{"op":"exit"}',{'Origin':origin,'Authorization':'Bearer '+token,'Content-Type':'application/json'})
   c.getresponse().read();c.close()
  try:proc.wait(15)
  except subprocess.TimeoutExpired:proc.terminate()
asyncio.run(main())
