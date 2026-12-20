"""Chrome/Edge native messaging. Only an enrolled extension receives the public job fields.
The loopback credential never leaves this process. Each reply frame stays below 1 MiB.
"""
from pathlib import Path
import json,sys,struct,base64,os,subprocess
from wire import encode,replace_file
from native import check
import webcli
APP='org.fam.kiwi'
EXTENSION='ljnjddmicpoafnpcdcljhpgnlceoopdl'
ORIGIN='chrome-extension://'+EXTENSION+'/'
def register(home,exe=None):
    import winreg
    exe=Path(exe or sys.executable).resolve()
    check(exe.name=='Mesh-Core.exe' and exe.is_file(),'INSTALL_ONLY')
    config=dict(name=APP,description='Mesh browser connector',path=str(exe),type='stdio',allowed_origins=[ORIGIN])
    m=home.parent/'kiwi-native.json';m.parent.mkdir(parents=True,exist_ok=True)
    replace_file(m,encode(config),16384)
    for browser in (r'Google\Chrome',r'Microsoft\Edge'):
        key='Software\\'+browser+'\\NativeMessagingHosts\\'+APP
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER,key)as k:winreg.SetValueEx(k,'',0,winreg.REG_SZ,str(m))
    return True
def run(home,origin):
    check(origin==ORIGIN,'NO_ACCESS')
    if os.name=='nt':
        import msvcrt
        msvcrt.setmode(sys.stdin.fileno(),os.O_BINARY);msvcrt.setmode(sys.stdout.fileno(),os.O_BINARY)
    inp=sys.stdin.buffer;out=sys.stdout.buffer
    while True:
        head=inp.read(4)
        if not head:return
        size=struct.unpack('<I',head)[0]
        if not 0<size<32*1024*1024:return
        frame=json.loads(inp.read(size));serial=frame['serial']
        if not isinstance(serial,int):return
        try:
            value=webcli.request(home,dict(op='browser34',packet=frame['packet']))
            payload=encode(dict(ok=True,value=value))
        except Exception as e:
            from desk import safe_error
            payload=encode(dict(ok=False,error=safe_error(e)))
        for i in range(0,len(payload),384000):
            packet=encode(dict(serial=serial,more=i+384000<len(payload),part=base64.b64encode(payload[i:i+384000]).decode('ascii')))
            out.write(struct.pack('<I',len(packet))+packet);out.flush()
