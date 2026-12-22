"""Android 16 test via the system photo picker on a disposable emulator only."""
import asyncio,base64,os,sys,tempfile,time
from pathlib import Path
from xml.etree import ElementTree as ET
from avd395 import invoke,shell,ui,hit,find,serial,pkg,App

def pick():
    for _ in range(7):
        file='/data/local/tmp/mesh-gallery316.xml'
        shell('uiautomator','dump',file)
        rows=ET.fromstring(invoke('exec-out','cat',file))
        item=next((e for e in rows.iter('node') if e.get('package','').endswith('documentsui') and
                  'Mesh316.png' in ((e.get('content-desc') or '')+(e.get('text') or ''))),None)
        if item is not None:
            hit(('',item.get('bounds')));return
        time.sleep(.4)
    raise RuntimeError('Gallery did not list the test image')

async def run(exe):
    assert os.environ.get('MESH_DISPOSABLE_AVD')=='yes' and serial=='emulator-5584'
    assert os.environ.get('MESH_HOSTED_TEST')=='yes'
    assert shell('getprop','ro.kernel.qemu')=='1' and '3.16.2' in shell('dumpsys','package',pkg)
    shell('pm','clear',pkg)
    shell('input','keyevent','KEYCODE_WAKEUP')
    shell('wm','dismiss-keyguard')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as temp:
        root=Path(temp)
        app=App(root/'desk',exe)
        try:
            await app.ready()
            await app.post('managed316',name='Mesh Lab')
            d=await app.post('invite')
            qr=root/'Mesh316.png';qr.write_bytes(base64.b64decode(d['qr'].split(',')[1]))
            path='/sdcard/Download/Mesh316.png'
            invoke('push',str(qr),path)
            shell('am','broadcast','-a','android.intent.action.MEDIA_SCANNER_SCAN_FILE','-d','file://'+path)
            shell('am','start','-n',pkg+'/.Kiwi')
            time.sleep(3)
            find('从相册选二维码')
            time.sleep(1)
            pick()
            print('Android picked the actual desktop QR',flush=True)
            s=await app.until(lambda s:any(c['online'] and c['code'] for c in s['contacts']),35)
            phone,=s['contacts'];mid=phone['id']
            evidence=find('核对码一致，连接',False)
            assert phone['code'].replace(' ','') in [e[0].replace(' ','') for e in evidence]
            await app.post('trust',to=mid,code=phone['code'])
            find('核对码一致，连接')
            await app.until(lambda s:s['contacts'][0]['state']=='paired',25)
            print('Android and Windows confirmed matching codes',flush=True)
            await app.post('note',to=mid,text='Mesh Android 316 sample')
            await app.until(lambda s:any('Mesh Android 316 sample' in str(e) and e['state']=='done' for e in s['history']),28)
            shell('am','force-stop',pkg)
            await asyncio.sleep(2)
            shell('am','start','-n',pkg+'/.Kiwi')
            await asyncio.sleep(6)
            await app.until(lambda s:s['contacts'][0]['state']=='paired',30)
            await app.post('note',to=mid,text='Mesh reconnect 316')
            await app.until(lambda s:any('Mesh reconnect 316' in str(e) and e['state']=='done' for e in s['history']),28)
            await app.post('block',to=mid)
            print('Android receipt before and after app restart. Desktop removed phone.',flush=True)
        finally:await app.end()
if __name__=='__main__':asyncio.run(run(sys.argv[1]))
