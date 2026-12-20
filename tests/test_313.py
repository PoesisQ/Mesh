"""No billable calls in this suite. See mail313 and ui313 for live tests."""
import asyncio,tempfile,unittest,json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from fabric import Node
from dsh312 import Manager
from native import Problem
from usage313 import estimate,limits
class LimitTests(unittest.TestCase):
    def test_price(self):
        model=dict(model='deepseek-v4-flash',provider='deepseek-official')
        bag=dict(uncachedInputTokens=1000000,cacheReadTokens=2000000,outputTokens=500000)
        v=estimate(bag,model)
        self.assertEqual((3.04,6.08),(v['low'],v['high']))
        self.assertIsNone(estimate(bag,dict(model='else')))
        self.assertIsNone(estimate({},model))
    def test_windows(self):
        row=dict(limitId='codex',primary=dict(usedPercent=23,windowDurationMins=300,resetsAt=100),
                 secondary=dict(usedPercent=13,windowDurationMins=10080,resetsAt=202))
        out=limits(dict(rateLimits=row,accountId="NEVER_OUT",rateLimitsByLimitId=dict(codex=row)))
        self.assertEqual([77,87],[a['left'] for a in out['rows']])
        self.assertNotIn('NEVER_OUT',json.dumps(out))
class RoundTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.n=Node(Path(self.temp.name))
        self.m=Manager(self.n,lambda:{'test':('test',[],Path.home())})
        self.s=self.m.runs313
        self.p=dict(mode='run313',source='test',sid='abc',requestId='unique',text='hello',cycles=1)
        self.r=[]
        async def call(v,mode,**fields):
            if mode=='read':return dict(running=False,rows=self.r.copy())
            if mode=='models':return dict(current={})
            if mode=='prompt':
                self.r.extend([dict(role='user',text=fields['text'],seq=len(self.r)+1),dict(role='assistant',text='answer',seq=len(self.r)+2)])
                return dict(accepted=True)
            raise AssertionError(mode)
        self.s.call=call
    async def asyncTearDown(self):
        await self.m.close();self.temp.cleanup()
    async def test_same_id(self):
        await self.m.command(self.p)
        await self.m.command(self.p)
        await self.s.tasks['unique']
        self.assertEqual(self.s.rows['unique']['state'],'done')
        self.assertEqual(len(self.r),4)
        m=Manager(self.n,self.m.discovery)
        await m.command(self.p)
        self.assertFalse(m.runs313.tasks)
        with self.assertRaisesRegex(Problem,'DUPLICATE'):await m.command(dict(self.p,text='other'))
        await m.close()
    async def test_stop_before_charge(self):
        await self.m.command(self.p)
        await self.m.command(dict(mode='stop313',run='unique'))
        self.assertEqual(self.s.rows['unique']['state'],'stopped')
        self.assertFalse(self.r)
    async def test_uncertain(self):
        self.s.rows['lost']=dict(id='lost',state='sending')
        self.s.recover()
        self.assertEqual(self.s.rows['lost']['state'],'check')
        self.assertFalse(self.s.tasks)
    async def test_ownership(self):
        await self.m.command(self.p)
        with self.assertRaisesRegex(Problem,'BUSY'):await self.m.command(dict(self.p,requestId='other'))
        with self.assertRaisesRegex(Problem,'NOT_FOUND'):
            await self.m.command(dict(mode='status313',run='unique'),link=type('Fake',(),{'pub':'different'})())
    def test_other_prompt(self):
        with self.assertRaisesRegex(Problem,'STALE'):
            self.s.tail(dict(before=3,prompt='q'),dict(rows=[dict(seq=4,role='user',text='other')]))
    async def test_paging(self):
        async def call(v,mode,**fields):
            if 'before' not in fields:return dict(rows=[dict(seq=95,role='assistant',text='result')],running=False,more=91)
            return dict(rows=[dict(seq=5,role='user',text='q')],more=None)
        self.s.call=call
        v=dict(owner='',inflight=True,before=3,prompt='q',state='thinking')
        self.assertEqual(self.s.tail(v,await self.s.read(v))[0]['text'],'result')
