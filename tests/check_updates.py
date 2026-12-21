"""Read-only release verification. No installs, network changes or private URLs in output."""
import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import upgrade314 as updates


def inspect(label, base, target):
    req = urllib.request.Request(base + "/stable314.bin", headers={
        "User-Agent": "Mesh/Windows", "Accept-Encoding": "identity",
    })
    with urllib.request.build_opener(updates.NoRedirect).open(req, timeout=28) as response:
        mode = response.headers.get("X-Mesh-Feed", "")
        data = response.read(16385)
    manifest = updates.signed(data)
    if mode not in {"updated", "current"}:
        raise ValueError("Mirror has not completed its last check")
    version = manifest["version"]
    if version != target:
        raise ValueError("Unexpected version")
    metadata = json.loads(base64.b64decode(json.loads(data)["payload"], validate=True))
    windows = hashlib.sha256()
    for i, offset in enumerate(range(0, manifest["size"], updates.CHUNK)):
        length = min(updates.CHUNK, manifest["size"] - offset)
        block = updates.read(base + f"/win314-{i}.bin", length)
        if len(block) != length:
            raise ValueError("Partial Windows download")
        windows.update(block)
    apk = metadata["android"]
    if not 0 < apk["size"] <= 24 * 1024**2:
        raise ValueError("Invalid APK size")
    mobile = updates.read(base + "/Mesh-" + version + ".apk", apk["size"])
    if windows.hexdigest() != manifest["sha256"] or len(mobile) != apk["size"] or hashlib.sha256(mobile).hexdigest() != apk["sha256"]:
        raise ValueError("Release data mismatch")
    print(label, version, mode, "verified Windows and Android")
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--desktop", action="store_true", help="Also read the connected local desktop's configured feed")
    parser.add_argument("--version", default=updates.VERSION)
    args = parser.parse_args()
    updates.version(args.version)
    import managed316
    origin = managed316.URL.replace("wss://", "https://", 1)
    endpoints = {"public": origin + "/install/" + "0" * 64}
    if args.desktop:
        from webcli import request
        root = Path(os.environ["LOCALAPPDATA"]) / "FAM" / "Mesh"
        local = request(root, dict(op="apk39", source="relay"))["url"].rsplit("/", 1)[0]
        if not re.fullmatch(r"https://[A-Za-z0-9.-]+(?::\d+)?/install/[0-9a-f]{64}", local):
            raise ValueError("No HTTPS update endpoint on this desktop")
        endpoints["desktop"] = local
    previous = None
    for label, address in endpoints.items():
        try:
            raw = inspect(label, address, args.version)
        except Exception as e:
            raise SystemExit(f"{label} update verification failed ({type(e).__name__})") from None
        if previous and raw != previous:
            raise SystemExit("Different signed manifests")
        previous = raw


if __name__ == "__main__":
    main()
