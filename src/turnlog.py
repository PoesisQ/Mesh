"""Public progress, separate from the transcript, model context and execution state."""
import asyncio
import hashlib
import json
from datetime import datetime
from pathlib import Path

WINDOW = 8 * 1024 * 1024
REPLAY_STEP = 8 * 1024 * 1024
MAX_LINE = 512 * 1024
KEEP = 12
ACTIONS = {
    'commandExecution': '运行命令', 'fileChange': '修改文件',
    'mcpToolCall': '调用工具', 'dynamicToolCall': '调用工具',
    'webSearch': '查找资料', 'collabAgentToolCall': '协作',
    'imageView': '查看图片', 'contextCompaction': '整理上下文',
    'extension': '使用扩展', 'subAgentActivity': '协作',
    'fileRead': '读取文件', 'fileSearch': '查找文件',
}


def seconds(value):
    try:
        if isinstance(value, str) and not value.isdigit():
            date = datetime.fromisoformat(value)
            if date.tzinfo is None:
                return None
            value = date.timestamp()
        n = int(value)
        if n >= 10**12:
            n //= 1000
        return n if 946684800 <= n < 253402300800 else None
    except (ValueError, TypeError, OverflowError, OSError):
        return None


def timed(row, *values):
    for v in values:
        when = seconds(v)
        if when:
            return dict(row, at=when)
    return row


def key(row):
    return row['role'], hashlib.sha256(row['text'].strip().encode('utf8', 'replace')).digest()


def hydrate(rows, previous):
    """A driver can omit times on reload. Never guess between repeated messages."""
    if not previous or all(r.get('at') for r in rows):
        return rows
    index = {}
    for r in previous:
        k = key(r)
        index[k] = None if k in index else r.get('at')
    return match(rows, index)


def match(rows, index):
    if not index:
        return rows
    seen = set()
    ambiguous = set()
    keys = [key(r) for r in rows]
    for k in keys:
        if k in seen:
            ambiguous.add(k)
        seen.add(k)
    return [r if r.get('at') or k in ambiguous or not index.get(k)
            else dict(r, at=index[k]) for r, k in zip(rows, keys)]


def started(state, kind, at):
    if kind in ACTIONS:
        state.update(current=ACTIONS[kind], currentAt=at, lastAt=at)


def record(state, kind, at, text=''):
    if kind == 'commentary' and isinstance(text, str) and text.strip():
        text = text.strip()
        text = text[:599] + '…' if len(text) > 600 else text
        steps = state.setdefault('steps', [])
        if not steps or steps[-1]['text'] != text:
            steps.append(dict(text=text, at=at))
            del steps[:-KEEP]
    elif kind in ACTIONS:
        label=ACTIONS[kind]
        if label==state.get('current'):
            state.pop('current',None)
            state.pop('currentAt',None)
        # Replace rather than mutate rows already handed to the UI thread.
        recent=state.get('recent',[])
        if recent and recent[-1]['label']==label:
            recent=recent[:-1]+[dict(recent[-1],at=at,n=recent[-1]['n']+1)]
        else:
            recent=recent[-5:]+[dict(label=label,at=at,n=1)]
        state.update(activity=label, activityAt=at, count=state.get('count', 0) + 1,recent=recent)
    else:
        return
    state['lastAt'] = at


