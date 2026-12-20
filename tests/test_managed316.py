"""Public provisioning must never silently replace an existing network."""
import asyncio
import secrets
import time
import unittest
from types import SimpleNamespace
from unittest.mock import patch, AsyncMock
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from fabric import token, untoken, unwrap
from native import Problem
import managed316 as m

def key():
    return secrets.token_hex(32)

class Managed(unittest.IsolatedAsyncioTestCase):
    def test_separate_owners(self):
        a,b={},{}
        m.configure(a)
        m.configure(b)
        self.assertNotEqual(a['managed']['space'],b['managed']['space'])
        self.assertNotEqual(a['managed']['device'],b['managed']['device'])
        self.assertEqual(a['managed']['space'],m.digest('mesh316:'+a['managed']['device']))

    async def test_do_not_move_or_restart(self):
        for kind in ('web','join','folder','local','host'):
            conf=dict(kind=kind,url='wss://example.org',peers={key():{}})
            n=SimpleNamespace(oplock=asyncio.Lock(),conf=conf,worker=None,start=AsyncMock())
            with self.assertRaisesRegex(Problem,'ALREADY'):
                await m.first(n,'test')
            self.assertIs(n.conf,conf)
            n.start.assert_not_called()

    def test_classic_invitation_still_valid(self):
        old=dict(key=key(),url='wss://example.org',pin='')
        self.assertEqual(untoken(token(old)),old)
        with self.assertRaises(Problem):untoken(token(dict(old,url=m.URL)))

    def test_reject_expired_misdirected_or_extra_fields(self):
        value=dict(v=316,key=key(),space=key(),url=m.URL,until=int(time.time())+300,pin='')
        self.assertEqual(untoken(token(value)),value)
        for override in (dict(url='wss://example.org'),dict(until=0),dict(until=True),
                         dict(pin=key()),dict(space='1'),dict(device=key()),dict(v=1)):
            with self.assertRaises(Problem):untoken(token(dict(value,**override)))

    async def test_no_device_or_network_secret_in_link(self):
        conf=dict(url=m.URL,key=key())
        m.configure(conf)
        n=SimpleNamespace(live=True,conf=conf,pub=key())
        with patch.object(m,'request',new_callable=AsyncMock,return_value={'until':int(time.time())+300}) as req:
            invite=await m.invitation(n)
        params=req.await_args.kwargs
        cfg=untoken(invite['join'])
        self.assertNotIn(conf['key'],str(cfg))
        self.assertNotIn(conf['managed']['device'],str(cfg))
        self.assertNotIn(cfg['key'],str(params))
        self.assertEqual(params['claim'],m.digest('ticket:'+m.digest('join:'+cfg['key'])))
        self.assertEqual(unwrap(AESGCM(bytes.fromhex(cfg['key'])),params['box'],'Mesh316:'+cfg['space']),conf['key'])
        self.assertNotIn(conf['managed']['device'],m.endpoint(conf,n.pub,'attach'))
        self.assertNotIn(cfg['key'],invite['phone'].partition('#')[0])
