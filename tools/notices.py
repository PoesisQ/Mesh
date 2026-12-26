"""Collect the notices from this build environment, without local installation paths."""
import sys
from importlib.metadata import distribution
from pathlib import Path

def main(output):
    root = Path(__file__).resolve().parents[1]
    notices = []
    def add(label, file):
        notices.append(label + "\n" + "-" * 60 + "\n" + Path(file).read_text(encoding="utf-8-sig"))
    add("Python " + sys.version.split()[0], Path(sys.base_prefix) / "LICENSE.txt")
    for name in ("aiohttp aiohappyeyeballs aiosignal attrs cffi cryptography frozenlist "
                 "h11 idna multidict pillow propcache pycparser segno typing-extensions "
                 "wsproto yarl zstandard pyinstaller").split():
        package = distribution(name)
        texts = [x for x in package.files if x.name.upper().startswith(("LICENSE", "COPYING"))
                 and x.suffix not in (".py", ".pyc")]
        if not texts:
            raise ValueError("Missing notice for " + name)
        for x in texts:
            add(f"{name} {package.version} / {x.name}", package.locate_file(x))
    add("Zstandard library", root / "tools" / "Zstd-LICENSE.txt")
    for file in ("dmsans", "notosanssc", "katex3111", "highlight3151", "pdf311", "markdown39"):
        add(file, root / "src" / "web" / (file + ".txt"))
    Path(output).write_text("\n\n".join(notices), encoding="utf-8")

if __name__ == "__main__":
    main(sys.argv[1])
