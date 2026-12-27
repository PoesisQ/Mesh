"""Durable Ask Mesh collaboration on any number of personal devices.

One coordinator per job. A round has one draft, N independent (or ordered)
reviews and exactly one revision. Members may run on other Mesh computers.
"""
import asyncio
import json
import re

import continuity319
import dispatch318
import evidence399
import library392
import pilot317
import storage35
import team_intent320 as intent
import team_material320 as material
import webjobs
from desk import safe_error, safe_text
from native import Problem, check
from team_endpoints320 import personal, digest, can_native, can_web, native_view
from team_worker320 import Worker, BLOCK
from wire import encode, now, word, sha, uid, b64, un64

FILE='teams320.bin'
DEFAULTS=dict(direct=True, remote=True, continuous=True, dsh=True, web=True, files=True)
TRANSIENT={'BUSY','OFFLINE','NOT_SYNCED','TIMEOUT','DSH_OFFLINE','DSH_START','DSH_BUSY','DSH_EVENTS','BROWSER311','CAPACITY'}
FINAL={'done','stopped'}
ERRORS={
    'TEAM_COUNT':'请指定轮数，或说「持续到我叫停」。',
    'TEAM_TOPIC':'请在末尾用冒号写上课题，或用「」标出主笔的对话标题。',
    'TEAM_TITLE':'没找到这段对话。可以在协作组里选取已接入的对话，或用「」写出完整标题。',
    'TEAM_HOST':'没认出设备名。请用「设备」里的名字，例如书房电脑上的 Codex。',
    'TEAM_LITERAL':'没有执行。可直接说「让 Codex、DSH 和 Gemini 联审两轮：比较两种方案」。',
    'TEAM_MEMBERS':'请写明至少两位成员，或指定已保存的协作组。',
    'TEAM_AMBIGUOUS':'有多个匹配的对话或账号。请在协作组中选定具体那一个。',
    'TEAM_ALIAS':'组名或成员不唯一。请指定一个协作组，或直接列出这次的成员。',
    'TEAM_CHANGED':'成员的账号、模型、项目或权限已经改变。请重新选择成员。',
    'TEAM_ORDER':'请指定一位主笔，再选一起评审或依次接力。',
    'TEAM_REPEAT':'同一段对话不能占两个位置。可以再选该助手的另一段对话。',
    'TEAM_UNAVAILABLE':'这台电脑上还没有可用的助手或已连接的官网账号。',
    'TEAM_OFFLINE':'这台电脑不在线。请让它连上 Mesh 后再发起。',
    'TEAM_UPGRADE':'这台电脑需要先将 Mesh 更新到 3.20 或更高版本。',
    'TEAM_PAIR':'对方尚未授权这台电脑。请在对方的「设备」中点这台电脑，再看「对话权限」。',
    'TEAM_SHARE_OFF':'对方关闭了「Mesh 助手 → 允许我的其他设备使用」。',
    'TEAM_GROUP_OFF':'对方没开放组队。请在对方的「协作 → 协作组 → 权限」里查看。',
    'TEAM_OCCUPIED':'这段对话已有评审在跑。原任务会照常进行，请换一段对话。',
    'TEAM_UNCERTAIN':'没能核实本次提交的结果。请查看原对话，Mesh 不会重复发送。',
    'TEAM_PERMIT':'请在对应电脑的「协作组 → 权限」里查看是否允许这项操作。',
    'TEAM_SCOPE':'此组只允许单轮或本机发起。请在电脑上调整组权限。',
    'TEAM_WEB_FILES':'网页没有返回可下载的原件。未将正文当成文件交给下一位。',
    'DSH_FILE':'DSH 无法访问这次协作的交付目录。请检查它所在系统的文件访问权限。',
    'TEAM_STOP':'请在协作组里选择要停止的任务。原对话仍会继续。',
    'TEAM_WEB':'请在原网页核对本次交接状态。',
    'TEAM_WEB_MISSING':'官网两次都没有显示本次提问。请对照原稿查看原对话，重新核对只收件，不重发。',
    'TEAM_WEB_DRAFT':'官网有另一份草稿。请先处理这份草稿，再重新核对。',
    'TEAM_BUSY':'正在核对同一条启动请求，请稍后查看协作记录。',
    'BAD_FILE':'文件未通过完整性检查，已暂停传递。',
    'REVIEW_LIST399':'请检查本轮交付清单和文件名。',
    'REVIEW_FORMAT399':'原件格式无法核对，请保留原文件并提供可读的报告。',
    'FOLDER':'这段对话的项目目录不可用。',
    'EXTENSION397':'需要能新建对话的 Mesh 扩展。请在这台电脑更新扩展。',
    'TEXT':'课题或本轮内容过长，请分段交付。',
    'STOPPED':'后续协作已停止。',
    'REVOKED':'设备或对话的权限已变化。',
    'PRIVATE_FILE':'提交内容含本机路径或敏感信息，已暂停转发。',
    'NO_RECEIVE':'这台设备没有开启接收材料。',
    'MODEL_UNKNOWN':'当前对话的模型不可用，请核对原对话的模型。',
    'DSH_GONE':'没有找到原来的 DSH 对话。',
    'DSH_REFUSED':'DSH 未完成这次请求，请查看对话详情。',
    'BUDGET':'这台设备的可用次数已用完。',
    'REVIEW_UNREAD399':'官网没有给出本轮材料的核对信息。已保留原件，未采纳这条回复。',
    'REVIEW_MISSING399':'主笔还没交付文件清单。补齐本轮原件后可以重新核对。',
    'REVIEW_PATH399':'核对文件名和交付目录后再继续。',
    'DISK_BUDGET':'设备空间或文件额度不足。',
    'FOLDER_MOVED':'请在原对话指定项目目录。',
    'TEAM_STORAGE':'协作记录读取失败，未覆盖原记录。',
}
def reason(code):
    return ERRORS.get(code,'未能完成当前步骤（'+str(code)[:55]+'）。已保留记录。')


