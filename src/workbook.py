"""Merge independent edits made by two FAM tabs without copying a stale notebook over another."""
from native import check

def combine(base, intended, stored):
    check(type(base) is dict and type(stored) is dict, 'BOOK_STALE')
    if base == stored:
        return intended
    merged = dict(stored)
    for field in set(base) | set(intended):
        before = base.get(field, [])
        after = intended.get(field, [])
        disk = stored.get(field, [])
        if before == after or after == disk:
            continue
        if disk == before:
            merged[field] = after
            continue
        def index(values):
            check(isinstance(values, list), 'BOOK_STALE')
            rows = {}
            for item in values:
                if isinstance(item, str):
                    key = item
                else:
                    check(isinstance(item, dict), 'BOOK_STALE')
                    key = item.get('name' if field == 'packs' else 'id')
                check(isinstance(key,str) and key and key not in rows, 'BOOK_STALE')
                rows[key] = item
            return rows
        previous, local, current = map(index, (before, after, disk))
        changes = {k for k in set(previous)|set(local) if previous.get(k)!=local.get(k)}
        for k in changes:
            check(current.get(k) in (previous.get(k), local.get(k)), 'BOOK_STALE')
        # Lead with newly added entries, preserve other tabs' order and don't revive deletions.
        keys = [k for k in local if k in changes and k not in current]
        keys.extend(k for k in current if k not in changes or k in local)
        merged[field] = [local[k] if k in changes else current[k] for k in keys]
    return merged
