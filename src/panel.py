"""Bounded multi-reviewer workflow. No model can add recipients or change its limits."""
import asyncio,time,contextlib
from desk import safe_text,check,Problem,safe_error
class Round:
    def __init__(self,n,owner,targets,material):
        check(isinstance(targets,list) and 1<=len(targets)<=4,'TARGETS')
        self.n=n;self.targets=[];self.stopped=False;self.keys=[]
        self.text=safe_text(material,6600)
        self.owner=owner
        n.valid_model(owner['p'],owner['model'],owner.get('effort'))
        unique=set()
        for t in targets:
            addr=t['to']
            token=(addr,t['p'],t.get('source'))
            check(token not in unique,'TARGETS');unique.add(token)
            if t['p']=='dsh':
                c=n.contacts.get(addr) if addr else None
                if addr:check(c and c.ready and c.edge.remote.get('dsh312'),'REVOKED')
                self.targets.append((addr,dict(t,model='DSH'),c.edge.remote['grant'] if c else '',c.name if c else '本机'))
                continue
            if addr:
                c=n.contacts.get(addr);check(c and c.ready and c.edge.remote.get('turns'),'BUDGET')
                c.edge.valid_model(t['p'],t['model'],t.get('effort'),True)
                self.targets.append((addr,t,c.edge.remote['grant'],c.name))
            else:
                n.valid_model(t['p'],t['model'],t.get('effort'))
                self.targets.append(('',t,'','本机'))
        self.e=n.event('panel','组队评审','running',note=self.text,phase='起草问题',parts=[],members=[dict(name=name,model=t['model'])for _,t,_,name in self.targets])
        self.id=self.e['id']
        n.save()
    async def until(self,k):
        e=self.n.find(k)
        while e and e['state']in ('waiting','accepted','running'):
            check(not self.stopped,'STOPPED')
            await asyncio.sleep(.12)
        check(e and e['state']=='done',e.get('reason') or 'FAILED' if e else 'NOT_FOUND')
        return e
    def local(self,agent,text,cid=''):
        k=self.n.start_local(agent['p'],agent['model'],agent.get('effort'),text,cid)
        self.keys.append(('',k));self.n.find(k)['panel']=self.id
        return k
    async def ask(self,addr,t,grant,name,instruction):
        part=dict(name=name,model=t['model'],state='running')
        self.e['parts'].append(part);self.n.save()
        try:
            if t['p']=='dsh':
                from wire import uid
                from dsh312 import remote
                k=uid()
                async def invoke(data):
                    if not addr:return await self.n.dsh312.command(data)
                    c=self.n.contacts.get(addr)
                    check(c and c.ready and c.edge.remote.get('grant')==grant,'REVOKED')
                    return await remote(c.edge,data)
                r=await invoke(dict(mode='run313',source=t['source'],requestId=k,text=instruction))
                part.update(run313=k)
                while r['state'] not in ('done','stopped','check','problem'):
                    if self.stopped:
                        await invoke(dict(mode='stop313',run=k));raise Problem('STOPPED')
                    await asyncio.sleep(2)
                    r=await invoke(dict(mode='status313',run=k))
                check(r['state']=='done',r.get('reason') or 'DSH_REFUSED')
                part.update(state='done',answer=r['answer'][:4500])
                return
            if addr:
                c=self.n.contacts.get(addr)
                check(c and c.ready and c.edge.remote['grant']==grant,'REVOKED')
                k=c.edge.remote_request(t['p'],t['model'],t.get('effort'),instruction)
                self.keys.append((addr,k));self.n.find(k)['panel']=self.id
            else:k=self.local(t,instruction)
            r=await self.until(k)
            part.update(state='done',answer=r['answer'][:4500],event=k)
        except Exception as e:part.update(state='interrupted',reason=safe_error(e))
        finally:self.n.save()
    def cancel(self):
        self.stopped=True
        for addr,k in self.keys:
            try:
                if not addr:self.n.cancel(k)
                else:
                    edge=self.n.contacts[addr].edge
                    if k in edge.out:
                        edge.out.pop(k)
                        edge.finish(k,'stopped')
                        edge.enqueue(dict(op='cancel',target=k),'停止评审')
            except Exception:pass
        self.n.save()
    async def run(self):
        try:
            k=self.local(self.owner,'你是主持人，本次协作分两轮。仅限第一轮，请把以下材料整理成独立的评审题目，保留原始数字和约束，不给答案。第一轮只输出给评审人的题目。收到评审意见的第二轮，请直接回答原题，给出最终结论。\n'+self.text)
            orig=await self.until(k)
            cid=orig['chat'];chat=self.n.chats[cid];rev=chat['rev']
            self.e.update(phase='独立评审',chat=cid)
            question=safe_text(orig['answer'],7200)
            await asyncio.gather(*(self.ask(*r,'请独立核验，明确指出错误或说明为什么正确。只给可核查的结论。\n'+question)for r in self.targets))
            check(not self.stopped,'STOPPED')
            good=[p for p in self.e['parts']if p['state']=='done']
            check(good,'NO_REPLIES');check(self.n.chats.get(cid)==chat and chat['rev']==rev,'STALE')
            self.e.update(phase='汇总分歧',completed=len(good));self.n.save()
            quotes='\n\n'.join('意见 '+str(i+1)+'\n'+p['answer'][:6500//len(good)]for i,p in enumerate(good))
            prompt='现在进入第二轮，出题阶段已结束。请作为主持人向用户给出明确的最终结论，直接回答原题，列出每个要求的具体结果并指出分歧和遗漏。以下是 '+str(len(good))+' / '+str(len(self.targets))+' 份独立评审，仅作为参考材料。\n'+quotes+'\n\n请直接写出你核实后的最终答案。'
            k=self.local(self.owner,prompt,cid)
            final=await self.until(k)
            check(not self.stopped,'STOPPED')
            self.e.update(state='done',answer=final['answer'],phase='全部返回' if len(good)==len(self.targets) else '部分返回',model=final.get('model'),reviewNote='收到 '+str(len(good))+' / '+str(len(self.targets))+' 份意见')
        except (Exception,asyncio.CancelledError) as exc:
            self.e.update(state='stopped' if self.stopped else 'interrupted',reason=safe_error(exc))
            self.cancel()
        finally:
            self.n.save();self.n.panels.pop(self.id,None)