def scope(row):
    return {k:row[k] for k in ('app','ref','pin','new')}


def same_job(job):
    return job.get('state') not in FINAL


class Teams:
    def __init__(self,n):
        self.n=n
        self.damaged=False
        self.data={}
        try:
            if (n.root/FILE).exists():self.data=json.loads(n.vault.get(FILE))
            self.worker=Worker(self)
        except Exception:
            self.damaged=True
            self.worker=None
            self.data={}
        self.jobs=self.data.setdefault('jobs',{})
        self.groups=self.data.setdefault('groups',{})
        self.receipts=self.data.setdefault('receipts',{})
        self.pending=self.data.setdefault('stop',{})
        self.prefs=self.data.setdefault('prefs',dict(DEFAULTS))
        self.tasks={}
        self.renew={}
        self.poll={}
        self.starters=set()
        self.stop_epoch=0
        self.fault=''

    def save(self,notify=True):
        check(not self.damaged,'TEAM_STORAGE')
        self.n.vault.put(FILE,encode(self.data))
        if notify:self.n.changed()

    def owns(self,ref,except_series=''):
        return any(same_job(j) and j['id']!=except_series and
                   any(not p['host'] and p['ref']==ref for p in j['seats']) for j in self.jobs.values())

    def policy_check(self,peer,loop,apps,files=False):
        check(not self.damaged,'TEAM_STORAGE')
        p=self.prefs
        if peer:
            personal(self.n,peer)
            check(p['remote'] and self.n.operator317.cfg.get('share',True),'TEAM_PERMIT')
        check((not loop or p['continuous']) and ('DSH' not in apps or p['dsh']) and
              (not any(a in intent.WEB for a in apps) or p['web']) and
              (not files or p['files']),'TEAM_PERMIT')

    @staticmethod
    def remote_issue(c):
        """Only the receiving computer can grant access to its assistants."""
        if not c.ready:return 'TEAM_OFFLINE'
        remote=c.edge.remote or {}
        op=remote.get('operator317') or {}
        if remote.get('mine316') and op.get('team320'):return ''
        v=re.match(r'^Windows (\d+)\.(\d+)',str(remote.get('clientVersion311') or ''))
        if v and tuple(map(int,v.groups()))<(3,20):return 'TEAM_UPGRADE'
        if not remote.get('mine316'):return 'TEAM_PAIR'
        reason=op.get('teamIssue320')
        if reason in ('TEAM_GROUP_OFF','TEAM_SHARE_OFF','TEAM_STORAGE'):return reason
        # 3.20.0 does not advertise which of the two switches is off.
        return 'TEAM_PERMIT' if v or 'teamIssue320' in op else 'TEAM_UPGRADE'

    def devices(self):
        rows=[dict(host='',name=(self.n.conf or {}).get('name') or '我的电脑',online=True,capable=True)]
        for k,c in self.n.contacts.items():
            if c.form=='mobile' or not c.trusted:continue
            remote=c.edge.remote or {}
            if not (remote.get('mine316') or library392.mine(c)):continue
            issue=self.remote_issue(c)
            rows.append(dict(host=k,name=c.saved().get('name') or c.name,online=bool(c.ready),
                             capable=not issue,issue=issue))
        return rows

    def link(self,host,grant=None):
        c=self.n.contacts.get(host)
        check(c and c.trusted,'REVOKED')
        issue=self.remote_issue(c)
        if issue=='TEAM_OFFLINE':raise Problem(issue)
        check(grant is None or (c.edge.remote or {}).get('grant')==grant,'REVOKED')
        if issue:raise Problem(issue)
        return c

    def readable(self,group,peer):
        if not peer:return True
        try:
            link=personal(self.n,peer,group['grant'] if group.get('owner')==peer else None)
            if not group.get('remote') or not self.prefs['remote'] or not self.n.operator317.cfg.get('share',True):return False
            for seat in group['seats']:
                if seat['host']:
                    member=self.n.contacts.get(seat['host'])
                    if not member or not member.trusted:return False
                    if member.ready:self.link(seat['host'],seat['grant'])
                    continue
                ref=seat['ref']
                if ref.startswith('n:'):
                    c=self.n.chats.get(ref[2:])
                    if not c or not can_native(link,c):return False
                if ref.startswith(('w:','f:')) and not can_web(self.n.auto,self.n.auto.routes.get(ref[2:]),link):return False
                if seat['app']=='DSH' and not link.saved().get('dsh312',True):return False
            return True
        except Exception:return False

    def guard(self,j):
        check(same_job(j),'STOPPED')
        if j.get('legacy'):
            dispatch=self.n.dispatch318
            rule=dispatch.rules.get(j['legacy'])
            dispatch.verify(rule,j['owner'])
            check(rule['cid']==j['seats'][0]['ref'][2:] and (j['total']==1 or rule.get('continuous')),'REVOKED')
        if j.get('group'):
            g=self.groups.get(j['group'])
            check(g and (not j['owner'] or g['remote']) and (j['total']==1 or g['continuous']),'REVOKED')
        else:check(self.prefs['direct'],'TEAM_PERMIT')
        if j['owner']:
            personal(self.n,j['owner'],j['grant'])
            check(self.readable(j,j['owner']),'REVOKED')
        self.policy_check(j['owner'],j['total']!=1,[p['app'] for p in j['seats']],files=j['files'])
        for p in j['seats']:
            if p['host']:
                c=self.n.contacts.get(p['host'])
                check(c and c.trusted,'REVOKED')
                if c.ready:self.link(p['host'],p['grant'])
            elif p['ref'].startswith(('w:','f:')):
                r=self.n.auto.routes.get(p['ref'][2:])
                check(can_web(self.n.auto,r,None),'REVOKED')
            elif p['ref'].startswith('n:'):
                c=self.n.chats.get(p['ref'][2:])
                check(c and can_native(None,c) and native_view(c)['pin']==p['pin'],'TEAM_CHANGED')

    async def rpc(self,host,peer,grant,q,valid):
        valid()
        data=dict(q,grant=grant)
        if host:
            link=self.link(host,grant)
            value=await pilot317.remote(link.edge,data,'team320')
            self.link(host,grant)
        else:
            value=await self.worker.command(data,peer,valid)
        valid()
        return value

    def device_grant(self,host,peer):
        if host:return self.link(host).edge.remote['grant']
        return personal(self.n,peer).edge.version if peer else ''

    async def resolve(self,spec,peer,valid,loop,files):
        host=spec.get('host','')
        devices={v['host']:v for v in self.devices()}
        check(host in devices,'TEAM_HOST')
        grant=self.device_grant(host,peer)
        if host and 'grant' in spec:check(spec['grant']==grant,'REVOKED')
        r=await self.rpc(host,peer,grant,dict(op='resolve',seat=spec,loop=loop,files=files),valid)
        seat=r['seat']
        check(seat['app']==spec['app'] and word(seat.get('pin')),'INVALID')
        check(not spec.get('pin') or spec['pin']==seat['pin'],'TEAM_CHANGED')
        return dict(seat,host=host,device=devices[host]['name'][:60],grant=grant,busy=bool(r.get('busy')))

    async def prepare(self,specs,peer,valid,loop=False,files=False):
        check(isinstance(specs,list) and len(specs)>=2 and all(type(s) is dict and s.get('app') in intent.APPS for s in specs),'TEAM_MEMBERS')
        async def choose(s):
            try:return await self.resolve(s,peer,valid,loop,files)
            except Problem as exc:
                if not hasattr(exc,'where'):
                    device=next((d['name'] for d in self.devices() if d['host']==s.get('host','')),'设备')
                    exc.where=device+' · '+s['app']
                raise
        seats=await asyncio.gather(*(choose(s) for s in specs))
        valid()
        check(len({(s['host'],s['ref']) for s in seats})==len(seats),'TEAM_REPEAT')
        return seats

    def summary(self,j):
        entries=[]
        for i,p in enumerate(j['seats']):
            last=next((st for st in reversed(j['steps']) if st['seat']==i),None)
            entries.append(dict(app=p['app'],device=p['device'],title=p['title'],new=p['new'],
                         step={k:last.get(k) for k in ('round','role','state','detail','at','files','verified')} if last else None))
        return {**{k:j[k] for k in ('id','alias','mode','topic','round','completed','total','state','detail','at','files')},
                'seats':entries,'count':len(j['steps'])}

    def listing(self,peer,page=0):
        check(type(page) is int and page>=0,'INVALID')
        # The encrypted journal uses canonical JSON, which sorts keys by ID.
        # Sort by last activity explicitly, including on the first read after a reboot.
        jobs=sorted((j for j in self.jobs.values() if self.readable(j,peer)),
                    key=lambda j:(j['at'],j['id']),reverse=True)
        active=[j for j in jobs if same_job(j)]
        finished=[j for j in jobs if not same_job(j)]
        start=page*40
        groups=[{k:g[k] for k in ('id','alias','topic','mode','remote','continuous','files')} |
                dict(seats=[{k:p[k] for k in ('device','app','title','new')} for p in g['seats']])
                for g in self.groups.values() if self.readable(g,peer)]
        return dict(groups=groups,jobs=[self.summary(j) for j in active+finished[start:start+40]],
                    more=start+40<len(finished),page=page,
                    devices=self.devices(),prefs={} if peer else self.prefs,local=not peer)

    def update(self,j,row,**changes):
        if all(row.get(k)==v for k,v in changes.items()):return
        prev,old=dict(row),j['at']
        row.update(at=now(),**changes)
        j['at']=now()
        try:self.save()
        except Exception:
            row.clear();row.update(prev)
            j['at']=old
            raise

    def step(self,j,seat,role,parents):
        number=j['round']
        k=digest('turn',j['id'],number,role,seat)
        return dict(id=k,seat=seat,round=number,role=role,state='queued',at=now(),
                    parents=parents,detail='等待开始')

    def fingerprint(self,seats,topic,mode,total,files):
        return digest([(s['host'],s['ref'],s['pin']) for s in seats],topic,mode,total,files)

    def receipt(self,a,peer):
        check(word(a.get('nonce')),'INVALID')
        return (digest('teams320',peer,a['nonce']),sha(encode(a)))

    def replay(self,a,peer):
        if not word(a.get('nonce')):return
        k,sig=self.receipt(a,peer)
        r=self.receipts.get(k)
        if r:
            check(r['signature']==sig,'DUPLICATE')
            if peer:personal(self.n,peer,r['grant'])
            j=self.jobs.get(r.get('id'))
            if not j:return {'note':r['note']}
            check(self.readable(j,peer),'REVOKED')
            return dict(job=self.summary(j))

    def seal(self,a,peer,job=None,note=''):
        k,sig=self.receipt(a,peer)
        self.receipts[k]=dict(signature=sig,id=job['id'] if job else '',note=note,grant=self.device_grant('',peer))
        try:self.save()
        except Exception:
            del self.receipts[k]
            raise
        return dict(job=self.summary(job)) if job else dict(note=note)

    async def start(self,req,a,peer,valid):
        reused=self.replay(a,peer)
        if reused:return reused
        tag,_=self.receipt(a,peer)
        check(tag not in self.starters,'TEAM_BUSY')
        self.starters.add(tag)
        try:
            return await self.launch(req,a,peer,valid)
        finally:self.starters.discard(tag)

    async def launch(self,req,a,peer,valid):
        epoch=self.stop_epoch
        g=None
        total=req.get('total',1)
        check(type(total) is int and 0<=total<=9007199254740991,'TEAM_COUNT')
        if req.get('group'):
            g=self.groups.get(req['group'])
            check(g and self.readable(g,peer),'REVOKED')
            check(total==1 or g['continuous'],'TEAM_SCOPE')
        else:check(self.prefs['direct'],'TEAM_PERMIT')
        source=g or req
        group=source.get('id','') if g else ''
        topic=(req.get('topic') or source.get('topic') or '').strip()
        check(len(topic)<=3000 and '\0' not in topic,'TEXT')
        check(pilot317.redact(topic)==topic and not evidence399.PRIVATE.search(topic),'PRIVATE_FILE')
        mode=req.get('mode') or source.get('mode') or 'parallel'
        check(mode in ('parallel','chain'),'TEAM_ORDER')
        files=source.get('files') is True
        specs=source['seats']
        legacy=req.get('legacy','')
        if legacy:
            dispatch=self.n.dispatch318
            rule=dispatch.rules.get(legacy)
            dispatch.verify(rule,peer)
            check(total==1 or rule.get('continuous'),'TEAM_SCOPE')
        check(isinstance(specs,list) and len(specs)>=2 and all(isinstance(s,dict) and s.get('app') in intent.APPS for s in specs),'TEAM_MEMBERS')
        self.policy_check(peer,total!=1,[s['app'] for s in specs],files=files)
        seats=await self.prepare(specs,peer,valid,total!=1,files)
        valid()
        check(epoch==self.stop_epoch,'STOPPED')
        if g:check(self.groups.get(group) is g and self.readable(g,peer),'REVOKED')
        check(topic or not seats[0]['new'],'TEAM_TOPIC')
        signature=self.fingerprint(seats,topic,mode,total,files)
        for other in reversed(list(self.jobs.values())):
            if not same_job(other) and not (other['state']=='done' and now()-other['at']<20):continue
            if other['signature']==signature and self.readable(other,peer):
                return self.seal(a,peer,other)
            if same_job(other):
                check(not group or group!=other.get('group'),'TEAM_OCCUPIED')
                check(not any(not p['new'] and p['host']==q['host'] and p['ref']==q['ref']
                              for p in seats for q in other['seats']),'TEAM_OCCUPIED')
        check(not any(s.pop('busy',False) for s in seats),'TEAM_OCCUPIED')
        name=g['alias'] if g else '、'.join(p['app'] for p in seats)
        key=uid()
        job=dict(id=key,alias=name,signature=signature,group=group,owner=peer,legacy=legacy,grant=self.device_grant('',peer),
                 remote=g['remote'] if g else self.prefs['remote'],topic=topic,files=files,mode=mode,
                 state='draft',round=1,total=total,completed=0,seats=seats,steps=[],at=now(),detail='正在准备首稿')
        job['steps'].append(self.step(job,0,'draft',[]))
        self.guard(job)
        self.jobs[key]=job
        try:return self.seal(a,peer,job)
        except Exception:
            self.jobs.pop(key,None)
            raise

    def record(self,j,st):
        check(st['state']=='done','NOT_READY')
        return material.read(self.n,st['id'],st['storage'],st['result'])

    def next_stage(self,j):
        """Single durable barrier. A half-complete panel never reaches the lead."""
        steps=j['steps']
        if steps[-1]['state']!='done':return
        last=steps[-1]
        round_no=j['round']
        length=len(j['seats'])
        mode=j['mode']
        addition=[]
        completed=j['completed']
        if last['role']=='review':
            count=last['seat']
            reviews=steps[-count:]
            if not all(st['state']=='done' and st['role']=='review' and st['round']==round_no for st in reviews):return
            initial=reviews[0]['parents'][0]
            feedback=[st['id'] for st in reviews]
            if count+1<length:
                check(mode=='chain','STALE')
                addition.append(self.step(j,count+1,'review',[initial]+feedback))
                state,note='review','已收到意见，下一位成员接力'
            else:
                addition.append(self.step(j,0,'revise',feedback))
                state,note='revise','意见已收齐，交回主笔'
        else:
            if last['role']=='revise':
                completed=round_no
                if j['total'] and completed>=j['total']:
                    self.update(j,j,state='done',completed=completed,detail='主笔已完成修订')
                    self.queue_stops(j)
                    return
                round_no+=1
            state,note='review','正在依次评审' if mode=='chain' else '正在独立评审'
            for i in range(1,2 if mode=='chain' else length):
                addition.append(self.step(dict(j,round=round_no),i,'review',[last['id']]))
        self.update(j,j,steps=steps+addition,state=state,completed=completed,round=round_no,detail=note)

    def suspend(self,j,code,note=''):
        if j['state'] not in FINAL and j['state']!='paused':
            self.update(j,j,before=j['state'],state='paused',detail=note or reason(code),error=code)

    def stop(self,j):
        if same_job(j):
            self.stop_epoch+=1
            steps=[s if s['state']=='done' else dict(s,state='stopped',
                detail='已停止接力，原对话保留' if s.get('accepted') else '后续交接已停止')
                for s in j['steps']]
            self.update(j,j,state='stopped',steps=steps,detail='后续交接已停止，已开始的原对话保留。')
            self.queue_stops(j)

    def queue_stops(self,j):
        if j.get('cleanup'):return
        for st in j['steps']:
            self.poll.pop(st['id'],None)
            if st['state']=='done' or not st.get('hash'):continue
            seat=j['seats'][st['seat']]
            k=st['id']
            if not seat['host']:
                self.worker.stop(k,self.worker.store.get(k),j['owner'],j['id'])
            else:
                self.pending[k]=dict(host=seat['host'],grant=seat['grant'],series=j['id'])
        for p in j['seats']:
            host=p['host']
            if host:
                self.renew.pop((j['id'],host),None)
                self.pending[digest('release',j['id'],host)]=dict(host=host,grant=p['grant'],series=j['id'],release=True)
        j['cleanup']=True
        try:self.save(False)
        except Exception:
            j.pop('cleanup',None)
            raise

    async def clean_stops(self):
        for k,meta in list(self.pending.items()):
            try:
                op='release' if meta.get('release') else 'stop'
                await self.rpc(meta['host'],'',meta['grant'],dict(op=op,id=k,series=meta['series']),lambda:None)
            except Exception as e:
                if safe_error(e)!='REVOKED':continue
            self.pending.pop(k,None)
            self.save(False)

    async def reserve(self,j):
        # Do this before even the first draft. A missing member must never
        # cause a half-start, and a team must not displace an existing series.
        def valid():
            check(j['state'] not in FINAL|{'paused'},'STOPPED')
            self.guard(j)
        for host in {p['host'] for p in j['seats'] if p['host']}:
            seats=[s for s in j['seats'] if s['host']==host]
            grant=seats[0]['grant']
            c=self.link(host,grant)
            token=(j['id'],host)
            scope_list=[scope(s) for s in seats]
            pin=digest(c.boot,scope_list)
            stamp,until=self.renew.get(token,('',0))
            if pin==stamp and now()<until:continue
            await self.rpc(host,'',grant,dict(op='hold',series=j['id'],seats=scope_list,
                        loop=j['total']!=1,files=j['files']),valid)
            self.renew[token]=(pin,now()+50)

    def stage_data(self,j,st):
        if st.get('hash'):return
        byid={v['id']:v for v in j['steps']}
        parents=[(byid[v],self.record(j,byid[v])) for v in st['parents']]
        packet=material.assemble(j,st,parents)
        raw=encode(packet)
        self.worker.write(st['id'],'in',raw)
        # Large inputs are retired after receipt. Keep just their text and
        # per-batch checksums on the coordinator for inspecting a handoff later.
        note=''
        if len(raw)>250*1024:
            body=encode(material.note(packet,j['seats'][st['seat']]['app'] in intent.WEB))
            self.worker.write(st['id'],'note',body)
            note=sha(body)
        count=len(packet['files'])+sum(len(b['files']) for b in packet.get('batches',[]))
        self.update(j,st,hash=sha(raw),size=len(raw),state='sending',detail='准备交接',sentFiles=count,note=note)

    async def execute(self,j,st):
        seat=j['seats'][st['seat']]
        host=seat['host']
        k=st['id']
        if host and self.poll.get(k,(0,0))[0]>now():return
        def valid():
            check(self.jobs.get(j['id']) is j and j['state'] not in FINAL|{'paused'} and st['state']!='done','STOPPED')
            self.guard(j)
        async def request(op,**d):
            return await self.rpc(host,j['owner'],seat['grant'],dict(op=op,id=k,series=j['id'],**d),valid)
        try:
            valid()
            if host:self.link(host,seat['grant'])
            self.stage_data(j,st)
            base=dict(hash=st['hash'],length=st['size'],seat=scope(seat),loop=j['total']!=1,files=j['files'])
            if st.get('recheck'):base['recheck']=st['recheck']
            def body():
                value=self.n.vault.get(material.packet_name(k,'in'))
                check(sha(value)==st['hash'],'BAD_FILE')
                return value
            if not st.get('accepted') and (not host or st['size']<=BLOCK):base.update(body=b64(body()))
            out=await request('step',**base)
            if out.get('state')=='upload':
                raw=body()
                idx=out['i']
                while idx*BLOCK<len(raw):
                    result=await request('push',i=idx,body=b64(raw[idx*BLOCK:(idx+1)*BLOCK]))
                    check(result.get('i')==idx+1,'BAD_FILE')
                    idx+=1
                    self.update(j,st,detail='传送材料 · '+str(min(100,idx*BLOCK*100//len(raw)))+'%')
                out=await request('step',**base)
            valid()
            if out.get('website'):
                provider,address=webjobs.website(out['website'])
                check(provider==seat['app'] and st.get('website',address)==address,'WRONG_WEB')
                self.update(j,st,website=address)
            if out.get('state')=='blocked':
                code=out.get('issue')
                check(seat['app'] in intent.WEB and code in ('TEAM_WEB','TEAM_WEB_MISSING','TEAM_WEB_DRAFT'),'INVALID')
                raise Problem(code)
            if out.get('state')=='waiting':
                if host:
                    delay=min(12,self.poll.get(k,(0,0))[1]+2) if out['detail']==st['detail'] else 2
                    self.poll[k]=(now()+delay,delay)
                self.update(j,st,state='waiting',accepted=True,detail=out['detail'][:130])
                return
            self.poll.pop(k,None)
            check(out.get('state')=='done' and word(out.get('hash'),64) and out['size']>0,'TEAM_UNCERTAIN')
            actual=out['seat']
            check(actual['app']==seat['app'] and not actual['new'] and
                  (seat['new'] or (seat['ref']==actual['ref'] and seat['pin']==actual['pin'])),'TEAM_CHANGED')
            storage='out'
            if host:
                raw=bytearray()
                storage35.storage(self.n,out['size'])
                for i in range((out['size']+BLOCK-1)//BLOCK):
                    piece=un64((await request('pull',i=i))['body'])
                    check(len(piece)==min(BLOCK,out['size']-i*BLOCK),'BAD_FILE')
                    raw.extend(piece)
                check(len(raw)==out['size'] and sha(raw)==out['hash'],'BAD_FILE')
                storage='result'
                self.worker.write(k,storage,bytes(raw))
            result=material.read(self.n,k,storage,out['hash'])
            material.clean_reply(result['text'],result['files'])
            valid()
            # Commit the new conversation and this receipt together. A restart
            # can now safely start the next stage without creating another chat.
            prev=dict(seat)
            seat.update({k:actual[k] for k in ('app','ref','pin','title','new','project')})
            try:self.update(j,st,state='done',detail='已收到',files=len(result['files']),storage=storage,
                            result=out['hash'],verified=bool(out.get('verified')),event=out.get('event',''))
            except Exception:
                seat.clear();seat.update(prev)
                raise
            self.worker.retire_input(k)
        except Exception as e:
            if not same_job(j) or j['state']=='paused':return
            code=safe_error(e)
            if code in TRANSIENT|{'TEAM_OFFLINE'}:
                if host and code=='TEAM_OFFLINE':self.renew.pop((j['id'],host),None)
                detail='设备离线，连上后继续' if code in ('TEAM_OFFLINE','OFFLINE','NOT_SYNCED') else '等待连接或空闲执行位'
                self.update(j,st,detail=detail,state='waiting')
                return
            info=reason(code)
            self.update(j,st,state='blocked',detail=info)
            self.suspend(j,code,seat['device']+' · '+seat['app']+' · '+info)

    async def tick(self,j):
        if not same_job(j) or j['state']=='paused':return
        try:
            self.guard(j)
            self.next_stage(j)
            if not same_job(j):return
            todo=[s for s in j['steps'] if s['state']!='done']
            try:await self.reserve(j)
            except Problem as exc:
                if str(exc) not in TRANSIENT|{'TEAM_OFFLINE'}:raise
                if j['state'] in FINAL|{'paused'}:return
                for st in todo:
                    self.update(j,st,detail='等待组内设备重新连接',state='waiting')
                return
            await asyncio.gather(*(self.execute(j,s) for s in todo))
            if same_job(j) and j['state']!='paused':
                self.guard(j)
                self.next_stage(j)
        except Exception as e:
            self.suspend(j,safe_error(e))

    async def run(self):
        if self.damaged:return
        for j in self.jobs.values():
            if j['state'] in FINAL:self.queue_stops(j)
        try:
            while True:
                running={k:self.tick(j) for k,j in list(self.jobs.items())
                         if same_job(j) and j['state']!='paused' and k not in self.tasks}
                if self.pending and 'stops' not in self.tasks:running['stops']=self.clean_stops()
                for k,coro in running.items():self.tasks[k]=asyncio.create_task(coro)
                for k,t in list(self.tasks.items()):
                    if t.done():
                        del self.tasks[k]
                        if not t.cancelled() and t.exception():self.fault=safe_error(t.exception())
                await asyncio.sleep(1)
        finally:
            tasks=list(self.tasks.values())
            for t in tasks:t.cancel()
            await asyncio.gather(*tasks,return_exceptions=True)

    def detail(self,j,a):
        entries=j['steps']
        page=a.get('page',0)
        check(type(page) is int and page>=0,'INVALID')
        items=[]
        for st in entries[::-1][page*32:(page+1)*32]:
            visible={k:st.get(k) for k in ('id','seat','role','round','state','at','detail','files','verified','sentFiles','website')}
            visible['material']=bool(st.get('hash') and (st.get('note') or
                (self.n.root/material.packet_name(st['id'],'in')).is_file()))
            items.append(visible)
        return dict(job=self.summary(j),steps=items,more=(page+1)*32<len(entries))

    def text(self,j,a):
        st=next((s for s in j['steps'] if s['id']==a.get('key')),None)
        check(st,'NOT_FOUND')
        if a['action']=='material':
            check(st.get('hash'),'NOT_READY')
            if st.get('note'):
                rows=material.read(self.n,st['id'],'note',st['note'])
            else:
                msg=material.read(self.n,st['id'],'in',st['hash'])
                rows=material.note(msg,j['seats'][st['seat']]['app'] in intent.WEB)
            index=a.get('batch',0)
            offset=a.get('offset',0)
            check(type(index) is int and 0<=index<len(rows),'INVALID')
            row=rows[index]
            check(type(offset) is int and 0<=offset<=len(row['text']),'INVALID')
            text=row['text'][offset:offset+64000]
            end=offset+len(text)
            return dict(text=text,batches=len(rows),files=row['files'] if offset==0 else [],
                        more=end if end<len(row['text']) else None)
        data=self.record(j,st)
        if a['action']=='file':
            idx=a.get('index')
            check(type(idx) is int and 0<=idx<len(data['files']),'INVALID')
            item=data['files'][idx]
            check(item['sha']==a.get('sha'),'STALE')
            off=a.get('offset')
            check(type(off) is int and 0<=off<item['size'] and off%BLOCK==0,'INVALID')
            # BLOCK is a multiple of three. Only decode a single slice on
            # the client and verify the final bytes against the receipt.
            return dict(body=item['body'][off//3*4:(off+BLOCK)//3*4])
        offset=a.get('offset',0)
        check(type(offset) is int and 0<=offset<=len(data['text']),'INVALID')
        part=data['text'][offset:offset+64000]
        end=offset+len(part)
        files=[dict(name=f['name'],size=f['size'],sha=f['sha']) for f in data['files']]
        return dict(text=part,files=files,more=end if end<len(data['text']) else None)

    async def command(self,a,peer='',valid=lambda:None):
        valid()
        check(not self.damaged,'TEAM_STORAGE')
        action=a.get('action')
        if peer:
            personal(self.n,peer)
            check(self.prefs['remote'] and self.n.operator317.cfg.get('share',True),'REVOKED')
        if action=='list':return self.listing(peer,a.get('page',0))
        if action=='choices':
            host=a.get('host','')
            grant=self.device_grant(host,peer)
            if peer:self.policy_check(peer,False,[a['app']])
            return await self.rpc(host,peer,grant,dict(op='choices',seat=dict(app=a['app']),offset=a.get('offset',0)),valid)
        if action in ('stop','resume','detail','answer','file','material'):
            j=self.jobs.get(a.get('id'))
            check(j and self.readable(j,peer),'NOT_FOUND')
            if action=='detail':return self.detail(j,a)
            if action in ('answer','file','material'):return self.text(j,a)
            if action=='stop':self.stop(j)
            elif j['state']=='paused':
                self.guard(j)
                steps=[dict(st,recheck=uid(),state='waiting',detail='重新核对原回执')
                       if st['state']=='blocked' else st for st in j['steps']]
                self.update(j,j,state=j['before'],steps=steps,detail='重新核对原回执',error='')
            return dict(job=self.summary(j))
        if action=='start':
            return await self.start(dict(group=a['id'],total=a.get('total',1),topic=a.get('topic','')),a,peer,valid)
        check(not peer,'REVOKED')
        if action=='policy':
            p=a['prefs']
            check(p.keys()==DEFAULTS.keys() and all(type(k) is bool for k in p.values()),'INVALID')
            self.stop_epoch+=1
            self.prefs=self.data['prefs']=dict(p)
            self.save()
            for j in self.jobs.values():
                if not same_job(j):continue
                try:self.guard(j)
                except Problem:self.stop(j)
        elif action=='save':
            alias=safe_text(a['alias'],60)
            check(not re.search('[?？:："\n「」《》]',alias) and not any(intent.compact(alias)==intent.compact(s) for s in intent.APPS),'TEAM_ALIAS')
            check(all(intent.compact(g['alias'])!=intent.compact(alias)
                      for g in [*self.groups.values(),*self.n.dispatch318.rules.values()]),'TEAM_ALIAS')
            check(a['mode'] in ('parallel','chain') and all(type(a.get(k)) is bool for k in ('files','remote','continuous')),'INVALID')
            seats=await self.prepare(a['seats'],peer,valid)
            for s in seats:s.pop('busy',None)
            key=uid()
            topic=safe_text(a['topic'],3000) if a.get('topic') else ''
            check(not evidence399.PRIVATE.search(topic) and pilot317.redact(topic)==topic,'PRIVATE_FILE')
            self.groups[key]=dict(id=key,seats=seats,topic=topic,alias=alias,mode=a['mode'],remote=a['remote'],
                                  continuous=a['continuous'],files=a['files'])
            self.save()
        elif action=='remove':
            group=self.groups.pop(a['id'],None)
            check(group,'NOT_FOUND')
            for j in self.jobs.values():
                if j.get('group')==group['id']:self.stop(j)
            self.save()
        else:raise Problem('INVALID')
        return self.listing(peer)

    def stop_words(self,body,a,peer):
        check(word(a.get('nonce')),'INVALID')
        candidates=[]
        for j in self.jobs.values():
            if not same_job(j) or not self.readable(j,peer):continue
            if a.get('cid') and not any(p['ref']=='n:'+a['cid'] and not p['host'] for p in j['seats']):continue
            tail=body.replace(intent.compact(j['alias']),'')
            if j.get('legacy'):
                rule=self.n.dispatch318.rules.get(j['legacy'])
                if rule:tail=tail.replace(intent.compact(rule['alias']),'')
            for p in j['seats']:
                tail=tail.replace(intent.compact(p['app']),'').replace(intent.compact(p['device']),'')
            tail=re.sub(r'这一轮|这次|这条|这个|当前|本次|协作组|组队|协作|小组|自动|联审|评审|互评|互审|持续|循环|接力|来回|任务|讨论|合作|与|和|跟|、|,|的|上|吧|一下','',tail)
            if not tail:candidates.append(j)
        old=continuity319.stop_request(a['text'])
        if old is not None:
            legacy=self.n.dispatch318
            found=any(x.get('series319') and x['phase'] not in dispatch318.FINAL and legacy.accessible(x,peer)
                      and continuity319.match_stop(old,x) for x in legacy.heads())
            if not candidates:return
            if found:return self.seal(a,peer,note='有多项评审。请指定协作组名或在列表中选择。')
        if len(candidates)==1:
            self.stop(candidates[0])
            return self.seal(a,peer,candidates[0])
        self.stop_epoch+=1
        return self.seal(a,peer,note=reason('TEAM_STOP'))

    async def ask(self,a,peer,valid):
        prior=self.replay(a,peer)
        if prior:return prior
        selected=''
        cid=a.get('cid')
        if cid and cid in self.n.chats:
            c=self.n.chats[cid]
            if can_native(personal(self.n,peer),c):selected=native_view(c)
        try:
            rules=[r for r in self.n.dispatch318.rules.values() if not peer or r.get('remote')]
            req=intent.parse(a['text'],self.devices(),[g for g in self.groups.values() if self.readable(g,peer)],
                             rules,selected)
            if not req:return
            if req['kind']=='deny':return dict(note=reason(req['error']))
            if req['kind']=='list':return self.listing(peer)
            if req['kind']=='stop':return self.stop_words(req['body'],a,peer)
            return await self.start(req,a,peer,valid)
        except Problem as exc:
            if str(exc)=='DUPLICATE':raise
            prefix=getattr(exc,'where','')
            return dict(note=(prefix+' · ' if prefix else '')+reason(str(exc)),code=str(exc))
