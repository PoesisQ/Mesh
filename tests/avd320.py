"""Opt-in end-to-end test on a disposable Android emulator and a scratch desktop.

Uses installed Codex, Antigravity and DSH accounts, one real four-call cycle.
Never uses an existing project, Mesh profile or USB phone. DSH may charge.
--relay opts in to a second packaged client and a fresh managed Space. It
revokes the two participants afterwards. The empty Space can remain on the relay.
"""
import asyncio
import os
import re
import sys
import tempfile
import time
from pathlib import Path
from urllib.parse import urlsplit

from avd319 import connect
from avd395 import invoke,shell,ui,hit,find,shot,serial,pkg
from ui_mesh import App

def tap(label):
    find(label)
    time.sleep(.7)

def launch():
    for item in ui():
        if item[0]=='关闭':
            hit(item)
            break
    time.sleep(.8)
    tap('问 Mesh')
    tap('协作组')
    for _ in range(5):
        group=next((x for x in ui() if x[0].startswith('潮汐')),None)
        if group:
            hit(group)
            break
        time.sleep(.5)
    else:raise AssertionError('Missing saved group')
    tap('开始')
    tap('开始协作')
    find('停止后续协作',False)
    shot('reports/android320-start.png')

def reply():
    find('已完成',False,count=8)
    tap('查看每轮回复')
    for _ in range(6):
        item=next((i for i in ui() if '查看回复' in i[0] and '修订' in i[0]),None)
        if item:
            hit(item)
            break
        time.sleep(.5)
    else:raise AssertionError('Missing revision button')
    for _ in range(5):
        if any('15' in i[0] for i in ui()):
            shot('reports/android320-final.png')
            return
        time.sleep(1)
    raise AssertionError('Answer missing on Android')

async def partner(one,two):
    await two.ready()
    invite=await one.post('invite')
    await two.post('open',kind='join',name='实验电脑',invite=invite['join'])
    def pending(s):return any(r.get('code') for r in s['contacts'])
    a,b=await asyncio.gather(one.until(pending,50),two.until(pending,50))
    x,=a['contacts']
    y,=b['contacts']
    assert x['code']==y['code'] and x['code']
    for node,link in ((one,x),(two,y)):
        await node.post('trust',to=link['id'],code=link['code'],mine316=True)
    await one.until(lambda s:any(c['id']==x['id'] and c.get('peer',{}).get('operator317',{}).get('team320') for c in s['contacts']),60)
    await two.until(lambda s:s['live'] and len(s['me']['engines'])>=2,55)
    print('Second packaged client paired over managed relay',flush=True)
    return x['id']

async def run(exe,relay):
    if (os.environ.get('MESH_DISPOSABLE_AVD')!='yes' or serial!='emulator-5584'
            or shell('getprop','ro.kernel.qemu')!='1' or '3.20.0' not in shell('dumpsys','package',pkg)):
        raise RuntimeError('Requires the disposable Mesh 3.20.0 emulator')
    Path('reports').mkdir(exist_ok=True)
    shell('pm','clear',pkg)
    shell('input','keyevent','KEYCODE_WAKEUP')
    shell('wm','dismiss-keyguard')
    with tempfile.TemporaryDirectory(dir=Path.cwd()/'.runtime',prefix='AvdTeam-',ignore_cleanup_errors=True) as tmp:
        app=App(Path(tmp)/'controller',exe)
        second=None
        connected=False
        port=None
        def team(action='list',**d):
            return app.post('operator317',data=dict(cmd='team320',action=action,**d))
        try:
            await app.ready()
            other=''
            if relay:
                await app.post('managed316',name='书房电脑')
                second=App(Path(tmp)/'partner',exe)
                other=await partner(app,second)
            else:
                await app.post('open',kind='local',name='书房电脑')
            await app.until(lambda s:s['live'] and len(s['me']['engines'])>=2,55)
            seats=[dict(app=k,host='' if k=='Antigravity' else other) for k in ('DSH','Codex','Antigravity')]
            g=await team('save',alias='潮汐',seats=seats,
                         mode='parallel',remote=True,files=False,continuous=True,
                         topic='标签 2、3、3、10 去掉重复标签后，求和并独立核对一次。只写中文和阿拉伯数字，60 字内，不使用工具，不读写文件。')
            assert len(g['groups'])==1
            u=(await app.post('invite'))['phone']
            if relay:
                from managed316 import URL
                assert u.startswith('https:'+URL[4:]+'/#')
            else:
                assert urlsplit(u).hostname=='127.0.0.1'
                port='tcp:'+str(urlsplit(u).port)
                invoke('reverse','--no-rebind',port,port)
            visible=await asyncio.to_thread(connect,re.search(r'FAM3-[A-Za-z0-9_-]{50,1800}',u).group())
            s=await app.until(lambda s:any(c.get('code') for c in s['contacts']))
            peer,=[p for p in s['contacts'] if p.get('code')]
            assert peer['code'] and peer['code'].replace(' ','') in [e[0].replace(' ','') for e in visible]
            await app.post('trust',to=peer['id'],code=peer['code'],mine316=True)
            await asyncio.to_thread(tap,'核对码一致，连接')
            await asyncio.sleep(3)
            connected=True
            await asyncio.to_thread(launch)
            j,=(await team())['jobs']
            assert j['total']==1 and len(j['seats'])==3
            if relay:assert [x['device'] for x in j['seats']]==['实验电脑','实验电脑','书房电脑']
            last=''
            end=time.monotonic()+750
            while time.monotonic()<end:
                record=await team('detail',id=j['id'])
                j=record['job']
                progress=(j['state'],[s['state'] for s in record['steps']])
                if progress!=last:
                    print('Android',progress,flush=True)
                    last=progress
                if j['state'] in ('paused','stopped','done'):break
                await asyncio.sleep(2)
            assert j['state']=='done' and j['completed']==1 and j['count']==4,j['detail']
            assert all(st['state']=='done' for st in record['steps'])
            await asyncio.to_thread(reply)
            print('PASS Android initiated a real three-member group and read the revision')
        except Exception:
            if connected:shot('reports/android320-err.png')
            raise
        finally:
            shell('am','force-stop',pkg)
            if port:invoke('reverse','--remove',port)
            try:
                if relay:
                    links=(await app.post('state'))['contacts']
                    for contact in links:await app.post('block',to=contact['id'])
                    print('Removed test members',len(links),flush=True)
            finally:
                if second:await second.end()
                await app.end()

if __name__=='__main__':
    if len(sys.argv)<3 or sys.argv[1]!='--live' or sys.argv[3:] not in ([],['--relay']):
        raise SystemExit('Requires --live path/to/Mesh-Core.exe [--relay]')
    asyncio.run(run(str(Path(sys.argv[2]).resolve(strict=True)),len(sys.argv)==4))
