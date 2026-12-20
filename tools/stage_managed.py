"""Copy only the public web client and optional verified release into the managed deployment."""
from pathlib import Path
import argparse
import hashlib
import shutil

ROOT=Path(__file__).resolve().parents[1]
def digest(b):return hashlib.sha256(b).hexdigest()
def main():
    p=argparse.ArgumentParser()
    p.add_argument('--release',action='store_true')
    release=p.parse_args().release
    dst=ROOT/'cloud/shared/public'
    dst.mkdir(exist_ok=True)
    if dst.resolve()!=dst:raise ValueError('destination')
    src=ROOT/'src/web'
    assets={x.name:x for x in src.iterdir()}
    if any(not p.is_file() or p.is_symlink() or p.suffix not in {
            '.txt','.woff2','.css','.js','.html','.webmanifest','.png','.svg'
    } for p in assets.values()):raise ValueError('source')
    if release:
        import sys
        sys.path.insert(0,str(ROOT/'src'))
        from upgrade314 import VERSION,signed
        channel=ROOT/'cloud/web'
        metadata=signed((channel/'stable314.bin').read_bytes())
        if metadata['version']!=VERSION:raise ValueError('version')
        win=(ROOT/'dist/github/Mesh-Windows-x64.exe').read_bytes()
        if digest(win)!=metadata['sha256']:raise ValueError('windows')
        chunks=sorted(channel.glob('win314-*.bin'))
        if win!=b''.join(x.read_bytes() for x in chunks):raise ValueError('parts')
        if (ROOT/'dist/github/Mesh-Android.apk').read_bytes()!=(channel/'android39.bin').read_bytes():raise ValueError('apk')
        for name in ['stable314.bin','android39.bin']+[x.name for x in chunks]:assets[name]=channel/name
    if any(x.name not in assets and x.name!='_headers' or x.is_symlink() or not x.is_file() for x in dst.iterdir()):
        raise ValueError('Use an empty staging directory for this release.')
    for name,path in assets.items():
        if path.is_symlink() or path.stat().st_size>25*1024**2:raise ValueError(name)
        shutil.copyfile(path,dst/name)
    (dst/'_headers').write_text("""/*
  Cache-Control: no-cache
  Referrer-Policy: no-referrer
  X-Content-Type-Options: nosniff
  Content-Security-Policy: default-src 'self'; font-src 'self' blob: data:; base-uri 'none'; frame-ancestors 'none'; object-src 'none'; form-action 'none'; img-src 'self' data: blob:; media-src 'self' blob:; connect-src 'self' wss:; style-src 'self' 'unsafe-inline'
""",encoding='utf8')
    print('Staged',len(assets),'public assets')
if __name__=='__main__':main()
