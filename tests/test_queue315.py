"""Real encrypted job journal. No request to a live service."""
from pathlib import Path
import tempfile,unittest,sys
from main import Node
from native import Problem
from automation34 import Automation
from webjobs import Jobs
from wire import uid,now
def setUpModule():
    Path(".runtime").mkdir(exist_ok=True)


class Queue315(unittest.TestCase):
 def setUp(self):
  folder=tempfile.TemporaryDirectory(dir='.runtime',ignore_cleanup_errors=True)
  self.addCleanup(folder.cleanup)
  self.n=Node(Path(folder.name).resolve());self.j=Jobs(self.n);self.a=Automation(self.j)
  self.url='https://gemini.google.com/app/test315-a'
  self.other='https://gemini.google.com/app/test315-b'
  self.p=uid()
  for url in (self.url,self.other):
   self.a.bind(dict(url=url,profile=self.p))
   r=next(r for r in self.a.routes.values() if r['url']==url)
   self.a.command(dict(cmd='save',id=r['id'],cwd=str(self.n.root),agents396=[]))
 def add(self,url=None):
  return self.j.submit(dict(url=url or self.url,prompt=uid(),files=[]))['id']
 def poll(self,*busy):
  return self.a.browser(dict(profile=self.p,cmd='poll',build=31500,busy=list(busy),sites311=['Gemini']))
 def mark(self,k,phase,**kw):
  self.j.change(self.j.rows[k],phase,**kw)
 def test_draft_error_does_not_own_route(self):
  a=self.add();b=self.add();self.mark(a,'ready',problem='PAUSED')
  self.assertEqual(self.poll()['id'],b)
 def test_order_and_isolation(self):
  a=self.add();b=self.add();c=self.add(self.other)
  self.mark(a,'waiting',baseline='c'*64)
  self.assertEqual(self.j.call({'cmd':'status','id':b})['queue315']['blocker'],a)
  self.assertEqual(self.poll(a)['id'],c)
  self.assertIsNone(self.poll(a,c))
  self.mark(a,'waiting',problem='官网没有回复')
  self.assertEqual(self.poll(c)['id'],b)
  self.assertEqual(self.j.rows[a]['phase'],'waiting')
 def test_restart_posted_first(self):
  a,b=self.add(),self.add();self.mark(b,'sending',baseline='b'*64,lease=uid())
  self.j=Jobs(self.n);self.a=Automation(self.j)
  job=self.poll();self.assertEqual((job['id'],job['phase']),(b,'unknown'))
  with self.assertRaises(Problem):
   self.a.browser(dict(profile=self.p,cmd='lease',id=a,url=self.url,rev=self.j.rows[a]['rev'],baseline='f'*64))
 def test_read_and_wait(self):
  a=self.add();self.mark(a,'waiting',baseline='c'*64)
  self.poll(a)
  self.a.reader311.enqueue(self.p,'Gemini','index','')
  self.assertEqual(self.poll(a)['op'],'read311')
 def test_timeout_not_resend(self):
  a=self.add();self.mark(a,'waiting',baseline='c'*64,created=now()-36000)
  self.assertEqual(self.poll()['phase'],'waiting')
  self.assertEqual(self.poll()['id'],a)
  self.assertEqual(self.j.rows[a]['phase'],'waiting')
 def test_lost_poll_fair(self):
  a=self.add();b=self.add(self.other)
  self.assertEqual({self.poll()['id'],self.poll()['id']},{a,b})
 def test_stale_tick(self):
  a=self.add()
  with self.assertRaises(Problem):
   self.a.browser(dict(profile=self.p,cmd='tick',id=a,url=self.url,rev=-1))
if __name__=='__main__':unittest.main()
