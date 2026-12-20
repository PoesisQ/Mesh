"""No DSH account required. Both protocol shapes and the peer boundary."""
import asyncio,base64,tempfile,unittest,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
import dsh312 as d
from native import Problem

class Peer:
    trusted=True
    def __init__(self):self.data={'library392':'control'}
    def permitted(self):return True
    def saved(self):return self.data

class TestDSH(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.h=d.Host('windows',('test',[],Path.home()))
        self.h.modern=True
    async def asyncTearDown(self):await self.h.close()
    def test_access(self):
        peer=Peer();self.assertTrue(d.access(peer))
        for fields in ({'library392':'read'},{'scope34':{'cwd':'C:/work'}},{'scope34':{'mode':'readonly'}},{'dsh312':False}):
            peer=Peer();peer.data.update(fields)
            self.assertFalse(d.access(peer))
        peer=Peer();peer.trusted=False;self.assertFalse(d.access(peer))
    def test_versions(self):
        events=[{'event':{'type':role+'/message','seq':i,'data':data}}for i,(role,data)in enumerate([
            ('user',dict(source=dict(kind='runtime-context'),content='ctx')),
            ('user',dict(content=[dict(type='text',text='一个问题')])),
            ('assistant',dict(message=dict(content=[dict(type='reasoning',text='internal'),dict(type='text',text='yes')])))])]
        for kind in ['events','records']:
            self.assertEqual([i['text']for i in d.messages({kind:events})],['一个问题','yes'])
    async def test_rpc(self):
        sent=[]
        async def send(method,packet):
            sent.append((method,packet['payload']))
            return dict(type='server-response',rpcId=packet['rpcId'],result=dict(ok=True,value=1))
        self.h.send=send
        await self.h.rpc('list');await self.h.rpc('models/catalog');await self.h.rpc('state',dict(sessionId='a'))
        self.h.modern=False;await self.h.rpc('list')
        self.assertEqual(sent,[('session/list',{'args':{'_request':{}}}),('models/catalog',{'args':{}}),
                               ('session/state',{'args':{'request':{'sessionId':'a'}}}),('session.list',{})])
    async def test_pending(self):
        h=self.h
        await h.frame(dict(type='waterfall',eventId='x',agentId='s',event='approval/request',request=dict(toolName='sample')))
        with self.assertRaisesRegex(Problem,'STALE'):await h.respond('unrelated',dict(id='x',allow=True))
        with self.assertRaisesRegex(Problem,'INVALID'):await h.respond('s',dict(id='x',allow='yes'))
        await h.frame(dict(type='cancel',eventId='x'))
        self.assertFalse(h.pending)
        h.legacy(dict(rpcId='q',payload=dict(type='question/requested',sessionId='s',questions=[dict(id='one',options=[dict(label='A')])])))
        with self.assertRaises(Problem):await h.respond('s',dict(id='q',answers=[dict(id='one',selected=['B'])]))
        h.legacy(dict(rpcId='r',payload=dict(type='question/resolved',sessionId='s',questionRpcId='q')))
        self.assertFalse(h.pending)
    async def test_files(self):
        chunk=dict(name='课题.txt',file='id',sid='s',start=0,total=4,body=base64.b64encode(b'12').decode())
        for patch in [dict(name='../oops'),dict(start=1),dict(name='a:b')]:
            with self.assertRaises(Problem):self.h.chunk({**chunk,**patch})
        self.assertEqual(self.h.chunk(chunk)['received'],2)
        with self.assertRaises(Problem):self.h.chunk(chunk)
        self.assertEqual(self.h.chunk({**chunk,'start':2})['received'],4)
        with self.assertRaises(Problem):await self.h.attachment('other','id',lambda:None)
    async def test_idempotent(self):
        h=self.h;count=[]
        async def start():pass
        async def rpc(method,data):
            count.append(method);await asyncio.sleep(.01);return {'accepted':True}
        h.start=start;h.rpc=rpc
        m=d.Manager(discovery=lambda:{'windows':None});m.hosts['windows']=h
        a=dict(mode='prompt',delivery='queue',sid='s',source='windows',text='read',requestId='x')
        await asyncio.gather(m.command(a),m.command(a.copy()))
        with self.assertRaises(Problem):await m.command(dict(a,text='changed'))
        self.assertEqual(count,['prompt'])
    async def test_no_arbitrary_rpc(self):
        m=d.Manager(discovery=lambda:{})
        for mode in ('shell','open','release','credentials','host312','rpc','run'):
            with self.assertRaises(Problem):await m.command(dict(mode=mode))
    async def test_release(self):
        self.h.ready.set();self.h.busy=1
        m=d.Manager();m.hosts['windows']=self.h
        with self.assertRaisesRegex(Problem,'RUNNING'):await m.local(dict(source='windows',action='release'))
    async def test_expiry(self):
        async def noop():pass
        self.h.start=noop
        m=d.Manager(discovery=lambda:{'windows':None});m.hosts['windows']=self.h
        checks=[]
        def guard():
            checks.append(1)
            if len(checks)==3:raise Problem('REVOKED')
        with self.assertRaisesRegex(Problem,'REVOKED'):await m.command(dict(mode='create',source='windows',requestId='new'),guard)
        self.assertEqual(self.h.busy,0)
    def test_external_launch_path(self):
        self.assertFalse(d.desktop_command(Path('relative')))
        self.assertIsNone(d.desktop_command(Path(tempfile.gettempdir())))
if __name__=='__main__':unittest.main()