class Tail:
    """A bounded initial seek and incremental complete lines only. No log writes."""
    def __init__(self):
        self.pos = 0
        self.signature = None
        self.skip = False
        self.times = {}
        self.state = {}
        self.turn = self.root = ''
        self.ended = False
        self.older = None
        self.replay = None
        self.pending = False

    def event(self, obj, tid):
        data = obj['payload']
        if data.get('thread_id', tid) != tid:
            return
        event = data['type']
        turn = data.get('turn_id') or ''
        root = data.get('root_turn_id') or turn
        if event == 'task_started':
            if root and root == turn:
                self.older = self.replay = None
            if root != self.root:
                self.state = {}
            self.state.pop('endedAt', None)
            self.turn, self.root, self.ended = turn, root, False
            when = seconds(data.get('started_at')) or seconds(obj.get('timestamp'))
            if when:
                self.state.setdefault('startedAt', when)
            return
        if event not in ('task_complete', 'turn_aborted', 'item_completed', 'item_started',
                         'agent_message', 'token_count', 'exec_command_begin'):
            return
        if turn and self.turn and turn != self.turn:
            return
        if turn and not self.turn:
            self.turn, self.root = turn, root
        if event in ('task_complete', 'turn_aborted'):
            self.ended = True
            self.state.pop('current',None)
            self.state.pop('currentAt',None)
            self.state['endedAt'] = seconds(data.get('completed_at')) or seconds(obj.get('timestamp'))
            if seconds(data.get('started_at')):
                self.state.setdefault('startedAt', seconds(data['started_at']))
            return
        if self.ended:
            return
        at = seconds(data.get('completed_at_ms')) or seconds(obj.get('timestamp'))
        if event=='token_count':
            # A real event from this turn, never a polling timestamp or a token total.
            if at:self.state['observedAt']=at
            return
        if event=='exec_command_begin':
            started(self.state,'commandExecution',at)
            return
        if event=='item_started':
            kind=data['item']['type']
            started(self.state,kind[:1].lower()+kind[1:],at)
            return
        if event == 'agent_message' and data.get('phase') == 'commentary':
            record(self.state, 'commentary', at, data.get('message'))
        if event != 'item_completed':
            return
        item = data['item']
        kind = item['type']
        if kind in ('AgentMessage', 'UserMessage'):
            body = '\n'.join(x['text'] for x in item.get('content', [])
                             if x.get('type') in ('Text', 'text') and isinstance(x.get('text'), str))
            user = kind == 'UserMessage'
            if not user and item.get('phase') == 'commentary':
                record(self.state, 'commentary', at, body)
            elif body and (user or item.get('phase') in ('final_answer', None)):
                k = key(dict(role='user' if user else 'agent', text=body))
                if len(self.times) >= 240:
                    self.times.pop(next(iter(self.times)))
                self.times[k] = None if k in self.times else (seconds(data.get('started_at_ms')) if user else None) or at
        elif isinstance(kind, str):
            record(self.state, kind[:1].lower() + kind[1:], at)

    def consume(self, f, tid, end, budget):
        # Budget ends between records. A partial last line stays pending until
        # the writer finishes it, including when it contains split UTF-8.
        stop = min(end, self.pos + budget)
        f.seek(self.pos)
        while self.pos < stop:
            line = f.readline(min(end - self.pos, MAX_LINE))
            if not line:
                break
            if not line.endswith(b'\n'):
                if len(line) < MAX_LINE:
                    break
                self.skip = True
                self.pos += len(line)
                continue
            self.pos += len(line)
            if self.skip:
                self.skip = False
                continue
            if b'"event_msg"' not in line[:256] or b'"Reasoning"' in line[:384]:
                continue
            try:
                obj = json.loads(line)
                if obj.get('type') == 'event_msg':
                    self.event(obj, tid)
            except (ValueError, TypeError, KeyError, AttributeError, RecursionError):
                continue

    def find_start(self, f, tid, end):
        # Search one strip per tick. Overlap includes the JSON header and a
        # split marker, without treating text quoted in another event as a start.
        high = self.older
        self.older = low = max(0, high - REPLAY_STEP)
        left = max(0, low - 4096)
        f.seek(left)
        block = f.read(min(end, high + 32) - left)
        i = len(block)
        while True:
            i = block.rfind(b'"task_started"', low-left, i)
            if i < 0:
                return
            if i >= high-left:
                continue
            begin = block.rfind(b'\n', 0, i) + 1
            if not begin and left:
                continue
            f.seek(left + begin)
            line = f.readline(min(end - left - begin, MAX_LINE))
            if not line.endswith(b'\n'):
                continue
            try:
                obj = json.loads(line)
                data = obj['payload']
                if (obj.get('type') != 'event_msg' or data.get('type') != 'task_started'
                        or data.get('thread_id', tid) != tid):
                    continue
                turn = data.get('turn_id')
                root = data.get('root_turn_id') or turn
            except (ValueError, TypeError, KeyError, AttributeError, RecursionError):
                continue
            if not turn or (self.root and self.root != root and self.turn != self.root):
                self.older = 0
                return
            if root == turn:
                self.replay = Tail()
                self.replay.pos = left + begin
                return

    def recover(self, f, tid):
        # The hot tail keeps following the writer. Publish the historical pass
        # only once it reaches the exact same byte and the same turn.
        if self.replay is None and self.older:
            self.find_start(f, tid, self.pos)
        shadow = self.replay
        if shadow is None:
            return
        shadow.consume(f, tid, self.pos, REPLAY_STEP)
        if shadow.pos < self.pos:
            return
        self.replay = None
        self.older = 0
        if shadow.ended or not shadow.turn or (self.turn and self.turn != shadow.turn):
            return
        self.older = None
        self.turn, self.root = shadow.turn, shadow.root
        self.state, self.times = shadow.state, shadow.times

    def read(self, path, tid, active=False):
        st = path.stat()
        signature = st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns
        if signature == self.signature and not self.pending and not (active and not self.ended and (self.older or self.replay)):
            return
        if signature != self.signature and (self.signature is None or signature[:2] != self.signature[:2]
                                           or st.st_size <= self.signature[2]):
            self.__init__()
        if st.st_size - self.pos > WINDOW and not (active and self.signature):
            # Skip to the visible end first. Never splice an unobserved range
            # into the previous turn, even if the file grew in a single write.
            self.__init__()
            self.pos = st.st_size - WINDOW
            self.skip = True
            self.older = st.st_size
        with path.open('rb') as f:
            old = self.pos
            self.consume(f, tid, st.st_size, WINDOW)
            # A large tool result can exceed a whole read budget. On the live
            # cursor, drain it in slices without forgetting earlier actions.
            self.pending = self.pos < st.st_size and self.pos - old >= WINDOW
            if active and not self.ended and self.older is not None:
                self.recover(f, tid)
        self.signature = signature


