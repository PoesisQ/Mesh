"""Isolated profile tests. No conversation is sent to a real website."""
import unittest,tempfile
from pathlib import Path
from main import Node
from native import Problem
from automation34 import Automation
from webjobs import Jobs
from webread311 import ident
from wire import uid,now
from webhistory3102 import describe
def setUpModule():
    Path(".runtime").mkdir(exist_ok=True)


class OfficialTargets(unittest.TestCase):
 def setUp(self):
  folder=tempfile.TemporaryDirectory(dir='.runtime',ignore_cleanup_errors=True);self.addCleanup(folder.cleanup)
  self.n=Node(Path(folder.name).resolve());self.j=Jobs(self.n);self.a=Automation(self.j)
  self.p=uid();self.url='https://chatgpt.com/c/aaaaaaaa-bbbbbbbb'
  self.poll()
 def poll(self):
  return self.a.browser(dict(profile=self.p,cmd='poll',build=31500,busy=[],sites311=['ChatGPT','Gemini']))
 def lookup(self,url):
  return self.a.command(dict(cmd='web311',mode='lookup',url=url))
 def activate(self,row,**kw):
  return self.a.command(dict(cmd='connect3151',**dict({'id':row['id'],'url':row['url']},**kw)))
 def test_read_then_submit_exactly_once(self):
  r=self.lookup(self.url)
  self.assertEqual(self.a.routes,{})
  self.assertFalse('profile' in self.a.command(dict(cmd='web311',mode='resolve3151',id=r['id'])))
  d=self.activate(r)
  self.assertEqual(d['id'],ident(self.p,self.url))
  self.assertFalse(d['fetch'] or d['peer'] or d['agent'] or d['cwd'])
  task=dict(id=uid(),route396=r['id'],epoch396=d['epoch'],files=[],url=r['url'],prompt='Only a fixture',current396=True)
  x=self.j.submit(task)
  self.assertEqual(self.activate(r)['epoch'],d['epoch'])
  self.assertEqual(self.j.submit(task)['id'],x['id'])
  self.assertEqual(len(self.j.rows),1)
  lease=self.poll()
  self.assertEqual((lease['id'],lease['url']),(x['id'],self.url))
  self.assertEqual(self.j.rows[x['id']]['profile34'],self.p)
  q=dict(profile=self.p,id=x['id'],url=self.url,baseline='d'*64)
  token=self.a.browser(dict(q,cmd='lease',rev=lease['rev']))
  with self.assertRaises(Problem):self.a.browser(dict(q,cmd='lease',rev=lease['rev']))
  posted=self.a.browser(dict(q,**token,cmd='receipt',outcome='submitted'))
  self.assertEqual(posted['phase'],'waiting')
  self.assertEqual(self.a.browser(dict(q,cmd='complete',text='Answer',rev=posted['rev'])),'received')
  self.assertIsNone(self.poll())
 def test_offline_or_changed_or_disabled(self):
  r=self.lookup(self.url)
  with self.assertRaises(Problem):self.activate(r,url='https://chatgpt.com/c/bbbbbbbb-aaaaaaaa')
  self.a.heartbeat[self.p]=now()-120
  with self.assertRaises(Problem):self.activate(r)
  self.poll();self.activate(r);self.a.command(dict(cmd='off',id=r['id']))
  with self.assertRaises(Problem):self.activate(r)
  self.assertFalse(self.a.routes[r['id']]['enabled'])
 def test_alias_and_profile_preserved(self):
  urls=['https://gemini.google.com/'+x+'app/test3151' for x in ('','u/0/','u/1/')]
  a,b,c=map(self.lookup,urls)
  reader=self.a.reader311
  self.assertEqual(len(reader.unique('Gemini')),2)
  self.assertIn(a['id'],reader.unique('Gemini')[0]['aliases3151'])
  alias=reader.find(a['id']);p=uid();k=ident(p,urls[0])
  reader.rows[k]=dict(alias,id=k,profile=p)
  self.assertEqual(len(reader.unique('Gemini')),3)
  self.a.heartbeat[p]=now();reader.profiles[p]=['Gemini']
  self.activate(a)
  with self.assertRaises(Problem):self.activate(reader.rows[k])
 def test_manual_and_download_watch(self):
  k=uid()
  from wire import encode
  self.j.vault.put('workbook.bin',encode(dict(cases=[dict(id=k,phase='waiting',site=dict(url=self.url),prompt='Manual',itemsOut=[])])))
  self.j.submit(dict(id=k,url=self.url,files=[],prompt='Manual',case=k,posted=True))
  row=self.j.rows[k]
  j=describe(self.j,row)
  self.assertFalse(j['watching'] or j['route'])
  self.assertTrue(describe(self.j,dict(row,watch='test'))['watching'])
  self.assertIsNone(self.poll())
