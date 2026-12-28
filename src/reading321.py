"""Read-only message index. Receipts carry one small window, never a whole transcript."""
import asyncio
import hashlib
import json
import re
import time
from collections import OrderedDict
from native import check, Problem

PART = 68000
INDEX = 256
HEADING = re.compile(r'(?m)^#{1,2}[ \t]+(.{1,140})$')
LESSON = re.compile(r'第\s*[一二三四五六七八九十百零〇两\d]+\s*[讲课章节回]')


def caption(text):
    intro = text[:3500]
    headings = HEADING.findall(intro)
    title = next((h for h in headings if LESSON.search(h)), None) or next(iter(headings), '')
    return ' '.join((title or intro[:180]).replace('**', '').split())[:66], bool(title)


def origin(c):
    w = c.get('watch') or {}
    return (c['provider'], c.get('native') or w.get('id'), w.get('origin') or c.get('agy', 'cli'))


def read(root, source, cwd, local):
    import native, history37
    provider, tid, mode = source
    if not tid:
        return local
    check(native.permitted_id(tid), 'WRONG_THREAD')
    if provider == 'agy':
        return native.read_agy(cwd if history37.present(cwd) else root/'discovery'/'agy', tid, mode)
    # Effectively unbounded, with cursor validation and no second full-tools request.
    with native.Pipe('codex', root/'discovery'/'codex') as q:
        return history37.read(q, tid, None)['rows']


class Book:
    def __init__(self, rows):
        self.at = time.monotonic()
        self.rows, self.index, self.size = [], [], 0
        repeats = {}
        version = hashlib.sha256()
        for r in rows:
            text = r['text']
            role = r['role']
            if not text or role not in ('user', 'agent', 'assistant'):
                continue
            body = text.encode()
            self.size += max(len(body), len(text)*2) + 400
            digest = hashlib.blake2s(body, digest_size=12, person=role[:8].encode()).hexdigest()
            repeats[digest] = repeats.get(digest, 0) + 1
            key = digest + '.' + str(repeats[digest])
            version.update(key.encode())
            title, heading = caption(text)
            self.index.append([key, role, title, r.get('at'), len(text), heading])
            self.rows.append(dict(role=role, text=text, at=r.get('at')))
        self.version = version.hexdigest()[:32]

    def page(self, data):
        def offset(k):
            n = data.get(k, 0)
            check(type(n) is int and n >= 0, 'INVALID')
            return n
        total = len(self.rows)
        result = dict(version=self.version, total=total)
        if data.get('version'):
            check(data['version'] == self.version, 'STALE')
        if 'i' not in data:
            start = offset('start')
            return dict(result, start=start, index=self.index[start:start + INDEX])
        i, pos = offset('i'), offset('pos')
        check(i < total and data.get('version') and pos < len(self.rows[i]['text']), 'STALE')
        end = offset('end') if 'end' in data else i + 1
        check(i < end <= min(i+24, total), 'INVALID')
        block, left = [], PART
        while i < end and left:
            r = self.rows[i]
            part = r['text'][pos:pos + left]
            block.append(dict(r, text=part))
            left -= len(part)
            pos += len(part)
            if pos == len(r['text']):
                i, pos = i + 1, 0
        return dict(result, rows=block, next=i, pos=pos)


async def fetch(node, data, valid=lambda: None):
    """Cache by local chat and native origin. Check the current grant even for hits."""
    check(isinstance(data, dict) and isinstance(data.get('cid'), str), 'INVALID')
    cid = data['cid']
    valid()
    c = node.chats.get(cid)
    check(c, 'NOT_FOUND')
    key = (cid, origin(c))
    cache = vars(node).setdefault('_books321', OrderedDict())
    pending = vars(node).setdefault('_reads321', {})
    book = cache.get(key)
    stamp = (c.get('updated'), len(c['rows']), hash(c['rows'][-1]['text']) if c['rows'] else None)
    if not book or (not data.get('version') and
                    (stamp != book.stamp or time.monotonic()-book.at > 90 or data.get('refresh'))):
        async def build():
            try:
                rows = await asyncio.to_thread(read, node.root, key[1], c.get('cwd'), list(c['rows']))
                b = await asyncio.to_thread(Book, rows)
                b.stamp = stamp
                if node.chats.get(cid) is c and origin(c) == key[1]:
                    cache[key] = b
                    cache.move_to_end(key)
                    while len(cache) > 1 and (len(cache) > 8 or sum(x.size for x in cache.values()) > 32*1024**2):
                        cache.popitem(last=False)
                return b
            finally:
                pending.pop(key, None)
        if key not in pending:
            check(len(pending) < 4, 'CAPACITY')
            pending[key] = asyncio.create_task(build())
        book = await asyncio.shield(pending[key])
    else:
        cache.move_to_end(key)
    valid()
    check(node.chats.get(cid) is c and origin(c) == key[1], 'STALE')
    result = book.page(data)
    # File authorization must use complete lines, even when a URL spans two packets.
    refs = None
    if 'i' in data and not result['pos']:
        start = data.get('first', data['i'])
        check(type(start) is int and 0 <= start <= data['i'] and result['next'] - start <= 24, 'INVALID')
        refs = dict(rows=book.rows[start:result['next']])
    return result, refs


async def remote(edge, data):
    from wire import uid, now
    edge.can_send()
    check(edge.remote.get('reading321'), 'OLD_VERSION')
    k = uid()
    pending = vars(edge).setdefault('pending310', {})
    fut = pending[k] = asyncio.get_running_loop().create_future()
    grant = edge.remote['grant']
    edge.out[k] = dict(id=k, op='native34', action='reading321', grant=grant, until=now()+175, data=data)
    edge.changed()
    try:
        reply = await asyncio.wait_for(fut, 175)
        check(edge.link.ready and grant == edge.remote.get('grant'), 'REVOKED')
        check(reply.get('state') == 'done', reply.get('reason') or 'NOT_FOUND')
        return json.loads(reply['reply'])
    except asyncio.TimeoutError:
        raise Problem('TIMEOUT') from None
    finally:
        pending.pop(k, None)
        edge.out.pop(k, None)


def paragraph(owner, scope, request, rows=None):
    """Keep oversized provider messages atomic for Markdown, split only the wire representation."""
    from wire import uid
    now = time.monotonic()
    saved = vars(owner).setdefault('_texts321', OrderedDict())
    while saved and next(iter(saved.values()))[0] < now-300:
        saved.popitem(last=False)
    if rows is not None:
        if not request.get('chunks321'):
            return rows
        out=[]
        for row in rows:
            if len(row['text']) <= PART:
                out.append(row)
                continue
            token=uid()
            while len(saved)>=12:saved.popitem(last=False)
            saved[token]=(now,scope,row['text'])
            out.append(dict(row,text=row['text'][:PART],part321=token))
        return out
    token=request['part321']
    at=request.get('offset')
    check(isinstance(token,str) and token in saved and saved[token][1]==scope,'STALE')
    text=saved[token][2]
    check(type(at) is int and 0<at<len(text),'INVALID')
    end=min(at+PART,len(text))
    return dict(text=text[at:end],offset=end,more=end<len(text))
