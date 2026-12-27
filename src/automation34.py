"""Owner-defined routes on the desk. No browser login cookies, desktop secrets or paths go to other peers."""
import asyncio,os,re,time,contextlib
from pathlib import Path
from wire import sha,encode,word,uid,now,FILE_MAX
from native import check,Problem
from desk import safe_error,safe_text
import webjobs,parcels,owner34,review397
RESTAGE319='官网保留了问题，但附件栏为空。等待重新附加原件。'
MISSING320='官网仍未显示本次提问。请在原对话核对发送记录，原稿已保留。'
# Older extensions can report this while Chrome is still navigating from
# the composer. Poll the original tab only. Never mark a submission as sent,
# grant another click, or loosen account and initial-prompt matching.
ADOPT320={
    '当前页面与新建对话的账号不一致，没有再次发送。',
    '还不能确认新对话里的首条消息。继续处理只会核对，不会重发。',
    '新对话地址尚未稳定，稍后只核对原标签。',
}
TRANSIENT319=re.compile(
    r'继续收件不会重发|官网没有响应|未定位聊天输入区|官网输入框暂时不可用|暂时找不到发送按钮|'
    r'等官网就绪|没有找到本地文件菜单|网络(?:中断|连接|错误)|请先打开电脑工作台|'
    r'No tab with id|Frame with ID|frame was removed|tab was closed|'
    r'context invalidated|The message port closed|network error|ERR_(?:CONNECTION|NETWORK|TIMED_OUT)',re.I)

def repeatable319(row):
    if not (row.get('review397',{}).get('dispatch318') or row.get('team320')) or not row.get('auto') or row.get('lease'):return False
    if row['phase']=='ready':return not row.get('source') and not row.get('baseline')
    return row['phase'] in ('waiting','unknown') and bool(row.get('baseline'))

