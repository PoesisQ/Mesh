"""Synthetic adapters exercise the production journal, recovery and browser protocol."""
import asyncio
import itertools
import json
import re
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import evidence399
import main
import team_intent320 as intent
import team_material320 as material
import teams320
from fabric import Node
from native import Problem
from wire import encode, sha, uid, now


class Decisions(unittest.TestCase):
    def parse(self,text):
        return intent.parse(text,[dict(host='',name='我的电脑'),dict(host='other',name='wing')],
                            [dict(id='crew',alias='湖光')],[dict(id='legacy',alias='tradi',site='Gemini',cid='one',route='two')])

    def test_literals(self):
        got=self.parse('让本机 Codex、wing 上的 Antigravity、DSH、Gemini 和 ChatGPT 一起持续评审，直到我叫停：Case-Sensitive A')
        self.assertEqual(got['total'],0)
        self.assertEqual(got['topic'],'Case-Sensitive A')
        self.assertEqual([s['host'] for s in got['seats']],['','other','','',''])
        self.assertEqual(self.parse('让五个端联审 12 轮：测试')['total'],12)
        self.assertEqual(self.parse('让我的电脑的 DSH 和 wing 上的 Codex 依次协作三轮：A')['mode'],'chain')
        self.assertEqual(self.parse('让湖光持续互评，直到我叫停')['group'],'crew')
        self.assertEqual(self.parse('让 Gemini「项目一」和 ChatGPT「方案 A」一起评审')['seats'][0]['match'],'项目一')
        self.assertEqual(self.parse('让 DSH、Gemini 一起研究全球能源路径')['topic'],'全球能源路径')
        self.assertIsNone(self.parse('让tradi和Gemini持续来回评审、研究、再评审，直到我叫停。'))
        self.assertEqual([m.get('ref') for m in self.parse('让tradi和Gemini、DSH持续互评')['seats']],['n:one','w:two',None])
        self.assertEqual(self.parse('让五个端一起评审，由DSH做主笔：资料')['seats'][0]['app'],'DSH')
        self.assertEqual(self.parse('由 wing 的 ChatGPT 牵头，五个端一起评审：材料')['seats'][0]['host'],'other')
        self.assertTrue(all(s['host']=='other' for s in self.parse('让 wing 的五个端一起评审：资料')['seats']))
        self.assertEqual(self.parse('让 Codex 和 Gemini 一起研究 GPU 的 BreakEven 模型')['topic'],'GPU 的 BreakEven 模型')
        self.assertEqual(self.parse('让 Gemini 里的「项目: A」和 Codex 一起互审，直到我叫停')['total'],0)
        self.assertEqual(self.parse('DSH 和 Antigravity 互评 4 轮：A/B')['total'],4)

    def test_not_orders(self):
        for phrase in ['能不能让五个端合作：案例','如果让 DSH 和 Codex 一起评审：测试','不要让湖光继续评审','请翻译“让DSH和Gemini协作”',
                       '这五个端一起研究吗','不让 Codex 和 Antigravity 评审：内容','停止tradi的持续评审吗？',
                       '让 Codex 和 DSH 持续研究两轮：矛盾','让陌生设备的DSH和Codex联审：测试','让 A 与 B 协作']:
            with self.subTest(phrase=phrase):
                try:plan=self.parse(phrase)
                except Problem:continue
                self.assertNotIn((plan or {}).get('kind'),('run','stop'))

    def test_one_sentence_subject_lead_and_order(self):
        plan=self.parse('让 Codex 负责研究，另外四个端一起审，直到我叫停：方案')
        self.assertEqual((len(plan['seats']),plan['total']),(5,0))
        plan=self.parse('让 DSH 和 wing 的 Gemini 互评，主笔是 Gemini：话题')
        self.assertEqual((plan['seats'][0]['host'],plan['seats'][0]['app']),('other','Gemini'))
        plan=self.parse('让 ChatGPT 评审 Gemini「首稿」的成果：核对进度')
        self.assertEqual((plan['seats'][0]['app'],plan['seats'][0]['match']),('Gemini','首稿'))
        self.assertEqual(self.parse('让 Codex 和 DSH 审三轮：测试')['total'],3)
        plan=self.parse('让五个端一起研究一下 AI 风险并持续互评，直到我叫停')
        self.assertEqual((plan['topic'],plan['total']),('AI 风险',0))
        plan=self.parse('让本机 Codex 和 wing 的 Codex 互相评审三轮，研究 A、B 的关系')
        self.assertEqual(plan['topic'],'A、B 的关系')
        self.assertEqual([s['host'] for s in plan['seats']],['','other'])
        with self.assertRaisesRegex(Problem,'TEAM_ORDER'):
            self.parse('让本机 Codex 和 wing 的 Codex 互评，主笔是 Codex：A')
        plan=self.parse('让 Codex「抽样复查」带上实际文件，和 Gemini、DSH 一起评审一轮：交付报告与原表')
        self.assertTrue(plan['files'])
        self.assertEqual(plan['seats'][0]['match'],'抽样复查')
        self.assertFalse(self.parse('让 DSH 和 Gemini 互评：原件和副本如何区分')['files'])

    def test_user_guide_examples(self):
        guide=(Path(__file__).resolve().parents[1]/'docs'/'协作组.md').read_text('utf-8')
        examples=re.findall(r'^\| [^|]+ \| ((?:让|停止|看看)[^|。]+) \|$',guide,re.M)
        self.assertGreaterEqual(len(examples),8)
        for phrase in examples:
            with self.subTest(phrase=phrase):
                x=self.parse(phrase.replace('书房电脑','wing').replace('月报组','湖光'))
                self.assertIn(x.get('kind'),('run','stop','list'))


