"""Offline protocol edge cases. No network, credential or real thread required."""
import sys,unittest,threading,time
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
import writer393 as queue
from native import Problem
TEXT="同一条测试消息"
ROOT=Path(__file__).resolve().parent
class RPC:
    def __init__(self):
        self.info=dict(id='demo',originator='Codex Desktop',cwd=str(ROOT),model='model',
                       reasoningEffort='high',modelProvider='openai',turns=[dict(id='previous',status='completed')])
        self.pending=[];self.adds=0;self.polls=0;self.deleted=[];self.behavior='done'
    def call(self,method,p,**kw):
        assert p['threadId']=='demo'
        if method=='thread/queue/list':return dict(data=self.pending)
        if method=='thread/queue/add':
            self.adds+=1;self.item=dict(p,id='mine')
            if self.behavior in ('pending','withdraw','duplicate'):
                self.pending=[dict(self.item,id='other',clientUserMessageId='foreign'),self.item]
                if self.behavior=='duplicate':self.pending.append(dict(self.item,id='duplicate'))
            if self.behavior in ('responseLost','withdraw'):raise Problem('TIMEOUT')
            return dict(queuedSubmission=self.item)
        if method=='thread/queue/delete':
            self.deleted.append(p['queuedSubmissionId'])
            self.pending=[v for v in self.pending if v['id']!=p['queuedSubmissionId']]
            return {}
        if method=='thread/read':return dict(thread=self.info)
        if method=='thread/turns/list':
            if not self.adds:return dict(data=[dict(id='previous',status='completed')])
            if self.pending:return dict(data=[])
            self.polls+=1
            name='foreign' if self.behavior=='wrong' else 'request'
            state='interrupted' if self.polls==1 or self.behavior=='abort' else 'completed'
            items=[dict(type='userMessage',clientId=name,content=[dict(type='text',text=TEXT)]),
                   dict(type='agentMessage',text='done',phase='final_answer')]
            return dict(data=[dict(id='actual',status=state,items=items)])
        raise AssertionError(method)

class TestQueue(unittest.TestCase):
    def setUp(self):
        self.p=RPC()
        self.c=SimpleNamespace(mode='owner',seconds=3,request393='request',activity=lambda msg:None,cancellation='')
        self.cancel=threading.Event()
    def attempt(self,expected='previous',timeout=1.5):
        return queue.dispatch(self.p,self.p.info,ROOT,TEXT,'model','high',False,'openai',
                              self.c,self.cancel,None,expected,pickup_seconds=timeout)
    def test_exact(self):
        for b in ['done','responseLost']:
            self.setUp();self.p.behavior=b
            answer=self.attempt()
            self.assertEqual(answer['text'],'done');self.assertEqual(self.p.adds,1)
            self.assertEqual(self.p.polls,2);self.assertEqual(answer['proof'],'desktop-queue-client-id')
    def test_no_second_user(self):
        self.p.behavior='wrong'
        with self.assertRaisesRegex(Problem,'UNCONFIRMED'):self.attempt(timeout=0)
        self.assertEqual(self.p.adds,1);self.assertFalse(self.p.deleted)
    def test_expire_or_revoke_before_send(self):
        self.c.deadline37=time.time()-1
        with self.assertRaisesRegex(Problem,'EXPIRED'):self.attempt()
        self.c.deadline37=time.time()+2;self.cancel.set()
        with self.assertRaisesRegex(Problem,'STOPPED'):self.attempt()
        self.assertEqual(self.p.adds,0)
    def test_retract_only_own_item(self):
        for b in ['pending','withdraw']:
            self.setUp();self.p.behavior=b
            with self.assertRaisesRegex(Problem,'TIMEOUT'):self.attempt(timeout=0)
            self.assertEqual(self.p.adds,1);self.assertEqual(self.p.deleted,['mine'])
            self.assertEqual(self.p.pending[0]['id'],'other')
            self.assertEqual(self.c.cancellation,'confirmed')
    def test_ambiguous_ticket(self):
        self.p.behavior='duplicate'
        with self.assertRaisesRegex(Problem,'UNCONFIRMED'):self.attempt(timeout=0)
        self.assertEqual(self.p.adds,1);self.assertFalse(self.p.deleted)
    def test_lifecycle_abort(self):
        self.p.behavior='abort'
        with patch.object(queue.ownership37,'source',return_value=Path('test')),patch.object(queue.ownership37.TurnMarker,'read',return_value=('turn_aborted','actual')):
            with self.assertRaisesRegex(Problem,'STOPPED'):self.attempt()
        self.assertEqual(self.c.cancellation,'confirmed');self.assertEqual(self.p.adds,1)
    def test_no_model_or_project_change(self):
        for k,v in [('model','other'),('reasoningEffort','low'),('cwd',str(ROOT.parent)),('modelProvider','another'),('originator','terminal')]:
            self.setUp();self.p.info[k]=v
            self.assertIsNone(self.attempt());self.assertEqual(self.p.adds,0)
        self.setUp();self.c.mode='project';self.assertIsNone(self.attempt())
        self.c.mode='owner';self.p.pending=[dict(id='other')];self.assertIsNone(self.attempt())
        self.assertEqual(self.p.adds,0)
    def test_stale(self):
        with self.assertRaisesRegex(Problem,'STALE'):self.attempt(expected='next')
        self.assertEqual(self.p.adds,0)
if __name__=='__main__':unittest.main()
