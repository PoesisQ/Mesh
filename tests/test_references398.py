"""On-demand personal file transfer and backwards compatible output delivery."""
import asyncio
import base64
import hashlib
import json
import secrets
import tempfile
import unittest
from pathlib import Path
from fabric import Node, Contact, setup, uid, now, Problem
from main import Server
import library392, parcels, references398, transfers

class LinkedFiles(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.folder=tempfile.TemporaryDirectory(dir=Path.cwd(),ignore_cleanup_errors=True)
        self.addCleanup(self.folder.cleanup)
        self.work=Path(self.folder.name)
        n=Node(self.work/'state')
        n.conf=n.data.setdefault('network',setup('test','local'))
        n.live=True;n.drop=18
        n.seed=bytes.fromhex(n.conf['key'])
        from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey
        n.private=X25519PrivateKey.generate()
        n.pub=n.private.public_key().public_bytes_raw().hex()
        Server(n)
        self.chat=n.create('codex','test','fixture','medium')
        self.cid=self.chat['id']
        self.source=self.work/'asset.bin'
        self.data=secrets.token_bytes(1090000)
        self.source.write_bytes(self.data)
        (self.work/'other.txt').write_text('local','utf8')
        self.chat.update(cwd=str(self.work),rows=[dict(role='agent',text='[document](asset.bin)')])
        addr=secrets.token_hex(32)
        n.conf['peers'][addr]=dict(name='phone',until=now()+300,models={},left=0,services=[],receive=True)
        link=Contact(n,addr,'phone',uid());n.contacts[addr]=link
        link.last=now();link.verified=True;link.remoteTrust=True
        library392.configure(n,link,'control')
        e=self.edge=link.edge
        e.remote=dict(supportsIndex392=True,block398=transfers.PHONE398,grant=uid(),receive=True,maxTransfer=2**53-1)
        library392.focus(e,self.cid)
    async def fetch(self,**kw):
        return await references398.fetch(self.edge,dict(dict(cid=self.cid,manual=True,target='asset.bin'),**kw),lambda:None)
    async def test_specific_reference(self):
        for error,opts in [('REF_CLICK',dict(manual=False)),('REF_CLICK',dict(inline=True)),('REF_UNLISTED',dict(target='other.txt')),('REF_CHAT',dict(refPage='unseen'))]:
            with self.assertRaisesRegex(Problem,error):await self.fetch(**opts)
        self.assertFalse(self.edge.out)
        info=await self.fetch(known=hashlib.sha256(self.data).hexdigest())
        self.assertNotIn('transfer',info)
    async def test_downgrade(self):
        info=await self.fetch()
        e=self.edge
        self.assertTrue(e.export()['asks'])
        self.assertFalse(e.export()['asks']) # no duplicates while waiting for the receipt
        e.core.save()
        self.assertFalse(e.link.saved()['outbox'])
        self.assertFalse(self.chat.get('outputs'))
        library392.configure(e.core,e.link,'read')
        self.assertFalse(e.export()['asks'])
        self.assertNotIn(info['transfer'],e.out)
        with self.assertRaisesRegex(Problem,'REVOKED'):await self.fetch()
    async def test_file_replaced(self):
        info=await self.fetch()
        e=self.edge
        first=e.export()['asks'][0]
        self.assertNotIn('ref398',first)
        self.assertEqual(first['unit398'],transfers.PHONE398)
        self.source.write_bytes(b'new')
        transfers.accept(e,dict(receipts=[dict(id=info['transfer'],state='more',offset=1)],acks=[],asks=[]))
        msg=e.export()
        self.assertFalse(msg['asks'])
        self.assertEqual(msg['catalog']['refErrors398'][info['transfer']],'REF_CHANGED')
    async def test_snapshot(self):
        e=self.edge
        asset=parcels.publish(e.core,self.cid,[dict(name='asset.bin',size=len(self.data),sha=hashlib.sha256(self.data).hexdigest(),body=base64.b64encode(self.data).decode())])[0]
        def pull():
            reply={}
            e.receive_one(dict(id=uid(),op='pull',grant=e.version,until=now()+150,chat=self.cid,asset=asset['id'],sha=asset['sha']),reply)
            return reply['transfer']
        k=pull();result=bytearray()
        for i in range(3):
            frame=e.export()['asks'][0]
            self.assertEqual(frame['op'],'part33')
            result.extend(base64.b64decode(frame['body']))
            if i<2:transfers.accept(e,dict(receipts=[dict(id=k,state='more',offset=i+1)],acks=[],asks=[]))
        self.assertEqual(result,self.data)
        e.out.pop(k);e.remote.pop('block398')
        pull();frame=e.export()['asks'][0]
        self.assertEqual(frame['op'],'file')
        self.assertEqual(base64.b64decode(frame['body']),self.data)


    async def test_direct_offline_queued_then_phone(self):
        e=self.edge
        e.link.last=0
        k=e.deliver_file('upgrade.apk',self.data)
        self.assertEqual(e.out[k]['grant'],'')
        self.assertTrue(e.find(k)['state']=='queued')
        e.link.last=now()
        e.remote['receive']=False
        self.assertFalse(e.export()['asks'])
        self.assertFalse(e.out[k]['grant'])
        e.remote['receive']=True
        result=bytearray()
        for idx in range(3):
            frame,=e.export()['asks']
            self.assertEqual(frame['grant'],e.remote['grant'])
            self.assertEqual(frame['op'],'part33')
            self.assertEqual(frame['offset'],idx)
            result.extend(base64.b64decode(frame['body']))
            if idx<2:transfers.accept(e,dict(receipts=[dict(id=k,state='more',offset=idx+1)],acks=[],asks=[]))
        self.assertEqual(result,self.data)
        self.assertEqual(e.out[k]['grant'],e.remote['grant'])

    async def test_offline_direct_no_regrant(self):
        e=self.edge
        e.link.last=0
        k=e.deliver_file('upgrade.apk',self.data)
        e.link.last=now()
        first,=e.export()['asks']
        self.assertTrue(first['body'])
        e.remote['grant']=uid()
        frame,=e.export()['asks']
        self.assertTrue(frame['statusOnly'])
        self.assertFalse(frame['body'])
        self.assertNotEqual(e.out[k]['grant'],e.remote['grant'])

    async def test_offline_direct_current_limit(self):
        e=self.edge
        e.link.last=0
        k=e.deliver_file('upgrade.apk',self.data)
        e.link.last=now()
        e.remote['maxTransfer']=10000
        self.assertFalse(e.export()['asks'])
        self.assertEqual(e.find(k)['reason'],'FILE_LIMIT')
        self.assertNotIn(k,e.out)

if __name__=='__main__':unittest.main()
