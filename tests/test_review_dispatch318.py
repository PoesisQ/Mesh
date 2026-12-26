"""Job-journal tests for the one-shot review. No browser or live provider."""
import json
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

import evidence399 as ev
import review397 as rv
import test_review397 as old
import webjobs
from automation34 import Automation
from native import Problem
from wire import uid


class OneShot(unittest.TestCase):
    def setUp(self):
        Path('.runtime').mkdir(exist_ok=True)
        t = old.Chain()
        t.setUp()
        self.addCleanup(t.doCleanups)
        self.t, self.j, self.n, self.c = t, t.j, t.n, t.c
        self.c['cwd'] = str(self.n.root)
        self.root = uid()
        self.plan = dict(chat=self.c['id'], instruction='continue', rev=self.c['rev'],
                         evidence399=True, includeLast=True, rounds=1)
        self.n.start_local = Mock(side_effect=AssertionError('unexpected native export'))
        self.handoff = Mock(side_effect=self.deliver)
        module = patch.dict(sys.modules, dispatch318=SimpleNamespace(deliver=self.handoff))
        module.start()
        self.addCleanup(module.stop)

    def deliver(self, auto, row, reply):
        self.assertEqual(row['root397'], self.root)
        self.assertTrue(row['checked399'])
        self.assertTrue(row['review397']['dispatch318'])
        return auto.jobs.change(row, 'received', filed=True, end397='done')

    def create(self, **kwargs):
        return self.t.create(id=self.root, new397=False, _dispatch318=True,
                             review397=self.plan, **kwargs)

    def stage(self, large=False):
        folder = self.n.root / ev.folder(self.root, 0)
        folder.mkdir(parents=True)
        files = {'paper.md': b'actual result', 'table.csv': b'a,b\nsample,2.1234567\n'}
        if large:
            files['detail.txt'] = b'abcdef\n' * 170000
        (folder / ev.MANIFEST).write_text(json.dumps(
            dict(report='paper.md', files=list(files), focus=['table.csv'])))
        for name, data in files.items():
            (folder / name).write_bytes(data)

    def tick(self, key):
        rv.run(self.j.automatic, self.j.rows[key], self.t.r)
        return self.j.rows[key].get('next397')

    def receive(self, key, reply, source='browser34'):
        row = self.j.rows[key]
        self.j.change(row, 'waiting')
        self.j.receive(self.j.rows[key], dict(url=row['url'], text=reply), source)

    def restart(self):
        self.j = webjobs.Jobs(self.n)
        Automation(self.j)

    def test_active_native_thread_and_manifest_only(self):
        self.c['rows'].append(dict(role='user', text='do not send'))
        self.n.locks[self.c['id']] = uid()
        self.stage()
        req = self.create()
        self.assertEqual(req['phase'], 'after397')
        self.assertNotIn('wait', req['review397'])
        self.assertEqual(req['items'], [])
        self.tick(self.root)
        row = self.j.rows[self.root]
        self.assertEqual(row['phase'], 'ready')
        files = dict(webjobs.verified(self.j.parts(row, 'out')))
        self.assertEqual(set(files), {'R0-Report.md', 'R0-Evidence.md'})
        self.assertEqual(files['R0-Report.md'], b'actual result')
        self.assertIn(b'2.1234567', files['R0-Evidence.md'])
        self.assertNotIn('下一版', row['prompt'])
        self.assertNotIn(rv.END, row['prompt'])
        self.n.start_local.assert_not_called()

    def test_no_implicit_export_or_recent_reply(self):
        self.assertFalse(self.create()['items'])
        with self.assertRaisesRegex(Problem, 'REVIEW_MISSING399'):
            self.tick(self.root)
        self.n.start_local.assert_not_called()
        self.handoff.assert_not_called()

    def test_reject_extra_input_stale_revision_and_invalid_rounds(self):
        with self.assertRaisesRegex(Problem, 'INVALID'):
            self.create(files=[webjobs.packaged('extra.md', b'unrelated')])
        self.plan['rev'] += 1
        with self.assertRaisesRegex(Problem, 'STALE'):
            self.create()
        self.plan.update(rev=self.c['rev'], rounds=2)
        with self.assertRaisesRegex(Problem, 'INVALID'):
            self.create()
        self.assertFalse(self.j.rows)

    def test_public_plan_cannot_enable_dispatch(self):
        req = self.t.create(new397=False, review397=dict(self.plan, dispatch318=True))
        self.assertNotIn('dispatch318', req['review397'])
        self.assertEqual(req['items'][0]['name'], 'Agent-Result-0.md')

    def test_interrupted_pack_write_can_resume(self):
        self.stage()
        self.create()
        with patch.object(self.j, 'change', side_effect=OSError('journal unavailable')):
            with self.assertRaises(OSError):
                self.tick(self.root)
        self.restart()
        self.tick(self.root)
        self.assertEqual(len(self.j.rows[self.root]['items']), 2)

    def test_manual_receipt_cannot_resume_codex(self):
        self.stage()
        self.create()
        self.tick(self.root)
        info = self.j.rows[self.root]['evidence399']
        self.receive(self.root, info['mark'] + ' 2.1234567', 'chosen')
        with self.assertRaisesRegex(Problem, 'REVIEW_UNREAD399'):
            self.tick(self.root)
        self.handoff.assert_not_called()
        self.assertEqual(len(self.j.rows), 1)

    def test_browser_receipt_with_long_review(self):
        self.stage()
        self.create()
        self.tick(self.root)
        row = self.j.rows[self.root]
        reply = row['evidence399']['mark'] + ' 2.1234567\n' + '复核结果。' * 2000
        with patch.object(self.j.automatic, 'active', return_value=self.t.r):
            received = self.t.send(row)
            self.t.call('complete', text=reply, **received)
        self.assertFalse(self.j.rows[self.root]['text'])
        self.tick(self.root)
        self.handoff.assert_called_once()
        self.assertEqual(self.handoff.call_args.args[2], reply)
        self.assertEqual(len(self.j.rows), 1)

    def test_unread_recheck_stops_without_returning_partial_review(self):
        self.stage()
        self.create()
        self.tick(self.root)
        key = self.root
        self.receive(key, '【材料不全】')
        second = self.tick(key)
        self.receive(second, '【材料不全】')
        with self.assertRaisesRegex(Problem, 'REVIEW_UNREAD399'):
            self.tick(second)
        self.handoff.assert_not_called()
        self.assertEqual(len(self.j.rows), 2)

    def test_batch_restart_recheck_and_completed_marker_return_once(self):
        self.stage(large=True)
        self.create()
        key = self.root
        self.tick(key)
        self.assertIn('batch399', self.j.rows[key])
        while self.j.rows[key].get('batch399'):
            marks = self.j.rows[key]['batch399']['marks']
            self.receive(key, ' '.join(marks) + '\n【本批复核】明细数据重复，需核对。\n' + rv.END)
            self.restart()
            key = self.tick(key)
            self.handoff.assert_not_called()
        mark = self.j.rows[key]['evidence399']['mark']
        self.receive(key, mark + '\n' + rv.END)  # Missing the probe value.
        final = self.tick(key)
        self.assertTrue(self.j.rows[final]['recheck399'])
        self.handoff.assert_not_called()
        reply = mark + ' 2.1234567\n核验结果\n' + rv.END
        self.receive(final, reply)
        self.restart()
        self.tick(final)
        self.restart()
        self.tick(final)
        self.handoff.assert_called_once()
        self.assertEqual(self.handoff.call_args.args[2], reply)
        self.assertFalse(self.j.rows[final].get('next397'))
        self.n.start_local.assert_not_called()