class Automation:
    def __init__(self,jobs):
        self.jobs=jobs;self.node=jobs.node
        self.routes=self.node.data.setdefault('routes34',{})
        self.heartbeat={};self.progress={};self.stop={};self.builds={};self.checks396={}
        self.followers310={};self.turns315={}
        self.wake=None
        jobs.automatic=self
        from webread311 import Reader
        self.reader311=Reader(self)
    def personal316(self):
        import library392
        return {k for k,c in getattr(self.node,'contacts',{}).items() if library392.mine(c)}
    def peers396(self,r):
        # Derived access must disappear when a device is downgraded. Never
        # materialize it in the route's list of individually approved guests.
        legacy=r.get('peers396',[r['peer']] if r.get('peer') else [])
        personal=self.personal316()
        return sorted((set(legacy)-personal)|(personal-set(r.get('skip316',[]))))
    def readers316(self,r):
        personal=self.personal316()
        inherited={p for p in personal if self.node.contacts[p].saved().get('webRead311')}
        return sorted(((set(r.get('readers3102',[]))-personal)|(inherited-set(r.get('noRead316',[])))) & set(self.peers396(r)))
    def fresh397(self,p):
        # Remember the last confirmed capability only for opted-in profiles.
        # The delivery lane still requires a fresh poll from a capable extension.
        if p in self.builds:return self.builds[p]>=3970
        return bool(self.wake and self.wake.bindings.get(p,{}).get('fresh'))
    def summary(self,peer=None):
        routes=[]
        for k,r in self.routes.items():
            live=self.heartbeat.get(r['profile'],0)>now()-40
            if peer:
                if not (r['enabled'] and peer in self.peers396(r)):continue
                read=peer in self.readers316(r)
                routes.append(dict(read3102=read,url=r['url'] if read else '',current396=True,newOnly397=bool(r.get('newOnly397')),fresh397=self.fresh397(r['profile']),detected396=r.get('detected396',[]),id=k,title=r['title'],site=r['site'],online=live,model=r.get('model',''),effort=r.get('effort',''),sheetModel35=r.get('sheetModel35',''),sheetEffort35=r.get('sheetEffort35','')))
            else:routes.append(dict(r,peers396=self.peers396(r),readers3102=self.readers316(r),fresh397=self.fresh397(r['profile']),online=live,build=self.builds.get(r['profile'],0)))
        return routes
    def route(self,url):return next((r for r in self.routes.values() if r['url']==url and r['enabled']),None)
    def bind(self,p):
        profile=p.get('profile');check(word(profile),'INVALID')
        start=review397.start_site(p['url'])
        site,url=(start,p['url']) if start else webjobs.website(p['url'])
        k=sha(encode([profile,url]))[:32]
        self.heartbeat[profile]=now()
        if k not in self.routes:
            self.routes[k]=dict(id=k,url=url,site=site,profile=profile,title=safe_text(p.get('title')or site,200),
                                enabled=False,model='',effort='',names=[],fetch=True,cwd='',agent=None,peer='',epoch=uid())
        if start:
            self.routes[k].update(newOnly397=True,enabled=True,title=site+' 新对话')
        self.node.save()
        return {'name':self.routes[k]['title']}
    def command(self,a):
        n=self.node;cmd=a['cmd']
        if cmd=='web311':return self.reader311.command(a)
        if cmd=='connect3151':
            # Called by the local composer on send. A directory read never grants delivery.
            k=a.get('id');check(word(k),'INVALID')
            row=self.reader311.find(k)
            site,url=webjobs.website(a.get('url'))
            p=row['profile']
            check(row['site']==site and row['url']==url and sha(encode([p,url]))[:32]==k,'WRONG_WEB')
            check(p in self.reader311.online(site),'BROWSER311')
            if k in self.routes:
                check(self.routes[k].get('enabled') and self.routes[k]['profile']==p and self.routes[k]['url']==url,'REVOKED')
            else:
                check(not self.route(url),'PROFILE311')
                self.bind(dict(profile=p,url=url,title=row.get('title')or site))
                self.command(dict(cmd='save',id=k,fetch=False))
            return next(x for x in self.summary() if x['id']==k)
        if cmd=='grant311':
            link=n.contacts.get(a.get('to'))
            check(link and link.trusted and type(a.get('enabled')) is bool,'INVALID')
            check(not a['enabled'] or link.permitted() and link.saved().get('library392')=='control','REVOKED')
            link.saved()['webRead311']=a['enabled']
            if not a['enabled']:self.reader311.revoke(link)
            link.edge.changed();n.save()
            return True
        if cmd=='list':return dict(routes=self.summary(),running=[dict(id=k,**info)for k,info in self.progress.items() if now()-info['at']<45 and k in self.jobs.rows and self.jobs.rows[k]['phase'] in ('waiting','unknown','ready','sending') and not self.jobs.rows[k].get('filed')])
        if cmd=='options396':
            r=self.routes.get(a.get('id'))
            check(r and r['site']=='Gemini','NOT_FOUND')
            check(self.heartbeat.get(r['profile'],0)>now()-40,'OFFLINE')
            check(self.builds.get(r['profile'],0)>=3960,'EXTENSION396')
            check(not any(x.get('auto')==r['id'] and x['phase'] in ('ready','waiting','sending','unknown') and not x.get('problem') for x in self.jobs.rows.values()),'BUSY')
            self.checks396={k:v for k,v in self.checks396.items() if v['until']>now()}
            k=uid()
            options={}
            if a.get('apply396') is True:
                model,level=a.get('model'),a.get('effort','')
                check(r['enabled'] and model and level in ('','low','medium','high'),'MODEL_UNKNOWN')
                webjobs.choice('Gemini',model,level)
                options=dict(apply396=True,model=model,effort=level)
            self.checks396[k]=dict(route=r['id'],until=now()+50,profile=r['profile'],url=r['url'],sent=False,options=options)
            return k
        if cmd=='readOptions396':
            data=self.checks396.get(a.get('id'))
            check(data and now()<=data['until'],'TIMEOUT')
            return data.get('value')
        if cmd=='remote':
            d=n.contacts.get(a['to']);check(d and d.ready,'OFFLINE')
            route=next((t for t in d.edge.remote.get('webRoutes',[]) if t['id']==a['route']),None)
            check(route and (not a.get('grant') or a['grant']==d.edge.remote.get('grant')),'REVOKED')
            check(not a.get('current396') or route.get('current396'),'NEED_UPGRADE')
            check(not a.get('new397') or route.get('fresh397'),'EXTENSION397')
            review397.model_check(route,a.get('model',''))
            f=a.get('files',[]);webjobs.verified(f)
            return d.edge.enqueue(dict(op='web34',route=a['route'],unpack310=a.get('unpack310') is True,new397=a.get('new397') is True,text=safe_text(a['text'],128000),attachments=f,current396=a.get('current396') is True,model=a.get('model',''),effort=a.get('effort','')),'交给官网')
        if cmd=='cancel':
            row=self.jobs.rows.get(a['id']);check(row and row.get('auto'),'NOT_FOUND')
            if row.get('root397'):
                for item in list(self.jobs.rows.values()):
                    if item.get('root397')==row['root397'] and not item.get('filed') and item['phase']!='closed':self.cancel(item)
            else:self.cancel(row)
            return True
        r=self.routes.get(a.get('id'));check(r,'NOT_FOUND')
        if cmd in ('off','forget'):
            r.update(enabled=False,epoch=uid())
            for row in list(self.jobs.rows.values()):
                if row.get('auto')==r['id'] and row['phase']!='closed' and (not row.get('filed') or row.get('delivery')in n.jobs or any(k in n.jobs for k in row.get('deliveries396',{}).values())):self.cancel(row)
            if cmd=='forget':del self.routes[r['id']]
            n.save();return True
        check(cmd=='save','INVALID')
        dst=a.get('cwd','').strip()
        if dst:dst=str(webjobs.directory(str(Path(dst).expanduser().resolve())))
        who=a.get('peer','')
        allowed=a.get('peers396',[who] if who else [])
        check(isinstance(allowed,list) and all(isinstance(x,str) and x in n.contacts and n.contacts[x].trusted for x in allowed),'NO_PAIR')
        allowed=list(dict.fromkeys(allowed))
        readers=a.get('readers3102',[p for p in r.get('readers3102',[]) if p in allowed])
        check(isinstance(readers,list) and all(p in allowed for p in readers),'REVOKED')
        personal=self.personal316()
        skipped=set(r.get('skip316',[]))
        no_read=set(r.get('noRead316',[]))
        if 'peers396' in a:
            skipped=(skipped-personal)|(personal-set(allowed))
        if 'readers3102' in a:
            eligible={p for p in personal if n.contacts[p].saved().get('webRead311')}
            no_read=(no_read-eligible)|(eligible-set(readers))
        allowed=[p for p in allowed if p not in personal]
        readers=[p for p in readers if p not in personal]
        who=allowed[0] if allowed else ''
        names=a.get('names',[])
        check(type(names)is list and len(set(names))==len(names),'DUPLICATE_NAME')
        for v in names:webjobs.allowed_name(v)
        choices=a.get('agents396',[a['agent']] if a.get('agent') else [])
        check(isinstance(choices,list),'NO_AGENT')
        agents=[];destinations=set()
        for entry in choices:
            check(type(entry)is dict,'NO_AGENT')
            target=n.chats.get(entry.get('chat',''))
            check(not entry.get('chat') or target and not target['readonly'] and target['provider']==entry['provider'],'NOT_FOUND')
            n.valid_model(entry['provider'],entry['model'],entry.get('effort'))
            safe_text(entry['instruction'])
            if target and dst and len(choices)==1:check(owner34.work(n,target)==Path(dst),'FOLDER')
            if not target:check(dst,'FOLDER')
            key=entry.get('chat') or ('new',entry['provider'],entry['model'],entry.get('effort'))
            check(key not in destinations,'DUPLICATE')
            destinations.add(key)
            agents.append({s:entry.get(s) for s in ('chat','provider','model','effort','instruction')})
        check(not r.get('newOnly397') or not agents,'NO_AGENT')
        agent=agents[0] if agents else None
        model,effort=a.get('model',''),a.get('effort','')
        webjobs.choice(r['site'],model,effort)
        sheet,level='',''
        if r['site']=='Gemini':
            sheet=a.get('sheetModel35',r.get('sheetModel35',''))
            level=a.get('sheetEffort35',r.get('sheetEffort35','')) if sheet else ''
            check(isinstance(sheet,str),'MODEL_UNKNOWN')
            webjobs.choice(r['site'],sheet,level)
        review397.model_check(r,model);review397.model_check(r,sheet)
        if r.get('enabled'):
            for row in list(self.jobs.rows.values()):
                if row.get('auto')==r['id'] and row['phase']!='closed' and not row.get('filed'):self.cancel(row)
        for other in self.routes.values():
            if not r.get('newOnly397') and other!=r and other['url']==r['url'] and other['enabled']:raise Problem('ALREADY')
        r.update(enabled=True,skip316=sorted(skipped),noRead316=sorted(no_read),epoch=uid(),model=model,effort=effort,sheetModel35=sheet,sheetEffort35=level,names=names,fetch=bool(a.get('fetch',True)),
            inlineTables=bool(r['site']=='Gemini' and a.get('inlineTables',False)),csvText=bool(r['site']=='Gemini' and a.get('csvText',False)),cwd=dst,agent=agent,agents396=agents,peer=who,peers396=allowed,readers3102=list(dict.fromkeys(readers)),title=safe_text(a.get('title') or r['title'],200))
        n.save();return True
    def cancel(self,row):
        if row.get('batch399'):
            b=row['batch399']
            for index in range(b['index'],b['total']+1):
                (self.jobs.root/review397.spill399(self.jobs,b['seed'],index)).unlink(missing_ok=True)
        if row.get('export399') in self.node.jobs:self.node.cancel(row['export399'])
        k=row['id'];self.progress.pop(k,None)
        for delivery in {row.get('delivery'),*row.get('deliveries396',{}).values()}:
            if delivery in self.node.jobs:self.node.cancel(delivery)
        # A collaboration may have opened another tab in a busy profile. A
        # route-wide Stop could interrupt the user's unrelated research there.
        if not row.get('team320'):self.stop[k]=(row['profile34'],row['url'],now()+180)
        self.jobs.change(row,'closed',watch=None,problem='STOPPED',beforeStop396=row.get('problem',''),phaseAtStop396=row['phase'])
    def active(self,row):
        r=self.routes.get(row.get('auto'))
        if not r or not r['enabled'] or r['epoch']!=row.get('epoch34'):return
        if row.get('team320'):
            teams=getattr(self.node,'teams320',None)
            if not teams or not teams.worker or not teams.worker.web_allowed(row):return
        if row.get('review397',{}).get('dispatch318'):
            dispatcher=getattr(self.node,'dispatch318',None)
            if not dispatcher or not dispatcher.allowed(row):return
        if row.get('from34'):
            link=self.node.contacts.get(row['from34'])
            if not link or not link.permitted() or not link.trusted or link.edge.version!=row['grant34'] or row['from34'] not in self.peers396(r):return
        return r
    def assign(self,out,a):
        if a.get('manual') or a.get('posted'):return
        r=self.routes.get(a.get('route396')) if review397.start_site(out['url']) else self.route(out['url'])
        if not r:return
        check(r['url']==out['url'] and r['enabled'],'REVOKED')
        if a.get('current396') is True:
            out.update(model='',effort='',current396=True)
        elif not out['model']:
            if r.get('sheetModel35') and any(item['name'].lower().endswith(('.csv','.tsv')) for item in out['items']):
                out.update(model=r['sheetModel35'],effort=r.get('sheetEffort35',''))
            else:out.update(model=r['model'],effort=r['effort'])
        out.update(auto=r['id'],inlineTables=bool(r.get('inlineTables')),csvText=bool(r.get('csvText')),epoch34=r['epoch'],profile34=r['profile'],fetch34=r['fetch'],names34=r['names'])
        if a.get('_peer'):out.update(from34=a['_peer'],grant34=a['_grant'])
    def remote(self,edge,q,receipt):
        k=q['id'];r=self.routes.get(q['route']);link=edge.link
        check(r and r['enabled'] and link.pub in self.peers396(r) and link.permitted(),'REVOKED')
        check(not q['attachments'] or edge.receive,'NO_RECEIVE')
        self.jobs.submit(dict(id=k,url=r['url'],route396=r['id'],epoch396=r['epoch'],new397=q.get('new397') is True,unpack310=q.get('unpack310') is True,files=q['attachments'],prompt=q['text'],current396=q.get('current396') is True,model=q.get('model',''),effort=q.get('effort',''),
            _peer=link.pub,_grant=edge.version,sender='手机' if link.form=='mobile' else 'FAM'))
        receipt.update(state='running')
    # A thread has one writer. Jobs already submitted are read-only until we
    # can identify a reply. A parked draft must not hold the writer forever.
    def lanes315(self,profile):
        lanes={}
        for r in self.jobs.rows.values():
            if r.get('profile34')!=profile or r['phase'] not in ('ready','sending','waiting','unknown') or not self.active(r):continue
            if r.get('team320') and not self.node.teams320.worker.web_allowed(r,lease=True):continue
            if r.get('new397') and self.builds.get(profile,0)<3970:continue
            if r['phase']=='unknown' and not r.get('baseline'):continue
            if r.get('problem') not in ('','SEND_UNKNOWN',None):continue
            lanes.setdefault(r['url'],[]).append(r)
        for queue in lanes.values():
            queue.sort(key=lambda r:(r['phase']=='ready',r['created']))
        return lanes
    def progress315(self,row):
        if not row.get('auto') or row.get('filed'):return {}
        if row['phase']=='received' and not row.get('problem'):
            route=self.active(row)
            n=self.node
            if not route:return {}
            cfg=row.get('review397') or route.get('agent') or {}
            ids=[cfg.get('chat') or row.get('createdChat')]+[a.get('chat') for i,a in enumerate(route.get('agents396') or []) if str(i) not in row.get('deliveries396',{})]
            if row.get('delivery') and cfg.get('chat') and row.get('review397'):
                e=n.find(row['delivery']) or {}
                label='助手修改中' if e.get('state')=='running' else '核对助手回件'
            elif any(cid in n.locks for cid in ids if cid):label='已收回复，等目标助手本轮结束'
            elif any((n.chats.get(cid)or{}).get('isolated37') or (n.chats.get(cid)or{}).get('serviceTurn35') for cid in ids if cid):label='已收回复，原客户端仍在执行'
            elif not owner34.room(n):label='已收回复，等待空闲执行位'
            elif row.get('from34'):label='已收回复，等发起设备接收'
            else:return {}
            return dict(queue315=dict(age=max(0,now()-row['changed']),label=label,phase='received'))
        if row['phase'] not in ('ready','sending','waiting','unknown','after397'):return {}
        k=row['id'];p=row.get('profile34');q=self.lanes315(p).get(row['url'],[])
        event=self.progress.get(k,{})
        hint=event.get('step','') if now()-event.get('at',0)<45 else ''
        info=dict(age=max(0,now()-row['created']),at=event.get('at',0),phase=row['phase'])
        if row.get('problem') not in ('','SEND_UNKNOWN',None):
            hint='已暂停，原稿已保留' if row['phase']=='ready' else '需要核对，只收回复，不重发'
        elif row['phase']=='after397':
            hint='等助手交付本轮成果'
        elif self.heartbeat.get(p,0)<now()-40:
            hint=self.wake.hint(p) if self.wake and self.wake.eligible(row) else '等浏览器插件上线'
        elif row.get('new397') and self.builds.get(p,0)<3970:hint='浏览器插件需要更新'
        elif q and q[0]['id']!=k:
            head=q[0]
            info.update(blocker=head['id'],position=next((i+1 for i,r in enumerate(q) if r['id']==k),0))
            hint='前一条还在'+{'sending':'发送','waiting':'等回复','ready':'准备材料','unknown':'核对发送结果'}[head['phase']]
        elif row.get('retryAt319',0)>now() and row.get('new397') and row.get('lookups320'):
            hint='等新对话地址稳定，只核对原标签'
        elif row.get('retryAt319',0)>now() and row.get('notVisible320'):hint='官网暂未显示提问，正在核对原对话'
        elif row.get('retryAt319',0)>now():hint='连接恢复后继续收件，不会重发' if row.get('baseline') else '等网页恢复后继续准备'
        elif row.get('checkAt3102',0)>now():hint='等官网显示附件'
        elif not hint:hint={'ready':'等浏览器取件','waiting':'核对官网回复','sending':'等待发送回执','unknown':'核对发送结果，不重发'}[row['phase']]
        if hint=='等官网回答' and info['age']>=180:
            hint='官网尚无可核对的回复'
        return dict(queue315=dict(info,label=hint))
    def next315(self,profile,busy):
        # Rotate between conversations (also after a dropped native-host reply).
        heads=[q[0] for q in self.lanes315(profile).values()]
        heads=[r for r in heads if r['id'] not in busy and r['phase']!='sending' and r.get('retryAt319',0)<=now() and
               not (r['phase']=='ready' and r.get('checkAt3102',0)>now())]
        if heads:
            r=min(heads,key=lambda x:(self.turns315.get(x['id'],0),x['created']))
            self.turns315[r['id']]=time.monotonic()
            return r
    def browser(self,p):
        profile=p.get('profile');check(word(profile),'INVALID')
        self.heartbeat[profile]=now();j=self.jobs;cmd=p['cmd']
        if cmd=='status':return dict(count=sum(1 for r in self.routes.values() if r['profile']==profile))
        if cmd=='bind':return self.bind(p)
        if cmd=='options396':
            item=self.checks396.get(p.get('id'))
            check(item and item['sent'] and item['until']>=now() and item['profile']==profile and item['url']==p['url'],'STALE')
            value=p.get('value')
            check(type(value)is dict and len(encode(value))<4096,'INVALID')
            item['value']=value
            r=self.routes.get(item['route'])
            if r and value.get('models') and type(value['models']) is list:
                options=[m for m in value['models'] if isinstance(m,str) and len(m)<64]
                if options and options!=r.get('detected396'):
                    r['detected396']=options;self.node.save()
            return True
        if cmd in ('readResult311','readPulse311'):return self.reader311.finish(p)
        if cmd=='poll':
            self.builds[profile]=p.get('build',340)
            for k,(target,url,deadline) in list(self.stop.items()):
                if now()>deadline:self.stop.pop(k,None)
                elif target==profile:
                    self.stop.pop(k,None);return dict(op='stop',url=url,id=k)
            reading=self.reader311.poll(p)
            if reading:return reading
            if self.builds[profile]>=3960 and not p.get('busy'):
                for key,item in self.checks396.items():
                    if not item['sent'] and now()<item['until'] and item['profile']==profile:
                        item['sent']=True
                        return dict(op='options396',site='Gemini',url=item['url'],id=key,**item['options'])
            r=self.next315(profile,set(p.get('busy',[])))
            if r:
                proof=bool(r.get('team320') or r.get('review397',{}).get('dispatch318') and
                           ((r.get('evidence399') or {}).get('mark') or (r.get('batch399') or {}).get('marks')))
                return dict(op='auto',proof319=proof,new397=bool(r.get('new397')),id=r['id'],rev=r['rev'],site=r['site'],url=r['url'],model=r['model'],effort=r['effort'],
                             items=[] if r.get('inline34')else r['items'],previousPrompt=r.get('previousPrompt34',''),prompt=r['prompt'],phase=r['phase'],baseline=r.get('baseline',''),names=r['names34'],fetch=r['fetch34'])
            return None
        k=p.get('id');row=j.rows.get(k)
        check(row and row.get('profile34')==profile and row['phase']!='closed' and self.active(row),'REVOKED')
        check(row['url']==p['url'],'WRONG_WEB')
        if cmd=='tick':
            check(row['phase'] in ('ready','waiting','sending','unknown') and p.get('rev',row['rev'])==row['rev'],'STALE')
            self.progress[k]=dict(at=now(),step=str(p.get('step',''))[:80]);return row['phase']
        if cmd=='error':
            self.progress.pop(k,None)
            check(row['rev']==p['rev'],'STALE')
            error=str(p['error'])[:170]
            # The linked extension has verified a stable, empty Gemini tray
            # and pinned the original URL, question and item digests. It must
            # still pass the normal one-use send lease after reattaching.
            if (error==RESTAGE319 and row['phase']=='ready' and row['site']=='Gemini'
                and 0<len(row.get('items',()))<=10 and not row.get('restaged319')
                and not any(row.get(k) for k in ('baseline','lease','source','inline34','problem'))):
                j.change(row,'ready',problem='',restaged319=True,checkAt3102=0)
                return 'ready'
            if (row.get('new397') and row['phase'] in ('waiting','unknown')
                and row.get('baseline') and not row.get('lease') and error in ADOPT320
                and row.get('lookups320',0)<3):
                attempt=row.get('lookups320',0)
                j.change(row,row['phase'],problem='SEND_UNKNOWN' if row['phase']=='unknown' else '',
                         lookups320=attempt+1,retryAt319=now()+(5,15,45)[attempt])
                return row['phase']
            # Composer clearance is not proof that the site retained the message.
            # Each missing-question report follows an idle period and a read-only
            # probe. Never count a long generation, a queue or a connection fault.
            if (row.get('team320') and not row.get('new397') and repeatable319(row)
                    and row['phase'] in ('waiting','unknown') and error.startswith('官网还没显示本次提问')):
                count=row.get('notVisible320',0)+1
                j.change(row,'unknown',problem=MISSING320 if count>=2 else 'SEND_UNKNOWN',
                         notVisible320=count,retryAt319=0 if count>=2 else now()+12)
                return 'unknown'
            if repeatable319(row) and TRANSIENT319.search(error):
                # Preserve the pre-click fingerprint in all post-send states.
                # The retry can only collect a reply, even after host restart.
                count=row.get('retries319',0)+1
                delay=(12,30,75,150,300)[min(count,5)-1]
                j.change(row,row['phase'],problem='SEND_UNKNOWN' if row['phase']=='unknown' else '',
                         retries319=count,retryAt319=now()+delay)
                return row['phase']
            # Gemini can expose the draft before it paints any attachment chips.
            # Only recheck a prepared draft. No upload bytes, no acquired send lease.
            n=row.get('checks3102',0)
            if (row['phase']=='ready' and row['site']=='Gemini' and row.get('items')
                and not any(row.get(k) for k in ('baseline','lease','source','inline34'))
                and error=='没有识别到本轮附件。请检查官网是否支持这种文件。' and n<2
                and self.builds.get(profile,0)>=3970 and not row.get('problem')):
                due=now()+(12,36)[n]
                j.change(row,'ready',problem='',checks3102=n+1,checkAt3102=due)
                return 'ready'
            if row.get('from34') and row['phase']=='ready':
                # This side has not posted. Hand editing back to the originating device.
                link=self.node.contacts.get(row['from34'])
                receipt=link and link.edge.received.get(k)
                if receipt:
                    j.change(row,'closed',problem='STOPPED',beforeStop396=error,phaseAtStop396='ready')
                    receipt.update(state='refused',reason='WEB_PREPARE396')
                    self.node.save()
                    return 'closed'
            updated=j.change(row,'unknown' if row['phase']=='sending' else row['phase'],problem=error)
            return updated['phase']
        check(row['rev']==p['rev'],'STALE')
        if cmd=='adopt397':return review397.adopt(self,row,p)
        if row['phase']=='ready' and row.get('checkAt3102'):
            check(now()>=row['checkAt3102'],'STALE')
            check(cmd not in ('piece35','out'),'草稿附件状态已变。请先在官网核对。')
        if cmd=='piece35':
            check(not row.get('inline34') and row['phase']=='ready','STALE')
            return j.piece(row,p['index'],p['slice'])
        if cmd=='out':return [] if row.get('inline34') else j.parts(row,'out')
        if cmd=='lease':
            check(row['phase']=='ready','STALE')
            head=self.lanes315(profile).get(row['url'],[])
            check(head and head[0]['id']==k,'STALE')
            marker=p['baseline'];check(word(marker,64),'INVALID')
            token=uid();v=j.change(row,'sending',lease=token,baseline=marker,retryAt319=0,retries319=0)
            return dict(rev=v['rev'],lease=token)
        if cmd=='receipt':return j.call(p)
        if cmd=='complete':
            check(not row.get('new397') and row['phase'] in ('waiting','unknown') and row.get('baseline') and p['baseline']==row['baseline'],'STALE')
            text=p['text'];check(type(text)is str and len(text)<=2000000,'TEXT')
            received=[]
            for f in p.get('downloads',[]):
                path=Path(f['path']);name=webjobs.allowed_name(f['name'])
                check(path.is_absolute() and path.parent==webjobs.downloads().resolve() and webjobs.download_name(row['site'],name,path.name),'FOLDER')
                sig=webjobs.safe_download(path.parent,path.name);check(sig and sig[1]//1000000000>=row['created']-5,'STALE')
                item=webjobs.read_downloads(path.parent,[path.name],[sig])[0]
                item['name']=name;received.append(item)
            check(set(row['names34']).issubset({o['name']for o in received}),'MISSING_ATTACHMENT')
            if len(text)>8000:
                received.append(webjobs.packaged('Kiwi-answer-'+k[:8]+'.md',text.encode()));text=''
            self.progress.pop(k,None)
            return j.receive(row,dict(url=row['url'],text=text,files=received),'browser34')['phase']
        raise Problem('UNSUPPORTED')
    def occupied315(self,cid):
        n=self.node
        if not owner34.room(n) or cid in n.locks:return True
        c=n.chats.get(cid) if cid else None
        if not c:return False
        if c.get('serviceTurn35') or c.get('isolated37'):return True
        hub=getattr(n,'bridge',None)
        if hub and hub.find(c):return True
        return bool(c.get('native') and any(n.chats.get(k,{}).get('native')==c['native'] and n.chats.get(k,{}).get('provider')==c['provider'] for k in n.locks))
    def file(self,row,r):
        j=self.jobs;k=row['id'];n=self.node
        files=j.parts(row,'in')
        if row.get('text'):files.append(webjobs.packaged('Kiwi-answer-'+k[:8]+'.md',row['text'].encode()))
        if r.get('cwd'):
            root=webjobs.directory(r['cwd']);dest=root/'.fam'/'web'/k
            check(dest.resolve()==dest,'FOLDER')
            dest.mkdir(parents=True,exist_ok=True)
            for name,b in webjobs.verified(files):
                f=dest/name
                check(f.resolve()==f and not f.is_symlink(),'BAD_FILE')
                if not f.exists():
                    with f.open('xb')as fp:fp.write(b)
                check(f.stat().st_nlink==1 and f.stat().st_size==len(b) and sha(f.read_bytes())==sha(b),'ALREADY_EXISTS')
        if row.get('from34'):
            link=n.contacts[row['from34']]
            if not link.ready:return
            rr=link.edge.received.get(k);check(rr,'STALE')
            completed=dict(row.get('relayed',{}))
            for f in files:
                if f['name'] not in completed:
                    completed[f['name']]=link.edge.deliver_file(f['name'],webjobs.verified([f])[0][1])
                    j.change(row,'received',relayed=completed);row=j.rows[k]
            rr.update(state='done',reply=row.get('text','')or '原件已交给发送队列');n.save()
        agents=r.get('agents396',[])
        if len(agents)>1:
            # A stable key per recipient allows partial completion, restart and retry.
            done=dict(row.get('deliveries396',{}));issues={}
            parts=j.parts(row,'in');reference=webjobs.handoff_context(row,parts)
            for index,entry in enumerate(agents):
                slot=str(index)
                if slot in done:continue
                cid=entry.get('chat') or ''
                tag=sha(encode(['web396',k,slot]))[:32]
                previous=next((h['id'] for h in n.timeline if h.get('delivery')==tag),None)
                if not previous and self.occupied315(cid):continue
                try:
                    target=n.chats.get(cid)
                    event=previous or n.start_local(entry['provider'],entry['model'],entry.get('effort'),entry['instruction'],cid,
                        attachments=parts,delivery=tag,expected=target['rev'] if target else 0,
                        project=None if cid else dict(cwd=r['cwd']),reference=reference)
                except Exception as exc:
                    issues[slot]=safe_error(exc);continue
                done[slot]=event
                j.change(row,'received',deliveries396=dict(done),delivery=next(iter(done.values())))
                row=j.rows[k]
            if issues:
                j.change(row,'received',deliveryErrors396=issues,problem='ROUTE_PARTIAL396')
                return
            if len(done)<len(agents):return
            j.change(row,'received',filed=True,deliveryErrors396={})
            return
        agent=r.get('agent')
        if agent and not row.get('delivery'):
            dest=agent.get('chat') or row.get('createdChat','')
            if not dest:
                if not owner34.room(n):return
                chat=n.create(agent['provider'],row['title'],agent['model'],agent.get('effort'))
                chat['cwd']=r['cwd'];dest=chat['id'];n.save()
                j.change(row,'received',createdChat=dest);row=j.rows[k]
            if self.occupied315(dest):return
            check(n.chats[dest]['provider']==agent['provider'] and not n.chats[dest]['readonly'],'READ_ONLY')
            if row.get('createdChat') and not n.chats[dest].get('native'):
                parts=j.parts(row,'in')
                reference=webjobs.handoff_context(row,parts)
                delivery=sha(encode(['web32',k]))[:32]
                check(not any(e.get('delivery')==delivery for e in n.timeline),'DUPLICATE')
                received,context=parcels.intake(n,parts,'官网')
                key=n.spawn(n.chats[dest],agent['instruction'],agent['model'],agent.get('effort'),materials=received,context=reference+context,delivery=delivery)
                j.change(row,'received',delivery=key)
            else:
                try:j.deliver(row,agent)
                except Problem as exc:
                    if str(exc)=='BUSY':return
                    raise
            row=j.rows[k]
        j.change(row,'received',filed=True)
    async def run(self):
        while True:
            await asyncio.sleep(.75)
            for key,pulse in list(self.progress.items()):
                if key not in self.jobs.rows or self.jobs.rows[key]['phase'] in ('closed','received') or now()-pulse['at']>600:self.progress.pop(key,None)
            for row in list(self.jobs.rows.values()):
                if not row.get('auto') or row.get('filed'):continue
                try:
                    if row['phase']=='closed' and row.get('from34'):
                        link=self.node.contacts.get(row['from34'])
                        rr=link and link.edge.received.get(row['id'])
                        if rr and rr['state']=='running':rr.update(state='refused',reason='STOPPED');self.node.save()
                        continue
                    if row['phase']=='closed':continue
                    if row.get('team320'):
                        # TeamWorker owns termination, recovery and the sole
                        # reply destination. Pause alone never closes a receipt.
                        continue
                    r=self.active(row)
                    if not r:self.cancel(row);continue
                    if row.get('problem'):continue
                    if row.get('review397'):
                        if row['review397'].get('dispatch318'):
                            review397.run(self,row,r)
                        else:
                            import recovery310
                            if not recovery310.following(self,row):review397.run(self,row,r)
                    elif row['phase']=='received' and not row.get('new397'):self.file(row,r)
                except Exception as exc:
                    if self.jobs.rows.get(row['id']) is row:self.jobs.change(row,row['phase'],problem=safe_error(exc))
