"""Offline integration of the owner rule, evidence pack, web journal and return.

Two independent projects and browser profiles. The fake host only records native
orders. Browser messages below are direct calls to the production protocol.
"""
import asyncio
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

import automation34
import bridge35
import dispatch318
import evidence399
import pilot317
import review397
import webjobs
from native import Problem
from wire import encode, uid


class Host:
    name = 'fixture'
    loading = False

    def __init__(self, root):
        self.root = root
        self.data = {'global36': {'codex': True}}
        self.jobs, self.chats, self.contacts, self.locks = {}, {}, {}, {}
        self.orders = []
        self.vault = SimpleNamespace(get=lambda name: (root/name).read_bytes(),
                                     put=lambda name, raw: (root/name).write_bytes(raw))
        self.bridge = bridge35.Bridge(self)
        self.valid_model = Mock()
        self.find = Mock(return_value={'state': 'running'})
        self.changed = Mock()
        self.operator317 = pilot317.Operator(self)
        self.operator317.configure(dict(key='sk-'+uid(), share=True))

    def save(self):
        self.journal = encode(self.data)

    def start_local(self, provider, model, effort, message, cid, *, delivery, expected):
        assert expected == self.chats[cid]['rev']
        seen = self.data.setdefault('deliveryIds', {})
        assert delivery not in seen, 're-issued a recorded native order'
        self.orders.append((cid, message, delivery))
        seen[delivery] = uid()
        self.save()
        return seen[delivery]

    def phone(self):
        prefs = dict(library392='control', mine316=True, webRead311=True)
        peer = uid()
        link = self.contacts[peer] = SimpleNamespace(
            trusted=True, pub=peer, permitted=lambda: True, saved=lambda: prefs)
        link.edge = SimpleNamespace(link=link, version=uid(), services={'codex'}, access={})
        return peer


