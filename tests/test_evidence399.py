import io,json,unittest,tempfile,re
from pathlib import Path
from unittest.mock import Mock
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
import test_review397 as old
from wire import uid,sha
from native import Problem
import webjobs,review397 as rv,evidence399 as ev
from automation34 import Automation

def setUpModule():
    Path(".runtime").mkdir(exist_ok=True)


class Files(unittest.TestCase):
 def setUp(self):
  tmp=tempfile.TemporaryDirectory(dir='.runtime',ignore_cleanup_errors=True)
  self.addCleanup(tmp.cleanup)
  self.root=Path(tmp.name).resolve();self.key=uid()
  self.d=self.root/ev.folder(self.key,1);self.d.mkdir(parents=True)
  self.m=dict(report='main.md',method='method.md',focus=['data.csv'],files=['main.md','method.md','data.csv'])
  for name,b in [('main.md','报告'),('method.md','method'),('data.csv','col1,col2\r\nx,-12.345678909\r\n')]:
   (self.d/name).write_bytes(b.encode())
 def collect(self):
  (self.d/ev.MANIFEST).write_text(json.dumps(self.m),encoding='utf8')
  return ev.collect(self.root,self.key,1)
 def test_select(self):
  self.m['slices']=[dict(source='data.csv',where=dict(group='focus'))]
  original=b'\xef\xbb\xbfgroup,x,n\r\nother,"a",0.987654321\r\nfocus,"abc\r\ndef",-2.345678910\r\n'
  (self.d/'data.csv').write_bytes(original)
  m,data=self.collect()
  raw,checks,p=ev.extracts(m,data)
  self.assertEqual(checks[0]['count'],1)
  self.assertNotIn(b'other',raw)
  self.assertIn(b'focus,"abc\r\ndef",-2.345678910\r\n',raw)
  self.assertEqual(p['value'],'-2.345678910')
  fs,info,groups=ev.package(2,m,data)
  self.assertIn(raw,dict(webjobs.verified(fs))['R2-Evidence.md'])
  self.assertEqual(info['probe']['selection'],1)
 def test_probe_names_the_evidence_section_not_a_table_local_index(self):
  self.m['files'].append('regions.csv')
  (self.d/'regions.csv').write_bytes(b'zone,n\nx,3\n')
  self.m['slices']=[dict(source=n,where={k:'x'}) for n,k in
                    [('regions.csv','zone'),('data.csv','col1'),('regions.csv','zone')]]
  fs,info,_=ev.package(2,*self.collect())
  text=dict(webjobs.verified(fs))['R2-Evidence.md'].decode()
  q=ev.request(2,info)
  self.assertIn('片段 S2 · data.csv',q)
  self.assertIn('## 片段 S2 · data.csv',text)
  self.assertIn('## 片段 S3 · regions.csv',text)
  self.assertNotIn(info['probe']['value'],q)
 def test_bad_filter(self):
  for name,where in [('data.csv',dict(col1='unknown')),('file.csv',dict(col1='x')),('data.csv',dict(wrong='x'))]:
   self.m['slices']=[dict(source=name,where=where)]
   with self.assertRaisesRegex(Problem,'REVIEW_SLICE'):ev.package(1,*self.collect())
 def test_oversize_slice(self):
  self.m['slices']=[dict(source='data.csv',where=dict(col1='x'))]
  (self.d/'data.csv').write_bytes(b'col1,col2\n'+b'x,1.23456789\n'*15000)
  with self.assertRaisesRegex(Problem,'REVIEW_SLICE'):ev.package(1,*self.collect())
 def test_actual(self):
  (self.d/'private.md').write_text('private')
  m,data=self.collect()
  out,info,groups=ev.package(1,m,data)
  sent=dict(webjobs.verified(out))
  self.assertFalse(groups);self.assertNotIn('private.md',data)
  self.assertEqual(sent['R1-Report.md'],data['main.md'])
  self.assertEqual(sent['R1-Methods.md'],data['method.md'])
  self.assertIn(data['data.csv'],sent['R1-Evidence.md'])
  self.assertNotIn(info['probe']['value'],ev.request(1,info))
  self.assertFalse(ev.receipt(info,'【评审完成】'))
  self.assertFalse(ev.receipt(info,info['mark']+' 12.345678909'))
  self.assertTrue(ev.receipt(info,info['mark']+' −12.345678909'))
 def test_bad(self):
  for s in ('../out','/Users/files','C:/data','data\\x','auth.json','.env','new/../secret.md'):
   self.m['files'][-1]=s;self.m['focus']=[]
   with self.assertRaises(Problem):self.collect()
 def test_missing(self):
  self.m['files'].append('gone.csv')
  with self.assertRaisesRegex(Problem,'REVIEW_MISSING'):self.collect()
 def test_private(self):
  for s in ('D:/hidden/stuff',' api_key = value-here','person@example.com'):
   (self.d/'main.md').write_text(s)
   with self.assertRaisesRegex(Problem,'PRIVATE_FILE'):self.collect()
 def test_link(self):
  (self.d/'n.md').hardlink_to(self.d/'main.md')
  with self.assertRaises(Problem):self.collect()
 def test_exact_split(self):
  data=b'\xef\xbb\xbf'+('unicode中文\r\n'*29000+'终'*134000).encode()
  docs,_,_=ev.split_documents([('a.csv',data)],'R1')
  buf=b''
  for item,tag in docs:
   b=webjobs.verified([item])[0][1];b.decode('utf8')
   self.assertIn(('END '+tag).encode(),b)
   header=b.splitlines(keepends=True)[:2]
   pos,size=map(int,re.findall(rb'\d+',header[1]))
   self.assertEqual(pos,len(buf));off=sum(map(len,header))
   buf+=b[off:off+size]
  self.assertEqual(buf,data)

