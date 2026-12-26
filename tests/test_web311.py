"""Read-only browser shelf integration tests. No real identities, cookies or conversations."""
import tempfile,unittest
from pathlib import Path
from types import SimpleNamespace as Obj
from native import Problem
import webread311 as rd
from wire import now
class TestVault:
    def __init__(self,p):self.p=p
    def put(self,k,b):(self.p/k).write_bytes(b)
    def get(self,k):return (self.p/k).read_bytes()
class Read(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        root=Path(tmp.name)
        self.a=Obj(node=Obj(root=root,vault=TestVault(root),contacts={}),routes={},heartbeat={})
        self.s=rd.Reader(self.a)
        self.p='a'*32;self.peer='b'*64
        self.url='https://gemini.google.com/u/0/app/12345678'
        self.grant=dict(library392='control',webRead311=True)
        self.link=Obj(trusted=True,permitted=lambda:True,saved=lambda:self.grant,pub=self.peer,edge=Obj(received={},reads311=set()))
        self.a.node.contacts[self.peer]=self.link
        self.poll()
    def cmd(self,mode,peer='',**kw):return self.s.command(dict(mode=mode,**kw),peer)
    def poll(self,profile=None,build=31104,busy=None):
        p=profile or self.p;self.a.heartbeat[p]=now()
        return self.s.poll(dict(profile=p,build=build,sites311=['Gemini','ChatGPT'],busy=busy or []))
    def finish(self,t,profile=None,**kw):
        return self.s.finish(dict(cmd='readResult311',id=t,profile=profile or self.p,result=kw))
    def item(self):return self.cmd('lookup',url=self.url)['id']
    def receive(self,rows,partial=False):
        key=self.item();t=self.cmd('read',id=key)['ticket'];self.assertEqual(self.poll()['id'],t)
        self.finish(t,url=self.url,partial=partial,messages=[dict(role='user' if i%2==0 else 'assistant',text=s)for i,s in enumerate(rows)])
        return self.cmd('page',id=key)
    def test_alias_isolation(self):
        u=self.url
        items=[u,u.replace('/u/0',''),u.replace('/u/0','/u/1')]
        t=self.cmd('refresh',site='Gemini')['tickets'][0];self.poll()
        self.finish(t,rows=[dict(title='提问',url=x,opened=x==u) for x in items])
        index=self.cmd('index',site='Gemini');self.assertEqual(index['total'],2)
        self.assertEqual(index['rows'][0]['url'],u)
        self.cmd('forget',id=self.item())
        self.assertEqual(self.cmd('index',site='Gemini')['total'],1)
    def test_other_profile(self):
        self.poll('c'*32)
        with self.assertRaisesRegex(Problem,'PROFILE311'):self.item()
    def test_old_build(self):
        self.poll(build=3970)
        self.assertEqual(self.cmd('refresh',site='Gemini')['tickets'],[])
    def test_wrong_site(self):
        for url in ['https://other.example.com/c/12345678','https://chatgpt.com/settings','https://gemini.google.com/app/12345678?key=secret','file:///app/12345678']:
            with self.assertRaises(Problem):self.cmd('lookup',url=url)
    def test_wrong_reply(self):
        key=self.item();t=self.cmd('read',id=key)['ticket'];self.poll()
        with self.assertRaisesRegex(Problem,'STALE'):self.finish(t,'d'*32)
        with self.assertRaisesRegex(Problem,'WRONG_WEB'):self.finish(t,url=self.url+'a',messages=[])
        self.assertEqual(self.cmd('page',id=key)['messages'],[])
    def test_busy_and_queue(self):
        key=self.item();t=self.cmd('read',id=key)['ticket']
        self.assertEqual(self.cmd('read',id=key)['ticket'],t)
        self.assertIsNone(self.poll(busy=['job']))
        self.assertEqual(self.poll()['id'],t)
        self.assertIsNone(self.poll())
        self.finish(t,problem='EMPTY311')
        self.assertEqual(self.cmd('check',ticket=t)['problem'],'EMPTY311')
    def test_older_messages(self):
        self.receive(['one','two','three','four','five','six'])
        v=self.receive(['five','six'],True)
        self.assertEqual(v['count'],6)
        self.assertFalse(v['partial'])
        self.assertEqual(self.receive(['another','branch'],True)['count'],2)
    def test_stale_hidden_tab_cannot_erase_verified_official_reply(self):
        self.receive(['one','two','question','verified answer'])
        self.a.jobs=Obj(rows={'receipt':dict(profile34=self.p,url=self.url,
           site='Gemini',phase='received',source='browser34',checked399=True,
           changed=now(),text='verified answer')})
        key=self.item()
        t=self.cmd('read',id=key)['ticket']
        item=self.poll()
        self.assertTrue(item['deep'] and item['fresh319'])
        self.finish(t,url=self.url,messages=[dict(role='user',text='one'),dict(role='assistant',text='two'),
                     dict(role='user',text='question')],busy=True)
        fresh=self.cmd('page',id=key)
        self.assertFalse(fresh['busy'])
        self.assertEqual(fresh['messages'][-1]['text'],'verified answer')
        # A different question or a different profile must never inherit an answer.
        self.assertEqual(self.receive(['one','two','branch'])['count'],3)
        self.receive(['one','two','question','verified answer'])
        self.a.jobs.rows['receipt']['profile34']='0'*32
        self.assertEqual(self.receive(['one','two','question'])['count'],3)
    def test_pagination_and_expired(self):
        v=self.receive(list(map(str,range(45))))
        self.assertEqual(v['earlier'],13)
        key=self.item()
        self.assertEqual(len(self.cmd('page',id=key,end=13,at=v['changed'])['messages']),13)
        with self.assertRaisesRegex(Problem,'STALE'):self.cmd('page',id=key,end=13,at=1)
        self.a.heartbeat[self.p]=0
        with self.assertRaisesRegex(Problem,'BROWSER311'):self.cmd('read',id=key)
        self.assertEqual(self.cmd('page',id=key)['count'],45)
    def test_remote_revoke(self):
        key=self.item();t=self.cmd('read',self.peer,id=key)['ticket'];self.poll()
        self.grant['webRead311']=False
        with self.assertRaisesRegex(Problem,'REVOKED'):self.finish(t,url=self.url,messages=[])
        self.s.revoke(self.link);self.assertNotIn(t,self.s.jobs)
        with self.assertRaisesRegex(Problem,'REVOKED'):self.cmd('index',self.peer,site='Gemini')
    def test_peer_cannot_delete(self):
        self.receive(['sample']);key=self.item()
        with self.assertRaises(Problem):self.cmd('forget',self.peer,id=key)
        self.assertTrue(self.cmd('page',id=key)['messages'])
    def test_cache_reopen(self):
        self.receive(['one','two']);self.s=rd.Reader(self.a);key=self.item()
        page=self.cmd('page',id=key)
        self.assertFalse(page['online']);self.assertNotIn('profile',page)
        self.assertEqual(page['count'],2)
    def test_no_copy_after_forget(self):
        self.receive(['one']);key=self.item()
        t=self.cmd('read',id=key)['ticket'];self.poll();self.cmd('forget',id=key)
        with self.assertRaisesRegex(Problem,'STALE'):self.finish(t,url=self.url,messages=[])
        self.assertFalse((self.a.node.root/rd.fname(key)).exists())
if __name__=='__main__':unittest.main()
