"""Offline checks for message windows and local quota records."""
import asyncio
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import dsh312
from desk import Vault
from native import Problem
import history37
import reading321
import quotas321


class Reader(unittest.IsolatedAsyncioTestCase):
    def test_repeated_and_long(self):
        text='行🌊\n'*160001
        rows=[dict(role='user',text='继续') for _ in range(805)]
        rows.append(dict(role='agent',text=text))
        b=reading321.Book(rows)
        self.assertNotEqual(b.index[0][0],b.index[1][0])
        self.assertEqual(b.index,reading321.Book(rows+rows[:1]).index[:-1])
        i=0
        while i<len(rows):
            p=b.page(dict(start=i))
            self.assertEqual(p['total'],806)
            self.assertTrue(0<len(p['index'])<=256)
            i+=len(p['index'])
        i,pos,parts=i-1,0,[]
        while i<len(rows):
            p=b.page(dict(i=i,pos=pos,version=b.version))
            parts.append(p['rows'][0]['text'])
            self.assertLessEqual(len(parts[-1]),reading321.PART)
            pos,i=p['pos'],p['next']
        self.assertEqual(''.join(parts),text)
        for opts in (dict(i=0,version='other'),dict(start=-1),dict(i=0,version=b.version,end=55)):
            with self.assertRaises(Problem):b.page(opts)

    def test_all_native_pages(self):
        def page(q,tid,count,cursor):
            n=int(cursor or 0)
            return dict(data=[dict(items=[dict(type='agentMessage',text=str(i))]) for i in range(n,n+64)],
                        nextCursor=str(n+64) if n<576 else None)
        with patch.object(history37,'meta',return_value={'id':'a'}),patch.object(history37,'page',page):
            full=history37.read(None,'a',None)
            self.assertEqual([r['text'] for r in full['rows']],[str(i)for i in reversed(range(640))])
            self.assertFalse(full['more37'])
        with patch.object(history37,'meta',return_value={'id':'a'}),patch.object(history37,'page',return_value=dict(data=[],nextCursor='loop')):
            with self.assertRaisesRegex(Problem,'STALE'):history37.read(None,'a',None)

    async def test_cached_read_still_requires_access(self):
        n=SimpleNamespace(root=Path.cwd(),chats={'c':dict(provider='codex',rows=[dict(role='user',text='test')])})
        a=dict(cid='c')
        with patch.object(reading321,'read',wraps=reading321.read) as loads:
            r,_=await asyncio.gather(reading321.fetch(n,a),reading321.fetch(n,a))
            self.assertEqual(loads.call_count,1)
        def denied():raise Problem('REVOKED')
        with self.assertRaisesRegex(Problem,'REVOKED'):await reading321.fetch(n,a,denied)
        n.chats['c']['rows'].append(dict(role='agent',text='next'))
        result,_=await reading321.fetch(n,a)
        self.assertNotEqual(result['version'],r[0]['version'])
        with self.assertRaisesRegex(Problem,'STALE'):
            await reading321.fetch(n,dict(a,i=0,version=r[0]['version']))

    async def test_dsh_large(self):
        h=dsh312.Host('test',('test',[],Path.home()))
        h.modern=True
        long='🌐'*315000
        async def rpc(mode,data):
            if mode=='state':return dict(running=False)
            if mode=='events':return dict(events=[dict(seq=1,type='assistant/message',data=dict(text=long))])
            return {}
        h.rpc=rpc
        try:
            p=await h.history('s',dict(chunks321=True))
            r=p['rows'][0]
            value=r['text']
            while len(value)<len(long):
                q=dict(part321=r['part321'],offset=len(value))
                with self.assertRaises(Problem):await h.history('other',q)
                value+=(await h.history('s',q))['text']
            self.assertEqual(value,long)
        finally:await h.close()


class Quota(unittest.TestCase):
    def test_ledger(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)
            n=SimpleNamespace(root=path,vault=Vault(path))
            q=quotas321.Ledger(n)
            now=1800000000
            q.backfill([(now-500,300,80,now-200),(now-400,300,70,now-200)],now)
            def sample(at,value,offline=False):
                q.observe(dict(codex=dict(at=at,rows=[dict(label='Codex',left=value,minutes=300,reset=now+7000)],unavailable=offline,secret='not saved')),now)
            sample(now-100,99)
            sample(now-50,0,True)
            sample(now-1,98)
            sample(now-1,98)
            out=q.digest(dict(days=1),now)
            self.assertEqual((out['count'],out['down'],out['up'],out['events']),(4,11,0,3))
            self.assertTrue(out['changes'][1][3])
            self.assertNotIn('not saved',n.vault.get(quotas321.FILE).decode())
            self.assertNotIn(b'Codex',(path/quotas321.FILE).read_bytes())
            self.assertEqual(out,quotas321.Ledger(n).digest(dict(days=1),now))
            q.configure(dict(enabled=False))
            sample(now,77)
            self.assertEqual(q.digest({},now)['count'],4)
            q.configure(dict(clear=True))
            self.assertFalse(quotas321.Ledger(n).digest({},now)['series'])

    def test_gaps_and_different_sources(self):
        now=1800000000
        q=quotas321.Ledger(None)
        for src in ['account-A','account-B']:
            for i in range(800):
                q.observe(dict(source=src,dsh=dict(balance=i*.1,currency='CNY',at=now-800+i)),now)
        q.observe(dict(dsh=dict(balance=None,at=now,estimate=132)),now)
        v=q.digest({},now)
        self.assertEqual(len(v['series']),2)
        self.assertNotIn('account-A',json.dumps(v))
        self.assertEqual(len(v['changes']),40)
        self.assertTrue(v['more'])
        self.assertEqual(q.digest(dict(before=v['more']),now)['changes'][0][0],v['more']-1)
        self.assertEqual(v['up'],79.9)
        self.assertFalse(q.digest({},now+91*86400)['series'])
