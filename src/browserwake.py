"""Local Windows browser wake-up. Only the existing extension may claim work."""
import asyncio
import contextlib
import json
import os
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path

from native import check
from wire import encode, now, sha, word

# The clock in Automation is a wall clock shared with the encrypted journal.
OFFLINE = 40
STARTUP = 20
SETTLE = 5
ACK = 60
RETRY = 180
LIMIT = 2
DIRECTORY = re.compile(r'Default|Profile [1-9][0-9]{0,5}')
BROWSERS = {'Chrome': ('Google/Chrome', 'chrome.exe'),
            'Edge': ('Microsoft/Edge', 'msedge.exe')}


@dataclass(frozen=True)
class Target:
    browser: str
    directory: str
    executable: Path
    key: str
    label: str

    def public(self):
        return dict(key=self.key, label=self.label)


def targets():
    """Return installed, non-guest profiles. Never enumerate cookies or history."""
    if os.name != 'nt':
        return []
    choices = []
    for browser, (product, binary) in BROWSERS.items():
        apps = [Path(os.environ[base]) / product / 'Application' / binary
                for base in ('ProgramFiles', 'ProgramFiles(x86)', 'LOCALAPPDATA') if os.environ.get(base)]
        exe = next((p for p in apps if p.is_absolute() and p.is_file()), None)
        root = Path(os.environ['LOCALAPPDATA']) / product / 'User Data'
        if exe is None:
            continue
        try:
            index = root / 'Local State'
            if index.stat().st_size > 32 * 1024 * 1024:
                continue
            cache = json.loads(index.read_bytes())['profile']['info_cache']
            if not isinstance(cache, dict):
                continue
        except (OSError, ValueError, KeyError, TypeError):
            continue
        for name, meta in sorted(cache.items()):
            if not DIRECTORY.fullmatch(name) or not isinstance(meta, dict) or meta.get('is_omitted'):
                continue
            path = root / name
            try:
                if path.is_symlink() or path.resolve(strict=True) != root.resolve(strict=True) / name:
                    continue
                if not (path / 'Preferences').is_file():
                    continue
                # A removed and re-created "Profile 1" is not the same target.
                st = path.stat()
                key = sha(encode([browser, name, st.st_dev, st.st_ino, getattr(st, 'st_birthtime_ns', 0)]))
            except (OSError, RuntimeError):
                continue
            alias = str(meta.get('name') or '').strip()[:40]
            if '@' in alias:
                alias = ''
            choices.append(Target(browser, name, exe, key,
                                  ' · '.join(filter(None, [browser, alias, name]))))
    return choices


def launch(target):
    """No shell, no user URL or prompt. Open a window for the extension's background tabs."""
    check(target.browser in BROWSERS and DIRECTORY.fullmatch(target.directory), 'INVALID')
    exe = target.executable
    check(exe.is_absolute() and exe.name.lower() == BROWSERS[target.browser][1], 'INVALID')
    si = subprocess.STARTUPINFO()
    si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    si.wShowWindow = 7  # SW_SHOWMINNOACTIVE
    return subprocess.Popen([str(exe), '--profile-directory=' + target.directory,
                             '--start-minimized', '--new-window', 'about:blank'],
                            shell=False, cwd=exe.parent, startupinfo=si,
                            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL)


