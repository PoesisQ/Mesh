"""Exercise the actual desktop bundle against a separate encrypted workbench."""
import asyncio,os,time,sys,subprocess,json
from pathlib import Path
for d in ('.runtime','reports'):Path(d).mkdir(exist_ok=True)
from playwright.async_api import async_playwright
import http.client
async def main():
 root=Path('.runtime/labdrag3152').resolve()
 root.mkdir(exist_ok=True)
 args=[sys.executable,'-B','src/main.py'] if not sys.argv[1:] or sys.argv[1].startswith("--") else [sys.argv[1]]
 proc=subprocess.Popen(args+['--no-open','--home',str(root)],stdout=subprocess.DEVNULL,stderr=open('.runtime/testdrag.err','wb'),creationflags=subprocess.CREATE_NO_WINDOW)
 marker=root/'running'
 try:
  for _ in range(100):
   if marker.is_file():break
   await asyncio.sleep(.18)
  path=marker.read_text()
  async with async_playwright() as pw:
   b=await pw.chromium.launch(channel='msedge',headless=True)
   p=await b.new_page(viewport={'width':1250,'height':860},has_touch=True,reduced_motion='reduce')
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
   # Capture actual link-editor calls; keep the test local, no writes or browser session.
   await p.evaluate("""()=>{window.calls=[];window.taps=[];window.observed=[];
     window.savedEditor=linkEditor;window.savedDirectory=directoryFor;linkEditor=(s,b,a)=>calls.push(a+'>'+b);
     directoryFor=(d,k)=>taps.push(k);
     for(const n of ['pointercancel','lostpointercapture','pointerup'])document.addEventListener(n,e=>observed.push(n),true)
   }""")
   async def run(width,touch,refresh=False,extras=False):
    await p.set_viewport_size({'width':width,'height':900})
    await p.wait_for_timeout(260)
    cs=await p.context.new_cdp_session(p)
    async def move(t,x,y):
     if touch:
      await cs.send('Input.dispatchTouchEvent',{'type':{'d':'touchStart','m':'touchMove','u':'touchEnd','x':'touchCancel'}[t],'touchPoints':[] if t in 'ux' else [{'x':x,'y':y,'id':1,'radiusX':4,'radiusY':4,'force':1}]})
     else:
      if t!='u':await p.mouse.move(x,y)
      if t=='d':await p.mouse.down()
      if t=='u':await p.mouse.up()
    async def points():
     return await p.evaluate("""()=>Object.fromEntries([...document.querySelectorAll('.canvas36 [data-app],.canvas36 .hub36')].map(el=>{let r=el.getBoundingClientRect();return [el.dataset.app||'hub',[r.left+r.width/2,r.top+r.height/2,r.width,r.height]]}))""")
    coords=await points()
    assert len(coords)==6,coords.keys()
    tags=[k for k in coords if k!='hub']
    failures=[];total=0
    for a in tags:
     for b in tags:
      if a==b:continue
      total+=1
      x,y,w,h=coords[a];X,Y,W,H=coords[b]
      await p.evaluate("()=>{calls.length=taps.length=observed.length=0}")
      await move('d',x,y)
      if refresh and total%3==1:await p.evaluate('render()')
      await move('m',x+(X-x)*.34,y+(Y-y)*.34)
      if refresh and total%3!=1:await p.evaluate('render()')
      if total%2==0:await move('m',*coords['hub'][:2])
      if not refresh or total%4!=0:await move('m',X,Y)
      else:await move('m',X,Y+H/2+6)
      if a=='Codex' and b=='Gemini' and extras:
       await p.locator('.map36').screenshot(path='reports/wire3152-'+str(width)+'.png')
      await move('u',X,Y)
      res=await p.evaluate("()=>[calls,taps,observed,!!document.querySelector('.wire313,[data-drag],[data-hold3152]')]")
      if res[0]!=[a+'>'+b] or res[1] or res[3]:failures.append([a,b,res])
    print('touch' if touch else 'mouse',width,'refresh',refresh,'PASS',total-len(failures),'/',total,'sample failures',failures[:1],flush=True)
    if extras:
     assert not failures,failures[:2]
     x,y,w,h=coords['Codex'];X,Y=coords['Gemini'][:2]
     await p.evaluate("()=>{calls.length=taps.length=0}")
     await move('d',x,y);await p.evaluate('render()');await move('u',x,y);await p.wait_for_timeout(130)
     assert await p.evaluate("taps.join()==='Codex'&&!calls.length")
     await p.evaluate("taps.length=0")
     await move('d',x,y);await move('m',X,Y)
     if touch:await move('x',X,Y)
     else:await p.keyboard.press('Escape');await move('u',X,Y)
     assert await p.evaluate("!taps.length&&!calls.length&&!document.querySelector('[data-drag],[data-hold3152],.wire313')")
     await move('d',x,y);await move('m',X,Y);await move('m',x,y);await move('u',x,y)
     assert await p.evaluate("!taps.length&&!calls.length")
     await move('d',x,y);await move('m',x+16,y+16)
     await p.evaluate("""()=>{let e=document.querySelector('.source313');e.dispatchEvent(new PointerEvent('pointercancel',{pointerId:99991,bubbles:true}));e.dispatchEvent(new PointerEvent('lostpointercapture',{pointerId:99991,bubbles:true}));render()}""")
     await move('m',X,Y);await move('u',X,Y)
     assert await p.evaluate("!taps.length&&calls.join()==='Codex>Gemini'")
     await p.evaluate("calls.length=0")
     if not touch:
      await move('d',x,y);await move('m',x+20,y+20)
      await p.evaluate("""()=>{let e=document.querySelector('.source313');if(e.hasPointerCapture(1))e.releasePointerCapture(1)}""")
      await move('m',X,Y);await move('u',X,Y)
      assert await p.evaluate("calls.join()==='Codex>Gemini'&&!taps.length")
     print('Tap, cancel, re-entry, unrelated pointer, capture loss OK',flush=True)
    await cs.detach()
   fixed='--fixed' in sys.argv
   for width,touch in [(1250,False),(393,True)]:
    await run(width,touch,False,False)
    await run(width,touch,True,fixed)
   if fixed:
    for width,touch in [(730,False),(328,True),(700,True),(701,False)]:await run(width,touch,True,True)
   if fixed:
    await p.evaluate("()=>{linkEditor=savedEditor;directoryFor=savedDirectory}")
    for width,touch,first,second in [(1240,False,'Codex','ChatGPT'),(393,True,'Gemini','Antigravity')]:
     await p.set_viewport_size({'width':width,'height':875})
     await p.wait_for_timeout(250)
     async def center(app):
      r=await p.locator('[data-app="'+app+'"]').bounding_box()
      return r['x']+r['width']/2,r['y']+r['height']/2
     x,y=await center(first);X,Y=await center(second)
     cs=await p.context.new_cdp_session(p)
     async def dispatch(t,u,v):
      if touch:await cs.send('Input.dispatchTouchEvent',{'type':'touch'+t,'touchPoints':[] if t=='End' else [{'id':1,'x':u,'y':v}]})
      else:
       await p.mouse.move(u,v)
       if t=='Start':await p.mouse.down()
       if t=='End':await p.mouse.up()
     await p.evaluate("observed.length=0")
     await dispatch('Start',x,y)
     await p.evaluate("async()=>{window.mapBefore3152=document.querySelector('.canvas36');await update(true);await update(true)}")
     await dispatch('Move',x+35,y+25)
     await p.evaluate("async()=>{document.querySelector('.hub36 img').dispatchEvent(new Event('load'));await update(true)}")
     await p.wait_for_timeout(5700)
     assert await p.locator('.wire313').count()==1
     await dispatch('Move',X,Y)
     await p.evaluate("async()=>{await update(true);await update(true)}")
     # Browser may coalesce the last touchmove until the next animation frame.
     await p.wait_for_function("label=>mapBefore3152.isConnected&&mapBefore3152.querySelector('.target36')?.dataset.app===label",arg=second,timeout=1200)
     await dispatch('End',X,Y)
     await layer.locator('.terminal313').last.wait_for(state='visible',timeout=25000)
     await p.wait_for_function('!mapBefore3152.isConnected')
     pair=await layer.locator('.terminal313>b').all_text_contents()
     assert pair==[first,second],pair
     print('Real editor after 5 live updates + 5.7s hold + image reflow + repaint',pair,flush=True)
     await p.locator('#close').click()
     await cs.detach()
   assert not errors,errors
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
