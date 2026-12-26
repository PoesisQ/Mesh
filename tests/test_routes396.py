"""Isolate the dispatch boundary. Test durable per-destination progress and retries."""
import tempfile,unittest
from pathlib import Path
from unittest.mock import Mock
from main import Node
from automation34 import Automation
from webjobs import Jobs
from native import Problem
from wire import uid
def setUpModule():
    Path(".runtime").mkdir(exist_ok=True)


class RouteTests(unittest.TestCase):
 def setUp(self):
  folder=tempfile.TemporaryDirectory(dir='.runtime',ignore_cleanup_errors=True)
  self.addCleanup(folder.cleanup)
  self.n=Node(Path(folder.name).resolve());self.j=Jobs(self.n);self.auto=Automation(self.j)
  self.n.valid_model=Mock()
  self.url='https://gemini.google.com/app/check-route-396'
  self.auto.bind(dict(url=self.url,profile=uid()))
  self.r=next(iter(self.auto.routes.values()))
  self.agents=[dict(provider=p,chat='',model='sample',effort=None,instruction='review') for p in ('codex','agy')]
  self.cfg=dict(cmd='save',id=self.r['id'],cwd=str(self.n.root),agents396=self.agents)
 def test_multiple_auto(self):
  self.auto.command(self.cfg)
  req=self.j.submit(dict(url=self.url,prompt='analysis',files=[]))
  k=req['id'];self.j.change(self.j.rows[k],'waiting')
  self.j.receive(self.j.rows[k],dict(url=self.url,text='ok',files=[]),'browser34')
  self.n.start_local=Mock(side_effect=['first',Problem('BUSY'),'second'])
  self.auto.file(self.j.rows[k],self.r)
  row=self.j.rows[k]
  self.assertEqual(row['deliveries396'],{'0':'first'})
  self.assertEqual(row['deliveryErrors396'],{'1':'BUSY'})
  self.j.call(dict(cmd='retry34',id=k,rev=row['rev']))
  Jobs2=Jobs(self.n)
  Automation(Jobs2).file(Jobs2.rows[k],self.r)
  done=Jobs2.rows[k]
  self.assertEqual(done['deliveries396'],{'0':'first','1':'second'})
  self.assertTrue(done['filed'])
  self.assertEqual([v.args[0] for v in self.n.start_local.call_args_list],['codex','agy','agy'])
  self.assertEqual(self.n.start_local.call_args_list[1].kwargs['delivery'],self.n.start_local.call_args_list[2].kwargs['delivery'])
  self.assertEqual(len(self.n.start_local.call_args_list[0].kwargs['attachments']),1)
 def test_duplicates(self):
  with self.assertRaisesRegex(Problem,'DUPLICATE'):
   self.auto.command({**self.cfg,'agents396':self.agents*2})
 def test_peer_grant(self):
  with self.assertRaisesRegex(Problem,'NO_PAIR'):
   self.auto.command({**self.cfg,'peers396':[uid()]})
 def test_old(self):
  self.auto.command(dict(cmd='save',id=self.r['id'],agent=self.agents[0],cwd=str(self.n.root)))
  self.assertEqual(self.r['agents396'],self.agents[:1])
 def _draft3102(self):
  from webjobs import packaged
  self.auto.command(self.cfg)
  req=self.j.submit(dict(url=self.url,prompt='review',files=[packaged('report.md',b'draft')]))
  k=req['id']
  def post(cmd,**extra):
   row=self.j.rows[k]
   return self.auto.browser(dict(cmd=cmd,id=k,rev=row['rev'],url=self.url,profile=self.r['profile'],build=3970,**extra))
  self.assertEqual(post('poll')['id'],k)
  return k,post,'没有识别到本轮附件。请检查官网是否支持这种文件。'
 def test_late_draft3102(self):
  from unittest.mock import patch
  import wire
  k,post,error=self._draft3102()
  with patch('automation34.now',return_value=wire.now()) as clock:
   self.assertEqual(post('error',error=error),'ready')
   self.assertIsNone(post('poll'))
   self.auto=Automation(Jobs(self.n))
   self.j=self.auto.jobs
   self.assertIsNone(post('poll'))
   clock.return_value+=13
   self.assertEqual(post('poll')['items'],self.j.rows[k]['items'])
   for cmd in ('out','piece35'):
    with self.assertRaises(Problem):post(cmd)
   post('lease',baseline='0'*64)
   self.assertIsNone(post('poll'))
   post('error',error=error)
   self.assertEqual(self.j.rows[k]['phase'],'unknown')
   self.assertIsNone(post('poll'))
 def test_persistent_draft3102(self):
  from unittest.mock import patch
  import wire
  k,post,error=self._draft3102()
  with patch('automation34.now',return_value=wire.now()) as clock:
   for wait in (12,36):
    post('error',error=error)
    clock.return_value+=wait-1
    self.assertIsNone(post('poll'))
    clock.return_value+=1
    self.assertEqual(post('poll')['id'],k)
   post('error',error=error)
   self.assertEqual(self.j.rows[k]['problem'],error)
   clock.return_value+=3600
   self.assertIsNone(post('poll'))
 def test_no_retry_on_other_error3102(self):
  k,post,error=self._draft3102()
  post('error',error='官网型号已变')
  self.assertEqual(self.j.rows[k]['problem'],'官网型号已变')
  self.assertIsNone(post('poll'))
 def test_one_verified_empty_draft_rearms_before_lease_only(self):
  from automation34 import RESTAGE319
  k,post,error=self._draft3102()
  post('error',error=RESTAGE319)
  self.assertTrue(self.j.rows[k]['restaged319'])
  self.assertEqual(post('poll')['phase'],'ready')
  self.assertEqual(post('out')[0]['name'],'report.md')
  post('error',error=RESTAGE319)
  self.assertIsNone(post('poll'))
  self.assertEqual(self.j.rows[k]['problem'],RESTAGE319)
 def test_no_restage_after_lease(self):
  from automation34 import RESTAGE319
  k,post,error=self._draft3102()
  post('lease',baseline='0'*64)
  post('error',error=RESTAGE319)
  self.assertEqual(self.j.rows[k]['phase'],'unknown')
  self.assertIsNone(post('poll'))
 def test_no_retry_after_submission3102(self):
  k,post,error=self._draft3102()
  lease=post('lease',baseline='a'*64)
  post('receipt',lease=lease['lease'],outcome='submitted')
  post('error',error=error)
  self.assertEqual(self.j.rows[k]['phase'],'waiting')
  self.assertEqual(self.j.rows[k]['problem'],error)
  self.assertIsNone(post('poll'))
if __name__=='__main__':unittest.main()
