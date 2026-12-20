"""Read Mesh handoffs without touching browser pages, marking deliveries or running a review."""
from native import check
import review397

def describe(jobs,row,local=True):
    data={k:row[k] for k in ('id','rev','site','title','phase','changed','created','filed','problem',
         'end397','round397','model','effort','next397','checked399','new397','manifestOnly3102','checkAt3102') if k in row}
    data['count']=len(row.get('items',[]))
    data['replyFiles']=len(row.get('returned',[]))
    plan=row.get('review397') or {}
    data['autoReview']=bool(plan and not plan.get('reviewOnly399'))
    data['hasReturn']=bool(row.get('delivery') or row.get('deliveries396'))
    if row.get('delivery'):
        e=jobs.node.find(row['delivery'])
        if e:data['deliveryState']=e['state']
    if local:
        if hasattr(getattr(jobs,'automatic',None),'progress315'):data.update(jobs.automatic.progress315(row))
        data.update(url=row['url'],route=row.get('auto') or row.get('route396',''),watching=bool(row.get('watch')),case=row.get('case',''))
        data['chat']=plan.get('chat') or (row.get('receiver')or{}).get('chat') or row.get('chat','')
        data['name']=(jobs.node.chats.get(data['chat']) or {}).get('title','')
    return data

def history(jobs,data,peer=None):
    route=None
    if peer:
        auto=jobs.automatic
        route=auto.routes.get(data.get('route'))
        check(route and route.get('enabled') and not route.get('newOnly397') and
              peer in auto.peers396(route) and peer in route.get('readers3102',[]),'REVOKED')
    def visible(row):
        if route:
            return (row.get('auto')==route['id'] and row.get('profile34')==route['profile'] and
                    row.get('url')==route['url'] and row['phase']=='received')
        return True
    if not data.get('id'):
        recent=sorted((r for r in jobs.rows.values() if visible(r)),key=lambda r:-r['created'])
        if peer:
            offset=data.get('offset',0)
            check(type(offset) is int and offset>=0,'INVALID')
            recent=recent[offset:offset+50]
        return [describe(jobs,r,not peer) for r in recent]
    row=jobs.rows.get(data['id'])
    check(row and visible(row),'NOT_FOUND')
    result=describe(jobs,row,not peer)
    # Long messages are stored in an answer attachment. Read only a returned turn.
    result['prompt']=row.get('original397') or row.get('original396') or row.get('prompt','')
    result['answer']=(review397.answer(jobs,row) if row['phase']=='received' or
                      row.get('returned') or row.get('text') else '')
    result['items']=[{k:x[k] for k in ('name','size') if k in x} for x in row.get('items',[])]
    result['returned']=[{k:x[k] for k in ('name','size') if k in x} for x in row.get('returned',[])
                        if x['name']!='Kiwi-answer-'+row['id'][:8]+'.md']
    if not peer:
        result['fullPrompt']=row.get('prompt','')
        result['sources']=[dict(path=x['path'],attachment=x['attachment'],size=x['size'])
                         for x in (row.get('evidence399') or {}).get('files',[])]
    return result
