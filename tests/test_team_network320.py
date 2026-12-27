"""Protocol tests. Separate owner identities and an actual loopback relay, fixture providers."""
import asyncio
import os
import tempfile
import unittest
from pathlib import Path

from aiohttp.test_utils import unused_port

import main
import library392
import team_material320
import teams320
import webjobs
from fabric import Node
from wire import sha, uid, now


class Network(unittest.IsolatedAsyncioTestCase):
    async def until(self, cond):
        async with asyncio.timeout(12):
            while not cond():
                await asyncio.sleep(.04)

    async def asyncSetUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.log=[]
        self.nodes=[]
        for i in range(2):
            root=Path(self.tmp.name).resolve()/str(i)
            root.mkdir()
            def model(p,root,text,name,effort,native,*args,index=i):
                self.log.append((index,p,text))
                return dict(thread=native or uid(),model=name,text='Evidence '+str(len(self.log)))
            n=Node(root,lab=True,engine=model)
            main.Server(n)
            n.engines={p:[dict(id='test',name='Local fixture',efforts=[])] for p in ('codex','agy')}
            n.teams320.worker.started=0
            self.nodes.append(n)
            self.addAsyncCleanup(n.dsh312.close)
            self.addAsyncCleanup(n.shared.close)
            self.addAsyncCleanup(n.shutdown)
        a,b=self.nodes
        await a.configure('local','主机',port=unused_port())
        await self.until(lambda:a.live)
        await b.configure('join','wing',invite=a.invitations()['join'])
        await self.until(lambda:b.pub in a.contacts and a.pub in b.contacts and
                       a.contacts[b.pub].verified and b.contacts[a.pub].verified and
                       a.contacts[b.pub].online and b.contacts[a.pub].online)
        first,second=a.contacts[b.pub],b.contacts[a.pub]
        self.assertEqual(first.code,second.code)
        first.approve(first.code,True)
        second.approve(second.code,True)
        await self.until(lambda:all(any(d['host'] and d['capable'] for d in n.teams320.devices())
                                    for n in self.nodes))
        self.a,self.b=a,b

    async def plan(self, text, receiver=None):
        host=receiver or self.a
        reply=await host.operator317.command(dict(cmd='plan',text=text,nonce=uid()))
        return reply['team320']

    async def test_reverse_grant_is_not_an_upgrade_or_a_silent_send(self):
        a,b=self.nodes
        def remote():
            return next(d for d in a.teams320.devices() if d['host']==b.pub)
        # The caller trusts its other computer. The other computer has
        # not yet shared its assistants back, even though both are up to date.
        library392.configure(b,b.contacts[a.pub],'shared')
        await self.until(lambda:remote().get('issue')=='TEAM_PAIR')
        self.assertTrue(remote()['online'])
        self.assertFalse(remote()['capable'])
        reply=await self.plan('让 wing 的 Codex 和本机 Antigravity 互评：核对数据')
        self.assertEqual(reply['code'],'TEAM_PAIR')
        self.assertIn('对话权限',reply['note'])
        self.assertNotIn('更新',reply['note'])
        self.assertFalse(self.log or a.teams320.jobs)
        library392.configure(b,b.contacts[a.pub],'mine')
        await self.until(lambda:remote()['capable'])
        b.teams320.prefs['remote']=False
        b.changed()
        await self.until(lambda:remote().get('issue')=='TEAM_GROUP_OFF')
        b.teams320.prefs['remote']=True
        b.operator317.cfg['share']=False
        b.changed()
        await self.until(lambda:remote().get('issue')=='TEAM_SHARE_OFF')
        b.operator317.cfg['share']=True
        b.changed()
        await self.until(lambda:remote()['capable'])
        available=await a.teams320.command(dict(action='choices',app='Codex',host=b.pub))
        self.assertTrue(any(row['new'] for row in available['items']))
        self.assertFalse(self.log or a.teams320.jobs)

    async def test_device_diagnostics_support_previous_clients(self):
        from types import SimpleNamespace
        status=teams320.Teams.remote_issue
        def seen(version,mine=True,op=None,ready=True):
            snapshot=dict(mine316=mine,clientVersion311='Windows '+version,operator317=op or {})
            return status(SimpleNamespace(ready=ready,edge=SimpleNamespace(remote=snapshot)))
        self.assertEqual(seen('3.19.0'),'TEAM_UPGRADE')
        self.assertEqual(seen('3.20.0',False),'TEAM_PAIR')
        self.assertEqual(seen('3.20.0'),'TEAM_PERMIT')
        self.assertEqual(seen('3.20.0',True,{'team320':True}),'')
        self.assertEqual(seen('3.20.1',True,{'team320':True},False),'TEAM_OFFLINE')
        self.assertEqual(seen('3.20.1',True,{'teamIssue320':'untrusted label'}),'TEAM_PERMIT')

    async def test_recover_after_next_complete_snapshot_not_on_an_announcement(self):
        a,b=self.nodes
        link=a.contacts[b.pub]
        a.packet_failed(None,ValueError('not logged'))
        self.assertFalse(a.snapshot()['fault'])
        self.assertEqual(a.packet_info['code'],'FAILED')
        a.packet_failed(b.pub,teams320.Problem('STALE'))
        self.assertEqual(a.snapshot()['fault'],'PACKET')
        self.assertEqual(a.snapshot()['packetInfo320']['pending'],1)
        self.assertTrue(link.resync316)
        self.assertNotIn('not logged',str(a.packet_info))
        self.assertNotIn(b.pub,str(a.packet_info))
        # A live link alone cannot dismiss the warning.
        self.assertTrue(link.ready and link.needs_snapshot)
        a.error='WAIT_LINK'
        self.assertEqual(a.snapshot()['fault'],'WAIT_LINK')
        await self.until(lambda:not link.needs_snapshot)
        self.assertEqual(a.snapshot()['fault'],'WAIT_LINK')
        a.error=''
        self.assertFalse(a.snapshot()['fault'])
        self.assertEqual(a.snapshot()['packetInfo320']['pending'],0)
        self.assertEqual(a.packet_info['count'],2)

    async def drive(self, until):
        team=self.a.teams320
        async with asyncio.timeout(28):
            j,=team.jobs.values()
            while not until(j) and j['state'] not in ('done','stopped','paused'):
                team.poll.clear()
                await team.tick(j)
                await asyncio.sleep(.035)
        self.assertTrue(until(j),str((j['state'],j['detail'])))
        return j

    async def test_five_endpoints_across_devices_web_lead_and_wsl_participant(self):
        # Only the second desktop has the connected web profiles and DSH.
        # Use the same adapter fixtures as the ordered-pair matrix. All grants,
        # reservations, transport and journal commits run on the actual nodes.
        if __package__:
            from . import test_teams320 as adapters
        else:
            import test_teams320 as adapters
        a,b=self.nodes
        self.server=type('Backend',(),dict(auto=b.auto,jobs=b.auto.jobs))()
        self.events=[]
        self.reply=lambda app,text:adapters.Teams.reply(self,app,text)
        fixture=adapters.DSH(self)
        b.dsh312.command=fixture.command
        b.dsh312.cache=fixture.cache
        for site,home in [('Gemini','https://gemini.google.com/app'),('ChatGPT','https://chatgpt.com')]:
            profile=uid()
            b.auto.bind(dict(profile=profile,title=site,url=home))
            b.auto.builds[profile]=32000
        async with asyncio.timeout(15):
            out=await self.plan('让 wing 的 ChatGPT、本机 Codex、wing 的 Gemini、wing 的 DSH 和本机 Antigravity 一起评审两轮：检查收件')
        self.assertIn('job',out)
        j,=a.teams320.jobs.values()
        self.assertEqual([s['host'] for s in j['seats']],[b.pub,'',b.pub,b.pub,''])
        async with asyncio.timeout(35):
            while j['state'] not in ('paused','stopped','done'):
                a.teams320.poll.clear()
                await a.teams320.tick(j)
                adapters.Teams.web(self)
                await asyncio.sleep(.03)
        self.assertEqual(j['state'],'done',j['detail'])
        self.assertEqual(j['completed'],2)
        self.assertEqual((len(self.log),len(self.events)),(4,7))
        self.assertEqual(len(fixture.rows),1)
        self.assertFalse(a.auto.jobs.rows)
        self.assertEqual(len(b.auto.jobs.rows),5)
        self.assertEqual(len({r['url'] for r in b.auto.jobs.rows.values()}),2)
        self.assertTrue(all(r['phase']=='received' for r in b.auto.jobs.rows.values()))
        for s in j['steps']:
            self.assertTrue(a.teams320.record(j,s)['text'])
        await a.teams320.clean_stops()
        self.assertFalse(b.teams320.worker.holds)

    async def test_reopen_wire_and_release(self):
        a,b=self.nodes
        denied=await self.plan('让未知的 wing 上的 Codex 和 Antigravity 互评：方案')
        self.assertEqual(denied['code'],'TEAM_HOST')
        await b.teams320.command(dict(action='policy',prefs=dict(b.teams320.prefs,continuous=False)))
        denied=await self.plan('让本机 Codex 和 wing 上的 Antigravity 持续互评：方案')
        self.assertEqual(denied.get('code'),'TEAM_PERMIT',denied)
        self.assertFalse(a.teams320.jobs)
        self.assertFalse(self.log)
        await b.teams320.command(dict(action='policy',prefs=dict(b.teams320.prefs,continuous=True)))
        out=await self.plan('让 wing 上的 Antigravity 和本机 Codex 互评两轮：设计重试测试')
        self.assertIn('job',out)
        j=await self.drive(lambda j:j['state']=='review')
        self.assertEqual(len(self.log),1)
        a.teams320=teams320.Teams(a)
        a.teams320.worker.started=0
        b.teams320=teams320.Teams(b)
        b.teams320.worker.started=0
        j=await self.drive(lambda j:j['completed']==1)
        ref=j['seats'][0]['ref']
        self.assertTrue(b.teams320.worker.reserved(ref))
        other=await self.plan('让 Antigravity「设计重试测试」和 Codex 联审：另一次协作',receiver=b)
        self.assertEqual(other.get('code'),'TEAM_OCCUPIED',other)
        j=await self.drive(lambda j:j['state']=='done')
        self.assertEqual([e[0] for e in self.log],[1,0,1,0,1])
        for i in range(1,5):self.assertIn('Evidence '+str(i),self.log[i][2])
        self.assertTrue(a.teams320.pending)
        await a.teams320.clean_stops()
        self.assertFalse(a.teams320.pending)
        self.assertFalse(b.teams320.worker.reserved(ref))
        self.assertFalse(b.teams320.worker.holds)
        self.assertTrue(b.contacts[a.pub].edge.until320)
        edge=b.contacts[a.pub].edge
        durable=uid()
        transient=uid()
        edge.seen.update((durable,transient))
        edge.until320[transient]=now()-1
        edge.prune320()
        self.assertNotIn(transient,edge.seen)
        self.assertIn(durable,edge.seen)

    async def test_chunk_push_pull_and_stop(self):
        a,b=self.nodes
        out=await self.plan('让本机 Antigravity 和 wing 的 Codex 持续互评：传输测试')
        self.assertIn('job',out)
        task=await self.drive(lambda j:j['state']=='review')
        step=task['steps'][-1]
        doc=os.urandom(1103000)
        original=team_material320.assemble
        def package(*args):
            envelope=original(*args)
            envelope['files']=[webjobs.packaged('example.bin',doc)]
            return envelope
        from unittest.mock import patch
        with patch('team_material320.assemble',side_effect=package):
            a.teams320.stage_data(task,step)
        worker=b.teams320.worker
        real=worker.result
        def with_file(r,seat,text,*args,**kwargs):
            files=worker.load(r)['files']
            self.assertEqual(webjobs.verified(files)[0][1],doc)
            return real(r,seat,text,files)
        worker.result=with_file
        j=await self.drive(lambda j:j['state']=='revise')
        self.assertEqual(a.teams320.record(j,step)['files'][0]['sha'],sha(doc))
        info=await a.teams320.command(dict(action='material',id=j['id'],key=step['id']))
        self.assertIn('本轮',info['text'])
        self.assertEqual(info['files'],[dict(name='example.bin',size=len(doc),sha=sha(doc))])
        self.assertFalse(list(b.root.glob('participant320-*-*.bin')))
        for machine in (a,b):
            self.assertFalse((machine.root/team_material320.packet_name(step['id'],'in')).exists())
        self.assertEqual(len(self.log),2)
        output=await self.plan('停止这次协作')
        self.assertEqual(output['job']['state'],'stopped')
        await a.teams320.clean_stops()
        await a.teams320.tick(j)
        self.assertEqual(len(self.log),2)
        self.assertFalse(b.teams320.worker.holds)

    async def test_expiry_is_not_a_permanent_lock_or_a_new_delivery(self):
        a,b=self.nodes
        await self.plan('让 wing 的 Codex 和本机 Antigravity 互评两轮：验证离线恢复')
        j=await self.drive(lambda j:j['completed']==1)
        ref=j['seats'][0]['ref']
        worker=b.teams320.worker
        self.assertTrue(worker.reserved(ref))
        sid=j['id']
        prev=worker.holds[sid]
        # Simulate an unfinished participant record left by a disconnected
        # controller. Neither an expired nor a revoked reservation owns it.
        key=uid()
        row=dict(peer=a.pub,grant=prev['grant'],series=sid,state='queued',id=key,
                 loop=True,seat=teams320.scope(j['seats'][0]))
        worker.store[key]=row
        try:
            worker.holds[sid]=dict(prev,until=now()-1)
            self.assertFalse(worker.reserved(ref))
            with self.assertRaisesRegex(Exception,'TEAM_OFFLINE'):worker.guard(row)
            worker.holds[sid]=dict(prev,grant=uid())
            self.assertFalse(worker.reserved(ref))
        finally:
            worker.store.pop(key)
            worker.holds[sid]=dict(prev,until=now()-1)
        a.teams320.renew.clear()
        await self.drive(lambda j:j['state']=='done')
        self.assertEqual(len(self.log),5)


if __name__=='__main__':unittest.main()
