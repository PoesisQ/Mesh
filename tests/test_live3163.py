"""Real encrypted peer transport with independent stores, no external submissions."""
import ownership37
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey

import fabric
import main
import owner34
import library392
import dsh312
import webread311
import upgrade314
import turnlog


class Peers(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(tmp.cleanup)
        def node(name):
            n=fabric.Node(Path(tmp.name)/name)
            n.conf=n.data.setdefault('network',fabric.setup(name,'local'))
            n.seed=b'm'*32
            n.private=X25519PrivateKey.generate()
            n.pub=n.private.public_key().public_bytes_raw().hex()
            n.live=True;n.drop=18;n.fresh=120;n.folder=None
            main.Server(n)
            n.engines.update({p:[dict(id='test')] for p in ('codex','agy','route')})
            return n
        self.a=node('a');self.b=node('b')
        def link(n,m):
            c=fabric.Contact(n,m.pub,'other',m.boot)
            n.contacts[c.pub]=c
            c.last=fabric.now();c.verified=True;c.remoteTrust=True
            return c
        self.tx=link(self.a,self.b)
        self.rx=link(self.b,self.a)
        self.rx.approve(self.rx.code)

    def chat(self):
        c=self.a.create('codex','project','test','medium')
        c.update(native='target',rows=[dict(role='agent',text='x'*28000)],isolated37='turn',external=True)
        self.a.index36.version=1
        return c

    async def test_operator317_remote_authorization(self):
        import pilot317, json, owner34
        self.tx.approve(self.tx.code,True)
        edge=self.tx.edge
        p=self.a.operator317
        fake='sk-'+'a'*32
        p.configure(dict(key=fake,share=True))
        c=self.chat()
        library392.focus(edge,c['id'])
        pilot317.mark(self.a,c['id'],edge)
        exported=edge.export()['catalog']
        self.assertTrue(exported['operator317']['ready'] and exported['resume317']['here'])
        self.assertNotIn(fake,str(exported))
        self.assertFalse(pilot317.resume(self.a)['here'])
        async def call(data):
            q=dict(id=fabric.uid(),grant=edge.version,until=fabric.now()+10,action='operator317',data=data)
            rr=dict(id=q['id'],state='running')
            await owner34.remote_native(edge,q,rr)
            return rr
        with patch.object(pilot317,'post',return_value=('ok',5)) as api:
            for cmd in ['status','save','remove']:
                self.assertEqual((await call(dict(cmd=cmd)))['state'],'refused')
            brief=dict(cmd='brief',text='Summarize',excerpt='A')
            self.assertEqual(json.loads((await call(brief))['reply'])['summary'],'ok')
            edge.share(c['id'],'none')
            self.assertFalse(pilot317.resume(self.a,edge))
            self.assertEqual((await call(dict(cmd='mark',cid=c['id'])))['state'],'refused')
            library392.configure(self.a,self.tx,'read')
            self.assertEqual((await call(brief))['state'],'refused')
            self.assertNotIn('operator317',edge.export()['catalog'])
            self.assertEqual(api.call_count,1)

    async def test_personal_timeline(self):
        import pilot317
        self.tx.approve(self.tx.code,True)
        a=self.a.auto
        url='https://chatgpt.com/c/12345678-1234-1234-1234-123456789012'
        a.bind(dict(profile='1'*32,url=url,title='Review thread'))
        r=next(iter(a.routes.values()))
        a.command(dict(cmd='save',id=r['id']))
        a.jobs.rows['x']=dict(id='x',rev=1,filed=True,site='ChatGPT',title='private question',phase='received',
                              created=1,changed=2,profile34=r['profile'],url=url,auto=r['id'])
        items=pilot317.web_events(self.tx.edge)
        self.assertEqual(len(items),1)
        self.assertNotIn('private question',str(items))
        self.assertNotIn(url,str(items))
        a.command(dict(cmd='save',id=r['id'],peers396=[]))
        self.assertFalse(pilot317.web_events(self.tx.edge))

    def test_pair_scope(self):
        with self.assertRaises(fabric.Problem):self.tx.approve('wrong',True)
        self.assertFalse(self.tx.trusted)
        self.tx.approve(self.tx.code,True)
        self.assertTrue(library392.mine(self.tx))
        self.assertFalse(library392.mine(self.rx))
        self.assertTrue(self.tx.edge.receive and dsh312.access(self.tx) and webread311.access(self.tx))
        self.assertEqual(set(self.tx.edge.services),{'codex','agy','route'})
        self.assertFalse(self.rx.edge.services)
        self.assertEqual(self.tx.saved()['until'],0)
        self.a.engines['codex'].append(dict(id='another'))
        library392.sync_models(self.tx.edge)
        self.assertIn('another',self.tx.saved()['models']['codex'])
        self.tx.saved()['dsh312']=False
        library392.sync_models(self.tx.edge)
        self.assertFalse(dsh312.access(self.tx))
        self.tx.block()
        self.assertFalse(library392.mine(self.tx))

    def test_explicit_and_hidden(self):
        self.tx.approve(self.tx.code)
        library392.configure(self.a,self.tx,'control')
        c=self.chat()
        other=self.a.create('codex','hidden','test','medium')
        other.update(native='hidden',external=True)
        self.tx.edge.share(c['id'],'write')
        self.tx.edge.share(other['id'],'none')
        library392.configure(self.a,self.tx,'mine')
        self.assertEqual('write',self.tx.edge.access[c['id']])
        self.assertNotIn(other['id'],[x['id'] for x in self.tx.edge.export()['catalog']['chats']])
        self.tx.edge.share(c['id'],'read')
        library392.sync_models(self.tx.edge)
        self.assertEqual('read',self.tx.edge.access[c['id']])
        library392.configure(self.a,self.tx,'read')
        self.assertFalse(dsh312.access(self.tx) or webread311.access(self.tx))

    async def test_web_and_revocation(self):
        self.tx.approve(self.tx.code,True)
        a=self.a.auto
        a.bind(dict(profile='1'*32,url='https://chatgpt.com/c/12345678-1234-1234-1234-123456789012',title='test'))
        route=next(iter(a.routes.values()))
        self.assertEqual(a.summary(self.b.pub),[])
        a.command(dict(cmd='save',id=route['id']))
        self.assertTrue(a.summary(self.b.pub)[0]['read3102'])
        a.command(dict(cmd='save',id=route['id'],peers396=[]))
        self.assertEqual(a.summary(self.b.pub),[])
        a.command(dict(cmd='save',id=route['id'],peers396=[self.b.pub],readers3102=[]))
        self.assertFalse(a.summary(self.b.pub)[0]['read3102'])
        self.assertNotIn(self.b.pub,route['peers396'])
        library392.configure(self.a,self.tx,'shared')
        self.assertEqual(a.summary(self.b.pub),[])

    async def test_new_web_binding_is_not_a_send(self):
        self.tx.approve(self.tx.code,True)
        p='a'*32
        url='https://chatgpt.com/c/12345678-1234-1234-1234-123456789012'
        k=webread311.ident(p,url)
        auto=self.a.auto
        auto.reader311.rows[k]=dict(id=k,profile=p,site='ChatGPT',url=url,title='Bound')
        auto.reader311.profiles[p]=['ChatGPT'];auto.heartbeat[p]=fabric.now()
        async def bind(address):
            req=dict(id=fabric.uid(),action='connect316',data=dict(id=k,url=address),
                     grant=self.tx.edge.version,until=fabric.now()+60)
            rr=dict(state='running')
            await owner34.remote_native(self.tx.edge,req,rr)
            return rr['state']
        self.assertEqual('refused',await bind(url[:-1]+'3'))
        self.assertNotIn(k,auto.routes)
        self.assertEqual('done',await bind(url))
        self.assertEqual(k,auto.summary(self.b.pub)[0]['id'])
        self.assertFalse(auto.jobs.rows)
        auto.command(dict(cmd='save',id=k,peers396=[]))
        self.assertEqual('refused',await bind(url))
        self.assertFalse(auto.jobs.rows)

    def test_live_frames_loss_and_fallback(self):
        self.tx.approve(self.tx.code,True)
        self.rx.read(self.tx.packet())
        self.tx.read(self.rx.packet())
        c=self.chat()
        def feed(n):
            p=dict(count=n,activity='修改文件',steps=[],lastAt=1797926400+n)
            self.a.turnlogs['target']=('turn',False,p,{})
            return self.tx.packet()
        first=feed(1)
        self.rx.read(first)
        def count():return self.rx.edge.remote['chats'][0]['progress316']['count']
        self.assertEqual(count(),1)
        missed=feed(2)
        third=feed(3)
        self.rx.read(third)
        self.rx.read(missed)
        self.assertEqual(count(),3)
        self.assertLess(len(third),len(first)//5)
        self.rx.rx316=None
        self.rx.read(feed(4))
        self.assertTrue(self.rx.resync316)
        self.tx.read(self.rx.packet())
        self.rx.read(feed(5))
        self.assertEqual(count(),5)
        self.assertFalse(self.rx.resync316)
        self.tx.edge.remote.pop('supportsPulse316')
        self.assertGreater(len(feed(6)),len(first)*.85)
        self.tx.edge.share(c['id'],'none')
        self.rx.read(feed(7))
        self.assertEqual(self.rx.edge.remote['chats'],[])
        print('Encrypted bytes, full / progress',len(first),len(third))

    def test_actions_are_public_only(self):
        tail=turnlog.Tail()
        def event(kind,**kw):
            tail.event(dict(timestamp='2026-12-22T08:00:00Z',payload=dict(type=kind,turn_id='turn',**kw)),'target')
        event('task_started')
        event('item_started',item=dict(type='CommandExecution',command='SECRET'))
        self.assertEqual(tail.state['current'],'运行命令')
        for _ in range(4):event('item_completed',item=dict(type='CommandExecution',stdout='SECRET'))
        event('token_count',usage='SECRET')
        self.assertNotIn('current',tail.state)
        self.assertEqual(tail.state['recent'][0]['n'],4)
        self.assertEqual(tail.state['observedAt'],1797926400)
        event('item_completed',item=dict(type='SubAgentActivity',details='SECRET'))
        self.assertNotIn('SECRET',str(tail.state))
        self.assertEqual(len(tail.state['recent']),2)
        event('task_complete')
        event('item_started',item=dict(type='CommandExecution'))
        self.assertNotIn('current',tail.state)

    def test_old_start_survives_long_silence(self):
        f=self.a.root/'activity.jsonl'
        f.write_bytes(b'{"type":"event_msg","payload":{"type":"task_started","turn_id":"run","started_at":1797926400}}\n'+b'X'* (turnlog.WINDOW+100))
        reader=ownership37.TurnMarker()
        self.assertEqual(reader.read(f),('task_started','run'))
        self.a.starts316['target']=('run',reader.started)
        self.a.turnlogs=turnlog.scan({},dict(target=f))
        chat=dict(native='target',provider='codex')
        info=turnlog.display(self.a,chat,[],None,dict(external=True,isolated37='run'))[1]
        self.assertEqual(info['startedAt'],1797926400)
        self.assertIsNone(turnlog.display(self.a,chat,[],None,dict(external=True,isolated37='other'))[1])

    async def test_wait_and_cancel(self):
        server=main.Server(self.a)
        server.installed=True
        u=server.upgrades
        ver='4.0.0'
        u.state='staged';u.info=dict(version=ver,sha256='x');u.origin='origin'
        async def command(cmd):return (await u.command(dict(cmd=cmd,version=ver)))['phase']
        with patch.object(upgrade314,'channel',return_value='origin'),patch.object(upgrade314,'checked',return_value=True),patch.object(upgrade314,'launch') as launch:
            self.a.jobs['busy']={}
            self.assertEqual(await command('schedule'),'deferred')
            self.assertEqual(await command('resume'),'deferred')
            self.assertEqual(await command('unschedule'),'staged')
            del self.a.jobs['busy']
            self.assertEqual(await command('resume'),'staged')
            launch.assert_not_called()
            self.assertEqual(await command('schedule'),'idleReady')
            self.assertEqual(await command('resume'),'switching')
            launch.assert_called_once()
            self.assertFalse(u.scheduled())