class Review(unittest.TestCase):
    prompt = '把tradi这轮做出来的成果交给Gemini审，审完交回Codex继续做'
    report = b'# Research\nCheck the country table.\n'
    table = b'country,share\nAA,0.71234567\nBB,0.28765433\n'
    baseline = 'a'*64

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.n = Host(Path(tmp.name).resolve())
        self.phone, self.other = self.n.phone(), self.n.phone()
        self.attach()
        self.c, self.r = self.pair('source', 'https://gemini.google.com/app/abc12345678')
        self.c2, self.r2 = self.pair('second', 'https://chatgpt.com/c/def12345678')
        self.rule = self.grant()

    def attach(self):
        self.jobs = webjobs.Jobs(self.n)
        self.auto = self.n.auto = automation34.Automation(self.jobs)
        self.d = self.n.dispatch318 = dispatch318.Dispatch(self.n)
        self.d.started -= 10

    def restart(self, j):
        self.n.data = json.loads(self.n.journal)
        self.attach()
        self.r, self.r2 = [self.auto.routes[x['id']] for x in (self.r, self.r2)]
        return self.d.jobs[j['id']]

    def pair(self, title, url):
        root = self.n.root/title
        root.mkdir()
        cid = uid()
        c = self.n.chats[cid] = dict(id=cid, native=uid(), provider='codex', title=title,
            rev=1, cwd=str(root), readonly=False, model='fixture', effort='medium',
            rows=[dict(role='agent', text='never export the private transcript')])
        self.auto.bind(dict(profile=uid(), url=url, title=title+' review'))
        r = next(x for x in self.auto.routes.values() if x['url']==url)
        r['enabled'] = True
        return c, r

    def grant(self, **kw):
        p = dict(action='save', cid=self.c['id'], route=self.r['id'], alias='tradi',
                 focus='Inspect table totals', remote=True, live=True)
        return self.d.command({**p, **kw})['rules'][-1]

    def plan(self, **kw):
        values = dict.fromkeys(pilot317.FIELDS, '')
        values.update(action='review_return', partner='Gemini', agent='Codex', target='tradi')
        return {**values, **kw}

    def decide(self, text=None, peer='', plan=None, **kw):
        request = dict(text=text or self.prompt, nonce=uid(), cid='')
        return self.d.decide({**request, **kw}, plan or self.plan(), peer)

    def start(self, **kw):
        return self.d.jobs[self.decide(**kw)['dispatch318']['id']]

    def export(self, j):
        folder = Path(self.n.chats[j['cid']]['cwd'])/evidence399.folder(j['id'],0)
        folder.mkdir(parents=True)
        (folder/'report.md').write_bytes(self.report)
        (folder/'data.csv').write_bytes(self.table)
        (folder/'unlisted.md').write_text('private', encoding='utf-8')
        (folder/evidence399.MANIFEST).write_bytes(encode(dict(
            report='report.md', files=['report.md','data.csv'], focus=['data.csv'])))
        return folder

    def ready(self, **kw):
        j = self.start(**kw)
        self.d.tick(j)
        self.assertEqual(j['phase'], 'export')
        self.export(j)
        self.d.tick(j)
        self.web_review(j['id'])
        self.assertEqual(self.jobs.rows[j['id']]['phase'], 'ready')
        return j

    def web_review(self, key):
        row = self.jobs.rows[key]
        review397.run(self.auto, row, self.auto.routes[row['auto']])

    def browser(self, key, cmd, **kw):
        r = self.jobs.rows[key]
        p = dict(profile=r['profile34'], cmd=cmd, url=r['url'], id=key, rev=r['rev'])
        return self.auto.browser({**p, **kw})

    def post(self, key):
        lease = self.browser(key,'lease',baseline=self.baseline)
        self.browser(key,'receipt',lease=lease['lease'],outcome='submitted')

    def receive(self, key, text=None):
        e = self.jobs.rows[key]['evidence399']
        answer = ' '.join([e['mark'], *e.get('marks',[]), e['probe']['value'], 'Check AA and BB.'])
        self.browser(key,'complete',baseline=self.baseline,text=text or answer)
        self.web_review(key)

    def test_protocol_and_applied_proof(self):
        j = self.ready()
        key = j['id']
        self.assertEqual(self.n.orders[0][0], self.c['id'])
        row = self.jobs.rows[key]
        self.assertEqual(row['url'], self.r['url'])
        self.assertTrue(row['current396'])
        self.assertIn('Inspect table totals', row['prompt'])
        files = dict(webjobs.verified(self.browser(key,'out')))
        self.assertEqual(files['R0-Report.md'], self.report)
        self.assertIn(self.table, files['R0-Evidence.md'])
        self.assertNotIn(b'unlisted.md', files['R0-Evidence.md'])
        self.assertNotIn(b'private transcript', b''.join(files.values()))
        self.post(key)
        self.d.tick(j)
        self.assertEqual(j['phase'],'waitingWeb')
        self.receive(key)
        self.assertTrue(j['checked'])
        self.assertEqual(j['phase'],'return')
        root = dispatch318.location(self.n,self.c,j)
        self.assertEqual((root/'review.md').read_text(encoding='utf-8'),j['review'])
        self.d.tick(j)
        self.assertEqual(j['phase'],'following')
        self.assertEqual([x[0] for x in self.n.orders], [self.c['id']]*2)
        self.assertNotEqual(self.n.orders[0][2], self.n.orders[1][2])
        self.assertNotIn(j['review'],self.n.orders[1][1])
        proof = root/'applied.md'
        action = 'Checked data.csv and found total share is 1.'
        for text in ('wrong\n'+action, j['stamp'], j['stamp']+'\nok'):
            proof.write_text(text, encoding='utf-8')
            self.d.tick(j)
            self.assertEqual(j['phase'],'following')
        proof.write_text(j['stamp']+'\n'+action, encoding='utf-8')
        self.d.tick(j)
        public = self.d.command(dict(action='list'))['jobs'][0]
        self.assertEqual(public['phase'],'done')
        self.assertEqual(public['result'],action)
        self.assertEqual(public['names'],['report.md','data.csv'])
        self.assertNotIn('stamp',public)
        self.assertEqual(self.start()['id'],key)
        self.assertEqual(len(self.n.orders),2)

    def test_two_independent_bindings_and_duplicate_protection(self):
        self.grant(cid=self.c2['id'],route=self.r2['id'])
        nonce = uid()
        j = self.ready(nonce=nonce)
        self.assertIs(self.start(nonce=nonce),j)
        self.assertIs(self.start(),j)
        text = self.prompt.replace('Gemini','ChatGPT')
        with self.assertRaisesRegex(Problem,'DUPLICATE'):
            self.decide(text,plan=self.plan(partner='ChatGPT'),nonce=nonce)
        other = self.ready(text=text,plan=self.plan(partner='ChatGPT'),cid=self.c2['id'])
        self.assertNotEqual(j['id'],other['id'])
        self.assertEqual(self.jobs.rows[other['id']]['url'],self.r2['url'])
        self.assertEqual(len(self.n.orders),2)
        self.d.command(dict(action='remove',id=self.rule['id']))
        self.assertEqual(j['phase'],'cancel')
        self.assertEqual(self.jobs.rows[j['id']]['phase'],'closed')
        self.assertEqual(self.jobs.rows[other['id']]['phase'],'ready')
        self.post(other['id'])
        self.receive(other['id'])
        self.d.tick(other)
        self.assertEqual(self.n.orders[-1][0],self.c2['id'])

    def test_operator_command_has_no_transcript_or_device_ids(self):
        with patch.object(pilot317,'post',return_value=(json.dumps(self.plan()),15)) as model:
            out = asyncio.run(self.n.operator317.command(dict(
                cmd='plan',text=self.prompt,cid=self.c['id'],nonce=uid()),peer=self.phone))
        self.assertEqual(model.call_args.args[1]['input'],self.prompt)
        self.assertEqual(out['plan']['action'],'review')
        self.assertEqual(out['dispatch318']['phase'],'waiting')
        self.assertFalse(self.n.orders)

    def test_only_literal_authorized_two_way_requests(self):
        for patch_data in (dict(nonce=''),dict(nonce='invalid'),dict(cid=self.c2['id']),
                dict(plan=self.plan(agent='DSH')),dict(plan=self.plan(other='another')),
                dict(plan=self.plan(device='wrong')),dict(plan=self.plan(target='other')),
                dict(text='不要'+self.prompt),dict(text='如果'+self.prompt),
                dict(text='把tradi交给Gemini审'),dict(text='把本轮交给Gemini审，交回Codex'),
                dict(text='把 tradition 这轮成果交给 Gemini 审，交回Codex继续做'),
                dict(text='请告诉我把tradi这轮交给Gemini评审并交回Codex继续做的步骤'),
                dict(text='把tradi交给Gemini审，审完交回Codex别继续做'),
                dict(text=self.prompt+'和ChatGPT'),dict(text=self.prompt+'？')):
            with self.subTest(args=patch_data):
                self.assertIn('note318',self.decide(**patch_data))
        self.assertEqual(self.decide(plan=self.plan(action='review')),{})
        self.assertFalse(self.d.jobs)
        self.assertEqual(self.start(text='把当前成果给 Gemini 审，审完交回 Codex 继续做',
                                    cid=self.c['id'],plan=self.plan(target=''))['cid'],self.c['id'])

    def test_resume_command_without_rebilling_or_retargeting(self):
        req = dict(cmd='plan',text=self.prompt,cid=self.c['id'],nonce=uid())
        def send(a):return asyncio.run(self.n.operator317.command(a,peer=self.phone))
        with patch.object(pilot317,'post',return_value=(json.dumps(self.plan()),15)) as model:
            first=send(req)
            self.restart(self.d.jobs[first['dispatch318']['id']])
            resumed=send(req)
            self.assertEqual(first['dispatch318']['id'],resumed['dispatch318']['id'])
            self.assertEqual(resumed['tokens'],0)
            for kw in [dict(text=self.prompt+'修改'),dict(cid=self.c2['id'])]:
                with self.assertRaisesRegex(Problem,'DUPLICATE'):send(dict(req,**kw))
            self.assertEqual(model.call_count,1)

    def test_completed_own_turn_with_single_revision_advance(self):
        self.n.locks[self.c['id']]=uid()
        j=self.start()
        self.d.tick(j)
        self.assertFalse(self.n.orders)
        del self.n.locks[self.c['id']]
        self.c['rev']+=1
        self.n.find.return_value=dict(state='done')
        self.d.tick(j)
        self.assertEqual(len(self.n.orders),1)

    def test_rule_input_and_catalog(self):
        for args,code in [(dict(alias='ＴＲＡＤＩ',cid=self.c2['id']),'DUPLICATE'),
                          (dict(alias='duplicate'),'DUPLICATE'),(dict(alias=' '),'TEXT'),
                          (dict(focus='x'*2001),'TEXT'),(dict(alias='sk-'+uid()),'GPT_SECRET')]:
            with self.subTest(args=args),self.assertRaisesRegex(Problem,code):
                self.grant(**args)
        self.c2['readonly'] = True
        self.r2['newOnly397'] = True
        catalog = self.d.command(dict(action='list'))
        self.assertEqual([x['id'] for x in catalog['chats']],[self.c['id']])
        self.assertEqual([x['id'] for x in catalog['routes']],[self.r['id']])
        with self.assertRaisesRegex(Problem,'WRONG_THREAD'):
            self.grant(cid=self.c2['id'],alias='other')
        with self.assertRaisesRegex(Problem,'REVOKED'):
            self.grant(route=self.r2['id'],alias='other')

    def test_remote_authority_and_isolation(self):
        self.grant(cid=self.c2['id'],route=self.r2['id'],alias='private',remote=False)
        j = self.ready(peer=self.phone)
        listing = self.d.command(dict(action='list'),self.phone)
        self.assertFalse(listing['routes'] or listing['chats'])
        self.assertEqual([x['alias'] for x in listing['rules']],['tradi'])
        self.assertFalse(self.d.listing(self.other)['jobs'])
        for action in ('remove','save','cancel'):
            with self.assertRaisesRegex(Problem,'REVOKED'):
                self.d.command(dict(action=action,id=j['id']),self.other)
        link = self.n.contacts[self.phone]
        for field, val in [('mine316',False),('webRead311',False),('scope34',{'limit':True}),
                           ('library392','read'),('hidden392',[self.c['id']])]:
            with self.subTest(field=field),patch.dict(link.saved(),{field:val}):
                self.assertFalse(self.d.listing(self.phone)['jobs'])
                self.assertIn('note318',self.decide(peer=self.phone))
                self.assertIsNone(self.auto.active(self.jobs.rows[j['id']]))
        with patch.dict(self.n.operator317.cfg,share=False):
            self.assertFalse(self.d.listing(self.phone)['rules'])
        with patch.dict(self.r,noRead316=[self.phone]):
            self.assertFalse(self.d.listing(self.phone)['rules'])
        with patch.dict(link.edge.access,{self.c['id']:'read'}):
            self.assertFalse(self.d.listing(self.phone)['rules'])
        link.edge.version = uid()
        with self.assertRaisesRegex(Problem,'REVOKED'):
            self.d.tick(j)
        self.assertIsNone(self.auto.active(self.jobs.rows[j['id']]))

    def hook(self, topic, turn):
        return self.n.bridge.event(dict(provider='codex',origin='fixture',topic=topic,
            cwd=self.c['cwd'],tid=self.c['native'],turn=turn))

    def test_busy_wait_and_live_acceptance(self):
        turn = uid()
        self.hook('UserPromptSubmit', turn)
        signal = self.n.bridge.find(self.c)
        j = self.start()
        rule = self.d.rules[self.rule['id']]
        with patch.dict(rule,live=False):
            self.d.tick(j)
            self.assertFalse(self.n.orders or signal['items'])
        self.d.tick(j)
        self.d.tick(j)
        self.assertEqual(j['phase'],'waiting')
        self.assertEqual(len(signal['items']),1)
        self.assertFalse(self.hook('PostToolUse',uid()))
        self.assertEqual(j['phase'],'waiting')
        result = self.hook('PostToolUse',turn)
        self.assertIn(j['id'],result['hookSpecificOutput']['additionalContext'])
        self.assertEqual(j['phase'],'export')
        self.export(j)
        self.d.tick(j)
        self.web_review(j['id'])
        self.post(j['id'])
        self.receive(j['id'])
        self.d.tick(j)
        self.assertEqual(j['phase'],'return')
        self.assertEqual(len(signal['items']),1)
        self.d.command(dict(action='cancel',id=j['id']))
        self.assertFalse(self.hook('PostToolUse',turn))
        self.assertFalse(self.n.orders)
        self.assertEqual(j['phase'],'cancel')

    def test_end_of_step_acceptance_does_not_cancel_other_inputs(self):
        turn = uid()
        self.hook('UserPromptSubmit',turn)
        j = self.start()
        self.d.tick(j)
        bridge = self.n.bridge
        bridge.push(self.c,'steer','ordinary instruction',bridge.find(self.c)['run'],lambda:None)
        self.d.command(dict(action='remove',id=j['rule']))
        result = self.hook('PostToolUse',turn)['hookSpecificOutput']['additionalContext']
        self.assertIn('ordinary instruction',result)
        self.assertNotIn(j['id'],result)
        self.assertEqual(j['phase'],'cancel')
        self.assertFalse(self.jobs.rows)

    def test_failed_checkpoint_retries_only_the_unaccepted_order(self):
        turn = uid()
        self.hook('UserPromptSubmit',turn)
        j = self.start()
        self.d.tick(j)
        bridge = self.n.bridge
        bridge.push(self.c,'steer','ordinary instruction',bridge.find(self.c)['run'],lambda:None)
        with patch.object(self.n,'save',side_effect=OSError('fixture disk error')):
            result = self.hook('PostToolUse',turn)['hookSpecificOutput']['additionalContext']
        self.assertIn('ordinary instruction',result)
        self.assertNotIn(j['id'],result)
        self.assertEqual(j['phase'],'waiting')
        self.d.tick(j)
        content = self.hook('PostToolUse',turn)['hookSpecificOutput']['additionalContext']
        self.assertIn(j['id'],content)
        self.assertNotIn('ordinary instruction',content)
        self.assertEqual(j['phase'],'export')
        self.assertFalse(self.hook('PostToolUse',turn))

    def test_unsaved_rule_or_job_is_not_authority(self):
        with patch.object(self.n,'save',side_effect=OSError('fixture disk error')):
            with self.assertRaises(OSError):
                self.grant(cid=self.c2['id'],route=self.r2['id'],alias='second')
            with self.assertRaises(OSError):
                self.start()
        self.assertEqual(list(self.d.rules),[self.rule['id']])
        self.assertFalse(self.d.jobs or self.n.orders)
        self.assertNotIn('dispatch318',self.decide(
            text='把second交给ChatGPT审，交回Codex继续做',
            plan=self.plan(target='second',partner='ChatGPT')))

    def test_restart_recovers_lost_ack_without_second_send(self):
        nonce = uid()
        j = self.start(nonce=nonce)
        key = j['id']
        with patch.object(self.d,'change',side_effect=RuntimeError('simulated interruption')):
            with self.assertRaises(RuntimeError):
                self.d.tick(j)
        j = self.restart(j)
        self.d.tick(j)
        self.assertEqual(len(self.n.orders),1)
        self.export(j)
        self.d.tick(j)
        self.web_review(key)
        self.browser(key,'lease',baseline=self.baseline)
        j = self.restart(j)
        self.assertIs(self.start(nonce=nonce),j)
        self.d.tick(j)
        self.assertEqual(j['phase'],'receipt')
        with self.assertRaisesRegex(Problem,'STALE'):
            self.browser(key,'lease',baseline=self.baseline)
        with patch.object(dispatch318,'filed',side_effect=RuntimeError('before filing')):
            with self.assertRaises(RuntimeError):
                self.receive(key)
        j = self.restart(j)
        self.d.tick(j)
        self.assertTrue(self.jobs.rows[key]['filed'])
        self.assertEqual(j['phase'],'following')
        j = self.restart(j)
        self.d.tick(j)
        self.assertEqual(len(self.n.orders),2)
        self.assertEqual(len(self.jobs.rows),1)

    def test_mismatched_browser_and_unread_files(self):
        j = self.ready()
        key = j['id']
        self.post(key)
        for fields,code in [(dict(profile=self.r2['profile']),'REVOKED'),
                            (dict(url=self.r2['url']),'WRONG_WEB'),(dict(baseline='b'*64),'STALE')]:
            with self.subTest(args=fields), self.assertRaisesRegex(Problem,code):
                self.browser(key,'complete',**{'baseline':self.baseline,'text':'wrong',**fields})
        self.receive(key,'I have not read the attachments')
        nxt = self.jobs.rows[key]['next397']
        self.assertTrue(self.jobs.rows[nxt]['recheck399'])
        self.post(nxt)
        with self.assertRaisesRegex(Problem,'REVIEW_UNREAD399'):
            self.receive(nxt,'【材料不全】')
        self.assertFalse(j.get('checked'))
        self.assertEqual(len(self.n.orders),1)

    def test_changed_binding_and_modified_review(self):
        j = self.ready()
        key = j['id']
        for resource, change in [(self.r,dict(profile=uid())),(self.r,dict(epoch=uid())),
                                 (self.c,dict(native=uid())),(self.c,dict(cwd=self.c2['cwd']))]:
            with self.subTest(change=change),patch.dict(resource,change):
                self.assertFalse(self.d.allowed(self.jobs.rows[key]))
                with self.assertRaises(Problem):
                    self.d.tick(j)
        self.post(key)
        self.receive(key)
        (dispatch318.location(self.n,self.c,j)/'review.md').write_text('changed',encoding='utf-8')
        with self.assertRaisesRegex(Problem,'STALE'):
            self.d.tick(j)
        self.assertEqual(len(self.n.orders),1)

    def test_no_switch_to_newer_turn_before_export(self):
        j = self.start()
        self.c['rev'] += 1
        with self.assertRaisesRegex(Problem,'STALE'):
            self.d.tick(j)
        self.d.cancel(j)
        self.hook('UserPromptSubmit',uid())
        active = self.start()
        self.hook('UserPromptSubmit',uid())
        with self.assertRaisesRegex(Problem,'STALE'):
            self.d.tick(active)
        self.assertFalse(self.n.orders or self.n.bridge.find(self.c)['items'])

    def test_new_native_owner_after_request_is_not_the_source_turn(self):
        j = self.start()
        self.n.locks[self.c['id']] = uid()
        with self.assertRaisesRegex(Problem,'STALE'):
            self.d.tick(j)
        self.assertFalse(self.n.orders)

    def test_prompt_pending_and_interrupted_do_not_start_a_new_turn(self):
        self.c['async395'] = {'waiting':True}
        j = self.start()
        self.d.tick(j)
        self.assertEqual(j['phase'],'waiting')
        self.assertFalse(self.n.orders)
        self.c.pop('async395')
        self.c['interrupted'] = True
        with self.assertRaisesRegex(Problem,'NATIVE_STOP397'):
            self.d.tick(j)
        self.assertFalse(self.n.orders)

    def test_slow_research_does_not_timeout_or_reissue(self):
        j = self.start()
        self.d.tick(j)
        j['at'] -= 7200
        self.d.tick(j)
        self.d.tick(j)
        self.assertEqual(j['phase'],'export')
        self.assertFalse(self.d.public(j)['done'])
        self.assertEqual(len(self.n.orders),1)
        self.export(j)
        self.d.tick(j)
        self.assertIn(j['id'],self.jobs.rows)

    def test_cannot_deliver_stale_rows_or_nonfinal_receipts(self):
        j = self.ready()
        row = self.jobs.rows[j['id']]
        self.assertTrue(self.d.allowed(row))
        self.assertFalse(self.d.allowed(dict(row)))
        for change in [dict(auto=self.r2['id']), dict(profile34=uid()), dict(epoch34=uid()),
                       dict(site=self.r2['site']), dict(url=self.r2['url'])]:
            with self.subTest(change=change), patch.dict(row,change):
                self.assertFalse(self.d.allowed(row))
        for change in [dict(dispatch318=False),dict(chat=self.c2['id']),
                       dict(native=self.c2['native']),dict(cwd=self.c2['cwd'])]:
            with self.subTest(change=change), patch.dict(row['review397'],change):
                self.assertFalse(self.d.allowed(row))
        with patch.dict(row,source='browser34',phase='received',checked399=True):
            for change in [dict(source='manual'),dict(phase='waiting'),dict(checked399=False),
                           dict(batch399={'index':1}),dict(next397=uid()),dict(evidence399=None)]:
                with self.subTest(change=change), patch.dict(row,change):
                    with self.assertRaisesRegex(Problem,'MISSING_PROOF'):
                        dispatch318.deliver(self.auto,row,'wrong origin')
        self.assertFalse((dispatch318.location(self.n,self.c,j)/'review.md').exists())
        self.assertFalse(j.get('checked'))

    def test_recheck_can_finish_only_once(self):
        j = self.ready()
        self.post(j['id'])
        self.receive(j['id'],'No evidence yet')
        key = self.jobs.rows[j['id']]['next397']
        self.post(key)
        self.d.tick(j)
        self.assertEqual(j['phase'],'waitingWeb')
        self.receive(key)
        self.assertEqual(j['row'],key)
        self.web_review(key)
        self.d.tick(j)
        self.d.tick(j)
        self.assertEqual(len(self.n.orders),2)
        self.assertEqual(len(self.jobs.rows),2)
        self.assertTrue(all(row['filed'] for row in self.jobs.rows.values()))

    def test_missing_manifest_file_and_invalid_manifest_stay_local(self):
        j = self.start()
        self.d.tick(j)
        self.d.tick(j)
        self.assertEqual(j['phase'],'export')
        root = self.export(j)
        for name, code in [('missing.csv','REVIEW_MISSING399'),('../other.md','REVIEW_PATH399'),
                           ('report.md','REVIEW_LIST399')]:
            with self.subTest(name=name):
                (root/evidence399.MANIFEST).write_bytes(encode(dict(
                    report='report.md', files=['report.md',name])))
                with self.assertRaisesRegex(Problem,code):
                    self.d.tick(j)
        self.assertFalse(self.jobs.rows)
        self.assertEqual(len(self.n.orders),1)

    def test_unpublished_operator_commands_are_rejected(self):
        request = dict(id=uid(), url=self.r['url'], files=[], prompt='sample',
                       route396=self.r['id'], epoch396=self.r['epoch'], cmd='submit')
        for field in ('_dispatch318','_next397'):
            with self.subTest(field=field), self.assertRaisesRegex(Problem,'INVALID'):
                self.jobs.call({**request,field:True})
        self.assertFalse(self.jobs.rows)