def scan(cursors, sources, active=()):
    for tid in cursors.keys() - sources.keys():
        del cursors[tid]
    result = {}
    for tid, path in sources.items():
        if tid not in cursors or cursors[tid][0] != path:
            cursors[tid] = (path, Tail())
        tail = cursors[tid][1]
        try:
            tail.read(Path(path), tid, tid in active)
        except (OSError, ValueError):
            cursors.pop(tid, None)
            continue
        # Immutable snapshots cross the worker/event loop boundary.
        state = dict(tail.state, steps=list(tail.state.get('steps', [])))
        if tail.pending:
            state['coverage'] = 'loading'
        elif tail.older is not None:
            state['coverage'] = 'loading' if tid in active and not tail.ended and (tail.older or tail.replay) else 'recent'
        result[tid] = (tail.turn, tail.ended, state, tail.times.copy())
    return result


async def monitor(n):
    cursors = {}
    while True:
        sources = {c['native']: n.sources37[c['native']] for c in n.chats.values()
                   if c.get('provider') in ('codex', 'route') and not c.get('readonly')
                   and c.get('native') in n.sources37}
        active = {c.get('native') for c in n.chats.values() if c.get('isolated37')
                  or c.get('serviceTurn35') or c.get('external') or c.get('id') in n.locks}
        snapshot = await asyncio.to_thread(scan, cursors, sources, active)
        if snapshot != n.turnlogs:
            n.turnlogs = snapshot
            n.changed()
        catching_up = any(state.get('coverage') == 'loading' for _, _, state, _ in snapshot.values())
        await asyncio.sleep(.15 if catching_up else 1.5)


def display(node, c, rows, control, execution):
    """Use the existing chat grant. An observation never acquires a writer or ends a turn."""
    if c.get('readonly') or c.get('provider') not in ('codex', 'route','agy'):
        return rows, None
    host = getattr(node, 'core', node)
    log = getattr(host, 'turnlogs', {}).get(c.get('native')) if c.get('provider')!='agy' else None
    progress = {}
    if log:
        turn, ended, state, index = log
        rows = match(rows, index)
        owner = (getattr(control, 'turn', None) or getattr(control, 'desktopTurn393', None)
                 or execution.get('isolated37') or execution.get('ownerTurn'))
        if (not owner or owner == turn) and (not control or owner) and not (ended and (control or execution.get('external'))):
            progress = state
        start = getattr(host, 'starts316', {}).get(c.get('native'))
        if start and (owner or turn) == start[0] and not progress.get('startedAt'):
            progress = dict(progress, startedAt=seconds(start[1]))
            if not turn and not ended and (state.get('observedAt') or 0)>=(progress['startedAt'] or 1):
                progress['observedAt']=state['observedAt']
    if control:
        live = getattr(control, 'public316', {})
        if (live.get('lastAt') or 0) >= (progress.get('lastAt') or 0) and live:
            progress = dict(live, steps=live.get('steps') or progress.get('steps', []),
                            observedAt=progress.get('observedAt'),startedAt=progress.get('startedAt'))
        progress = dict(progress, startedAt=progress.get('startedAt') or getattr(control, 'submitted316', None))
        if getattr(control, 'prompt316', None):
            progress['prompt'] = dict(text=control.prompt316, at=control.submitted316)
    if not control and not execution.get('external') and not progress.get('endedAt'):
        progress = {}
    if not any(progress.get(k) for k in ('steps','activity','startedAt','current','observedAt')):
        return rows, None
    return rows, progress


def read_times(work, tid):
    # Summary pages contain public rows only. Do not resume a thread for timestamps.
    import history37
    import native
    with native.Pipe('codex', work) as pipe:
        turns = history37.page(pipe, tid, 64)['data']
    return native.final_rows(dict(turns=turns[::-1]), True)


async def backfill(n):
    """Upgrade already attached old rows, without changing the revision or last activity."""
    work = n.root / 'discovery' / 'codex'
    await asyncio.sleep(3)
    for c in sorted(list(n.chats.values()), key=lambda v: v.get('updated') or 0, reverse=True):
        tid, rows = c.get('native'), c.get('rows', [])
        if (not tid or c.get('readonly') or c.get('provider') not in ('codex', 'route')
                or not any(not r.get('at') for r in rows)):
            continue
        try:
            prior = await asyncio.to_thread(read_times, work, tid)
        except Exception:
            continue
        if n.chats.get(c['id']) is not c or c.get('native') != tid or c.get('rows') is not rows:
            continue
        updated = hydrate(rows, prior)
        if updated != rows:
            c['rows'] = updated
            n.changed()
        await asyncio.sleep(.25)
