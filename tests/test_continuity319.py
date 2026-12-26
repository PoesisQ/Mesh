"""Round boundary, revocation and exactly-once regressions. Synthetic desktop."""
import asyncio
import json
import unittest
from unittest.mock import patch

import dispatch318
import continuity319
import evidence399
import ownership37
import pilot317
import test_dispatch318 as fixture
from native import Problem
from wire import uid

START='让tradi和Gemini持续来回评审、研究、再评审，直到我叫停。'
STOP='停止tradi的持续评审'

class Continuous(unittest.TestCase):
    def setUp(self):
        t=self.t=fixture.Review()
        t.setUp()
        self.addCleanup(t.doCleanups)
        self.n=t.n
        self.c=t.c
        self.peer=t.phone
        self.enable()

    @property
    def d(self):return self.n.dispatch318

    def enable(self,enabled=True):
        return self.d.command(dict(action='continuous',id=self.t.rule['id'],enabled=enabled))

    def ask(self,text=START,peer='',nonce=None,**kw):
        req=dict(cmd='plan',text=text,cid='',nonce=nonce or uid())
        with patch.object(pilot317,'post',side_effect=AssertionError('Unexpected GPT call')):
            out=asyncio.run(self.n.operator317.command({**req,**kw},peer=peer))
        self.assertEqual(out['tokens'],0)
        return out

    def start(self,**args):
        x=self.ask(**args)['dispatch318']
        self.assertTrue(x['continuous'])
        return self.d.head(self.d.jobs[x['id']])

    def package(self,j):
        self.d.tick(j)
        self.assertEqual(j['phase'],'export')
        self.t.report=b'new result '+str(j['round319']).encode()
        self.t.export(j)
        self.d.tick(j)
        self.t.web_review(j['id'])
        row=self.t.jobs.rows[j['id']]
        self.assertTrue(row['items'][0]['name'].startswith('R'+str(j['round319'])+'-Report'))
        return row

    def applied(self,j,first=False):
        if not first:self.package(j)
        self.t.post(j['id'])
        self.t.receive(j['id'])
        self.d.tick(j)
        self.assertEqual(j['phase'],'following')
        target=dispatch318.location(self.n,self.c,j)/'applied.md'
        target.write_text(j['stamp']+'\nRecalculated from data.csv. Result 1.0.',encoding='utf-8')

    def test_unlimited_distinct_rounds_and_replay(self):
        nonce=uid()
        j=self.start(nonce=nonce)
        base=j['id']
        for k in range(1,13):
            self.applied(j)
            self.d.tick(j)
            self.assertEqual(j['phase'],'done')
            j=self.t.restart(self.d.head(j))
            card,=self.d.listing('')['jobs']
            self.assertEqual((card['id'],card['completed'],card['round']),(base,k,k+1))
            self.assertFalse(card['done'])
            self.assertEqual(card['history'][0]['round'],k)
            self.assertTrue(card['history'][0]['checked'])
            self.assertEqual(len(card['history']),min(k,6))
            self.assertIs(self.start(nonce=nonce),j)
            self.assertIs(self.start(),j)
        self.assertEqual(len({r['evidence399']['mark'] for r in self.t.jobs.rows.values()}),12)
        self.assertEqual(len(self.n.orders),24)
        self.d.command(dict(action='cancel',id=base))
        self.assertEqual(j['phase'],'cancel')
        self.assertEqual(self.ask(nonce=nonce)['dispatch318']['phase'],'cancel')

    def test_live_step_only_and_stop_removes_only_our_item(self):
        turn=uid()
        self.t.hook('UserPromptSubmit',turn)
        j=self.start()
        self.d.tick(j)
        s=self.n.bridge.find(self.c)
        self.assertEqual(len(s['items']),1)
        self.n.bridge.push(self.c,'steer','untouched',s['run'],lambda: None)
        self.assertEqual(self.ask(STOP)['dispatch318']['phase'],'cancel')
        self.assertEqual(len(s['items']),1)
        context=self.t.hook('PostToolUse',turn)['hookSpecificOutput']['additionalContext']
        self.assertTrue(context.endswith('untouched'))
        self.assertNotIn(j['id'],context)
        self.assertFalse(self.n.orders or self.t.jobs.rows)

    def test_replay_reports_the_live_head_and_old_round_is_read_only(self):
        nonce=uid()
        root=self.start(nonce=nonce)
        req=dict(action='round',id=root['id'],round=1)
        with self.assertRaisesRegex(Problem,'NOT_FOUND'):self.d.command(req,self.peer)
        row=self.package(root)
        info=row['evidence399']
        answer=' '.join([info['mark'],*info['marks'],info['probe']['value'],'详细意见。'*8200,'末行'])
        self.t.post(root['id'])
        self.t.receive(root['id'],answer)
        self.d.tick(root)
        target=dispatch318.location(self.n,self.c,root)/'applied.md'
        target.write_text(root['stamp']+'\nChecked the raw records.',encoding='utf-8')
        self.d.tick(root)
        current=self.t.restart(self.d.head(root))
        live=self.ask(nonce=nonce)['dispatch318']
        self.assertEqual((live['id'],live['round'],live['phase'],live['records319']),(root['id'],2,'waiting',1))
        before=self.n.journal
        first=self.d.command(req,self.peer)
        self.assertTrue(first['complete'])
        self.assertEqual(first['files'],info['files'])
        self.assertEqual(first['attachments'],{f['name']:f['size'] for f in row['items']})
        self.assertEqual(first['result'],'Checked the raw records.')
        last=self.d.command(dict(req,offset=first['more']),self.peer)
        self.assertEqual(first['review']+last['review'],answer)
        self.assertFalse(last['more'] or last['files'] or last['attachments'])
        self.assertEqual(before,self.n.journal)
        for change in [dict(id=current['id']),dict(id=uid()),dict(round=0),dict(round=True),dict(round=2),dict(offset=-1)]:
            with self.assertRaises(Problem):self.d.command(dict(req,**change),self.peer)
        self.n.contacts[self.peer].saved()['webRead311']=False
        with self.assertRaisesRegex(Problem,'REVOKED'):self.d.command(req,self.peer)
        with patch.dict(self.t.jobs.rows[root['id']],text='Wrong answer'):
            short=self.d.command(req)
            self.assertFalse(short['complete'])
            self.assertEqual(short['review'],answer[:6000])
        self.assertEqual(current['phase'],'waiting')

    def test_cannot_renew_by_flag_or_model(self):
        self.enable(False)
        self.assertIn('note318',self.ask())
        self.assertFalse(self.d.jobs)
        with self.assertRaisesRegex(Problem,'REVOKED'):
            self.d.command(dict(action='continuous',id=self.t.rule['id'],enabled=True),self.peer)
        self.enable()
        for text in ['让tradi和Gemini互审一轮','让tradi和Gemini持续评审，到明天为止',
                '停止tradi和Gemini的持续评审','不要'+START,'能不能'+START,'先别'+START,
                '假如'+START,'请告诉我'+START,'比如'+START,'我是说“'+START+'”',
                '把tradi交给Gemini审，交回Codex继续做','让tradi和Gemini持续评审三轮',
                '让tradi和Gemini持续评审，同时给ChatGPT','让tradi和Gemini持续评审，等我确认',
                '让tradi和Gemini持续评审，最多5轮','让tradi和Gemini持续评审，完成后发给Antigravity']:
            with self.subTest(request=text):
                self.assertIn('note318',self.t.decide(text,plan=self.t.plan(action='review_loop')))
        self.assertFalse(self.d.jobs)
        self.assertIn('note318',self.t.decide(START,plan=self.t.plan(action='review_return')))
        self.assertFalse(self.d.jobs)

    def test_paired_device_reboot_grants_and_toggle(self):
        j=self.start(peer=self.peer)
        self.applied(j)
        self.d.tick(j)
        j=self.t.restart(self.d.head(j))
        self.assertEqual(self.d.listing(self.t.other)['jobs'][0]['round'],2)
        self.d.tick(j)
        self.assertEqual(j['phase'],'export')
        self.enable(False)
        self.assertEqual(j['phase'],'cancel')
        self.assertEqual(self.d.listing(self.peer)['jobs'][0]['completed'],1)
        self.enable()
        self.assertEqual(j['phase'],'cancel')

    def test_ordinary_one_shot_stays_one_shot(self):
        j=self.t.ready()
        self.applied(j,True)
        self.d.tick(j)
        self.assertEqual(j['phase'],'done')
        self.assertFalse(self.d.public(j)['continuous'])
        self.assertEqual(len(self.d.jobs),1)

    def test_upgrade_in_place(self):
        j=self.t.ready()
        self.assertIs(j,self.start())
        self.assertEqual(len(self.d.jobs),1)
        self.applied(j,True)
        self.d.tick(j)
        self.assertEqual(len(self.t.jobs.rows),1)
        self.assertEqual(self.d.head(j)['round319'],2)

    def test_double_tap_and_upgrade_receipts_survive_stop_and_restart(self):
        one=self.t.ready()
        first,second=uid(),uid()
        self.assertIs(one,self.start(nonce=first))
        self.assertIs(one,self.start(nonce=second,peer=self.peer))
        self.ask(STOP,peer=self.t.other)
        self.assertEqual(one['phase'],'cancel')
        self.t.restart(one)
        self.assertEqual(self.ask(nonce=first)['dispatch318']['phase'],'cancel')
        self.assertEqual(self.ask(nonce=second,peer=self.peer)['dispatch318']['phase'],'cancel')
        with self.assertRaisesRegex(Problem,'DUPLICATE'):self.ask(START+'！',nonce=first)
        self.assertEqual(len(self.d.jobs),1)

    def test_revoking_a_personal_device_hides_and_disables_stop(self):
        j=self.start(peer=self.peer)
        self.assertTrue(self.d.listing(self.t.other)['jobs'])
        self.n.contacts[self.t.other].saved()['webRead311']=False
        self.assertFalse(self.d.listing(self.t.other)['jobs'])
        with self.assertRaisesRegex(Problem,'REVOKED'):
            self.d.command(dict(action='cancel',id=j['id']),self.t.other)
        self.assertEqual(j['phase'],'waiting')

    def test_quiet_source_not_assumed_to_be_stopped(self):
        j=self.start()
        self.d.tick(j)
        self.d.quiet[j['id']]=dispatch318.now()-3600
        self.n.find.return_value=dict(state='done')
        self.d.tick(j)
        self.assertEqual(j['phase'],'export')
        self.assertIn('仍在等',j['detail'])
        self.t.export(j)
        self.d.tick(j)
        self.assertEqual(j['phase'],'ready')
        self.assertEqual(len(self.n.orders),1)

    def marker(self,turn,event='task_complete'):
        return (json.dumps(dict(type='event_msg',payload=dict(type=event,turn_id=turn)))+'\n').encode()

    def test_archived_receipt_is_streamed_on_demand_with_live_file_precedence(self):
        import zstandard
        ident=uid()
        path=self.n.root/'fixture.jsonl'
        z=path.with_name(path.name+'.zst')
        frame=zstandard.ZstdCompressor().compress
        z.write_bytes(frame(self.marker(ident,'task_started')+b'x'*140000+b'\n')+frame(self.marker(ident)))
        stamp=ownership37.receipt_stamp(path)
        self.assertEqual(ownership37.receipt_marker(path),('task_complete',ident))
        self.assertFalse(path.exists())
        self.assertIsNone(ownership37.probe(path))
        other=uid()
        path.write_bytes(self.marker(other,'task_started'))
        self.assertNotEqual(stamp,ownership37.receipt_stamp(path))
        self.assertEqual(ownership37.receipt_marker(path),('task_started',other))
        path.unlink()
        z.write_bytes(frame(self.marker(ident))+frame(self.marker(other,'turn_aborted')))
        self.assertEqual(ownership37.receipt_marker(path),('turn_aborted',other))
        z.write_bytes(b'bad stream')
        self.assertIsNone(ownership37.receipt_marker(path))

    def test_external_end_needs_matching_api_and_lifecycle_without_questions(self):
        turn,tid=uid(),self.c['native']
        path=self.n.root/'fixture.jsonl'
        path.write_bytes(self.marker(turn))
        message=dict(type='agentMessage',text='The final answer.',phase='final_answer')
        last=dict(id=turn,status='completed',items=[message])
        top=dict(cwd=self.c['cwd'],status=dict(type='notLoaded'))
        def read():return continuity319.completed_answer(self.c['cwd'],tid,turn,path)
        with patch('native.Pipe') as provider,patch('history37.meta',return_value=top),patch('ownership37.source',return_value=path):
            provider.return_value.__enter__.return_value.call.return_value={'data':[last]}
            self.assertEqual(read(),message['text'])
            for change in [dict(status='failed'),dict(status='inProgress'),dict(id=uid()),dict(error='unexpected')]:
                with patch.dict(last,change):self.assertFalse(read())
            with patch.dict(message,questions=[dict(title='Which source?')]):self.assertFalse(read())
            with patch.dict(top,status=dict(type='active')):self.assertFalse(read())
            with patch.dict(top,cwd='wrong'):self.assertFalse(read())
            for event in ('turn_aborted','task_started'):
                path.write_bytes(self.marker(turn,event))
                self.assertFalse(read())

    def test_recover_user_only_cached_tail_then_revalidate(self):
        turn=uid()
        self.t.hook('UserPromptSubmit',turn)
        j=self.start()
        self.d.tick(j)
        self.t.hook('PostToolUse',turn)
        self.t.hook('Stop',turn)
        path=self.n.root/'fixture.jsonl'
        path.write_bytes(self.marker(turn))
        self.n.sources37={self.c['native']:path}
        self.c.update(rows=[dict(role='user',text='Earlier input')],watch=dict(id=self.c['native']))
        self.d.quiet[j['id']]=dispatch318.now()-600
        async def refresh(cid):
            self.assertEqual(cid,self.c['id'])
            self.c['rows'].append(dict(role='agent',text='Updated results.'))
            self.c['rev']+=1
        self.n.watch_update=refresh
        async def tick():
            self.d.tick(j)
            await self.d.probes319[j['id']][1]
            self.d.tick(j)
        with patch.object(continuity319,'completed_answer',return_value='Updated results.'):
            asyncio.run(tick())
            self.assertFalse(self.n.orders)
            asyncio.run(tick())
            self.assertEqual(len(self.n.orders),1)

    def test_no_poll_storm_on_closed_mismatch_and_transient_read(self):
        turn=uid()
        self.t.hook('UserPromptSubmit',turn)
        j=self.start()
        self.d.tick(j)
        self.t.hook('PostToolUse',turn)
        self.t.hook('Stop',turn)
        path=self.n.root/'fixture.jsonl'
        path.write_bytes(self.marker(turn))
        self.n.sources37={self.c['native']:path}
        self.d.quiet[j['id']]=dispatch318.now()-600
        async def tick():
            self.d.tick(j)
            await self.d.probes319[j['id']][1]
            self.d.tick(j)
        with patch.object(continuity319,'completed_answer',side_effect=[None,'']) as read:
            asyncio.run(tick())
            self.d.tick(j)
            self.assertEqual(read.call_count,1)
            with patch('dispatch318.now',return_value=dispatch318.now()+60):
                asyncio.run(tick())
            with patch('dispatch318.now',return_value=dispatch318.now()+86400):
                self.d.tick(j)
            self.assertEqual(read.call_count,2)
            self.assertFalse(self.n.orders)

    def test_live_handoff_omission_recovers_only_once_unless_superseded(self):
        turn=uid()
        self.t.hook('UserPromptSubmit',turn)
        j=self.start()
        self.d.tick(j)
        self.t.hook('PostToolUse',turn)
        self.assertEqual(j['handedTurn319'],turn)
        self.t.hook('Stop',turn)
        path=self.n.root/'fixture.jsonl'
        self.n.sources37={self.c['native']:path}
        j=self.t.restart(j)
        body='Updated work is ready.'
        self.c['rows'][-1]['text']=body
        self.d.quiet[j['id']]=dispatch318.now()-600
        async def check_probe():
            path.write_bytes(self.marker(turn))
            self.d.next_probe319.clear()
            self.d.tick(j)
            await self.d.probes319[j['id']][1]
        with patch.object(continuity319,'completed_answer',return_value=body):
            asyncio.run(check_probe())
            path.write_bytes(self.marker(uid(),'task_started'))
            self.d.tick(j)
            self.assertFalse(self.n.orders)
            asyncio.run(check_probe())
            self.d.tick(j)
            self.assertEqual(len(self.n.orders),1)
            self.assertIn('mesh-review.json',self.n.orders[0][1])
            j=self.t.restart(j)
            self.d.tick(j)
            self.assertEqual(len(self.n.orders),1)

    def test_transient_web_failure_only_receives_after_submission(self):
        j=self.start()
        k=j['id']
        self.package(j)
        self.assertTrue(self.t.browser(k,'poll')['proof319'])
        self.t.post(k)
        self.t.browser(k,'error',error='官网已显示提问，暂未回复。原稿已保留，继续收件不会重发。')
        row=self.t.jobs.rows[k]
        self.assertEqual(row['phase'],'waiting')
        self.assertEqual(row['retries319'],1)
        self.assertIsNone(self.t.browser(k,'poll'))
        j=self.t.restart(j)
        with patch('automation34.now',return_value=row['retryAt319']+1):
            p=self.t.browser(k,'poll')
            self.assertEqual((p['phase'],p['baseline']),('waiting',self.t.baseline))
            with self.assertRaisesRegex(Problem,'STALE'):
                self.t.browser(k,'lease',baseline=self.t.baseline)
        self.t.receive(k)
        self.d.tick(j)
        self.assertEqual(j['phase'],'following')

    def test_one_supplement_only_for_verified_finished_native_turn(self):
        j=self.start()
        self.d.tick(j)
        def quiet(tail):
            self.d.quiet[j['id']]=dispatch318.now()-3600
            self.c['rows'][-1]['text']=tail
            self.d.tick(j)
        self.n.find.return_value=dict(state='done',chat=self.c['id'],answer='Input needed. 【等待用户】')
        quiet('Input needed. 【等待用户】')
        self.assertIn('答复',j['detail'])
        self.n.find.return_value=dict(state='done',chat=self.c['id'],answer='I have a result.')
        quiet('A different turn')
        self.c['isolated37']=uid()
        quiet('I have a result.')
        self.assertEqual(len(self.n.orders),1)
        self.c.pop('isolated37')
        quiet('I have a result.')
        self.assertEqual(len(self.n.orders),2)
        self.assertIn('mesh-review.json',self.n.orders[-1][1])
        j=self.t.restart(j)
        quiet('I have a result.')
        self.assertEqual(len(self.n.orders),2)
        self.t.export(j)
        self.d.tick(j)
        self.t.web_review(j['id'])
        self.t.post(j['id'])
        self.t.receive(j['id'])
        self.d.tick(j)
        self.assertEqual(j['phase'],'following')
        quiet('I have a result.')
        self.assertEqual(len(self.n.orders),4)
        self.assertIn(j['stamp'],self.n.orders[-1][1])
        self.assertIn('applied.md',self.n.orders[-1][1])
        quiet('I have a result.')
        self.assertEqual(len(self.n.orders),4)

    def test_resume_targets_one_failed_stage_and_never_resubmits(self):
        j=self.start()
        k=j['id']
        self.package(j)
        self.t.post(k)
        self.t.browser(k,'error',error='请先核对当前账号。')
        self.d.tick(j)
        tag=self.d.public(j)['retry319']
        self.assertTrue(tag['read'])
        req=dict(action='retry',id=k,**tag)
        self.d.command(req,self.peer)
        self.assertEqual(self.t.browser(k,'poll')['phase'],'waiting')
        with self.assertRaisesRegex(Problem,'STALE'):self.d.command(req)
        self.assertEqual(self.t.jobs.rows[k]['baseline'],self.t.baseline)
        self.ask(STOP)
        with self.assertRaisesRegex(Problem,'REVOKED'):self.d.command(req)

    def test_reuse_old_stop_request_does_not_stop_new_session(self):
        a=self.start()
        token=uid()
        self.ask(STOP,nonce=token)
        b=self.start()
        self.assertNotEqual(a['id'],b['id'])
        self.t.restart(b)
        self.assertEqual(self.ask(STOP,nonce=token)['dispatch318']['id'],a['id'])
        self.assertEqual(self.d.jobs[b['id']]['phase'],'waiting')
        self.assertIn('note318',self.ask('停止other的持续评审'))
        self.assertEqual(self.d.jobs[b['id']]['phase'],'waiting')
        self.assertEqual(self.ask('停止持续评审')['dispatch318']['phase'],'cancel')

    def test_two_missing_receipts_can_be_rechecked_in_place_after_restart(self):
        j=self.start()
        k=j['id']
        self.package(j)
        self.t.post(k)
        with self.assertRaisesRegex(Problem,'STALE'):
            self.d.command(dict(action='recheck',id=k,row=k,rev=self.t.jobs.rows[k]['rev']))
        self.t.receive(k,'【材料不全】No proof.')
        row=self.d.tail_row(j)
        k2=row['id']
        self.t.post(k2)
        with self.assertRaisesRegex(Problem,'REVIEW_UNREAD399'):
            self.t.receive(k2,'No proof again.')
        self.t.jobs.change(self.t.jobs.rows[k2],'received',problem='REVIEW_UNREAD399')
        self.d.tick(j)
        self.assertEqual(j['phase'],'unread319')
        self.assertEqual(len(self.n.orders),1)
        retry=self.d.public(j)['retry319']
        self.assertTrue(retry['recheck'])
        self.assertEqual(retry['row'],k2)
        req=dict(action='recheck',id=k,**retry)
        with self.assertRaisesRegex(Problem,'STALE'):self.d.command({**req,'action':'retry'})
        self.d.command(req,self.peer)
        j=self.t.restart(j)
        with self.assertRaisesRegex(Problem,'STALE'):self.d.command(req,self.peer)
        self.t.web_review(k2)
        nxt=self.d.tail_row(j)
        self.assertEqual(nxt['items'],row['items'])
        self.assertTrue(nxt['prompt'].startswith('第 2 次补核'))
        self.assertFalse(nxt.get('allowRecheck319'))
        self.t.post(nxt['id'])
        self.t.receive(nxt['id'])
        self.d.tick(j)
        self.assertEqual(j['phase'],'following')
        self.assertEqual(len(self.n.orders),2)
        with self.assertRaisesRegex(Problem,'STALE'):self.d.command(req)

    def test_bare_stop_without_a_running_series_never_calls_the_model(self):
        self.assertIn('没有找到',self.ask('叫停')['note318'])
        self.assertFalse(self.n.orders)

    def test_lost_empty_or_ambiguous_stop_must_not_cancel_later_work(self):
        empty,ambiguous=uid(),uid()
        first=self.ask('叫停',nonce=empty,peer=self.peer)
        a=self.t.restart(self.start())
        self.assertEqual(self.ask('叫停',nonce=empty,peer=self.peer),first)
        self.assertEqual(a['phase'],'waiting')
        self.t.grant(cid=self.t.c2['id'],route=self.t.r2['id'],alias='second',continuous=True)
        b=self.start(text='请让second和ChatGPT一直互审直到我说停')
        both=self.ask('停止自动评审',nonce=ambiguous)
        self.assertIn('多项',both['note318'])
        self.d.cancel(b)
        a=self.t.restart(a)
        self.assertEqual(self.ask('停止自动评审',nonce=ambiguous),both)
        self.assertEqual(a['phase'],'waiting')
        with self.assertRaisesRegex(Problem,'DUPLICATE'):self.ask(STOP,nonce=ambiguous)

    def test_stop_receipt_cannot_cross_revocation_or_select_new_target(self):
        key=uid()
        a=self.start()
        self.ask(STOP,peer=self.peer,nonce=key)
        self.assertEqual(a['phase'],'cancel')
        b=self.start()
        self.n.contacts[self.peer].edge.version=uid()
        with self.assertRaisesRegex(Problem,'REVOKED'):self.ask(STOP,peer=self.peer,nonce=key)
        self.assertEqual(b['phase'],'waiting')
        self.assertEqual(self.ask(STOP,peer=self.peer)['dispatch318']['phase'],'cancel')

    def test_stop_rollback_and_absent_grant(self):
        epoch=self.d.stop_epoch
        with patch.object(self.n,'save',side_effect=OSError('disk')):
            with self.assertRaises(OSError):self.ask(STOP)
        self.assertFalse(self.d.stop_notes)
        self.assertEqual(self.d.stop_epoch,epoch)
        nonce=uid()
        j=self.start(peer=self.peer,nonce=nonce)
        j.pop('grant')
        with self.assertRaisesRegex(Problem,'REVOKED'):self.ask(nonce=nonce,peer=self.peer)
        self.n.contacts.pop(self.peer)
        with self.assertRaisesRegex(Problem,'REVOKED'):self.ask(STOP,peer=self.peer)

    def test_explicit_stop_works_without_api_key_and_during_gpt(self):
        for stop in ['停止持续评审','停止tradi和Gemini的持续评审','停下tradi的循环评审','叫停','停止自动评审']:
            with self.subTest(stop=stop):
                self.start()
                with patch.object(self.n.operator317,'cfg',{}),patch.object(self.n.operator317,'busy',{''}):
                    self.assertEqual(self.ask(stop)['dispatch318']['phase'],'cancel')

    def test_ambiguous_stop_and_negative_commands_do_nothing(self):
        self.t.grant(cid=self.t.c2['id'],route=self.t.r2['id'],alias='second',continuous=True)
        a=self.start()
        b=self.start(text='请让second和ChatGPT一直互审直到我说停')
        self.assertIn('note318',self.ask('停止自动评审'))
        self.assertIn('note318',self.ask('不要停止tradi的持续评审'))
        self.assertIn('note318',self.ask('怎么停止评审？'))
        self.assertEqual([a['phase'],b['phase']],['waiting','waiting'])
        self.ask('停止自动评审',cid=self.c['id'])
        self.assertEqual([a['phase'],b['phase']],['cancel','waiting'])

    def test_crash_during_rollover_cannot_create_gap_or_fork(self):
        j=self.start()
        for k in (1,2):
            self.applied(j)
            with patch.object(self.n,'save',side_effect=OSError('out of space')):
                with self.assertRaises(OSError):self.d.tick(j)
            self.assertEqual(j['phase'],'following')
            self.assertIs(self.d.head(j),j)
            self.assertEqual(len(self.d.jobs),k)
            j=self.t.restart(j)
            self.d.tick(j)
            self.assertEqual(len(self.d.jobs),k+1)
            j=self.d.head(j)
        self.assertEqual(len(self.n.orders),4)

    def test_fix_invalid_selection_before_publishing(self):
        j=self.start()
        self.d.tick(j)
        path=self.t.export(j)/evidence399.MANIFEST
        original=path.read_bytes()
        bad=dict(json.loads(original),slices=[dict(source='data.csv',where=dict(unknown='no'))])
        path.write_text(json.dumps(bad),encoding='utf-8')
        with patch('dispatch318.now',return_value=dispatch318.now()+10):
            self.d.tick(j)
            self.assertEqual(j['phase'],'repair319')
            self.d.tick(j)
            self.d.tick(j)
            self.assertEqual(j['phase'],'new319')
            self.assertFalse(self.t.jobs.rows)
            self.assertEqual(len(self.n.orders),2)
        path.write_bytes(original)
        with patch('dispatch318.now',return_value=dispatch318.now()+30):
            self.d.tick(j)
        self.assertEqual(j['phase'],'ready')

    def test_duplicate_manifest_does_not_loop_or_upload(self):
        j=self.start()
        self.applied(j)
        self.d.tick(j)
        nxt=self.d.head(j)
        self.d.tick(nxt)
        folder=self.t.export(nxt)
        (folder/'report.md').rename(folder/'different.md')
        (folder/evidence399.MANIFEST).write_text(json.dumps(dict(report='different.md',files=['data.csv','different.md'])))
        for _ in range(7):self.d.tick(nxt)
        self.assertEqual(nxt['phase'],'new319')
        self.assertEqual(len(self.n.orders),4)
        self.assertEqual(len(self.t.jobs.rows),1)
        (folder/'different.md').write_bytes(b'new table results')
        self.d.refresh319.clear()
        self.d.tick(nxt)
        self.assertEqual(len(self.t.jobs.rows),2)

    def test_mutation_before_pack_is_detected(self):
        j=self.start()
        self.d.tick(j)
        folder=self.t.export(j)
        self.d.tick(j)
        (folder/'data.csv').write_bytes(b'changed after checkpoint')
        with self.assertRaisesRegex(Problem,'STALE'):self.t.web_review(j['id'])
        self.assertFalse(self.t.jobs.rows[j['id']]['items'])

    def test_stop_late_web_callback_and_native_return(self):
        for moment in ('ready','waiting','return','following'):
            with self.subTest(moment=moment):
                j=self.start()
                self.t.report=moment.encode()
                self.d.tick(j)
                self.t.export(j)
                self.d.tick(j)
                self.t.web_review(j['id'])
                if moment!='ready':self.t.post(j['id'])
                if moment in ('return','following'):self.t.receive(j['id'])
                if moment=='following':self.d.tick(j)
                self.ask(STOP)
                self.assertEqual(j['phase'],'cancel')
                with self.assertRaisesRegex(Problem,'REVOKED'):self.d.tick(j)
                self.assertIsNone(self.n.auto.active(self.t.jobs.rows[j['id']]))
                self.assertEqual(len(list(self.d.heads())),len(self.d.jobs))

    def test_stop_prevents_late_plan_commit(self):
        def post(*args):
            self.d.controls(dict(text=STOP,nonce=uid()),'')
            return json.dumps(self.t.plan(action='review_loop')),20
        with patch.object(pilot317,'post',side_effect=post):
            res=asyncio.run(self.n.operator317.command(dict(cmd='plan',
                text='为tradi开通一项由Gemini持续评审，审完交回Codex继续做的协作',nonce=uid())))
        self.assertIn('note318',res)
        self.assertFalse(self.d.jobs)

    def test_different_receipt_for_identical_content_in_new_series(self):
        m=dict(report='test.md')
        a,b=[evidence399.package(1,m,{'test.md':b'Test material'},round_key=uid())[1] for _ in range(2)]
        self.assertFalse(evidence399.receipt(a,b['mark']))
