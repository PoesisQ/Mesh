"""Opt-in user login launch. Never start an unrelated program and never modify network settings."""
from pathlib import Path
from native import check
from wire import replace_file
import sys,os,subprocess
def target():
    check(getattr(sys,'frozen',False),'INSTALL_ONLY')
    app=Path(sys.executable).resolve()
    if os.name=='nt':
        root=Path(os.environ['APPDATA'])/'Microsoft/Windows/Start Menu/Programs/Startup'
        launcher=app.parent/'Mesh.exe'
        check(launcher.is_file() and not launcher.is_symlink(),'STARTER')
        return root/'Mesh.lnk',launcher
    check(sys.platform.startswith('linux'),'UNSUPPORTED')
    root=Path(os.environ.get('XDG_CONFIG_HOME') or Path.home()/'.config')/'autostart'
    return root/'fam-mesh.desktop',app
def manage(action='status'):
    check(action in ('on','off','status'),'INVALID')
    if not getattr(sys,'frozen',False):return dict(available=False,enabled=False)
    path,app=target()
    check(path.is_absolute() and not path.is_symlink(),'BAD_FILE')
    if action=='on':path.parent.mkdir(parents=True,exist_ok=True)
    if os.name=='nt':
        # Fixed, current-user shortcut. Arguments contain no shell input.
        r=subprocess.run([str(app),'--login-'+action],capture_output=True,timeout=12,creationflags=subprocess.CREATE_NO_WINDOW)
        check(r.returncode in (0,10,11),'STARTER')
        return dict(available=True,enabled=r.returncode==10,prior=r.returncode==11)
    check(not any(c in str(app) for c in '\r\n"%$'+chr(96)+chr(92)),'BAD_FILE')
    data=('[Desktop Entry]\nType=Application\nName=FAM Workspace\nExec="'+str(app)+'" --no-open\nTerminal=false\nX-FAM=true\n').encode()
    existing=path.read_bytes() if path.exists() else b''
    if existing and existing!=data:
        check(b'\nX-FAM=true\n' in existing,'BAD_FILE')
        if action!='on':return dict(available=True,enabled=False,prior=True)
    if action=='on':replace_file(path,data)
    if action=='off':path.unlink(missing_ok=True)
    return dict(available=True,enabled=path.is_file())
