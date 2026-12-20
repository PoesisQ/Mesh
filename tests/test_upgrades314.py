import base64,hashlib,json,unittest,tempfile
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
from cryptography.hazmat.primitives.asymmetric import rsa,padding
from cryptography.hazmat.primitives import serialization as ser,hashes
import upgrade314 as u

class UpgradeTests(unittest.TestCase):
 def setUp(self):
  self.data=b'synthetic package'
  self.next_version=str(u.version(u.VERSION)[0]+1)+'.0.0'
  self.d=dict(version=self.next_version,size=len(self.data),sha256=hashlib.sha256(self.data).hexdigest())
 def test_envelope(self):
  key=rsa.generate_private_key(public_exponent=65537,key_size=2048)
  pub=key.public_key().public_bytes(ser.Encoding.DER,ser.PublicFormat.SubjectPublicKeyInfo)
  payload=json.dumps(dict(version=self.next_version,windows=self.d,format=1)).encode()
  signature=key.sign(payload,padding.PKCS1v15(),hashes.SHA256())
  def wrap(buf):return json.dumps(dict(payload=base64.b64encode(buf).decode(),signature=base64.b64encode(signature).decode())).encode()
  self.assertEqual(u.signed(wrap(payload),pub)['version'],self.next_version)
  with self.assertRaises(Exception):u.signed(wrap(payload+b' '),pub)
  with self.assertRaises(Exception):u.signed(wrap(payload))
 def test_parts(self):
  with tempfile.TemporaryDirectory()as folder,patch.object(u,'CHUNK',6):
   def get(url,size):
    i=int(url.split('-')[-1].split('.')[0])
    return self.data[i*6:i*6+size]
   result=u.download('https://example.invalid',self.d,Path(folder),lambda _:None,get)
   self.assertEqual(result.read_bytes(),self.data)
   self.assertTrue(u.checked(result,self.d))
   result.write_bytes(b'x'*len(self.data))
   with self.assertRaises(ValueError):u.download('',self.d,Path(folder),lambda _:None,lambda url,size:b'z'*size)
   self.assertFalse(any(Path(folder).glob('*.part')))
   self.assertFalse(u.checked(result,self.d))
 def test_downgrade(self):
  with self.assertRaises(ValueError):u.download('',dict(self.d,version='3.9.0'),None,None)
  with self.assertRaises(ValueError):u.download('',dict(self.d,version=u.VERSION),None,None)
 def test_idle_detection(self):
  edge=NS(out={'offline':{}},received={})
  contact=NS(ready=False,edge=edge)
  n=NS(jobs={},pendingUploads=0,panels={},chats={},contacts={'test':contact},
      dsh312=NS(hosts={},runs313=NS(tasks={})),timeline=[dict(state='waiting')])
  s=NS(n=n,auto=NS(progress={}),jobs=NS(rows={}),transfer38=NS(lock=NS(locked=lambda:False)))
  self.assertFalse(u.busy(s))
  contact.ready=True
  self.assertTrue(u.busy(s))
  contact.ready=False
  s.auto.progress['x']={}
  self.assertTrue(u.busy(s))
  s.auto.progress.clear()
  n.dsh312.hosts['x']=NS(running={'z'},pending={},queues={})
  self.assertTrue(u.busy(s))
  n.dsh312.hosts.clear()
  n.jobs['x']={}
  self.assertTrue(u.busy(s))

 def test_transient_network_retry(self):
  with patch.object(u.time,'sleep'),patch.object(u,'read_once',side_effect=[OSError('TLS'),OSError('timeout'),b'release']) as get:
   self.assertEqual(u.read('test',30),b'release')
   self.assertEqual(get.call_count,3)
  with patch.object(u.time,'sleep'),patch.object(u,'read_once',side_effect=ValueError('bad metadata')) as get:
   with self.assertRaises(ValueError):u.read('test',30)
   self.assertEqual(get.call_count,1)