class Sequence(unittest.TestCase):
 def setUp(self):
  t=old.Chain();t.setUp();self.addCleanup(t.doCleanups)
  self.t=t;self.n=t.n;self.j=t.j;self.r=t.r
  self.c=t.c;self.c['cwd']=str(self.n.root)
  self.req=t.create(new397=False,review397=dict(chat=self.c['id'],instruction='do',evidence399=True))
  self.k=self.req['id']
 def finish(self):
  j=self.j;self.n.find=Mock(return_value=dict(state='done',chat=self.c['id'],answer='project result'))
  j.change(j.rows[self.k],'received',text='first review',delivery=uid(),source='browser34')
 def stage(self,big=False):
  parent=self.n.root/ev.folder(self.k,1);parent.mkdir(parents=True)
  (parent/ev.MANIFEST).write_text(json.dumps(dict(report='paper.md',files=['paper.md','table.csv','detail.txt'],focus=['table.csv'])))
  (parent/'paper.md').write_text('article')
  (parent/'table.csv').write_text('a,b\nsample,2.1234567\n')
  (parent/'detail.txt').write_bytes(b'a\n'*(710000 if big else 3))
  return parent
 def tick(self,k):
  rv.run(self.j.automatic,self.j.rows[k],self.r)
  return self.j.rows[k].get('next397')
 def test_resume(self):
  self.finish();self.stage()
  q=self.j.change(self.j.rows[self.k],'closed')
  self.j.call(dict(cmd='resumeEvidence399',id=self.k,rev=q['rev']))
  key=self.tick(self.k)
  q=self.j.rows[key]
  self.assertIn('R1-Report.md',[f['name']for f in q['items']])
  self.assertEqual(q['url'],self.r['url'])
  self.assertTrue(q['review397']['evidence399'])
 def test_restart(self):
  self.finish();root=self.stage(True)
  k=self.tick(self.k)
  (root/'paper.md').write_text('changed after queue')
  self.n.start_local=Mock(return_value='next')
  while self.j.rows[k].get('batch399'):
   self.j=webjobs.Jobs(self.n);a=Automation(self.j)
   q=self.j.rows[k]
   self.j.change(q,'received',text=' '.join(q['batch399']['marks'])+'\n【本批复核】批注来自前批末尾的比对。\n【评审完成】')
   k=self.tick(k)
   self.assertFalse(self.n.start_local.called)
  q=self.j.rows[k]
  self.assertEqual(dict(webjobs.verified(self.j.parts(q,'out')))['R1-Report.md'],b'article')
  self.assertIn('批注来自前批',dict(webjobs.verified(self.j.parts(q,'out')))['R1-Evidence.md'].decode())
  self.assertEqual(q['evidence399']['batches'],q['evidence399']['notes'])
  self.assertFalse(list(self.j.root.glob('*.399')))
  self.j.change(q,'received',text='no evidence\n【评审完成】')
  second=self.tick(k)
  self.assertTrue(second);self.assertFalse(self.n.start_local.called)
  q=self.j.rows[second]
  self.j.change(q,'waiting')
  self.j.receive(self.j.rows[q['id']],dict(url=q['url'],text=q['evidence399']['mark']+' 2.1234567\nmore',files=[]),'browser34')
  self.tick(second)
  self.assertEqual(self.n.start_local.call_count,1)
  self.assertIn(ev.folder(self.k,2),self.n.start_local.call_args.args[3])
 def test_missing(self):
  self.finish();self.n.start_local=Mock(return_value='export')
  self.assertFalse(self.tick(self.k));self.n.start_local.assert_called_once()
  with self.assertRaisesRegex(Problem,'REVIEW_MISSING'):self.tick(self.k)
  self.assertEqual(len(self.j.rows),1)
 def test_stop(self):
  self.finish();self.stage(True);k=self.tick(self.k)
  self.j.automatic.cancel(self.j.rows[k])
  self.assertFalse(list(self.j.root.glob('*.399')))
  self.assertEqual(self.j.rows[k]['phase'],'closed')
 def test_once_only(self):
  self.j.automatic.cancel(self.j.rows[self.k])
  req=self.t.create(new397=False,review397=dict(chat=self.c['id'],instruction='review',includeLast=True,evidence399=True,reviewOnly399=True))
  key=req['id']
  self.n.start_local=Mock(side_effect=AssertionError('must never send to the agent'))
  with self.assertRaisesRegex(Problem,'REVIEW_MISSING399'):self.tick(key)
  d=self.n.root/ev.folder(key,0);d.mkdir(parents=True)
  (d/ev.MANIFEST).write_text(json.dumps(dict(report='paper.md',files=['paper.md'])))
  (d/'paper.md').write_text('done')
  self.tick(key)
  q=self.j.rows[key]
  self.j.change(q,'received',text=q['evidence399']['mark']+' More work is needed.')
  self.tick(key)
  self.assertEqual(self.j.rows[key]['end397'],'单次复核已收件')
  self.n.start_local.assert_not_called()
 def test_retry_notes(self):
  self.finish();self.stage(True);k=self.tick(self.k)
  q=self.j.rows[k]
  self.j.change(q,'received',text=' '.join(q['batch399']['marks'])+'\n【本批复核】无')
  k=self.tick(k)
  self.assertTrue(self.j.rows[k]['recheck399'])
  for i in range(5):
   q=self.j.rows[k]
   if not q.get('batch399'):break
   self.j.change(q,'received',text=' '.join(q['batch399']['marks'])+'\n【本批复核】已经正确核对数据值。')
   k=self.tick(k)
  self.assertEqual(q['evidence399']['batches'],q['evidence399']['notes'])
  self.assertNotIn('· 无',dict(webjobs.verified(self.j.parts(q,'out')))['R1-Evidence.md'].decode())
 def test_waiting_initial_batch(self):
  self.j.automatic.cancel(self.j.rows[self.k])
  self.n.locks[self.c['id']]='previous'
  self.n.find=Mock(return_value=dict(state='done',chat=self.c['id'],answer='first finish'))
  req=self.t.create(new397=False,review397=dict(chat=self.c['id'],instruction='do',evidence399=True,includeLast=True))
  key=req['id'];self.n.locks.clear()
  self.assertEqual(req['phase'],'after397')
  d=self.n.root/ev.folder(key,0);d.mkdir(parents=True)
  (d/ev.MANIFEST).write_text(json.dumps(dict(report='report.md',files=['report.md','rows.txt'])))
  (d/'report.md').write_text('original')
  (d/'rows.txt').write_bytes(b'full\n'*272000)
  self.tick(key)
  for _ in range(6):
   q=self.j.rows[key]
   self.assertEqual(q['phase'],'ready')
   if not q.get('batch399'):break
   self.j.change(q,'received',text=' '.join(q['batch399']['marks'])+'\n【本批复核】接到了所有采样记录。')
   key=self.tick(key)
  self.assertIn('evidence399',q)
  self.assertEqual(q['round397'],0)
  self.assertEqual(dict(webjobs.verified(self.j.parts(q,'out')))['Agent-Result-0.md'],b'first finish')
 def test_initial_export(self):
  self.j.automatic.cancel(self.j.rows[self.k])
  req=self.t.create(new397=False,review397=dict(chat=self.c['id'],instruction='do',evidence399=True,includeLast=True))
  key=req['id']
  self.assertEqual(req['phase'],'after397')
  self.n.start_local=Mock(return_value='pack')
  self.assertFalse(self.tick(key));self.n.start_local.assert_called_once()
  self.n.find=Mock(return_value=dict(state='running',chat=self.c['id']))
  self.assertFalse(self.tick(key));self.n.start_local.assert_called_once()
  d=self.n.root/ev.folder(key,0);d.mkdir(parents=True)
  (d/ev.MANIFEST).write_text(json.dumps(dict(report='report.md',files=['report.md'])))
  (d/'report.md').write_text('prior result')
  self.n.find.return_value.update(state='done',answer='ready')
  self.tick(key)
  q=self.j.rows[key]
  self.assertEqual(q['phase'],'ready')
  files=dict(webjobs.verified(self.j.parts(q,'out')))
  self.assertEqual(files['Agent-Result-0.md'],b'value 17')
  self.assertEqual(files['R0-Report.md'],b'prior result')
 def test_short_receipt(self):
  self.finish();self.stage(True);k=self.tick(self.k)
  q=self.j.rows[k];marks=q['batch399']['marks']
  self.j.change(q,'received',text=' '.join(marks[1:])+'\n【评审完成】')
  follow=self.tick(k)
  q=self.j.rows[follow];self.assertEqual(q['batch399']['marks'],marks[:1])
  self.assertEqual(len(q['items']),1)
  self.j.change(q,'received',text='no proof\n【评审完成】')
  with self.assertRaisesRegex(Problem,'REVIEW_UNREAD399'):self.tick(follow)
  self.assertFalse(self.j.rows[follow].get('delivery'))
 def test_wrong_owner(self):
  self.finish();self.stage()
  self.c['native']=uid()
  with self.assertRaisesRegex(Problem,'WRONG_THREAD'):self.tick(self.k)
  self.assertEqual(len(self.j.rows),1)
 def test_stop_marker(self):
  self.finish();self.stage()
  self.n.find.return_value.update(answer='must clarify\n【等待用户】')
  self.tick(self.k)
  self.assertEqual(self.j.rows[self.k]['end397'],'等你回复')
  self.assertEqual(len(self.j.rows),1)
 def test_duplicate_sealed(self):
  self.finish();self.stage(True);k=self.tick(self.k)
  q=self.j.rows[k]
  self.j.change(q,'received',text=' '.join(q['batch399']['marks'])+'\n【本批复核】批注来自独立的表格比对。')
  current=self.j.rows[k]
  first=self.tick(k)
  self.j.rows[k]=current
  self.assertEqual(self.tick(k),first)
  self.assertEqual(len(self.j.rows),3)
if __name__=='__main__':unittest.main()
