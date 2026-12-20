"""Codex desktop project labels. Metadata only, never changes a thread's cwd or grant."""
import contextlib,hashlib,json,sqlite3
from pathlib import Path
import bridge35,history37

def mapping(base=None):
    home=Path(base) if base is not None else bridge35.global_path('codex').parent
    file=home/'.codex-global-state.sqlite'
    sql="""SELECT key,value FROM settings WHERE scope='global' AND key IN (
        'local-projects','thread-project-assignments','thread-project-membership-host-ids','projectless-thread-ids')"""
    try:
        if not file.is_file():return {}
        with contextlib.closing(sqlite3.connect(file.resolve().as_uri()+'?mode=ro',uri=True,timeout=.25)) as conn:
            settings={k:json.loads(v)for k,v in conn.execute(sql)}
        projects=settings['local-projects'];assign=settings['thread-project-assignments']
        hosts=settings.get('thread-project-membership-host-ids',{})
        loose=set(settings.get('projectless-thread-ids',[]))
        ids={}
        for pid,p in projects.items():
            if not isinstance(p,dict) or p.get('id',pid)!=pid or not isinstance(p.get('rootPaths'),list):continue
            roots=list(dict.fromkeys(history37.norm(r)for r in p['rootPaths'] if isinstance(r,str) and '\0' not in r and Path(r).is_absolute()))
            if not roots:continue
            name=p.get('name')
            name=name.strip() if isinstance(name,str) else ''
            ids[pid]=dict(group394=hashlib.sha256(pid.encode()).hexdigest()[:32],
                          name394=(name or Path(roots[0]).name or roots[0])[:120],roots394=roots)
        return {tid:ids[a['projectId']]for tid,a in assign.items() if isinstance(a,dict)
                and a.get('projectKind')=='local' and a.get('projectId') in ids
                and hosts.get(tid,'local')=='local' and tid not in loose}
    except (sqlite3.Error,ValueError,TypeError,KeyError,AttributeError,OSError):return {}

def decorate(rows,base=None):
    assigned=mapping(base)
    for r in rows:
        if r.get('origin')=='codex' and r['id'] in assigned:r.update(assigned[r['id']])
    return rows