class DSH:
    def __init__(self,owner):
        self.owner=owner
        self.cache={'linux':('local',)}
        self.rows={}
        self.waiting=False
        self.runs313=type('Runs',(),{'rows':{}})()

    async def command(self,q,*args):
        op=q['mode']
        if op=='sources':return dict(sources=[dict(key='linux',label='local')])
        if op=='list':return dict(items=[dict(id=k,title='DSH '+k[:4],cwd='project') for k in self.rows])
        if op=='create':
            k=uid()
            self.rows[k]=[]
            return dict(sessionId=k)
        rows=self.rows[q['sid']]
        if op=='read':return dict(rows=rows,running=self.waiting)
        if op=='prompt':
            answer=self.owner.reply('DSH',q['text'])
            rows.append(dict(role='user',text=q['text'],seq=len(rows)+1))
            rows.append(dict(role='assistant',text=answer,seq=len(rows)+1))
            return True
        if op=='chunk':return True
        raise AssertionError(op)


class Teams(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.events=[]
        self.n=Node(Path(self.tmp.name),lab=True,engine=self.engine)
        self.server=main.Server(self.n)
        self.n.engines={p:[dict(id='test',efforts=[])] for p in ('codex','agy')}
        self.n.dsh312=DSH(self)
        self.reset()
        for site,home in [('Gemini','https://gemini.google.com/app'),('ChatGPT','https://chatgpt.com')]:
            key=uid()
            self.server.auto.bind(dict(profile=key,title=site,url=home))
            self.server.auto.builds[key]=31900

    def reset(self):
        self.t=self.n.teams320=teams320.Teams(self.n)
        self.t.worker.started=0

    async def asyncTearDown(self):
        await self.n.shutdown()

    def engine(self,p,root,text,model,effort,native,cancel,entered):
        dest=re.search(r'\.fam/review/[0-9a-f]+/r0',text)
        if dest:
            folder=root/dest.group()
            folder.mkdir(exist_ok=True,parents=True)
            (folder/'draft.md').write_bytes(b'my original report')
            (folder/'sum.csv').write_bytes(b'total\n47.8\n')
            (folder/'private.txt').write_text('unlisted')
            (folder/evidence399.MANIFEST).write_bytes(encode(dict(report='draft.md',focus=['sum.csv'],files=['draft.md','sum.csv'])))
        return dict(thread=native or uid(),model=model,text=self.reply('Codex' if p=='codex' else 'Antigravity',text))

    def reply(self,app,text):
        answer='ANSWER-'+app+'-'+str(len(self.events))
        self.events.append((app,text,answer))
        return answer

    async def ask(self,text,nonce=None):
        with patch('pilot317.post',side_effect=AssertionError('unexpected GPT fallback')):
            out=await self.n.operator317.command(dict(cmd='plan',text=text,nonce=nonce or uid()))
        self.assertEqual(out['tokens'],0)
        return out['team320']

    async def begin(self,text,**kw):
        out=await self.ask(text,**kw)
        self.assertIn('job',out)
        return self.t.jobs[out['job']['id']]

    async def test_list_reopens_newest_first_and_keeps_older_results(self):
        j=await self.begin('让 Codex、Antigravity 互评一轮：三个取样点')
        for i in range(43):
            k=('%032x' % (1000-i))
            self.t.jobs[k]=dict(j,id=k,at=500+i,state='done')
        self.t.save()
        self.reset()
        first=await self.t.command(dict(action='list'))
        second=await self.t.command(dict(action='list',page=1))
        self.assertTrue(first['more'])
        self.assertFalse(second['more'])
        for page in (first,second):
            self.assertEqual(page['jobs'][0]['id'],j['id'])
        self.assertEqual([it['at'] for it in first['jobs'][1:]+second['jobs'][1:]],list(range(542,499,-1)))
        with self.assertRaisesRegex(Problem,'INVALID'):
            await self.t.command(dict(action='list',page=-1))

    def web(self,skip='',bad=False):
        auto=self.server.auto
        jobs=self.server.jobs
        for row in list(jobs.rows.values()):
            k=row['id']
            if row['phase']!='ready' or row['site']==skip:continue
            def send(cmd,**kw):
                current=jobs.rows[k]
                return auto.browser(dict(cmd=cmd,id=k,profile=current['profile34'],url=current['url'],rev=current['rev'],**kw))
            baseline=uid()+uid()
            lease=send('lease',baseline=baseline)
            send('receipt',lease=lease['lease'],outcome='submitted')
            if row.get('new397'):
                url=row['url']+('/c/' if row['site']=='ChatGPT' else '/')+uid()
                send('adopt397',baseline=baseline,createdUrl=url)
            text=self.reply(row['site'],row['prompt'])
            parts=jobs.parts(row,'out')
            if parts:
                import webjobs
                raw=b'\n'.join(b for _,b in webjobs.verified(parts))
                self.assertNotIn(b'unlisted',raw)
                for mark in re.findall('本轮核对码 ([0-9a-f]+)',raw.decode()):
                    if not bad:text+=' '+mark+' 47.8'
            send('complete',baseline=baseline,text=text)

    async def walk(self,j,skip='',until=lambda j:False,bad=False):
        for i in range(60):
            await self.t.tick(j)
            if j['state'] in ('done','paused','stopped') or until(j):return
            self.web(skip,bad)
            await asyncio.sleep(.004)
        self.fail(str(j['detail'])+str(j['steps'][-1]))

    async def test_all_twenty_ordered_pairs(self):
        for a,b in itertools.permutations(intent.APPS,2):
            with self.subTest(primary=a,other=b):
                n=len(self.events)
                j=await self.begin('让'+a+'和'+b+'互评一轮：check all')
                await self.walk(j)
                self.assertEqual(j['state'],'done',j['detail'])
                turns=self.events[n:]
                self.assertEqual([x[0] for x in turns],[a,b,a])
                self.assertIn(turns[0][2],turns[1][1])
                self.assertIn(turns[1][2],turns[2][1])

    async def test_five_barrier_and_next_version(self):
        j=await self.begin('让五个端联审两轮：test')
        await self.walk(j,'Gemini',lambda j:len(self.events)>=4)
        for i in range(3):await self.t.tick(j)
        self.assertEqual(j['state'],'review')
        self.assertEqual(len(self.events),4)
        self.reset()
        j=self.t.jobs[j['id']]
        await self.walk(j)
        self.assertEqual((j['completed'],len(self.events)),(2,11),j['detail'])
        for v in self.events[1:5]:
            self.assertIn(v[2],self.events[5][1])
        for v in self.events[6:10]:
            self.assertIn(self.events[5][2],v[1])
        self.assertEqual(len(self.n.chats),2)
        self.assertEqual(len(self.n.dsh312.rows),1)
        self.assertEqual(len({r['url'] for r in self.server.jobs.rows.values()}),2)

    async def test_new_tab_delay_recheck_and_resume_never_grant_another_click(self):
        j=await self.begin('让 ChatGPT 和 Codex 联审：延迟导航')
        await self.t.tick(j)
        jobs=self.server.jobs
        auto=self.server.auto
        r=next(iter(jobs.rows.values()))
        def send(cmd,**kw):
            nonlocal r
            try:return auto.browser(dict(cmd=cmd,id=r['id'],profile=r['profile34'],url=r['url'],rev=r['rev'],**kw))
            finally:r=jobs.rows[r['id']]
        baseline=uid()+uid()
        lease=send('lease',baseline=baseline)['lease']
        send('receipt',outcome='unknown',lease=lease)
        for i in range(3):
            send('error',error='当前页面与新建对话的账号不一致，没有再次发送。')
            await self.t.tick(j)
            self.assertEqual(j['state'],'draft')
            self.assertIsNone(auto.next315(r['profile34'],set()))
            with patch('automation34.now',return_value=r['retryAt319']+1):
                self.assertIs(auto.next315(r['profile34'],set()),r)
            with self.assertRaisesRegex(Problem,'STALE'):
                send('lease',baseline=baseline)
        send('error',error='新对话地址尚未稳定，稍后只核对原标签。')
        await self.t.tick(j)
        self.assertEqual(j['state'],'paused')
        self.reset()
        j=self.t.jobs[j['id']]
        await self.t.command(dict(action='resume',id=j['id']))
        await self.t.tick(j)
        r=jobs.rows[r['id']]
        self.assertEqual((r['phase'],r['baseline'],r['problem']),('unknown',baseline,'SEND_UNKNOWN'))
        with self.assertRaisesRegex(Problem,'WRONG_WEB'):
            send('adopt397',baseline=baseline,createdUrl='https://gemini.google.com/app/'+uid())
        with self.assertRaisesRegex(Problem,'STALE'):
            send('lease',baseline=baseline)
        send('adopt397',baseline=baseline,createdUrl='https://chatgpt.com/c/'+uid())
        send('complete',baseline=baseline,text='原回答')
        await self.walk(j)
        self.assertEqual((j['state'],len(jobs.rows)),('done',2))
        self.assertIn('原回答',self.events[0][1])

    async def test_missing_question_preserves_original_and_retry_does_not_send(self):
        j=await self.begin('让 ChatGPT 和 Codex 联审：核对本次修订')
        await self.walk(j,until=lambda x:x['state']=='revise')
        await self.t.tick(j)
        jobs=self.server.jobs
        auto=self.server.auto
        k,=[k for k,r in jobs.rows.items() if r['phase']=='ready']
        def event(cmd,**kw):
            r=jobs.rows[k]
            return auto.browser(dict(cmd=cmd,id=k,profile=r['profile34'],url=r['url'],rev=r['rev'],**kw))
        baseline=uid()+uid()
        lease=event('lease',baseline=baseline)['lease']
        event('receipt',outcome='submitted',lease=lease)
        for _ in range(4):
            event('error',error='官网已显示提问，暂未回复。原稿已保留，继续收件不会重发。')
            await self.t.tick(j)
            self.assertEqual(j['state'],'revise')
        for i in range(2):
            event('error',error='官网还没显示本次提问。原稿已保留，继续收件不会重发。')
            await self.t.tick(j)
            self.assertEqual(j['state'],'paused' if i else 'revise')
        self.assertEqual(j['error'],'TEAM_WEB_MISSING')
        self.assertEqual(jobs.rows[k]['phase'],'unknown')
        info=await self.t.command(dict(action='detail',id=j['id']))
        st=info['steps'][0]
        self.assertTrue(st['material'])
        self.assertEqual(st['website'],jobs.rows[k]['url'])
        note=await self.t.command(dict(action='material',id=j['id'],key=st['id']))
        self.assertEqual(note['text'],jobs.rows[k]['prompt'])
        await self.t.command(dict(action='resume',id=j['id']))
        await self.t.tick(j)
        with self.assertRaisesRegex(Problem,'STALE'):
            event('lease',baseline=baseline)
        event('complete',baseline=baseline,text='修订稿')
        await self.walk(j)
        self.assertEqual((j['state'],len(jobs.rows)),('done',2))

    async def test_chain_and_resume(self):
        req='让 ChatGPT、DSH 和 Gemini 依次协作三轮：test'
        j=await self.begin(req)
        await self.walk(j,until=lambda j:len(self.events)>=2)
        self.reset()
        j=self.t.jobs[j['id']]
        await self.walk(j)
        self.assertEqual([v[0] for v in self.events],['ChatGPT']+['DSH','Gemini','ChatGPT']*3)
        self.assertIn(self.events[1][2],self.events[2][1])
        self.assertIn(self.events[1][2],self.events[3][1])
        self.assertIn(self.events[2][2],self.events[3][1])

    async def test_repeat_stop_and_replayed_ack(self):
        request='让 DSH 和 Gemini 一起持续互评，直到我叫停：A'
        nonce=uid()
        j=await self.begin(request,nonce=nonce)
        await self.walk(j,until=lambda j:j['completed']==3)
        self.assertEqual((await self.begin(request))['id'],j['id'])
        marker=uid()
        await self.ask('停止 DSH 和 Gemini 的持续协作',nonce=marker)
        self.assertEqual(j['state'],'stopped')
        self.reset()
        self.assertEqual((await self.begin(request,nonce=nonce))['state'],'stopped')
        other=await self.begin(request)
        await self.ask('停止 DSH 和 Gemini 的持续协作',nonce=marker)
        self.assertEqual(other['state'],'draft')
        self.assertEqual(len(self.t.jobs),2)

    async def test_revoke_before_browser_commit(self):
        j=await self.begin('让 Gemini 和 Codex 联审：test')
        await self.t.tick(j)
        row=next(iter(self.server.jobs.rows.values()))
        self.assertTrue(self.server.auto.lanes315(row['profile34']))
        await self.t.command(dict(action='policy',prefs=dict(self.t.prefs,web=False)))
        self.assertEqual(j['state'],'stopped')
        self.assertFalse(self.server.auto.lanes315(row['profile34']))
        self.assertEqual(self.server.jobs.rows[row['id']]['phase'],'closed')
        self.assertFalse(self.server.auto.stop)

    async def test_file_delivery(self):
        j=await self.begin('让 Codex 和 Gemini 联审实际文件：test')
        await self.walk(j)
        self.assertEqual(j['state'],'done',j['detail'])
        self.assertTrue(j['steps'][1]['verified'])
        self.assertEqual(j['steps'][0]['files'],2)

    async def test_missing_proof_is_not_success(self):
        j=await self.begin('让 Codex 和 Gemini 联审实际文件：test')
        await self.walk(j,bad=True)
        self.assertEqual(j['state'],'paused')
        self.assertEqual(j['error'],'REVIEW_UNREAD399')
        await self.t.command(dict(action='resume',id=j['id']))
        await self.walk(j)
        self.assertEqual(len(self.events),2)
        self.assertEqual(j['state'],'paused')

    async def test_new_team_does_not_claim_old_research(self):
        from dispatch318 import FINAL
        c=self.n.create('codex','已有项目','test',None)
        c['native']=uid()
        k=uid()
        self.n.dispatch318.jobs[k]=dict(id=k,rule=uid(),phase='export',cid=c['id'])
        out=await self.ask('让 Codex「已有项目」、Gemini 和 Antigravity 一起评审：test')
        self.assertEqual(out.get('code'),'TEAM_OCCUPIED')
        self.assertFalse(self.events)
        self.assertFalse(self.t.jobs)
        self.assertNotIn(self.n.dispatch318.jobs[k]['phase'],FINAL)
