"""Explicit reads of official UI text. Never creates a route, dispatch or agent turn."""
import json
from wire import word,uid,now,sha,encode
from native import check,Problem
from webjobs import website
from desk import safe_text
SITES=('Gemini','ChatGPT')
KEY='web-shelf311.bin'
def access(link):
    # Only the user's own linked devices can be granted a separate read share.
    return bool(link and link.trusted and link.permitted() and link.saved().get('webRead311') and link.saved().get('library392')=='control')
def ident(profile,url):return sha(encode([profile,url]))[:32]
def fname(key):
    check(word(key),'INVALID')
    return 'web-page311-'+key+'.bin'
class Reader:
    def __init__(self,auto):
        self.a=auto;self.n=auto.node;self.v=self.n.vault
        self.profiles={};self.jobs={};self.last={}
        self.rows=json.loads(self.v.get(KEY)) if (self.n.root/KEY).is_file() else {}
    def revoke(self,link):
        for k,t in list(self.jobs.items()):
            if t['peer']==link.pub:self.jobs.pop(k)
        for k in link.edge.reads311:
            r=link.edge.received.get(k)
            if r and 'reply' in r:r.clear();r.update(id=k,state='refused',reason='REVOKED')
        link.edge.reads311.clear()
    def online(self,site):
        return [p for p,sites in self.profiles.items() if site in sites and self.a.heartbeat.get(p,0)>now()-45]
    def last_review(self,profile,url):
        rows=getattr(getattr(self.a,'jobs',None),'rows',{})
        # Only the exact bound account and URL. Never fill a website response
        # with locally generated text or with another profile's cache.
        return max((row for row in rows.values() if row.get('profile34')==profile
                    and row.get('url')==url and row.get('site')=='Gemini'
                    and row.get('phase')=='received' and row.get('source')=='browser34'
                    and row.get('checked399')),key=lambda r:r['changed'],default=None)
    def poll(self,p):
        profile=p['profile']
        self.profiles[profile]=[s for s in SITES if s in (p.get('sites311')or [])] if p.get('build',0)>=31100 else []
        for k,x in list(self.jobs.items()):
            if x['until']<now():self.jobs.pop(k,None)
        # Reading the index or snapshot never types into a tab. The extension
        # uses a private background tab for deeper reads.
        if p.get('reading311') or p.get('busy') and p.get('build',0)<31107:return
        for k,x in self.jobs.items():
            if x['sent'] or x['profile']!=profile or x['site'] not in self.profiles[profile]:continue
            if x['peer'] and not access(self.n.contacts.get(x['peer'])):continue
            x['sent']=True
            fresh=x['kind']=='read' and not x.get('deep') and x['site']=='Gemini' and bool(
                self.last_review(profile,x['url']))
            # Earlier extensions only know how to create an independent
            # background view with deep=True. Newer ones needn't scroll it.
            return dict(op='read311',id=k,site=x['site'],kind=x['kind'],url=x.get('url',''),
                        deep=x.get('deep',False) or fresh,fresh319=fresh)
    def enqueue(self,profile,site,kind,peer,url='',deep=False):
        for key,x in self.jobs.items():
            if (x['profile'],x['site'],x['kind'],x['url'],x['peer'],x['deep'])==(profile,site,kind,url,peer,deep) and x['until']>=now():return key
        check(sum(x['until']>=now() for x in self.jobs.values())<32,'BUSY')
        key=uid()
        self.jobs[key]=dict(site=site,profile=profile,kind=kind,url=url,peer=peer,deep=deep,until=now()+80,sent=False)
        return key
    def find(self,key):
        row=self.rows.get(key)
        if row:return row
        r=self.a.routes.get(key)
        if r and not r.get('newOnly397') and word(r['profile']):
            s,u=website(r['url'])
            return dict(site=s,url=u,profile=r['profile'],title=r['title'],id=key)
        raise Problem('NOT_FOUND')
    def public(self,r):
        return {**{k:r[k]for k in ('site','id','url','title','changed','count','opened','partial','aliases3151')if k in r},
                'online':r['profile'] in self.online(r['site'])}
    def unique(self,site):
        # The same official chat may appear as /app/x and /u/0/app/x or
        # /c/x and /g/.../c/x. Never fold two profiles or two nondefault accounts.
        best={};group={}
        for r in self.rows.values():
            if r['site']!=site:continue
            parts=r['url'].split('/')
            account=parts[4] if site=='Gemini' and parts[3]=='u' else '0'
            key=(r['profile'],account,parts[-1])
            group.setdefault(key,[]).append(r)
            def rank(row):
                return (bool(row.get('opened')),bool(row.get('count')),row.get('changed',0),len(row['url']))
            if key not in best or rank(r)>rank(best[key]):best[key]=r
        # Preserve old bookmark keys when a project or default-account URL replaces an alias.
        return [dict(row,aliases3151=[a['id'] for a in group[k] if a['id']!=row['id']]) for k,row in best.items()]
    def command(self,q,peer=''):
        if peer:check(access(self.n.contacts.get(peer)),'REVOKED')
        op=q['mode']
        if op in ('index','refresh'):
            site=q.get('site');check(site in SITES,'INVALID')
            profiles=self.online(site);tickets=[]
            if op=='refresh':
                for p in profiles:tickets.append(self.enqueue(p,site,'index',peer))
            rows=sorted([self.public(x)for x in self.unique(site)],key=lambda r:(not r.get('opened'),-r.get('changed',0)))
            offset=q.get('offset',0);check(type(offset)is int and offset>=0,'INVALID')
            return dict(rows=rows[offset:offset+120],total=len(rows),tickets=tickets,online=len(profiles))
        if op=='check':
            key=q.get('ticket');check(word(key),'INVALID')
            x=self.jobs.get(key)
            if x and x['peer']==peer and x['until']>=now():return {'waiting':True}
            a=self.last.get(key)
            check(a and a['peer']==peer,'TIMEOUT')
            return {'problem':a.get('problem',''),'count':a.get('count',0),**({'samples':a['samples']} if not peer and a.get('samples') else {})}
        if op=='lookup':
            site,url=website(q.get('url'))
            match=[r for r in self.rows.values() if r['url']==url]
            if not match:
                profiles=self.online(site)
                check(len(profiles)==1,'PROFILE311')
                p=profiles[0];key=ident(p,url)
                self.rows[key]=dict(id=key,profile=p,site=site,url=url,title=site,changed=now())
                self.v.put(KEY,encode(self.rows))
                return self.public(self.rows[key])
            check(len(match)==1,'PROFILE311')
            return self.public(match[0])
        key=q.get('id');check(word(key),'INVALID')
        r=self.find(key)
        if op=='resolve3151':return self.public(r)
        if op=='read':
            check(r['profile'] in self.online(r['site']),'BROWSER311')
            return dict(ticket=self.enqueue(r['profile'],r['site'],'read',peer,r['url'],bool(q.get('deep'))))
        if op=='forget' and not peer:
            # Remove all aliases of this conversation from this profile only.
            def alias(url):
                parts=url.split('/')
                return parts[2],parts[4] if parts[3]=='u' else '0',parts[-1]
            remove=lambda v:v['profile']==r['profile'] and alias(v['url'])==alias(r['url'])
            for k,v in list(self.rows.items()):
                if remove(v):
                    (self.n.root/fname(k)).unlink(missing_ok=True)
                    self.rows.pop(k)
            self.v.put(KEY,encode(self.rows))
            for k,v in list(self.jobs.items()):
                if v['url'] and remove(v):self.jobs.pop(k)
            return True
        check(op=='page','INVALID')
        if not (self.n.root/fname(key)).exists():return dict(**self.public(r),messages=[])
        from reading321 import paragraph
        if q.get('part321'):return paragraph(self,(peer,key),q)
        doc=json.loads(self.v.get(fname(key)))
        check(doc['url']==r['url'] and doc['id']==key,'WRONG_WEB')
        if q.get('at'):check(q['at']==doc['at'],'STALE')
        end=q.get('end',len(doc['messages']))
        check(type(end)is int and 0<=end<=len(doc['messages']),'INVALID')
        start=end;total=0
        for m in reversed(doc['messages'][max(0,end-32):end]):
            total+=len(m['text'])
            if start<end and total>180000:break
            start-=1
        return dict(self.public(r),busy=doc['busy'],partial=doc['partial'],changed=doc['at'],
                    messages=paragraph(self,(peer,key),q,doc['messages'][start:end]),earlier=start,count=len(doc['messages']))
    def finish(self,p):
        t=p.get('id');x=self.jobs.get(t)
        check(x and x['sent'] and x['profile']==p['profile'] and x['until']>=now(),'STALE')
        if x['peer']:check(access(self.n.contacts.get(x['peer'])),'REVOKED')
        if p['cmd']=='readPulse311':x['until']=now()+65;return True
        out=dict(peer=x['peer'],problem='FAILED')
        try:
            v=p.get('result');check(type(v)is dict,'INVALID')
            # Numeric conversion diagnostics are local and transient. No page HTML or URLs.
            raw=v.get('samples')
            if not x['peer'] and type(raw) is list:
                out['samples']=[s for s in raw[:96] if type(s)is list and len(s)<=24 and all(type(i)is int and abs(i)<100000000 for i in s)]
            if v.get('problem'):
                if v['problem'] in ('PERMISSION311','SITE311','EMPTY311','LIMIT311','EMPTY_INDEX311'):out['problem']=v['problem']
                return True
            site,profile=x['site'],x['profile']
            if x['kind']=='index':
                entries=v.get('rows');check(type(entries)is list and len(entries)<=2500,'INVALID')
                updated={k:dict(r,opened=False) if r['site']==site and r['profile']==profile else r for k,r in self.rows.items()}
                for item in entries:
                    sr,url=website(item['url']);check(sr==site,'WRONG_WEB')
                    key=ident(profile,url)
                    row=dict(updated.get(key,{}))
                    row.update(id=key,site=site,profile=profile,title=safe_text(item['title'],220),url=url,opened=bool(item.get('opened')))
                    row.setdefault('changed',now());updated[key]=row
                self.v.put(KEY,encode(updated));self.rows=updated;out.update(problem='',count=len(entries))
            else:
                check(v['url']==x['url'] and website(v['url'])[0]==site,'WRONG_WEB')
                key=ident(profile,v['url']);msgs=v['messages']
                check(type(msgs)is list and 0<len(msgs)<=6000 and len(encode(msgs))<14000000,'LIMIT311')
                clean=[]
                import turnlog
                for m in msgs:
                    check(m['role'] in ('assistant','user'),'INVALID')
                    clean.append(turnlog.timed(dict(role=m['role'],text=safe_text(m['text'],1400000),files=[safe_text(n,200)for n in m.get('files',[])[:40]]),m.get('at')))
                doc=dict(id=key,url=x['url'],messages=clean,at=now(),busy=bool(v.get('busy')),partial=bool(v.get('partial')))
                # A refresh that only renders the tail must not discard already verified older text.
                if (doc['partial'] or clean[-1]['role']=='user') and (self.n.root/fname(key)).exists():
                    prior=json.loads(self.v.get(fname(key)))
                    old=prior['messages']
                    if prior['url']==x['url'] and prior['id']==key and len(clean)>1:
                        def content(msgs):return [(m['role'],m['text'],m.get('files',[])) for m in msgs]
                        before,after=content(old),content(clean)
                        if (site=='Gemini' and clean[-1]['role']=='user' and len(old)>=3 and
                            old[-1]['role']=='assistant' and before[-3:-1]==after[-2:]
                            and sum(v==after[-1] for v in before)==1):
                            receipt=self.last_review(profile,x['url'])
                            if receipt:
                                import review397
                                try:verified=review397.answer(self.a.jobs,receipt)
                                except (OSError,ValueError,Problem):verified=None
                                if verified and verified==old[-1]['text']:
                                    clean.append(old[-1])
                                    after=content(clean)
                                    doc['busy']=False
                        hits=[i for i in range(len(old)-1) if before[i:i+2]==after[:2]]
                        if doc['partial'] and len(old)>len(clean) and len(hits)==1 and before[hits[0]:]==after[:len(old)-hits[0]]:
                            for a,b in zip(old[hits[0]:],clean):
                                if a.get('at'):b.setdefault('at',a['at'])
                            doc.update(messages=old[:hits[0]]+clean,partial=prior['partial'])
                r=dict(self.rows.get(key,{}))
                r.update(id=key,site=site,profile=profile,url=x['url'],title=safe_text(v.get('title')or r.get('title')or site,220),changed=doc['at'],count=len(doc['messages']),partial=doc['partial'])
                self.v.put(fname(key),encode(doc));self.rows[key]=r;self.v.put(KEY,encode(self.rows))
                out.update(problem='',count=r['count'])
            return True
        finally:
            self.jobs.pop(t,None);self.last[t]=out
            while len(self.last)>200:self.last.pop(next(iter(self.last)))
