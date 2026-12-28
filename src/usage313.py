"""Read provider-reported limits locally. Never put raw account objects into a snapshot."""
import asyncio, time, os, subprocess, json, re, math, contextlib
from pathlib import Path
from native import Pipe,install

def number(x):
    if type(x) not in (float,int) or not math.isfinite(x):raise ValueError()
    return x

def limits(data):
    rows=[]
    for group in [data.get("rateLimits") or {},*(data.get("rateLimitsByLimitId") or {}).values()]:
        for k in ("primary","secondary"):
            a=group.get(k)
            if not a:continue
            row=dict(label=group.get("limitName") or group.get("limitId") or "Codex",minutes=a.get("windowDurationMins"),
                     left=round(100-number(a["usedPercent"]),2),reset=a.get("resetsAt"))
            if row not in rows:rows.append(row)
    c=(data.get('rateLimits') or {}).get("credits")or{}
    return dict(rows=rows,credits=c.get("balance") if c.get("hasCredits") else None,unlimited=bool(c.get('unlimited')))

def codex(root):
    with Pipe("codex",root) as pipe:
        return limits(pipe.call("account/rateLimits/read",{},timeout=20))

def run(cmd,env=None,cwd=None):
    result=subprocess.run(cmd,env=env,cwd=cwd,stdin=subprocess.DEVNULL,capture_output=True,timeout=45,
                          creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0),check=True)
    return json.loads(result.stdout)

def agy(root):
    env=os.environ.copy()
    if os.name=='nt':
        import winreg
        with contextlib.suppress(OSError):
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER,r'Software\Microsoft\Windows\CurrentVersion\Internet Settings') as k:
                addr=winreg.QueryValueEx(k,'ProxyServer')[0]
                if winreg.QueryValueEx(k,'ProxyEnable')[0] and re.fullmatch(r'127\.0\.0\.1:\d+',addr):
                    for p in ('HTTPS_PROXY','HTTP_PROXY'):env.setdefault(p,'http://'+addr)
    obj=run([install('agy'),'usage','--json'],env,root)
    rows=[]
    for group in obj['command']['data']['groups']:
        for bucket in group['buckets']:
            if bucket.get('remaining_fraction') is not None:
                rows.append(dict(label=group['name'],window=bucket['window'],left=round(number(bucket['remaining_fraction'])*100,2),reset=bucket.get('reset_time')))
    return dict(rows=rows)

# Compatible adapter for users who already have dsh-suite. No install or writes to its configuration.
SUITE=r"""
import os,glob,subprocess
os.chdir(os.path.expanduser('~/tryout_DSHarness/dsh-remote'))
os.environ['PATH']=':'.join(sorted(glob.glob(os.path.expanduser('~/.nvm/versions/node/v*/bin')),reverse=True)+['/usr/local/bin','/usr/bin','/bin'])
subprocess.run(['node','bin/dsh-suite.js','usage'],check=True,timeout=33)
"""
def deep(key,source):
    if key.startswith('wsl:'):
        raw=run([*source[1][:-1],SUITE])
        return dict(balance=number(raw['balance']) if raw.get('balance') is not None else None,currency=raw.get('currency'),
                    estimate=raw.get('totalCost'),unit=raw.get('costCurrency'),tokens=raw.get('totalTokens'),sample=raw['sampledAt'],
                    scope='suite',model=raw.get('model'),period=raw.get('nowPeriod'))
    token=os.getenv('DEEPSEEK_API_KEY')
    if token and os.getenv('DEEPSEEK_BASE_URL','https://api.deepseek.com').rstrip('/') in ('https://api.deepseek.com','https://api.deepseek.com/v1'):
        import http.client
        conn=http.client.HTTPSConnection('api.deepseek.com',timeout=15)
        try:
            conn.request('GET','/user/balance',headers={'Authorization':'Bearer '+token})
            res=conn.getresponse()
            if res.status==200:
                rows=json.loads(res.read())['balance_infos']
                return dict(balances=[dict(currency=r['currency'],balance=number(float(r['total_balance']))) for r in rows],scope='api')
        finally:conn.close()
    return dict(scope='usage')

def estimate(usage,model):
    if not isinstance(usage,dict) or not usage or not isinstance(model,dict) or model.get('provider')!='deepseek-official':return None
    rates={'deepseek-v4-flash':(.04,2,8),'deepseek-flash':(.04,2,8),'deepseek-v4.1-flash':(.04,2,8),'deepseek-v4-pro':(.30,9,27)}
    weights=rates.get(model.get('model'))
    if not weights:return None
    v=[usage.get('cacheReadTokens',0),usage.get('uncachedInputTokens',0)+usage.get('cacheWriteTokens',0),usage.get('outputTokens',0)]
    if not sum(v):return None
    full=sum(a*b for a,b in zip(v,weights))/1e6
    return dict(low=round(full/2,6),high=round(full,6),tokens=sum(v),currency='CNY',model=model['model'])

class Usage:
    def __init__(self,node=None):
        import quotas321
        self.ledger=quotas321.Ledger(node)
        self.cache={};self.busy={}
    async def monitor(self,manager):
        import quotas321
        await asyncio.sleep(8)
        while True:
            if self.ledger.enabled:
                if not self.ledger.data.get('imported'):
                    with contextlib.suppress(Exception):
                        now=int(time.time())
                        self.ledger.backfill(await asyncio.to_thread(quotas321.recent,now),now)
                with contextlib.suppress(Exception):
                    if not manager.cache:manager.cache=await asyncio.to_thread(manager.discovery)
                    for key in list(manager.cache) or ['']:
                        if self.ledger.enabled:await self.query(manager,dict(source=key))
            await asyncio.sleep(900)
    async def query(self,manager,a):
        root=manager.n.root/'discovery'/'usage313'
        root.mkdir(parents=True,exist_ok=True)
        key=a.get('source') or next(iter(manager.cache),'')
        async def sample(tag,f,*args):
            k=(tag,key if tag=='dsh' else '')
            old=self.cache.get(k,{})
            if time.time()-old.get('at',0)<(5 if a.get('refresh') else 120):return old
            if k not in self.busy or self.busy[k].done():
                self.busy[k]=asyncio.create_task(asyncio.to_thread(f,*args))
            try:
                v=await asyncio.shield(self.busy[k])
                self.cache[k]=dict(v,at=int(time.time()))
                return self.cache[k]
            except Exception:return dict(old,unavailable=True)
        c,g,d=await asyncio.gather(sample('codex',codex,root),sample('agy',agy,root),sample('dsh',deep,key,manager.cache.get(key)))
        result=dict(codex=c,agy=g,dsh=d,source=key)
        if key in manager.cache or not key:self.ledger.observe(result,int(time.time()))
        return result
