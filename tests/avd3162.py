"""Run only on the read-only disposable Windows Android 36 virtual device."""
import os,sys,asyncio,json,re,tempfile,time
from pathlib import Path
for d in ('.runtime','reports'):Path(d).mkdir(exist_ok=True)
from urllib.parse import urlsplit
from avd395 import invoke,shell,ui,hit,find,shot,serial,pkg,App
import hashlib

def by_text(text,count=6):
    for _ in range(count):
        for item in ui():
            if text in item[0] and item[1] and item[1]!='[0,0][0,0]':return item
        time.sleep(.5)
    raise AssertionError('control missing')

async def run(exe):
    # Read one explicitly selected active thread through a throwaway local pair.
    tid=os.environ['MESH_CHECK_THREAD']
    assert re.fullmatch('[a-z0-9-]{32,48}',tid)
    assert os.environ.get('MESH_DISPOSABLE_AVD')=='yes' and serial=='emulator-5584'
    assert shell('getprop','ro.kernel.qemu')=='1' and '3.18.0' in shell('dumpsys','package',pkg)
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
            index=await app.post('catalog36',refresh=True)
            key=hashlib.sha256(('codex|'+tid).encode()).hexdigest()[:32]
            assert any(r['key']==key for r in index['rows'])
            cid=await app.post('open36',key=key)
            def card(state):
                return next(c for c in state['me']['chats'] if c['id']==cid)
            state=await app.until(lambda s:card(s).get('progress316') and card(s)['rows'])
            chat=card(state)
            assert chat['execution']['external'] and chat['progress316'].get('steps')
            assert any(x.get('at') for x in chat['rows'])
            await app.post('share',to=mid,cid=cid,level='read')
            await asyncio.sleep(2)
            print('Local read-only pair, timed rows',sum(bool(x.get('at')) for x in chat['rows']),flush=True)
            for item in ui():
                if item[0]=='关闭':hit(item);break
            find('对话')
            time.sleep(1)
            hit(by_text(chat['title']))
            time.sleep(2)
            def stats():
                data=ui()
                strings=[x[0] for x in data if x[0]]
                steps=[int(m[1]) for s in strings if (m:=re.search(r'记录到\s*(\d+)\s*次操作',s))]
                stat=dict(live=any('本轮进展' in s for s in strings),clock=sum(bool(re.search(r'\d\d:\d\d',s)) for s in strings),
                          expanded=any(s=='开始' for s in strings),age=any('上次活动' in s for s in strings),
                          count=max(steps,default=0),elapsed=any('已用' in s for s in strings))
                print(stat,flush=True)
                return stat
            first=stats()
            if not first['live']:
                hit(by_text('看进展'))
                time.sleep(.7)
                first=stats()
            assert first['live'] and first['clock'] and first['elapsed'] and first['age'] and first['count']
            for _ in range(10):
                time.sleep(2)
                second=stats()
                if second['count']>first['count']:break
            assert second['count']>first['count'], 'no newly completed operation while observing'
            source=card(await app.post('state'))['progress316']
            assert second['count']<=source['count']
            print('Desktop count',source['count'],flush=True)
            if not second['expanded']:hit(by_text('本轮进展'))
            time.sleep(.6)
            assert any('开始' in x[0] for x in ui())
            print('Android timeline expanded OK',flush=True)
        finally:
            shell('am','force-stop',pkg)
            if port:invoke('reverse','--remove',port)
            await app.end()

if __name__=='__main__':asyncio.run(run(sys.argv[1]))
