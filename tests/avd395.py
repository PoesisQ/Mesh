"""Opt-in, on a disposable Android emulator and a scratch Mesh home only."""
import os,sys,json,time,re,asyncio,subprocess,tempfile,secrets
from pathlib import Path
from xml.etree import ElementTree as ET
from urllib.parse import urlsplit
from ui_mesh import App
import native,history37
adb=Path(os.environ['ANDROID_SDK_ROOT'])/'platform-tools'/'adb.exe'
serial='emulator-5584'
pkg='dev.meshdesk.kiwi'
def invoke(*args,data=None):
 p=subprocess.run([adb,'-s',serial,*args],capture_output=True,timeout=20,input=data)
 if p.returncode:raise RuntimeError('ADB '+args[0])
 return p.stdout
def shell(*args):return invoke('shell',*args).decode('utf8','replace').strip()
def ui():
 f='/data/local/tmp/mesh-u395.xml'
 shell('uiautomator','dump',f)
 a=ET.fromstring(invoke('exec-out','cat',f))
 return [(e.get('text')or e.get('content-desc')or'',e.get('bounds'),e.get('resource-id'))for e in a.iter('node') if e.get('package')==pkg]
def hit(x):
 l,t,r,b=map(int,re.findall(r'\d+',x[1]));assert r>l and b>t
 shell('input','tap',str((l+r)//2),str((t+b)//2))
def find(label,click=True,count=5):
 for _ in range(count):
  v=ui()
  rows=[x for x in v if label in (x[0].strip(),x[2]) or (label=='pending395' and any(t in x[0] for t in ('回答问题','处理授权')))]
  if not rows and label in ('pending395','月白','提交回答','本轮允许'):
   print(label,[(x[0][:9],x[2])for x in v if x[0] and len(x[0])<14][:18],flush=True)
  if rows:
   if click:hit(rows[-1])
   return v
  time.sleep(.7)
 raise AssertionError('missing control '+label)
def shot(name):
 Path(name).write_bytes(invoke('exec-out','screencap','-p'))
