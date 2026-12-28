"""Local quota observations, not a billing ledger. No prompts, account IDs or tokens."""
import datetime as dt
import hashlib
import json
import math
import os
import time
from pathlib import Path

from wire import encode
from native import check

FILE = 'quota321.bin'
DAY = 86400


def finite(x):
    return type(x) in (int,float) and math.isfinite(x)


def seconds(value):
    if finite(value):
        return int(value/1000 if value>10**11 else value)
    if isinstance(value,str):
        try:return int(dt.datetime.fromisoformat(value.replace('Z','+00:00')).timestamp())
        except (ValueError,OverflowError,OSError):pass
    return 0


def recent(now):
    """Sample recent local Codex quota events once. Bound reads even with GB rollouts."""
    base=Path(os.environ.get('CODEX_HOME') or Path.home()/'.codex')/'sessions'
    paths=[]
    for i in range(9):
        root=base/time.strftime('%Y/%m/%d',time.localtime(now-i*DAY))
        if not root.is_dir():continue
        for p in root.glob('rollout-*.jsonl'):
            try:
                if not p.is_file() or p.is_symlink() or not p.resolve().is_relative_to(base.resolve()):continue
                st=p.stat()
                if st.st_mtime>=now-7*DAY:paths.append((st.st_mtime,p,st.st_size))
            except OSError:continue
    out=[]
    unit=256*1024
    for _,p,size in sorted(paths,reverse=True)[:96]:
        try:
            with p.open('rb') as f:
                for pos in sorted({0,max(size-unit,0)}):
                    f.seek(pos)
                    for line in f.read(unit).splitlines():
                        if len(line)>16384 or b'"rate_limits":{' not in line:continue
                        try:
                            event=json.loads(line)
                            a=event.get('payload') or {}
                            if event.get('type')!='event_msg' or a.get('type')!='token_count':continue
                            stamp=seconds(event.get('timestamp'))
                            if not now-7*DAY<=stamp<=now:continue
                            quota=a.get('rate_limits') or {}
                            if quota.get('limit_id') not in (None,'codex'):continue
                            for field in ('primary','secondary'):
                                window=quota.get(field) or {}
                                used=window.get('used_percent')
                                duration=window.get('window_minutes')
                                if not finite(used) or not finite(duration) or not 0<=used<=100:continue
                                out.append((stamp,duration,round(100-used,2),seconds(window.get('resets_at'))))
                        except (TypeError,ValueError,AttributeError):continue
        except OSError:continue
    return sorted(set(out))


def metrics(data):
    for tag in ('codex','agy','dsh'):
        result=data.get(tag) or {}
        at=result.get('at')
        if result.get('unavailable') or not finite(at):continue
        for row in result.get('rows') or []:
            yield tag,'',str(row.get('label') or tag)[:80],row.get('minutes') or row.get('window') or '', '%',at,row.get('left'),seconds(row.get('reset'))
        if result.get('credits') is not None:
            try:value=float(result['credits'])
            except (TypeError,ValueError):continue
            yield tag,'','Codex 点数','','点',at,value,0
        if tag=='dsh':
            for row in result.get('balances') or [result]:
                value=row.get('balance')
                if value is not None:
                    yield tag,data.get('source') or '','DSH 余额','',str(row.get('currency') or '')[:12],at,value,0


