"""Read-only reconciliation of an accepted Codex Desktop delivery. Never resubmit a prompt."""
import asyncio
from pathlib import Path
import evidence399
import history37
import native
import ownership37
import owner34
from desk import safe_error, safe_text
from native import check, Problem
from wire import encode, sha


def guard(auto, row):
    n = auto.node
    cfg = row.get('review397') or {}
    c = n.chats.get(cfg.get('chat'))
    delivery = row.get('delivery')
    event = n.find(delivery)
    tag = sha(encode(['web32', row['id']]))[:32]
    check(auto.jobs.rows.get(row['id']) is row and auto.active(row) and
          row['phase'] == 'received' and row.get('source') == 'browser34' and
          not any(row.get(k) for k in ('filed','next397','end397','from34')) and
          cfg.get('provider') == 'codex' and cfg.get('evidence399') and
          c and c['provider'] == 'codex' and not c['readonly'] and
          c['native'] == cfg['native'] and str(owner34.work(n,c)) == cfg['cwd'] and
          delivery and event and event['chat'] == c['id'] and event.get('way') == 'local' and
          event.get('delivery') == tag and n.data.get('deliveryIds', {}).get(tag) == delivery and
          (event['state'] == 'interrupted' and event.get('reason') == 'UNCONFIRMED'
           or event['state'] == 'running' and event.get('recovering310') == row['id']) and
          delivery not in n.jobs and c['id'] not in n.locks, 'STALE')
    return event


def receipt(row, expected=None):
    cfg = row['review397']
    tid = cfg['native']
    with native.Pipe('codex',Path(cfg['cwd'])) as q:
        t = history37.live(q,tid)
    check(t.get('originator') == 'Codex Desktop' and
          history37.key(t.get('cwd')) == history37.key(cfg['cwd']) and t['turns'],'WRONG_THREAD')
    turn = t['turns'][0]
    ident = turn['id']
    check(not expected or expected == ident,'STALE')
    inputs = [s for s in turn['items'] if s.get('type') == 'userMessage'
              and s.get('clientId') == row['delivery']]
    folder = evidence399.folder(row['root397'],row['round397']+1)
    check(len(inputs) == 1 and any((folder in v.get('text','') and
          not v['text'].split(folder,1)[1][:1].isdigit()) for v in inputs[0]['content']
          if v.get('type') == 'text'),'WRONG_THREAD')
    path = ownership37.source(t)
    check(path,'UNCONFIRMED')
    state = ownership37.probe(path)
    if not state and turn['status']=='completed':
        state=ownership37.receipt_marker(path)
    check(state != ('turn_aborted',ident) and turn['status'] != 'failed' and not turn.get('error'),'NATIVE_STOP397')
    if turn['status'] == 'completed':
        check(state == ('task_complete',ident),'UNCONFIRMED')
        body = '\n'.join(i['text'] for i in native.final_rows({'turns':[turn]})
                         if i['role']=='agent').strip()
        check(body,'UNCONFIRMED')
        return ident,path,safe_text(body,2000000)
    check(turn['status'] in ('inProgress','interrupted') and
          state == ('task_started',ident),'UNCONFIRMED')
    return ident,path,None


async def confirmed(auto,row,expected):
    # Lifecycle writes and the summary RPC become visible at different times.
    for delay in (0,1,2,4,8,12,20):
        if delay:await asyncio.sleep(delay)
        guard(auto,row)
        try:return await asyncio.to_thread(receipt,row,expected)
        except Problem as e:
            if str(e) not in ('UNCONFIRMED','TIMEOUT','PROVIDER_OFFLINE'):raise
        except OSError:pass
    raise Problem('UNCONFIRMED')


async def observe(auto,row):
    jobs=auto.jobs
    event=None
    try:
        event=guard(auto,row)
        expected=row.get('observedTurn310') or event.get('desktopTurn310')
        ident,path,result=await confirmed(auto,row,expected)
        guard(auto,row)
        if not result:
            jobs.change(row,'received',observedTurn310=ident)
            row=jobs.rows[row['id']]
            event.update(state='running',recovering310=row['id'],desktopTurn310=ident)
            chat=auto.node.chats[event['chat']]
            chat.update(interrupted=False)
            auto.node.save()
            cursor=ownership37.TurnMarker()
            while True:
                await asyncio.sleep(3)
                guard(auto,row)
                marker=await asyncio.to_thread(cursor.read,path)
                if marker==('task_started',ident):continue
                check(not marker or marker[1]==ident,'STALE')
                check(marker!=('turn_aborted',ident),'NATIVE_STOP397')
                _,path,result=await confirmed(auto,row,ident)
                if result:break
        event=guard(auto,row)
        event.pop('recovering310',None)
        event.update(state='done',answer=result,proof='desktop-queue-client-id',
                     recoveredTurn310=ident,priorReason310=event.pop('reason','UNCONFIRMED'))
        auto.node.chats[event['chat']].update(interrupted=False)
        auto.node.save()
        jobs.change(row,'received',follow310=False,observedTurn310=ident)
    except Exception as ex:
        reason=safe_error(ex)
        if jobs.rows.get(row['id']) is row:
            jobs.change(row,row['phase'],problem=reason,follow310=False)
        if event and reason=='NATIVE_STOP397':
            event.update(state='interrupted',reason='STOPPED')
            auto.node.save()
    finally:
        if event and event.get('recovering310')==row['id']:
            event.pop('recovering310',None)
            event.update(state='interrupted')
            auto.node.save()
        auto.followers310.pop(row['id'],None)


def following(auto,row):
    ident=row['id']
    if ident in auto.followers310:return True
    if not row.get('delivery'):return False
    event=auto.node.find(row['delivery'])
    if not row.get('follow310'):
        # Only restart observations pinned by this release. Legacy errors require
        # an explicit retry, so old paused projects stay paused.
        if (event and event.get('desktopTurn310') and event.get('state')=='interrupted'
                and event.get('reason')=='UNCONFIRMED' and not row.get('observedTurn310')
                and row.get('review397',{}).get('evidence399') and not row.get('from34')):
            guard(auto,row)
            auto.jobs.change(row,row['phase'],follow310=True,observedTurn310=event['desktopTurn310'])
            return True
        return False
    if event and event.get('state')=='done' and event.get('recoveredTurn310'):
        auto.jobs.change(row,'received',follow310=False,observedTurn310=event['recoveredTurn310'])
        return True
    auto.followers310[ident]=asyncio.create_task(observe(auto,row))
    return True
