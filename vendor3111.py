"""Offline fonts and renderer. Recreate via npm pack katex@0.19.1 --ignore-scripts --pack-destination=.runtime"""
import base64, hashlib, re, tarfile
from pathlib import Path
src=Path('.runtime/katex-0.19.1.tgz')
assert base64.b64encode(hashlib.sha512(src.read_bytes()).digest()).decode()=='jG8uKntjSEcm2EpQOh0XturpPuuC9r3Sq5HLHdsFdWZT27E672SF19QEi+of0/YeOy15lDgRhKvr5614uRrEfA=='
web=Path('src/web')
with tarfile.open(src) as archive:
 def get(path):
  member=archive.getmember('package/'+path)
  assert member.isfile()
  return archive.extractfile(member).read()
 def embed(m):
  data=base64.b64encode(get('dist/'+m[1])).decode()
  return 'src:url(data:font/woff2;base64,'+data+') format("woff2")'
 css=get('dist/katex.min.css').decode()
 css,n=re.subn(r'src:url\((fonts/KaTeX_[\w-]+\.woff2)\)[^}]*',embed,css)
 assert n>=18 and 'url(fonts/' not in css
 (web/'katex3111.css').write_bytes(css.encode())
 (web/'katex3111.js').write_bytes(get('dist/katex.min.js'))
 (web/'katex3111.txt').write_bytes(b'KaTeX 0.19.1\n'+get('LICENSE'))
 print('offline fonts',n)