class Ledger:
    def __init__(self,n):
        self.n=n
        self.bad=False
        self.dirty=False
        self.data=dict(series={},enabled=True,imported=False)
        if n and hasattr(n,'vault') and (n.root/FILE).exists():
            try:
                d=json.loads(n.vault.get(FILE))
                assert isinstance(d['series'],dict) and isinstance(d['enabled'],bool)
                self.data=d
            except Exception:self.bad=True

    @property
    def enabled(self):
        return not self.bad and self.data['enabled']

    def save(self):
        if self.bad or not self.dirty or not hasattr(self.n,'vault'):return
        try:
            self.n.vault.put(FILE,encode(self.data))
            self.dirty=False
        except Exception:
            # Keep the last readable file and retry transient disk errors next time.
            self.dirty=True

    def add(self,tag,source,label,window,unit,at,value,reset,log=False):
        if not finite(value) or (unit=='%' and not 0<=value<=100):return
        code=hashlib.sha256(encode([tag,source,label.casefold(),window,unit])).hexdigest()[:24]
        series=self.data['series']
        if code not in series and len(series)>=96:return
        s=series.setdefault(code,dict(key=code,provider=tag,label=label,window=window,unit=unit,points=[],
                                     source=hashlib.sha256(source.encode()).hexdigest()[:16] if source else ''))
        pts=s['points']
        if pts:
            last=pts[-1]
            if at<last[0]:return
            if last[1]==value and abs(last[2]-reset)<90 and at-last[0]<3600:return
            if at==last[0]:pts.pop()
        pts.append([int(at),value,reset,int(log)])
        self.dirty=True

    def backfill(self,events,now):
        if self.enabled and not self.data['imported']:
            # Background collection may have raced the initial read.
            old=self.data['series']
            self.data['series']={}
            for at,w,value,reset in events:
                self.add('codex','','codex',w,'%',at,value,reset,True)
            fresh=self.data['series']
            for code,s in old.items():
                other=fresh.get(code)
                if other and s['points']:
                    cutoff=s['points'][0][0]
                    s['points'][:0]=[p for p in other['points'] if p[0]<cutoff]
                fresh[code]=s
            self.data['imported']=True
            self.dirty=True
            self.trim(now)
            self.save()

    def trim(self,now):
        for k,s in list(self.data['series'].items()):
            old=s['points']
            if old and old[0][0]>=now-90*DAY and len(old)<=12288:continue
            s['points']=[p for p in old if p[0]>=now-90*DAY][-12288:]
            if not s['points']:del self.data['series'][k]
            self.dirty=True

    def observe(self,result,now):
        if self.enabled:
            for fields in metrics(result):self.add(*fields)
            self.trim(now)
            self.save()

    def digest(self,args,now):
        days=args.get('days',7)
        check(type(days)is int and days in (1,7,30,90),'INVALID')
        start=now-days*DAY
        self.trim(now)
        self.save()
        groups=[]
        for code,s in self.data['series'].items():
            pts=s['points']
            if not pts:continue
            groups.append({**{k:s[k] for k in ('key','provider','label','window','unit')},'last':pts[-1][0]})
        groups.sort(key=lambda x:(('codex','agy','dsh').index(x['provider']),-x['last'],x['label'],str(x['window']),x['key']))
        result=dict(enabled=self.enabled,issue=self.bad or self.dirty,series=groups,days=days,start=start,now=now)
        if not groups:return result
        code=args.get('metric') or groups[0]['key']
        check(isinstance(code,str),'INVALID')
        if code not in self.data['series']:code=groups[0]['key']
        points=[p for p in self.data['series'][code]['points'] if start<=p[0]<=now]
        result.update(key=code,count=len(points))
        if not points:return result
        changes=[]
        buckets={}
        down=up=0
        for j,p in enumerate(points):
            bucket=buckets.setdefault((p[0]-start)*90//(now-start),[])
            bucket.append(p)
            if not j:continue
            prev=points[j-1]
            delta=round(p[1]-prev[1],8)
            if delta:
                reset=bool(prev[2] and (prev[0]<prev[2]<=p[0] or p[2] and abs(p[2]-prev[2])>120))
                changes.append([p[0],prev[1],p[1],reset,p[3]])
                if not reset:
                    down+=max(0,-delta)
                    up+=max(0,delta)
        compact=[]
        for b in buckets.values():
            compact.extend(sorted({tuple(p) for p in (b[0],min(b,key=lambda p:p[1]),max(b,key=lambda p:p[1]),b[-1])}))
        before=args.get('before',now+1)
        check(type(before)is int,'INVALID')
        page=[p for p in changes if p[0]<before][::-1]
        return dict(result,points=compact,down=round(down,8),up=round(up,8),changes=page[:40],
                    more=page[39][0] if len(page)>40 else None,events=len(changes),
                    logged=any(p[3] for p in points))

    def configure(self,args):
        if args.get('clear') is True:
            self.bad=False
            self.data.update(series={},imported=True)
        else:
            check(type(args.get('enabled')) is bool and not self.bad,'INVALID')
            self.data['enabled']=args['enabled']
        self.dirty=True
        self.save()
        check(not self.dirty,'STORAGE')
        return True
