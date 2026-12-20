"""Long-running local Codex reviews must resume by matching receipts, never by resending prompts."""
import asyncio
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock,patch
import ownership37 as own
import recovery310 as rc
from native import Problem
from wire import uid,sha,encode
from main import Node
from automation34 import Automation
from webjobs import Jobs


def life(phase,tid='turn-a'):
    return (json.dumps({'type':'event_msg','payload':{'type':phase,'turn_id':tid}})+'\n').encode()


def setUpModule():
    Path(".runtime").mkdir(exist_ok=True)


class Marker(unittest.TestCase):
    def test_long_turn(self):
        with tempfile.TemporaryDirectory(dir='.runtime') as root:
            path=Path(root)/'rollout.jsonl'
            path.write_bytes(life('task_started') + b'w' * 2100000 + b'\n')
            self.assertIsNone(own.probe(path,2**20))
            reader=own.TurnMarker()
            for _ in range(2):self.assertEqual(reader.read(path),('task_started','turn-a'))
            def append(data):
                with path.open('ab') as fp:fp.write(data)
            stop=life('turn_aborted')
            append(b'z'*2100000+b'\n'+stop[:30])
            self.assertEqual(reader.read(path),('task_started','turn-a'))
            append(stop[30:])
            self.assertEqual(reader.read(path),('turn_aborted','turn-a'))
            append(life('task_started','turn-b')+b'z'*1300000+b'\n')
            self.assertEqual(reader.read(path),('task_started','turn-b'))
            path.write_bytes(life('task_complete','turn-b'))
            self.assertEqual(reader.read(path),('task_complete','turn-b'))
            path.unlink()
            self.assertIsNone(reader.read(path))


class Receipt(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        root=tempfile.TemporaryDirectory(dir='.runtime',ignore_cleanup_errors=True)
        self.addCleanup(root.cleanup)
        work=Path(root.name).resolve()
        self.n=Node(work);self.j=Jobs(self.n);self.a=Automation(self.j)
        chat=self.n.create('codex','example','sample','high')
        chat.update(native=uid(),cwd=str(work),readonly=False)
        k=uid();rid=uid();epoch=uid()
        self.a.routes[rid]=dict(enabled=True,epoch=epoch)
        self.tag=sha(encode(['web32',k]))[:32]
        self.event=self.n.event('agent','example','interrupted',delivery=self.tag,chat=chat['id'],reason='UNCONFIRMED',way='local')
        self.n.data.setdefault('deliveryIds',{})[self.tag]=self.event['id']
        self.row=self.j.rows[k]=dict(auto=rid,epoch34=epoch,id=k,rev=1,phase='received',source='browser34',
            delivery=self.event['id'],root397=k,round397=0,problem='NATIVE_STOP397',
            review397=dict(provider='codex',evidence399=True,cwd=str(work),chat=chat['id'],native=chat['native']))
        self.item=dict(type='userMessage',clientId=self.event['id'],content=[dict(type='text',text='.fam/review/'+k+'/r1')])
        self.turn=dict(status='interrupted',id='turn-a',items=[self.item])
        self.meta=dict(cwd=str(work),originator='Codex Desktop',turns=[self.turn])
        self.n.start_local=Mock(side_effect=AssertionError('no replay'))
        for p in (patch.object(rc.native,'Pipe'),patch.object(rc.history37,'live',return_value=self.meta),
                  patch.object(own,'source',return_value=work/'x'),patch.object(own,'probe',return_value=('task_started','turn-a'))):
            p.start();self.addCleanup(p.stop)
    def test_match(self):
        self.assertEqual(rc.receipt(self.row)[0],'turn-a')
        with self.assertRaises(Problem):rc.receipt(self.row,'turn-b')
        self.item['clientId']='other'
        with self.assertRaises(Problem):rc.receipt(self.row)
        self.item['clientId']=self.event['id']
        self.item['content'][0]['text']='not this review'
        with self.assertRaises(Problem):rc.receipt(self.row)
    def arm(self):
        self.j.call(dict(cmd='retry34',rev=1,id=self.row['id']))
        return self.j.rows[self.row['id']]
    async def test_result(self):
        row=self.arm()
        self.assertTrue(row['follow310'])
        self.turn.update(status='completed')
        self.turn['items'].extend([dict(type='agentMessage',phase='commentary',text='in progress'),dict(type='agentMessage',phase='final_answer',text='final only')])
        with patch.object(own,'probe',return_value=('task_complete','turn-a')):
            await rc.observe(self.a,row)
        self.assertEqual(self.event['state'],'done')
        self.assertEqual(self.event['answer'],'final only')
        self.assertFalse(self.j.rows[row['id']]['follow310'])
        self.n.start_local.assert_not_called()
    async def test_abort(self):
        row=self.arm()
        with patch.object(own,'probe',return_value=('turn_aborted','turn-a')):
            await rc.observe(self.a,row)
        self.assertEqual(self.event['state'],'interrupted')
        self.assertTrue(self.j.rows[row['id']]['problem'])
        self.n.start_local.assert_not_called()
    async def test_while_running(self):
        row=self.arm()
        with patch.object(own.TurnMarker,'read',return_value=('task_complete','turn-a')),patch.object(asyncio,'sleep'),patch.object(rc,'receipt',side_effect=[('turn-a',Path('x'),None),('turn-a',Path('x'),'actual')]):
            await rc.observe(self.a,row)
        self.assertEqual(self.event.get('answer'),'actual')
        self.assertEqual(self.j.rows[row['id']]['observedTurn310'],'turn-a')
        self.n.start_local.assert_not_called()
    async def test_revoked(self):
        row=self.arm()
        self.a.routes[row['auto']]['enabled']=False
        await rc.observe(self.a,row)
        self.assertEqual(self.event['state'],'interrupted')
        self.n.start_local.assert_not_called()
