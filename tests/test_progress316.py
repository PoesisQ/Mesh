"""Public progress never joins the answer, a transfer or a permission decision."""
import asyncio
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import native
import owner34
import turnlog
from main import Node

AT = 1797926400


def line(event, turn='t', **rest):
    return (json.dumps(dict(timestamp='2026-12-22T08:00:00Z', type='event_msg',
                            payload=dict(type=event, turn_id=turn, **rest)), ensure_ascii=False) + '\n').encode()


def comment(text, turn='t', phase='commentary'):
    return line('item_completed', turn, thread_id='thread', item=dict(
        type='AgentMessage', content=[dict(type='Text', text=text)], phase=phase))


class TestLog(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / 'sample.jsonl'
        self.cursors = {}

    def scan(self, extra, mode='ab'):
        with self.path.open(mode) as f:
            f.write(extra)
        return turnlog.scan(self.cursors, {'thread': self.path})['thread']

    def test_split_utf8_and_commentary_only(self):
        msg = comment('核对进度')
        split = msg.find('度'.encode()) + 1
        sample = self.scan(line('task_started') + msg[:split])
        self.assertFalse(sample[2]['steps'])
        data = self.scan(msg[split:] + line('item_completed', item=dict(type='Reasoning', summary_text='SECRET'))
                         + line('item_completed', item=dict(type='CommandExecution', stdout='SECRET', command='SECRET'))
                         + line('agent_message', message='SECRET') + comment('SECRET', phase='final_answer'))
        self.assertNotIn('SECRET', str(data))
        self.assertEqual(data[2]['steps'], [dict(at=AT, text='核对进度')])
        self.assertEqual(data[2]['count'], 1)
        self.assertFalse(sample[2]['steps'])
        self.assertEqual(self.scan(b''), data)
        self.assertEqual(self.scan(comment('核对进度'))[2]['steps'], data[2]['steps'])

    def test_rotation_bounding_root_and_discard(self):
        r = self.scan(line('task_started') + b'{invalid}\n' + b'x' * (turnlog.MAX_LINE + 1)
                      + b'\n' + b''.join(comment(str(i)) for i in range(15)))
        self.assertEqual(len(r[2]['steps']), turnlog.KEEP)
        self.assertEqual(self.scan(line('task_complete'))[2]['endedAt'], AT)
        r = self.scan(line('task_started', 'next', root_turn_id='t') + comment('新进展', 'next'))
        self.assertNotIn('endedAt', r[2])
        self.assertEqual(len(r[2]['steps']), turnlog.KEEP)
        self.assertTrue(self.scan(line('turn_aborted', 'next'))[1])
        self.assertEqual(self.scan(line('task_started', 'new') + comment('无关', 'next'))[2]['steps'], [])
        r = self.scan(comment('replacement', 'r'), 'wb')
        self.assertEqual(r[0], 'r')
        self.assertEqual(turnlog.scan(self.cursors, {}), {})
        self.assertFalse(self.cursors)

    def test_turn_ownership_and_read_only(self):
        n = SimpleNamespace(turnlogs={'thread': self.scan(comment('public'))})
        c = dict(provider='route', native='thread', rev=11)
        for role in ('t', 'another'):
            p = turnlog.display(n, c, [], None, dict(external=True, isolated37=role))[1]
            self.assertEqual(bool(p), role == 't')
        self.assertIsNone(turnlog.display(n, dict(c, readonly=True), [], None, dict(external=True))[1])
        self.assertIsNone(turnlog.display(n, c, [], None, {})[1])
        self.assertEqual(c['rev'], 11)

    def test_time_source_and_ambiguous_old_rows(self):
        items = [dict(type='userMessage', content=[dict(type='text', text='hi')], startedAtMs=AT*1000),
                 dict(type='agentMessage', text='public', phase='commentary'),
                 dict(type='agentMessage', text='answer', phase='final_answer', completedAtMs=(AT+30)*1000)]
        rows = native.final_rows(dict(turns=[dict(status='completed', items=items)]))
        self.assertEqual(rows, [dict(role='user', text='hi', at=AT), dict(role='agent', text='answer', at=AT+30)])
        old = [dict(role='user', text='hi')]
        self.assertEqual(turnlog.hydrate(old, rows), rows[:1])
        self.assertEqual(turnlog.hydrate(old, rows+rows), old)
        self.assertEqual(turnlog.hydrate(old+old, rows), old+old)
        self.assertEqual(turnlog.seconds('2026-12-22T16:00:00+08:00'), AT)
        for value in (None, '', 0, -1, 'bad', 10**80):
            self.assertIsNone(turnlog.seconds(value))

    def test_cold_tail_and_old_legacy(self):
        self.path.write_bytes(b'Z' * turnlog.WINDOW + b'\n')
        r = self.scan(line('agent_message', phase='commentary', message='OK'))
        self.assertEqual(r[2]['steps'][0]['text'], 'OK')
        self.path.unlink()
        self.assertEqual(turnlog.scan(self.cursors, {'thread': self.path}), {})

    def follow(self, loops=1):
        for _ in range(loops):
            turn, _, state, _ = turnlog.scan(self.cursors, {'thread':self.path}, {'thread'})['thread']
            if state.get('coverage') != 'loading':
                break
        return turn, state

    @patch.object(turnlog, 'WINDOW', 1024)
    @patch.object(turnlog, 'REPLAY_STEP', 1024)
    def test_reopen_live_turn_while_writer_appends(self):
        action = line('item_completed', item=dict(type='CommandExecution', stdout='SECRET'))
        self.scan(line('task_started','before') + comment('earlier','before') + line('task_started')
                  + action*44 + comment('earliest') + b'X'*1600 + b'\n' + comment('latest') + action)
        self.assertEqual(self.cursors['thread'][1].state['count'], 1)
        first = self.follow()[1]
        self.assertEqual(first['coverage'], 'loading')
        self.assertEqual(first['steps'][-1]['text'], 'latest')
        with self.path.open('ab') as f:
            f.write(action + comment('进展')[:-3])
        turn,state = self.follow(40)
        self.assertNotIn('coverage',state)
        self.assertEqual((turn,state['count']),('t',46))
        self.assertEqual([s['text'] for s in state['steps']], ['earliest','latest'])
        self.assertNotIn('SECRET',str(state))
        self.assertEqual(first['count'],1)
        with self.path.open('ab') as f:
            f.write(comment('进展')[-3:] + action)
        last=self.follow()[1]
        self.assertEqual(last['count'],47)
        self.assertEqual(last['steps'][-1]['text'],'进展')
        self.assertEqual(self.follow()[1],last)

    @patch.object(turnlog, 'WINDOW', 1024)
    @patch.object(turnlog, 'REPLAY_STEP', 1024)
    def test_active_append_burst_and_recovery_after_rotation(self):
        action = line('item_completed', item=dict(type='FileChange'))
        self.scan(line('task_started') + action)
        with self.path.open('ab') as f:
            f.write(action*60 + b'X'*(turnlog.MAX_LINE+3) + b'\n' + action)
        self.assertEqual(self.follow()[1]['coverage'], 'loading')
        self.assertEqual(self.follow(30)[1]['count'],62)
        self.cursors.clear()
        self.assertEqual(self.follow()[1]['coverage'], 'loading')
        self.path.write_bytes(line('task_started','fresh') + comment('fresh','fresh'))
        turn,state=self.follow()
        self.assertEqual(turn,'fresh')
        self.assertNotIn('coverage',state)
        self.assertNotIn('count',state)

    @patch.object(turnlog, 'WINDOW', 1024)
    @patch.object(turnlog, 'REPLAY_STEP', 1024)
    def test_cold_continuation_and_new_turn_superseding_replay(self):
        action = line('item_completed', item=dict(type='WebSearch'))
        self.path.write_bytes(line('task_started') + action*23 + line('task_complete')
                              + line('task_started','next',root_turn_id='t') + comment('续','next'))
        self.assertEqual(self.follow()[1]['coverage'],'loading')
        turn,state=self.follow(30)
        self.assertEqual((turn,state.get('count')),('next',23))
        self.assertNotIn('coverage',state)
        self.cursors.clear()
        self.assertEqual(self.follow()[1]['coverage'],'loading')
        with self.path.open('ab') as f:
            f.write(line('task_started','other') + comment('new','other'))
        turn,state=self.follow(30)
        self.assertEqual(turn,'other')
        self.assertNotIn('count',state)
        self.assertNotIn('coverage',state)

    @patch.object(turnlog, 'WINDOW', 1024)
    @patch.object(turnlog, 'REPLAY_STEP', 1024)
    def test_marker_missing_and_other_thread_do_not_invent_a_total(self):
        self.scan(line('task_started',thread_id='different') + b'X'*4055 + b'\n' + comment('latest'))
        state=self.follow(15)[1]
        self.assertEqual(state['coverage'],'recent')
        self.assertEqual(self.follow()[1],state)


class TestLive(unittest.IsolatedAsyncioTestCase):
    async def test_live_and_trailing_delta(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
            n = Node(Path(d).resolve())
            c = n.create('codex', 'example', 'm', 'max')
            c['native'] = 'thread'
            def engine(*args, progress, control, **kwargs):
                import time
                control.ready('thread', 't')
                control.report316('commentary', 'first update')
                control.report316('webSearch')
                progress(None)
                progress('final')
                progress(' chunk')
                time.sleep(.75)
                return dict(thread='thread', model='m', text='final chunk')
            with patch('desk.run_turn', engine):
                n.engine = engine
                k = n.spawn(c, 'question', 'm', 'max')
                task = n.jobs[k]['task']
                await asyncio.sleep(.42)
                local, shared = n.chat_card(c), n.chat_card(c, True)
                await task
            self.assertEqual(local['progress316'], shared['progress316'])
            self.assertEqual(local['progress316']['activity'], '查找资料')
            self.assertEqual(shared['progress316']['steps'][0]['text'], 'first update')
            self.assertEqual(shared['stream'], 'final chunk')
            self.assertEqual([x['text'] for x in c['rows']], ['question', 'final chunk'])
            self.assertTrue(all(r['at'] for r in c['rows']))
            self.assertIsNone(n.chat_card(c)['progress316'])
            self.assertNotIn('first update', str(c))
