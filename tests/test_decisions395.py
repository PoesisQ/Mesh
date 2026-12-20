"""Run offline. An answer is scoped to a native pipe, task, question, and permitted device."""
import unittest,threading
from types import SimpleNamespace as Obj
from concurrent.futures import ThreadPoolExecutor
import decisions395 as d
from native import Problem
class Requests(unittest.TestCase):
 def setUp(self):
  self.stop=threading.Event()
  self.ctl=Obj(is_set=self.stop.is_set,closed=False,c={},turn='turn',thread='test',notify=lambda:None,mode='ask')
  self.q=d.Inbox(self.ctl);self.sent=[]
  self.p=Obj(send=self.sent.append)
  self.raw=dict(threadId='test',turnId='turn',questions=[dict(id='a',question='选色'),dict(id='b',question='开场')])
 def ask(self):
  self.q.add(self.p,dict(id=5,method=d.INPUT,params=self.raw))
  return self.q.waiting()['id']
 def test_concurrent(self):
  key=self.ask()
  def submit(i):
   try:return self.q.answer(dict(key=key,answers=['月白',str(i)]))
   except Problem as e:
    self.assertEqual(str(e),'STALE')
    return False
  with ThreadPoolExecutor(6)as t:self.assertEqual(sum(t.map(submit,range(10))),1)
  self.q.flush(Obj(send=self.sent.append));self.assertFalse(self.sent)
  self.q.flush(self.p);self.q.flush(self.p)
  self.assertEqual(len(self.sent),1)
  self.assertEqual(self.sent[0]['result']['answers']['a']['answers'],['月白'])
  self.assertIsNone(self.q.waiting())
 def test_validation(self):
  key=self.ask()
  for bad in [[],['x'],['x',' '],['x',True]]:
   with self.assertRaises(Problem):self.q.answer(dict(key=key,answers=bad))
  self.q.resolved(self.p,dict(requestId=5))
  with self.assertRaises(Problem):self.q.answer(dict(key=key,skip=True))
  self.assertFalse(self.sent)
 def test_cancel(self):
  self.q.answer(dict(key=self.ask(),skip=True));self.stop.set();self.q.flush(self.p)
  self.assertFalse(self.sent)
 def test_wrong_target(self):
  for k in ['threadId','turnId']:
   self.assertFalse(self.q.add(self.p,dict(id=2,method=d.EXEC,params={k:'other'})))
  self.assertFalse(self.sent);self.assertFalse(self.q.waiting())
 def test_grants(self):
  state=dict(library392='control')
  e=Obj(access={'id':'write'},chats={'id':dict(provider='codex')},services=['codex'],link=Obj(ready=True,permitted=lambda:True,saved=lambda:state))
  self.assertTrue(d.enabled(e,'id'))
  for perm in ['read','shared','']:
   state.update(library392=perm);self.assertFalse(d.enabled(e,'id'))
  state.update(library392='control',hidden392=['id']);self.assertFalse(d.enabled(e,'id'))
  state.pop('hidden392');e.link.ready=False;self.assertFalse(d.enabled(e,'id'))
  e.link.ready=True;e.link.permitted=lambda:False;self.assertFalse(d.enabled(e,'id'))
 def test_approval(self):
  for op in [d.EXEC,d.FILE]:
   self.assertEqual(d.result(op,{},dict(allow=False)),dict(decision='decline'))
   self.assertEqual(d.result(op,{},dict(allow=True)),dict(decision='accept'))
  p=dict(permissions=dict(network=dict(enabled=True)))
  self.assertEqual(d.result(d.PERM,p,dict(allow=True)),dict(permissions=p['permissions'],scope='turn'))
  self.assertFalse(d.result(d.PERM,p,dict(allow=False))['permissions'])
  with self.assertRaises(Problem):d.result(d.EXEC,{},dict(allow='yes'))
 def test_acp(self):
  p=dict(options=[dict(kind='allow_once',optionId='test-yes'),dict(kind='reject_once',optionId='test-no')])
  self.assertEqual(d.result(d.ACP,p,dict(option='test-no'))['outcome']['optionId'],'test-no')
  with self.assertRaises(Problem):d.result(d.ACP,p,dict(option='other-session'))
 def test_owner(self):
  self.ctl.mode='owner'
  self.q.add(self.p,dict(id=1,method=d.FILE,params={}))
  self.assertEqual(self.sent[0]['result']['decision'],'accept')
  self.assertTrue(self.ask());self.assertEqual(len(self.sent),1)
 def test_structured(self):
  m=dict(type='agentMessage',questions=[dict(title='配色',options=['白','蓝'])])
  a=d.questions395('x','y',[m,m])
  self.assertEqual(len(a['questions']),1)
  self.assertNotEqual(a['id'],d.questions395('x','z',[m])['id'])
  self.assertNotEqual(a['id'],d.questions395('other','y',[m])['id'])
  self.assertIsNone(d.questions395('x','y',[dict(type='agentMessage',text='1.白 2.蓝')]))
  self.assertIn('蓝',d.message395(a,dict(answers=['蓝'])))
  c={'answered395':a['id']}
  self.assertFalse(d.sync395(c,a));self.assertIsNone(c.get('async395'))
 def test_form(self):
  p=dict(requestedSchema=dict(properties=dict(k=dict(type='integer',maximum=4),ok=dict(type='boolean')),required=['k','ok']))
  self.assertEqual(d.result(d.MCP,p,dict(answers=['3','False'],allow=True))['content'],dict(k=3,ok=False))
  with self.assertRaises(Problem):d.result(d.MCP,p,dict(answers=['5','True'],allow=True))
if __name__=='__main__':unittest.main()
