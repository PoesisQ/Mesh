"""Run only on the read-only disposable Windows Android 36 virtual device."""
import os,sys,asyncio,json,re,tempfile,time
from pathlib import Path
for d in ('.runtime','reports'):Path(d).mkdir(exist_ok=True)
from urllib.parse import urlsplit
from avd395 import invoke,shell,ui,hit,find,shot,serial,pkg,App
from main import Node

def by_text(text,count=6):
    for _ in range(count):
        for item in ui():
            if text in item[0] and item[1] and item[1]!='[0,0][0,0]':return item
        time.sleep(.5)
    raise ValueError(text)

async def run(exe,groups=None):
    assert os.environ.get('MESH_DISPOSABLE_AVD')=='yes' and serial=='emulator-5584'
    assert shell('getprop','ro.kernel.qemu')=='1' and '3.16.0' in shell('dumpsys','package',pkg)
    shell('pm','clear',pkg)
    shell('input','keyevent','KEYCODE_WAKEUP')
    shell('wm','dismiss-keyguard')
    with tempfile.TemporaryDirectory(dir=Path.cwd(),prefix='ReaderTest-',ignore_cleanup_errors=True) as root:
        path=Path(root)
        app=App(path/'host',exe);port=None
        try:
            await app.ready();await app.post('open',kind='local',name='书房电脑')
            await app.until(lambda s:s['live']and not s['me']['loading'],60)
            url=(await app.post('invite'))['phone']
            port='tcp:'+str(urlsplit(url).port)
            assert urlsplit(url).hostname=='127.0.0.1'
            invoke('reverse','--no-rebind',port,port)
            token=re.search(r'FAM3-[A-Za-z0-9_-]{50,1800}',url).group()
            shell('am','start','-n',pkg+'/.Kiwi')
            time.sleep(3)
            find('粘贴邀请')
            time.sleep(.8)
            invoke('shell',data=('input text '+token+'\n').encode())
            time.sleep(.6)
            if 'mInputShown=true'in shell('dumpsys','input_method'):shell('input','keyevent','BACK')
            find('连接')
            state=await app.until(lambda s:any(c['online']and c['code']for c in s['contacts']),25)
            peer,=state['contacts'];mid=peer['id']
            evidence=find('核对码一致，连接',False)
            assert peer['code'].replace(' ','') in [e[0].replace(' ','') for e in evidence]
            await app.post('trust',to=mid,code=peer['code'])
            find('核对码一致，连接')
            await app.until(lambda s:s['contacts'][0]['state']=='paired',25)
            await app.post('library392',to=mid,mode='control')
            print('paired',flush=True)
            await asyncio.sleep(1)
            for text,box,rid in ui():
                if text=='关闭':hit((text,box));break
            await asyncio.sleep(.8)
            first=next(c for c in (await app.post("state"))['contacts'] if c['id']==mid)
            print('before',first['peer'].get('clientVersion311'),flush=True)
            home=find('工作台',False)
            if not any(e[0] in ('Codex','Gemini') for e in home):
                find('工作台')
                time.sleep(.9)
            def center(a):
                l,t,r,b=map(int,re.findall(r'\d+',a[1]))
                assert r>l and b>t
                return str((l+r)//2),str((t+b)//2)
            for i,(a,b,ms) in enumerate([('Codex','ChatGPT',1450),('Gemini','Antigravity',850),('Antigravity','DSH',520)]):
                items=ui()
                if i==0:
                    print('Nodes',[(e[0][:20],e[1]) for e in items if e[0] and (e[0].startswith(('Codex','ChatGPT','Antigravity','DSH','Gemini')))],flush=True)
                    shot('reports/android3152-map.png')
                def pos(label):
                    return center(next(e for e in items if e[0].startswith(label)))
                shell('input','swipe',*pos(a),*pos(b),str(ms))
                time.sleep(.55)
                rows=find('连接两段对话',False)
                if i==0:shot('reports/android3152-link.png')
                visible=[r[0] for r in rows if r[0]]
                where=visible.index('连接两段对话')
                if a not in visible[where:] or b not in visible[where:]:
                    rows=ui();visible=[r[0] for r in rows if r[0]]
                    where=visible.index('连接两段对话')
                assert a in visible[where:] and b in visible[where:] and visible[where:].index(a)<visible[where:].index(b),[t[:20] for t in visible[where:][:12]]
                print('Android swipe passed',a,b,ms,flush=True)
                find('关闭')
                time.sleep(.6)
            hit(by_text('Codex'))
            time.sleep(.9)
            labels=[item[0] for item in ui() if item[0]]
            print('After tap',[(s[:17]) for s in labels if 'Codex' in s or '对话' in s][:6],flush=True)
            assert '连接两段对话' not in labels and any('Codex' in s for s in labels)
            print('Android 3.16.0 PASS',flush=True)
        finally:
            shell('am','force-stop',pkg)
            if port:invoke('reverse','--remove',port)
            await app.end()

if __name__=='__main__':asyncio.run(run(sys.argv[1]))
