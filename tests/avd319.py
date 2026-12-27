"""Opt-in UI check on a disposable Android emulator, with no model or site calls."""
import os,asyncio,time,re,tempfile
from pathlib import Path
from unittest.mock import Mock
from aiohttp.test_utils import unused_port
from main import Server
from fabric import Node
from wire import uid,now
from urllib.parse import urlsplit
import avd395 as a
from avd395 import invoke,shell,ui,hit,find,shot,serial,pkg
def connect(token):
 shell('am','start','-n',pkg+'/.Kiwi')
 time.sleep(5)
 find('粘贴邀请')
 time.sleep(.8)
 invoke('shell',data=('input text '+token+'\n').encode())
 time.sleep(.8)
 if 'mInputShown=true'in shell('dumpsys','input_method'):shell('input','keyevent','BACK')
 find('连接')
 return find('核对码一致，连接',False)
def review():
 for item in ui():
  if item[0]=='关闭':hit(item);break
 time.sleep(.8)
 find('问 Mesh')
 find('自动评审')
 find('停止持续评审',False)
 shot('reports/android319-series.png')
def check():
 for _ in range(11):
  items=ui()
  if any('第 2 轮' in x[0] for x in items):break
  time.sleep(.7)
 else:raise AssertionError('second round missing')
 shot('reports/android319-poll.png')
 find('查看逐轮记录')
 find('原件清单')
 find('已核对。',False)
 shot('reports/android319-record.png')
 find('返回进度')
 find('停止持续评审')
 for _ in range(10):
  items=ui()
  if any('已停止持续评审' in x[0] for x in items):break
  time.sleep(.7)
 else:raise AssertionError('stop missing')
 shot('reports/android319-stop.png')
async def run():
 if (os.environ.get('MESH_DISPOSABLE_AVD')!='yes' or serial!='emulator-5584'
     or shell('getprop','ro.kernel.qemu')!='1' or '3.20.1' not in shell('dumpsys','package',pkg)):
  raise RuntimeError('Requires a disposable Mesh 3.20.1 emulator')
 Path('reports').mkdir(exist_ok=True)
 shell('pm','clear',pkg)
 shell('input','keyevent','KEYCODE_WAKEUP')
 shell('wm','dismiss-keyguard')
 with tempfile.TemporaryDirectory(dir=Path.cwd()/'.runtime',prefix='AvdSeries-',ignore_cleanup_errors=True) as tmp:
  root=Path(tmp).resolve();project=root/'fixture';project.mkdir()
  node=Node(root,lab=True);host=Server(node)
  node.engines['codex']=[dict(id='test',name='Fixture',efforts=['medium'])]
  node.start_local=Mock(side_effect=AssertionError('native disabled'))
  host.jobs.submit=Mock(side_effect=AssertionError('web disabled'))
  node.operator317.configure(dict(key='sk-'+uid(),share=True))
  source=node.create('codex','海盐项目','test','medium')
  source.update(cwd=str(project),native=uid(),updated=now())
  host.auto.bind(dict(profile=uid(),url='https://gemini.google.com/app/'+uid(),title='样本复核'))
  route=next(iter(host.auto.routes.values()))
  route['enabled']=True;node.save();port=None
  try:
   await node.configure('local','书房电脑',port=unused_port())
   for _ in range(100):
    if node.live:break
    await asyncio.sleep(.1)
   assert node.live
   action=node.dispatch318.command
   action(dict(action='save',cid=source['id'],route=route['id'],continuous=True,remote=True,live=True,alias='salty',focus='核对表中样本数。'))
   out=await node.operator317.command(dict(cmd='plan',text='让salty和Gemini持续往返评审，直到我叫停',nonce=uid(),cid=''))
   assert out['dispatch318']['continuous'] and out['tokens']==0
   j=node.dispatch318.jobs[out['dispatch318']['id']]
   u=node.invitations()['phone'];assert urlsplit(u).hostname=='127.0.0.1'
   port='tcp:'+str(urlsplit(u).port);invoke('reverse','--no-rebind',port,port)
   visible=await asyncio.to_thread(connect,re.search(r'FAM3-[A-Za-z0-9_-]{50,1800}',u).group())
   peer=next(iter(node.contacts.values()))
   assert peer.code.replace(' ','') in [e[0].replace(' ','') for e in visible]
   await host.action(dict(op='trust',to=peer.pub,code=peer.code,mine316=True))
   await asyncio.to_thread(find,'核对码一致，连接')
   await asyncio.sleep(3)
   print('Paired',flush=True)
   await asyncio.to_thread(review)
   print('Visible on Android',flush=True)
   node.dispatch318.change(j,'following','合成回执',names=['Report.md','data.csv'],checked=True,review='已核对。')
   node.dispatch318.advance(j,source,'已使用新数据核对样本量。')
   await asyncio.to_thread(check)
   assert node.dispatch318.head(j)['phase']=='cancel'
   assert not host.jobs.rows and not node.start_local.called and not host.jobs.submit.called
   print('Android UI verified synthetic progress, round history and owner stop',flush=True)
  except Exception:
   shot('reports/android319-err.png')
   raise
  finally:
   shell('am','force-stop',pkg)
   if port:invoke('reverse','--remove',port)
   await node.shutdown(); await node.shared.close();await node.dsh312.close()
if __name__=='__main__':asyncio.run(run())
