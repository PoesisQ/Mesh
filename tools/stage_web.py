"""Stage only public client assets. Use a fresh cloud/web directory for each release."""
import argparse
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--refresh", action="store_true", help="refresh UI files in an existing staging folder")
    args = parser.parse_args()
    dest = ROOT / "cloud" / "web"
    if dest.is_symlink() or dest.resolve() != dest:
        raise ValueError("Unexpected destination")
    if dest.exists() and any(dest.iterdir()) and not args.refresh:
        raise ValueError("Use a fresh checkout, or --refresh to keep existing update files")
    dest.mkdir(exist_ok=True)
    source = ROOT / "src" / "web"
    for path in source.iterdir():
        if not path.is_file() or path.is_symlink() or path.suffix not in {
            ".txt", ".woff2", ".webmanifest", ".css", ".js", ".png", ".svg", ".html"
        }:
            raise ValueError("Unexpected web asset " + path.name)
        if (dest / path.name).is_symlink():
            raise ValueError("Unexpected output link")
        shutil.copyfile(path, dest / path.name)
    print("Prepared web client. No deployment was made.")

if __name__ == "__main__":
    main()
