"""Long outputs, summary lag and observer restarts. No production profiles or model requests."""
import asyncio
import tempfile
import threading
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import ownership37 as own
import recovery310 as rc
import writer393 as queue
import test_recovery310 as fixtures
import test_queue393 as proto
from native import Problem


def setUpModule():
    Path(".runtime").mkdir(exist_ok=True)


class LongQueue(unittest.TestCase):
    def run_queue(self, rpc, cb):
        cancel=threading.Event()
        ctl=SimpleNamespace(mode='owner',seconds=0,request393='request',activity=lambda msg:None,
                            cancellation='',accepted310=cb)
        return queue.dispatch(rpc,rpc.info,proto.ROOT,proto.TEXT,'model','high',False,'openai',
                              ctl,cancel,None,'previous')

    def test_massive_turn_exact_completion(self):
        with tempfile.TemporaryDirectory(dir='.runtime') as folder:
            path=Path(folder)/'history.jsonl'
            path.write_bytes(fixtures.life('task_complete','previous'))
            rpc=proto.RPC()
            real=rpc.call
            progress=[]
            def record(which):
                progress.append(which)
                path.write_bytes(fixtures.life('task_started',which)+b'x'*(4*1024*1024)+b'\n')
            def call(method,data,**kw):
                o=real(method,data,**kw)
                if method=='thread/turns/list' and rpc.adds:
                    if rpc.polls<6:
                        o['data'][0]['status']='interrupted'
                        with path.open('ab') as stream:stream.write(b'x'*(1024*1024+512)+b'\n')
                    else:
                        with path.open('ab') as stream:stream.write(fixtures.life('task_complete','actual'))
                return o
            rpc.call=call
            times=iter(range(0,5000,80))
            with patch.object(own,'source',return_value=path),patch.object(queue.time,'monotonic',side_effect=lambda:next(times)),patch.object(threading.Event,'wait',return_value=False):
                result=self.run_queue(rpc,record)
            self.assertEqual(progress,['actual'])
            self.assertEqual(rpc.adds,1)
            self.assertEqual(result['text'],'done')
            self.assertGreater(path.stat().st_size,8*1024*1024)

    def test_observer_timeout_is_never_a_stop(self):
        rpc=proto.RPC();real=rpc.call
        def call(method,data,**kw):
            if method=='thread/turns/list' and rpc.polls:raise Problem('TIMEOUT')
            return real(method,data,**kw)
        rpc.call=call
        with patch.object(queue,'_stop_at_hook') as stop,self.assertRaisesRegex(Problem,'UNCONFIRMED'):
            self.run_queue(rpc,lambda _:None)
        stop.assert_not_called()
        self.assertEqual(rpc.adds,1)

    def test_rotation_same_length(self):
        with tempfile.TemporaryDirectory(dir='.runtime') as folder:
            original=Path(folder)/'session.jsonl';newfile=Path(folder)/'rotate.jsonl'
            r=own.TurnMarker()
            original.write_bytes(fixtures.life('task_started','first1'))
            self.assertEqual(r.read(original),('task_started','first1'))
            newfile.write_bytes(fixtures.life('task_started','second'))
            newfile.replace(original)
            self.assertEqual(r.read(original),('task_started','second'))

    def test_marker_crosses_read_boundary(self):
        with tempfile.TemporaryDirectory(dir='.runtime') as folder:
            f=Path(folder)/'cross.jsonl'
            f.write_bytes(fixtures.life('task_started','first1')+fixtures.life('turn_aborted','first1')+b'x'*(65536-54))
            self.assertEqual(own.TurnMarker().read(f),('turn_aborted','first1'))


class AutoResume(unittest.IsolatedAsyncioTestCase):
    setUp=fixtures.Receipt.setUp
    arm=fixtures.Receipt.arm
    async def test_after_server_restart(self):
        self.row['problem']=''
        self.event['desktopTurn310']='turn-a'
        self.assertTrue(rc.following(self.a,self.row))
        row=self.j.rows[self.row['id']]
        self.assertTrue(row['follow310'])
        self.assertEqual(row['observedTurn310'],'turn-a')
        with patch.object(rc,'receipt',return_value=('turn-a',None,'a final answer')) as get:
            self.assertTrue(rc.following(self.a,row))
            self.assertTrue(rc.following(self.a,row))
            await self.a.followers310[row['id']]
            get.assert_called_once_with(row,'turn-a')
        self.assertEqual(self.event['state'],'done')
        self.n.start_local.assert_not_called()

    async def test_no_legacy_unattended_resume(self):
        self.assertFalse(rc.following(self.a,self.row))
        self.assertFalse(self.a.followers310)

    async def test_changed_turn_never_reviewed(self):
        row=self.arm()
        self.turn['id']='turn-b'
        row['observedTurn310']='turn-a'
        await rc.observe(self.a,row)
        self.assertEqual(self.event['state'],'interrupted')
        self.assertEqual(self.j.rows[row['id']]['problem'],'STALE')
        self.n.start_local.assert_not_called()

    async def test_close_during_read(self):
        row=self.arm()
        async def close(*args):
            self.j.change(row,'closed',problem='STOPPED')
            return 'turn-a',None,'must not forward'
        with patch.object(rc,'confirmed',side_effect=close):
            await rc.observe(self.a,row)
        self.assertEqual(self.event['state'],'interrupted')
        self.assertEqual(self.j.rows[row['id']]['phase'],'closed')
        self.n.start_local.assert_not_called()

    async def test_late_rpc(self):
        row=self.arm()
        with patch.object(rc,'receipt',side_effect=[Problem('UNCONFIRMED'),Problem('TIMEOUT'),('turn-a',None,'received')]),patch.object(asyncio,'sleep'):
            await rc.observe(self.a,row)
        self.assertEqual(self.event['answer'],'received')
        self.assertEqual(self.event['state'],'done')
        self.n.start_local.assert_not_called()

    async def test_abort_cannot_resume(self):
        self.event['reason']='STOPPED'
        self.event['desktopTurn310']='turn-a'
        self.assertFalse(rc.following(self.a,self.row))
        with self.assertRaises(Problem):rc.guard(self.a,self.row)

    async def test_focus_keeps_destination(self):
        plan=dict(self.row['review397'])
        self.j.call(dict(cmd='retry34',rev=1,id=self.row['id'],focus310='compare regions',rounds=3))
        self.assertEqual(self.j.rows[self.row['id']]['review397'],dict(plan,focus310='compare regions',rounds=3))