class BrowserWake:
    """One binding and one bounded wake attempt per extension, not per tab or job."""
    def __init__(self, auto, discover=targets, start=launch, clock=now):
        self.auto, self.node = auto, auto.node
        self.discover, self.start, self.clock = discover, start, clock
        self.bindings = self.node.data.setdefault('browserWake', {})
        self.started = clock()
        self.due = {}
        self.children = []

    def groups(self):
        result = {}
        for route in self.auto.routes.values():
            p = route.get('profile')
            if route.get('enabled') and word(p):
                result.setdefault(p, []).append(route)
        return result

    def eligible(self, row):
        if row.get('filed') or not row.get('auto') or row.get('phase') not in ('ready', 'waiting', 'unknown'):
            return False
        if row.get('problem') not in ('', None, 'SEND_UNKNOWN'):
            return False
        if row['phase'] == 'unknown' and not row.get('baseline'):
            return False
        if row['phase'] == 'ready' and (row.get('problem') or row.get('checkAt3102', 0) > self.clock()):
            return False
        r = self.auto.active(row)
        return bool(r and r['profile'] == row.get('profile34') and r['site'] == row.get('site')
                    and (r['url'] == row.get('url') or row.get('new397') and r['id'] == row.get('parent397')))

    def pending(self):
        return {row['profile34'] for row in self.auto.jobs.rows.values() if self.eligible(row)}

    def online(self, profile):
        return self.auto.heartbeat.get(profile, 0) > self.clock() - OFFLINE

    def state(self, p):
        if self.online(p):
            return 'online'
        b = self.bindings.get(p)
        if not b:
            return 'off'
        if b.get('error'):
            return b['error']
        if b.get('attempts'):
            return 'opening' if self.clock() - b['at'] < ACK else 'unanswered'
        return 'pending' if p in self.due else 'idle'

    def hint(self, p):
        return {
            'pending': '浏览器离线，即将唤醒',
            'opening': '已请求打开浏览器，等插件连接',
            'unanswered': '插件还没连上，请检查浏览器或在设置中重试',
            'missing': '浏览器或个人资料已变更，请重新选择',
            'failed': '浏览器启动失败，请检查自动唤醒设置'
        }.get(self.state(p), '等浏览器插件上线')

    def update(self, p, value):
        old = self.bindings.get(p)
        if value == old:
            return
        if value is None:
            self.bindings.pop(p, None)
        else:
            self.bindings[p] = value
        try:
            self.node.save()
        except Exception:
            if old is None:
                self.bindings.pop(p, None)
            else:
                self.bindings[p] = old
            raise

    def settled(self, p):
        b = self.bindings[p]
        base = dict(target=b['target'], fresh=self.auto.builds.get(p, 0) >= 3970
                    if p in self.auto.builds else b.get('fresh', False))
        self.update(p, base)
        self.due.pop(p, None)

    async def command(self, a):
        choices = await asyncio.to_thread(self.discover)
        groups = self.groups()
        cmd = a.get('cmd', 'list')
        if cmd != 'list':
            p, target = a.get('profile'), a.get('target')
            check(word(p) and p in groups, 'NOT_FOUND')
            if cmd == 'set':
                check(target == '' or any(x.key == target for x in choices), 'WAKE_MISSING')
                check(not target or all(q == p or b['target'] != target for q, b in self.bindings.items()
                                        if q in groups), 'WAKE_DUPLICATE')
                if not target:
                    self.update(p, None)
                elif self.bindings.get(p, {}).get('target') != target:
                    self.update(p, dict(target=target, fresh=self.auto.builds.get(p, 0) >= 3970))
                self.due.pop(p, None)
            elif cmd == 'retry':
                check(p in self.bindings and not self.online(p) and p in self.pending(), 'STALE')
                check(self.state(p) != 'opening', 'BUSY')
                self.settled(p)
                self.due[p] = self.clock()
            else:
                check(False, 'INVALID')
        pending = self.pending()
        profiles = []
        for p, routes in groups.items():
            b = self.bindings.get(p, {})
            profiles.append(dict(profile=p, sites=sorted({r['site'] for r in routes}),
                                 example=routes[0]['title'], target=b.get('target', ''),
                                 state=self.state(p), pending=p in pending,
                                 attempts=b.get('attempts', 0)))
        return dict(profiles=profiles, choices=[x.public() for x in choices])

    async def tick(self):
        self.children[:] = [child for child in self.children if child.poll() is None]
        if not self.bindings:
            return
        groups, pending = self.groups(), self.pending()
        for p, b in list(self.bindings.items()):
            if self.bindings.get(p) is not b:
                continue
            if p not in groups:
                self.update(p, None)
                self.due.pop(p, None)
                continue
            if self.online(p) or p not in pending:
                self.settled(p)
                continue
            due = self.due.setdefault(p, max(self.started + STARTUP, self.clock() + SETTLE))
            # Don't create more windows if the first request was accepted but the
            # extension is disabled, signed out or belongs to another profile.
            if b.get('attempts'):
                if b.get('error') != 'failed' or b['attempts'] >= LIMIT:
                    continue
                due = max(due, b['at'] + RETRY)
            if self.clock() < due:
                continue
            choices = await asyncio.to_thread(self.discover)
            # The native port can reconnect or the user can revoke a route
            # while the filesystem is being checked. Re-evaluate on the event loop.
            if self.bindings.get(p) is not b or self.online(p) or p not in self.pending():
                continue
            target = next((x for x in choices if x.key == b['target']), None)
            record = dict(b, at=self.clock(), attempts=b.get('attempts', 0) + 1, error='')
            if not target:
                self.update(p, dict(record, error='missing'))
                continue
            # Persist first: even a crash after CreateProcess cannot loop on restart.
            self.update(p, record)
            try:
                self.children.append(self.start(target))
            except (OSError, ValueError, subprocess.SubprocessError):
                self.update(p, dict(record, error='failed'))

    async def run(self):
        while True:
            await asyncio.sleep(3)
            # Keep a discovery or storage failure out of the delivery loop.
            with contextlib.suppress(Exception):
                await self.tick()
