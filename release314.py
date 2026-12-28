"""Local release tool. Signing material stays in the publishing Windows profile."""
import argparse,base64,hashlib,json,os,re,sys,zipfile
from pathlib import Path
from cryptography.hazmat.primitives import serialization as ser,hashes
from cryptography.hazmat.primitives.asymmetric import rsa,padding
sys.path.insert(0,str(Path(__file__).resolve().parent/'src'))
from desk import Vault
root=Path(__file__).resolve().parent
def b64(v):return base64.b64encode(v).decode('ascii')
def main():
 a=argparse.ArgumentParser()
 a.add_argument('--init',action='store_true')
 a.add_argument('--publish',action='store_true')
 a.add_argument('--version',default='3.21.0')
 a.add_argument('--packages',type=Path,default=root/"dist")
 arg=a.parse_args()
 assert os.name=='nt'
 folder=Path(os.environ['LOCALAPPDATA'])/'FAM'/'MeshRelease'
 path=root/'src'/'mesh-release.pub'
 if arg.init:
  if not (folder/'sign.bin').is_file():
   if path.exists():raise RuntimeError('Restore publisher key first')
   private=rsa.generate_private_key(public_exponent=65537,key_size=3072)
   Vault(folder).put('sign.bin',private.private_bytes(ser.Encoding.DER,ser.PrivateFormat.PKCS8,ser.NoEncryption()))
 key=ser.load_der_private_key(Vault(folder).get('sign.bin'),password=None)
 public=b64(key.public_key().public_bytes(ser.Encoding.DER,ser.PublicFormat.SubjectPublicKeyInfo))
 if arg.init and not path.exists():path.write_bytes(public.encode())
 if public!=path.read_text('ascii').strip():raise RuntimeError('Signing identity changed')
 if not arg.publish:return
 version=arg.version
 assert re.fullmatch(r'\d+\.\d+\.\d+',version)
 out=root/'cloud/web'
 worker=(root/'cloud/worker.mjs').read_text('utf8')
 if f'filename="Mesh-{version}.apk"' not in worker or f"'Mesh-{version}.apk'" not in worker:
  raise ValueError("Update the APK filename and allowed alias in cloud/worker.mjs")
 if not (root/'src/upgrade314.py').read_text('utf8').count("VERSION='"+version+"'"):
  raise ValueError("Check src/upgrade314.py version")
 for asset in (root/'src/web').iterdir():
  if asset.is_file() and (out/asset.name).read_bytes()!=asset.read_bytes():
   raise ValueError('Sync the website before signing: '+asset.name)
 release={'format':1,'version':version,'note':'长对话支持目录、滑动跳转和接着读。手机切回前台保留原页，短暂断线时可以继续看当前内容。在「用量」里查看额度变化。电脑和手机请一起更新。'}
 for platform,ext in [('android','apk'),('windows','exe')]:
  data=(arg.packages/f'Mesh-{version}.{ext}').read_bytes()
  if platform=='android':
   assert data.startswith(b'PK') and len(data)<24*1024*1024
   with zipfile.ZipFile(arg.packages/f'Mesh-{version}.apk')as z:
    assert z.testzip() is None
    for f in ('you.js','you.css','desk.js','updates314.js','updates314.css','flow.js','mobile.js','reader39.js','reader39.css','highlight3151.js','highlight3151.txt','workspace.js','reading321.js','reading321.css','dsh312.js','compose396.js','webjobs.js','official311.js'):
     assert z.read('assets/'+f)==(root/'src'/'web'/f).read_bytes()
   (out/'android39.bin').write_bytes(data)
  else:
   assert data[:2]==b'MZ' and len(data)<=8*20*1024**2
   for i,offset in enumerate(range(0,len(data),20*1024**2)):
    (out/f'win314-{i}.bin').write_bytes(data[offset:offset+20*1024**2])
  release[platform]=dict(size=len(data),sha256=hashlib.sha256(data).hexdigest())
 with zipfile.ZipFile(arg.packages/f'Mesh-{version}.apk')as z:
  manifest=(root/'android/AndroidManifest.xml').read_text('utf8')
  assert ('versionName="'+version+'"') in manifest
  release['android']['code']=int(re.search(r'versionCode="(\d+)"',manifest)[1])
 payload=json.dumps(release,separators=(',',':'),ensure_ascii=False).encode()
 sig=key.sign(payload,padding.PKCS1v15(),hashes.SHA256())
 (out/'stable314.bin').write_text(json.dumps(dict(payload=b64(payload),signature=b64(sig))),encoding='ascii')
 print('Signed',version)
if __name__=='__main__':main()
