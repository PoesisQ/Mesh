"""Unpaired Windows app → public Android QR. No relay, browser login or message send."""
import asyncio
import base64
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from playwright.async_api import async_playwright
from ui_mesh import App
from reader39 import ANDROID_DOWNLOAD

async def main():
    runtime = Path(".runtime").resolve()
    runtime.mkdir(exist_ok=True)
    sdk = Path(os.environ.get("ANDROID_SDK_ROOT", Path(os.environ["LOCALAPPDATA"]) / "FAM/AndroidSDK"))
    jar = sdk / "zxing.jar"
    assert hashlib.sha256(jar.read_bytes()).hexdigest() == "8d8064c1636fdaef7189dd9055c7d59950a8940a12f2293956446ec3c109fd82"
    subprocess.run(["javac", "-cp", str(jar), "-d", str(runtime), "tests/ReadCode39.java"], check=True)
    def verify(path):
        result = subprocess.check_output(["java", "-cp", os.pathsep.join([str(jar), str(runtime)]),
                                          "ReadCode39", str(path)], text=True)
        assert result == hashlib.sha256(ANDROID_DOWNLOAD.encode()).hexdigest(), "QR target differs from source"
        print("QR decoded:", Path(path).name)
    verify("docs/images/android.png")
    setup = Path(sys.argv[1]).resolve()
    subprocess.run([str(setup), "--preview-setup"], cwd=runtime, check=True, timeout=18)
    verify(runtime / "mesh-setup-preview.png")
    with tempfile.TemporaryDirectory(dir=runtime, ignore_cleanup_errors=True) as root:
        app = App(Path(root) / "profile", str(Path(sys.argv[2]).resolve()))
        try:
            await app.ready()
            assert not (await app.post("state"))["kind"]
            data = await app.post("apk39")
            assert data["url"] == ANDROID_DOWNLOAD
            path = runtime / "download.png"
            path.write_bytes(base64.b64decode(data["qr"].split(",")[1]))
            verify(path)
            async with async_playwright() as p:
                b = await p.chromium.launch(channel="msedge", headless=True)
                page = await b.new_page(viewport={"width": 1024, "height": 740}, reduced_motion="reduce")
                await page.goto(app.url)
                await page.locator("#settings").click()
                dialog = page.locator("#layer")
                for name in ("添加设备", "安装安卓应用"):
                    await dialog.get_by_role("button", name=name, exact=True).click()
                shot = runtime / "displayed.png"
                await dialog.get_by_role("button", name="设置手机连接", exact=True).wait_for()
                await dialog.locator("img.qr").screenshot(path=shot)
                verify(shot)
                print("Unpaired download verified. No private invite used.")
                await b.close()
        finally:
            await app.end()

asyncio.run(main())
