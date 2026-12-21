"""Attach the official release mirror. The optional self-host config stays standalone."""
import argparse
import os
from pathlib import Path
import re
import subprocess
import tempfile
import tomllib

ROOT = Path(__file__).resolve().parents[1]
CLOUD = ROOT / "cloud"
FEED = CLOUD / "updates" / "wrangler.toml"


def release_config(directory):
    source = (directory / "wrangler.toml").read_text("utf8")
    feed = tomllib.loads(FEED.read_text("utf8"))
    return source.rstrip() + f'''

[[durable_objects.bindings]]
name = "MESH_RELEASES"
class_name = "ReleaseStore"
script_name = "{feed['name']}"
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", choices=("updates", "shared", "private"))
    parser.add_argument("--private-name", help="Existing private Worker name. Retain its remote variables.")
    parser.add_argument("--deploy", action="store_true", help="Default is a local dry run")
    args = parser.parse_args()
    if args.target == "private":
        if not re.fullmatch("[a-z][a-z0-9-]{0,61}[a-z0-9]", args.private_name or ""):
            parser.error("Specify the existing Worker with --private-name")
        for config in (FEED, CLOUD / "shared" / "wrangler.toml"):
            if tomllib.loads(config.read_text("utf8"))["name"] == args.private_name:
                parser.error("Use a separate private Worker")
    elif args.private_name:
        parser.error("--private-name is for private only")

    tools = Path(os.environ.get("FAM_DEPLOY_TOOLS") or Path(os.getenv("LOCALAPPDATA", Path.home())) / "FAM" / "cloud-cli")
    cli = tools / "node_modules" / "wrangler" / "bin" / "wrangler.js"
    if not cli.is_file():
        parser.error("Install the Mesh Wrangler tools first")
    env = {**os.environ, "WRANGLER_SEND_METRICS": "false", "npm_config_prefix": str(tools)}
    cmd = ["node", str(cli), "deploy"]
    if not args.deploy:
        cmd.append("--dry-run")
    if args.target == "updates":
        subprocess.run(cmd + ["--config", str(FEED)], check=True, env=env, cwd=FEED.parent)
        return
    directory = CLOUD if args.target == "private" else CLOUD / "shared"
    if args.target == "private":
        cmd += ["--name", args.private_name, "--keep-vars"]
    if args.deploy:
        # Only the prepared assets verified against the signed GitHub products.
        subprocess.run([os.sys.executable, "-B", str(ROOT / "tools" / "stage_managed.py"), "--release"],
                       check=True, cwd=ROOT, env=env)
        source = directory / ("web" if args.target == "private" else "public")
        if args.target == "private":
            public = CLOUD / "shared" / "public"
            wanted = {p.name for p in public.iterdir()} - {"_headers"}
            if source.resolve() != source or {p.name for p in source.iterdir()} != wanted or any(
                    (source / n).resolve() != source / n or
                    (source / n).read_bytes() != (public / n).read_bytes() for n in wanted):
                raise ValueError("Unexpected private deployment assets")
    with tempfile.NamedTemporaryFile(mode="w", dir=directory, prefix=".mesh-official-",
                                     suffix=".toml", encoding="utf8", delete=False) as tmp:
        tmp.write(release_config(directory))
    try:
        subprocess.run(cmd + ["--config", tmp.name], check=True, cwd=directory, env=env)
    finally:
        Path(tmp.name).unlink(missing_ok=True)


if __name__ == "__main__":
    main()
