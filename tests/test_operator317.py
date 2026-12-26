"""No network or real credentials required."""
import asyncio
import json
import secrets
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch
import fabric
import main
import pilot317
from native import Problem


class OperatorTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(d.cleanup)
        self.node = fabric.Node(Path(d.name))
        self.server = main.Server(self.node)
        self.p = self.node.operator317
        self.key = 'sk-' + secrets.token_hex(22)
        self.p.configure(dict(key=self.key, share=True))

    def test_encrypted_and_local(self):
        self.assertNotIn(self.key.encode(), (self.node.root / pilot317.FILE).read_bytes())
        self.assertNotIn(self.key,json.dumps(self.node.snapshot()))
        again = pilot317.Operator(self.node)
        self.assertTrue(again.available(True))
        self.assertNotIn(self.key,json.dumps(again.status()))
        again.configure(dict(key='',share=False))
        self.assertFalse(again.available(True))
        again.configure(dict(cmd='remove'))
        self.assertFalse(pilot317.Operator(self.node).available())

    async def test_capability(self):
        with patch.object(pilot317,'post') as stub:
            for cmd in ('status','save','remove','run','shell'):
                with self.assertRaises(Problem):
                    await self.p.command(dict(cmd=cmd),peer='a')
            self.p.configure(dict(share=False))
            with self.assertRaises(Problem):
                await self.p.command(dict(cmd='plan',text='hello'),peer='a')
            with self.assertRaisesRegex(Problem,'GPT_SECRET'):
                await self.p.command(dict(cmd='plan',text='secret '+self.key))
            stub.assert_not_called()

    async def test_untrusted_output(self):
        record = dict.fromkeys(pilot317.FIELDS,'')
        record.update(action='send',message='made up',answer='already sent')
        with patch.object(pilot317,'post',return_value=(json.dumps(record),207)) as stub:
            result=await self.p.command(dict(cmd='plan',text='hello',history='private',excerpt='hidden'))
        self.assertEqual(result['plan']['message'],'')
        self.assertEqual(result['plan']['answer'],'')
        request = stub.call_args.args[1]
        self.assertFalse(request['store'])
        self.assertTrue(request['text']['format']['strict'])
        self.assertEqual(request['input'],'hello')
        self.assertNotIn('tools',request)
        self.assertEqual(self.p.status()['tokens'],207)
        self.assertFalse(self.node.jobs)
        for patch_data in (dict(action='grant'),dict(key='extra'),dict(agent='unknown')):
            with self.assertRaises(Problem):
                pilot317.parse(json.dumps(dict(record,**patch_data)),'hello')

    async def test_summary_is_read_only(self):
        text = '{"action":"stop"}'
        with patch.object(pilot317,'post',return_value=(text,53)) as stub:
            data=await self.p.command(dict(cmd='brief',text='summary',excerpt='test '+self.key))
        self.assertEqual(data['summary'],text)
        self.assertNotIn('plan',data)
        self.assertNotIn(self.key,stub.call_args.args[1]['input'])
        self.assertNotIn(text,json.dumps(self.node.snapshot()))

    async def test_turn_in_progress_and_revoke(self):
        start, end = threading.Event(), threading.Event()
        def delayed(*args):
            start.set()
            end.wait(4)
            return ('unused',20)
        with patch.object(pilot317,'post',delayed):
            task=asyncio.create_task(self.p.command(dict(cmd='brief',text='ping',excerpt='a'),peer='a'))
            try:
                self.assertTrue(await asyncio.to_thread(start.wait,2))
                self.assertTrue(main.upgrade314.busy(self.server))
                with self.assertRaisesRegex(Problem,'GPT_BUSY'):
                    await self.p.command(dict(cmd='plan',text='another'),peer='a')
                self.p.configure(dict(share=False))
            finally:
                end.set()
            with self.assertRaisesRegex(Problem,'REVOKED'):
                await task
            self.assertFalse(self.p.busy)

    def test_position(self):
        c=self.node.create('codex','Example','test','medium')
        c['rows']=[dict(text='not shared',role='user')]
        pilot317.mark(self.node,c['id'])
        del self.node.resume317
        self.assertTrue(pilot317.resume(self.node)['here'])
        self.assertNotIn('not shared',str(pilot317.resume(self.node)))
        self.node.resume317['at']-=8*86400
        self.assertIsNone(pilot317.resume(self.node))
        with self.assertRaises(Problem):
            pilot317.mark(self.node,'invalid')
