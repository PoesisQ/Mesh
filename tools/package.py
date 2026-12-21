"""Produce the GitHub release from already signed local builds. No publishing."""
import base64
import hashlib
import json
import shutil
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from upgrade314 import CHUNK, VERSION, signed

DIST = ROOT / "dist"
OUT = DIST / "github"
WEB = ROOT / "cloud" / "web"
EXTENSION = "connect.html connect.js history311.js icon128.png icon16.png icon32.png icon48.png manifest.json runner.js site.js"
RELAY = "README.md Start-Relay.cmd check-relay.mjs deploy.mjs worker.mjs channel.mjs wrangler.toml"


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def create_zip(target, base, files):
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for name in sorted(files):
            item = base / name
            if item.resolve() != item or not item.is_file():
                raise ValueError(name)
            data = item.read_bytes()
            if name.endswith(".cmd"):
                data = data.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
            zi = zipfile.ZipInfo(name)
            zi.create_system = 0
            z.writestr(zi, data, zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(target) as z:
        if z.testzip() or sorted(z.namelist()) != sorted(files):
            raise ValueError(target)


def main():
    blob = (WEB / "stable314.bin").read_bytes()
    if signed(blob)["version"] != VERSION:
        raise ValueError("Unexpected update version")
    release = json.loads(base64.b64decode(json.loads(blob)["payload"], validate=True))
    windows = DIST / f"Mesh-{VERSION}.exe"
    android = DIST / f"Mesh-{VERSION}.apk"
    for system, path in [("windows", windows), ("android", android)]:
        spec = release[system]
        if path.stat().st_size != spec["size"] or digest(path) != spec["sha256"]:
            raise ValueError(f"{system} differs from signed manifest")
    if digest(WEB / "android39.bin") != digest(android):
        raise ValueError("Different Android update package")

    assets = {"android39.bin", "stable314.bin"}
    with windows.open("rb") as f:
        for index in range((windows.stat().st_size + CHUNK - 1) // CHUNK):
            name = f"win314-{index}.bin"
            if f.read(CHUNK) != (WEB / name).read_bytes():
                raise ValueError("Different Windows update part")
            assets.add(name)
    for p in (ROOT / "src" / "web").iterdir():
        if p.is_symlink() or not p.is_file() or digest(p) != digest(WEB / p.name):
            raise ValueError(p)
        assets.add(p.name)
    if {p.name for p in WEB.iterdir()} != assets:
        raise ValueError("Unexpected staging contents")

    products = ["Mesh-Windows-x64.exe", "Mesh-Android.apk", "Mesh-Web-Control.zip",
                "Mesh-Relay.zip", "Mesh-Android-QR.png"]
    if OUT.resolve() != OUT:
        raise ValueError(OUT)
    OUT.mkdir(exist_ok=True)
    if any(p.is_symlink() or not p.is_file() or p.name not in products + ["SHA256SUMS.txt"]
           for p in OUT.iterdir()):
        raise ValueError("Use a clean release directory")
    shutil.copyfile(windows, OUT / products[0])
    shutil.copyfile(android, OUT / products[1])
    create_zip(OUT / products[2], ROOT / "web-control", EXTENSION.split())
    create_zip(OUT / products[3], ROOT / "cloud", RELAY.split() + ["web/" + a for a in assets])
    shutil.copyfile(ROOT / "docs" / "images" / "android.png", OUT / products[4])
    checksums = "".join(f"{digest(OUT / name)}  {name}\n" for name in sorted(products))
    (OUT / "SHA256SUMS.txt").write_bytes(checksums.encode("ascii"))
    print(checksums, end="")


if __name__ == "__main__":
    main()
