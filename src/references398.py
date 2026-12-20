"""Owner-only, click-to-fetch paths from a specific conversation. No new permanent share."""
import asyncio
import hashlib
import os
import secrets
import time

import library392
import reader39
import storage35
from desk import check, file_label, safe_error, Problem
from wire import FILE_MAX, b64, now, sha, word
from transfers import BLOCK, unit398


def allowed(edge, cid):
    return (word(cid) and library392.role(edge) == 'control' and cid in edge.chats
            and cid in edge.access and cid not in library392.denied(edge)
            and (edge.access[cid] == 'write' or cid in edge.opened392))


def remember(edge, cid, result):
    """An older history window is valid only for this live edge + grant."""
    if not allowed(edge, cid):
        return
    pages = edge.pages398
    while len(pages) >= 10:
        pages.pop(next(iter(pages)))
    chat = edge.chats[cid]
    page = dict(id=cid, cwd=chat.get('cwd'), needsFolder37=chat.get('needsFolder37'),
                rows=result['rows'])
    token = secrets.token_hex(24)
    pages[token] = (edge.version, time.monotonic(), page)
    result['refPage'] = token


def ident(stat):
    return stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns


def read_checked(path, identity, offset=None, unit=BLOCK):
    """Verify the file identity before and after each independent read."""
    check(ident(reader39.verified_file(path)) == identity, 'REF_CHANGED')
    try:
        with path.open('rb') as stream:
            check(ident(os.fstat(stream.fileno())) == identity, 'REF_CHANGED')
            if offset is None:
                h = hashlib.sha256()
                while part := stream.read(BLOCK):
                    h.update(part)
                result = h.hexdigest()
            else:
                count = min(unit, identity[2] - offset)
                check(count > 0, 'REF_CHANGED')
                stream.seek(offset)
                result = stream.read(count)
                check(len(result) == count, 'REF_CHANGED')
            check(ident(os.fstat(stream.fileno())) == identity, 'REF_CHANGED')
            return result
    except (FileNotFoundError, NotADirectoryError):
        raise Problem('REF_MISSING')
    except PermissionError:
        raise Problem('REF_PERMISSION')
    except OSError:
        raise Problem('REF_IO')


def prepare(edge, cid, target, page, maximum):
    # Local reference parsing checks the *host's* transcript, volume, private
    # locations, credential files, and reparse points. Never use caller-supplied rows.
    path = reader39.reference(edge.core, dict(cid=cid, target=target, manual=True), page)
    return prepare_path(path,maximum)


def prepare_path(path,maximum):
    name = file_label(path.name)
    signature = ident(reader39.verified_file(path))
    check(signature[2] <= maximum, 'FILE_LIMIT')
    digest = read_checked(path, signature)
    return path, signature, dict(name=name, size=signature[2], sha=digest)


async def fetch(edge, data, valid):
    cid = data.get('cid')
    check(allowed(edge, cid), 'REVOKED')
    check(data.get('manual') is True and not data.get('inline'), 'REF_CLICK')
    page = None
    if data.get('refPage'):
        record = edge.pages398.get(data['refPage'])
        check(record and record[0] == edge.version and time.monotonic() - record[1] < 3600
              and record[2]['id'] == cid, 'REF_CHAT')
        page = record[2]
    edge.can_send()
    check(edge.remote.get('receive'), 'NO_RECEIVE')
    destination = edge.remote['grant']
    limit = min(storage35.single(edge), edge.remote.get('maxTransfer') or FILE_MAX)
    if data.get('bundle310'):
        import bundle310
        from pathlib import Path
        entry=await asyncio.to_thread(reader39.reference,edge.core,dict(cid=cid,target=data.get('target'),manual=True),page)
        valid()
        result=await asyncio.to_thread(bundle310.serve,entry,data,(edge.link.pub,edge.version,destination),limit)
        valid()
        check(allowed(edge,cid) and edge.remote.get('receive') and edge.remote.get('grant')==destination,'REVOKED')
        if not isinstance(result,Path):return result
        path,signature,info=await asyncio.to_thread(prepare_path,result,limit)
    else:
        path, signature, info = await asyncio.to_thread(prepare, edge, cid, data.get('target'), page, limit)
    valid()
    edge.can_send()
    check(allowed(edge, cid) and destination == edge.remote['grant'] and edge.remote.get('receive'), 'REVOKED')
    if not info['size'] or data.get('known') == info['sha']:
        return info
    event = edge.event('file', info['name'], 'waiting', pair=edge.link.session, way='out',
                       progress=0, total=info['size'], chat=cid)
    k = event['id']
    # The path and file identity stay only on the host, never in a sync packet or saved outbox.
    unit=unit398(edge) or (BLOCK if info['size']>FILE_MAX else FILE_MAX)
    edge.out[k] = dict(id=k, op='file', grant=destination, until=now() + 1800, chunked=True, offset=0, unit398=unit,
                       ref398=(cid, edge.version, path, signature), **info)
    return dict(info, transfer=k)


def packet(edge, request):
    cid, version, path, signature = request['ref398']
    try:
        check(allowed(edge, cid) and version == edge.version and edge.remote.get('receive')
              and edge.remote.get('grant') == request['grant'], 'REVOKED')
        check(request['until'] > now(), 'EXPIRED')
        unit=request['unit398']
        data = read_checked(path, signature, request['offset'] * unit, unit)
        wire = {k: request[k] for k in ('id','op','grant','until','size','name','sha')}
        wire['body'] = b64(data)
        if request['size'] > unit:
            wire.update(op='part33', offset=request['offset'], partHash=sha(data), unit398=unit)
        else:
            check(sha(data) == request['sha'], 'REF_CHANGED')
        return wire
    except Exception as exc:
        reason = safe_error(exc)
        edge.out.pop(request['id'], None)
        edge.finish(request['id'], 'refused', reason=reason)
        edge.errors398[request['id']] = (edge.version, reason)
        while len(edge.errors398) > 24:
            edge.errors398.pop(next(iter(edge.errors398)))
        edge.save()
        return None
