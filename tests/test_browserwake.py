"""Windows wake policy against Mesh's encrypted queue and extension protocol."""
import asyncio
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from automation34 import Automation
from browserwake import BrowserWake, Target, targets, launch
from main import Node
from native import Problem
from webjobs import Jobs
from wire import now, uid


class Wake(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(self.dir.cleanup)
        self.root = Path(self.dir.name).resolve()
        self.windows = []
        self.t = now()
        self.p, self.q = uid(), uid()
        self.a = Target('Chrome', 'Profile 1', self.root/'chrome.exe', 'a'*64, 'Poe')
        self.b = Target('Chrome', 'Default', self.root/'chrome.exe', 'b'*64, 'Poe')
        self.urls = {self.p:'https://gemini.google.com/app/test-wake-316',
                     self.q:'https://chatgpt.com/c/test-wake-316'}
        self.restart()
        for p, url in self.urls.items():
            self.auto.bind(dict(profile=p, url=url))
            route = next(r for r in self.auto.routes.values() if r['profile']==p)
            self.auto.command(dict(cmd='save', id=route['id'], cwd=str(self.root), agents396=[]))
            self.poll(p)

    def restart(self):
        self.node = Node(self.root)
        self.jobs = Jobs(self.node)
        self.auto = Automation(self.jobs)
        self.wake = BrowserWake(self.auto, lambda:[self.a, self.b], self.open, lambda:self.t)
        self.auto.wake = self.wake

    def open(self, target):
        self.windows.append(target.directory)
        return Mock()

    def poll(self, p, build=31502):
        return self.auto.browser(dict(profile=p, cmd='poll', build=build, busy=[], sites311=[]))

    def add(self, p, **kw):
        return self.jobs.submit(dict(url=self.urls[p], prompt=uid(), files=[], **kw))['id']

    async def bind(self, p, target):
        return await self.wake.command(dict(cmd='set', profile=p, target=target.key if target else ''))

    async def step(self, seconds=25):
        await self.wake.tick()
        self.t += seconds
        await self.wake.tick()

    async def test_only_offline_target_and_resume_without_resubmitting(self):
        await self.bind(self.p, self.a)
        await self.bind(self.q, self.b)
        k = self.add(self.p)
        self.add(self.p)
        self.auto.heartbeat.pop(self.p)
        rev = self.jobs.rows[k]['rev']
        await self.step()
        self.assertEqual(self.windows, ['Profile 1'])
        self.assertEqual(self.jobs.rows[k]['rev'], rev)
        self.assertIsNone(self.poll(self.q))
        self.assertEqual(self.wake.state(self.p), 'opening')
        item = self.poll(self.p)
        self.assertEqual((item['phase'], item['id']), ('ready', k))
        await self.wake.tick()
        self.assertNotIn('attempts', self.wake.bindings[self.p])
        args = dict(profile=self.p, url=item['url'], id=k)
        lease = self.auto.browser(dict(args, cmd='lease', rev=rev, baseline='c'*64))
        self.auto.browser(dict(args, cmd='receipt', outcome='submitted', **lease))
        self.restart()
        await self.step()
        self.assertEqual(self.windows, ['Profile 1', 'Profile 1'])
        old = self.poll(self.p)
        self.assertEqual((old['id'], old['phase']), (k, 'waiting'))
        self.assertEqual(self.auto.browser(dict(args, cmd='complete', rev=old['rev'],
                         baseline='c'*64, text='reply from the original conversation')), 'received')
        self.assertNotEqual(self.poll(self.p)['id'], k)

    async def test_manual_stale_archived_and_disabled_never_launch(self):
        await self.bind(self.p, self.a)
        self.add(self.p, manual=True)
        for phase, kw in [('ready', dict(problem='PAUSED')), ('ready', dict(filed=True)),
                          ('unknown', dict(problem='SEND_UNKNOWN', baseline='')),
                          ('sending', {}), ('closed', {}), ('after397', {}), ('received', {}),
                          ('ready', dict(epoch34=uid())), ('waiting', dict(from34=uid())),
                          ('ready', dict(profile34=self.q)), ('ready', dict(checkAt3102=self.t+900))]:
            k = self.add(self.p)
            self.jobs.change(self.jobs.rows[k], phase, **kw)
        self.add(self.q)
        self.auto.heartbeat.clear()
        await self.step()
        self.assertEqual(self.windows, [])
        await self.bind(self.q, self.b)
        await self.wake.tick()
        await self.bind(self.q, None)
        await self.step()
        self.assertEqual(self.windows, [])

    async def test_ambiguous_send_only_reconciles(self):
        await self.bind(self.p, self.a)
        k = self.add(self.p)
        self.jobs.change(self.jobs.rows[k], 'sending', baseline='c'*64, lease=uid())
        self.restart()
        await self.step()
        self.assertEqual(self.windows, ['Profile 1'])
        item = self.poll(self.p)
        self.assertEqual(item['phase'], 'unknown')
        with self.assertRaises(Problem):
            self.auto.browser(dict(profile=self.p, cmd='lease', id=k, url=item['url'],
                                   rev=item['rev'], baseline='a'*64))

    async def test_never_launch_per_tick_or_per_restart(self):
        await self.bind(self.p, self.a)
        self.add(self.p)
        self.auto.heartbeat.clear()
        await self.step()
        self.restart()
        await self.step(3600)
        self.assertEqual(self.windows, ['Profile 1'])
        self.assertEqual(self.wake.state(self.p), 'unanswered')
        await self.wake.command(dict(cmd='retry', profile=self.p))
        await self.wake.tick()
        self.assertEqual(self.windows, ['Profile 1', 'Profile 1'])
        with self.assertRaises(Problem):
            await self.wake.command(dict(cmd='retry', profile=self.p))

    async def test_new_chat_after_restart_requires_real_capability_at_dispatch(self):
        await self.bind(self.p, self.a)
        self.restart()
        r = self.auto.route(self.urls[self.p])
        k = self.add(self.p, route396=r['id'], epoch396=r['epoch'], new397=True)
        await self.step()
        self.assertEqual(self.windows, ['Profile 1'])
        self.assertIsNone(self.poll(self.p, 340))
        self.assertEqual(self.poll(self.p)['id'], k)

    async def test_missing_and_duplicate_profiles(self):
        await self.bind(self.p, self.a)
        with self.assertRaisesRegex(Problem, 'WAKE_DUPLICATE'):
            await self.bind(self.q, self.a)
        with self.assertRaisesRegex(Problem, 'WAKE_MISSING'):
            await self.wake.command(dict(cmd='set', profile=self.q, target='--profile-directory=Default'))
        self.add(self.p)
        self.wake.discover = lambda:[self.b]
        self.auto.heartbeat.clear()
        await self.step()
        self.assertEqual(self.windows, [])
        self.assertEqual(self.wake.state(self.p), 'missing')

    async def test_failed_process_bounded_retry(self):
        await self.bind(self.p, self.a)
        self.add(self.p)
        self.wake.start = Mock(side_effect=OSError('no process'))
        self.auto.heartbeat.clear()
        await self.step()
        self.assertEqual(self.wake.state(self.p), 'failed')
        await self.step(179)
        self.assertEqual(self.wake.start.call_count, 1)
        await self.step(1)
        await self.step(3600)
        self.assertEqual(self.wake.start.call_count, 2)

    async def test_revoke_during_scan(self):
        await self.bind(self.p, self.a)
        k = self.add(self.p)
        self.auto.heartbeat.clear()
        loop = asyncio.get_running_loop()
        def discover():
            loop.call_soon_threadsafe(self.auto.cancel, self.jobs.rows[k])
            return [self.a]
        self.wake.discover = discover
        await self.step()
        self.assertEqual(self.windows, [])
        self.assertEqual(self.jobs.rows[k]['phase'], 'closed')

    @unittest.skipUnless(os.name=='nt', 'Windows process flags')
    async def test_strict_local_targets_and_arguments(self):
        folder = self.root/'Google/Chrome'
        exe = folder/'Application/chrome.exe'
        exe.parent.mkdir(parents=True)
        exe.touch()
        data = folder/'User Data'
        for n in ['Profile 1', 'Guest Profile', 'Profile 2']:
            (data/n).mkdir(parents=True)
            (data/n/'Preferences').touch()
        data.joinpath('Local State').write_text(json.dumps(dict(profile=dict(info_cache={
            'Profile 1':dict(name='Poe'), 'Profile 2':dict(is_omitted=True),
            'Profile 9':{}, 'Guest Profile':{}, 'Default --bad':{}, '../':{}}))))
        with patch.dict(os.environ, dict(LOCALAPPDATA=str(self.root), ProgramFiles=str(self.root))):
            chosen, = targets()
            self.assertEqual(chosen.directory, 'Profile 1')
            self.assertEqual(chosen.key, targets()[0].key)
            with patch('subprocess.Popen') as popen:
                launch(chosen)
                args, kwargs = popen.call_args
                self.assertEqual(args[0], [str(exe), '--profile-directory=Profile 1',
                                 '--start-minimized', '--new-window', 'about:blank'])
                self.assertFalse(kwargs['shell'])
                self.assertEqual(kwargs['startupinfo'].wShowWindow, 7)
                with self.assertRaises(Problem):
                    launch(Target('Chrome', '../', exe, 'x', 'x'))
                popen.assert_called_once()
