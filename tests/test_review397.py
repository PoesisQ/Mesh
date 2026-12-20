import tempfile,unittest
from pathlib import Path
from unittest.mock import Mock
from main import Node
from automation34 import Automation
from webjobs import Jobs
from native import Problem
from wire import uid
import review397 as rv

def setUpModule():
    Path(".runtime").mkdir(exist_ok=True)


class Chain(unittest.TestCase):
 def setUp(self):
  folder=tempfile.TemporaryDirectory(dir='.runtime',ignore_cleanup_errors=True)
  self.addCleanup(folder.cleanup)
  self.n=Node(Path(folder.name).resolve());self.j=Jobs(self.n);self.a=Automation(self.j)
  self.n.valid_model=Mock()
  self.profile=uid()
  self.r=self.link('https://gemini.google.com/u/0/app/original0')
  self.new='https://gemini.google.com/u/0/app/abcdef397'
  self.c=self.n.create('codex','test','sample','high')
  self.c.update(native=uid(),rows=[dict(role='agent',text='value 17')])
 def call(self,cmd,**kw):
  return self.a.browser(dict(profile=self.profile,cmd=cmd,**kw))
 def link(self,url):
  self.call('bind',url=url,title='sample')
  r=next(v for v in self.a.routes.values() if v['url']==url)
  self.a.command(dict(cmd='save',id=r['id']))
  self.call('poll',busy=[],build=3970)
  return r
 def create(self,r=None,**kw):
  r=r or self.r
  return self.j.submit(dict(dict(url=r['url'],route396=r['id'],epoch396=r['epoch'],new397=True,files=[],prompt='review'),**kw))
 def loop(self,**kw):
  return self.create(review397=dict(chat=self.c['id'],instruction='do',**kw))
 def send(self,q):
  k=q['id'];url=q['url'];mark='1'*64
  p=self.call('poll',busy=[],build=3970)
  self.assertEqual(p['id'],k)
  lease=self.call('lease',id=k,url=url,baseline=mark,rev=q['rev'])
  self.call('receipt',id=k,url=url,rev=lease['rev'],lease=lease['lease'],outcome='unknown')
  return dict(id=k,url=url,rev=self.j.rows[k]['rev'],baseline=mark)
 def test_first(self):
  req=self.loop(includeLast=True)
  self.assertEqual(self.j.parts(req,'out')[0]['name'],'Agent-Result-0.md')
  m=self.send(req)
  for url in [self.r['url'],'https://gemini.google.com/u/1/app/abcde111','https://chatgpt.com/c/abcdefabcd']:
   with self.assertRaises(Problem):self.call('adopt397',createdUrl=url,**m)
  self.call('adopt397',createdUrl=self.new,**m)
  self.assertFalse(self.a.route(self.new)['agent'])
  self.assertNotEqual(self.r['url'],self.new)
  self.assertEqual(self.j.rows[m['id']]['url'],self.new)
 def test_chatgpt(self):
  r=self.link('https://chatgpt.com/c/abcd-123456789')
  req=self.create(r);self.assertEqual(req['url'],'https://chatgpt.com')
  m=self.send(req);self.call('adopt397',createdUrl='https://chatgpt.com/c/abcde-397',**m)
  self.assertEqual(self.j.rows[req['id']]['phase'],'waiting')
 def test_carbon(self):
  with self.assertRaisesRegex(Problem,'CARBON397'):self.create(model='4 Carbon',effort='high')
  self.assertEqual(len(self.j.rows),0)
  self.r['detected396']=['Carbon']
  self.assertEqual(self.create(model='Carbon')['model'],'Carbon')
 def test_chain(self):
  q=self.loop();k=q['id']
  m=self.send(q);self.call('adopt397',createdUrl=self.new,**m)
  r=self.a.route(self.new)
  self.j.receive(self.j.rows[k],dict(url=self.new,text='improve',files=[]),'browser34')
  self.n.start_local=Mock(return_value='d1')
  rv.run(self.a,self.j.rows[k],r)
  self.assertEqual(self.n.start_local.call_args.args[4],self.c['id'])
  self.n.find=Mock(return_value=dict(state='running',chat=self.c['id']))
  rv.run(self.a,self.j.rows[k],r);self.assertEqual(len(self.j.rows),1)
  self.n.find.return_value.update(state='done',answer='answer to this review')
  rv.run(self.a,self.j.rows[k],r)
  follow=self.j.rows[self.j.rows[k]['next397']]
  self.assertEqual(follow['url'],self.new)
  self.assertEqual(follow['round397'],1)
  self.assertEqual(self.j.parts(follow,'out')[0]['name'],'Revision-1.md')
  self.j.change(follow,'received',text='ok\n【评审完成】')
  rv.run(self.a,self.j.rows[follow['id']],r)
  self.assertTrue(self.j.rows[follow['id']]['filed'])
  self.assertEqual(self.n.start_local.call_count,1)
 def test_busy(self):
  cid=self.c['id'];self.n.locks[cid]='first'
  req=self.loop(includeLast=True)
  self.assertEqual(req['phase'],'after397')
  self.assertIsNone(self.call('poll',build=3970,busy=[]))
  self.n.find=Mock(return_value=dict(state='done',chat=cid,answer='latest reply'))
  rv.run(self.a,self.j.rows[req['id']],self.r)
  self.assertEqual(self.j.rows[req['id']]['phase'],'ready')
  self.assertEqual(len(self.j.rows[req['id']]['items']),1)
  self.a.command(dict(cmd='cancel',id=req['id']))
  self.assertEqual(self.call('poll',build=3970,busy=[])['op'],'stop')
  self.assertIsNone(self.call('poll',build=3970,busy=[]))
 def test_blank(self):
  for home in ['https://chatgpt.com','https://gemini.google.com/app','https://gemini.google.com/u/0/app']:
   self.call('bind',url=home,title='blank')
   r=self.a.route(home)
   self.assertTrue(r and r['newOnly397'])
   with self.assertRaisesRegex(Problem,'WEB_LINK'):
    self.j.submit(dict(url=home,route396=r['id'],epoch396=r['epoch'],prompt='do not send'))
   req=self.create(r)
   self.assertEqual(req['url'],home)
   self.assertTrue(req['new397'])
   self.a.cancel(self.j.rows[req['id']])
 def test_citations(self):
  import base64
  text='[ref](https://example.com/author) [local](D:/Notes/Private.md)\nfile:///C:/Documents/path'
  data=base64.b64decode(rv.latest(text,1)['body']).decode()
  self.assertIn('https://example.com/author',data)
  self.assertNotIn('Private.md',data)
  self.assertNotIn('Documents',data)
 def test_duplicate(self):
  first=self.loop()
  with self.assertRaisesRegex(Problem,'LOOP_BUSY397'):self.loop()
  self.assertIsNone(self.call('poll',busy=[],build=3960))
  self.assertEqual(len(self.j.rows),1)
if __name__=='__main__':unittest.main()
