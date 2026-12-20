"""Minimal stdio adapter for the native applications' documented hooks."""
from pathlib import Path
import sys, json, re, http.client

def dispatch(home, provider, d):
    marker=(home/'running').read_text('ascii')
    m=re.fullmatch(r'(http://127\.0\.0\.1:([0-9]{3,5}))/#desk-([a-f0-9]{64})',marker)
    if not m:return {}
    if provider=='agy':
        tid=d.get('conversationId')
        if d.get('rootConversationId',tid)!=tid:return {}
        event=d.get('hookEventName')
        origin='desktop' if 'antigravity' in Path(d.get('transcriptPath','')).parts else 'cli'
        step=d.get('invocationNum')
        turn=None
    else:
        if d.get('agent_id') or d.get('agent_type'):return {}
        tid=d.get('session_id');event=d.get('hook_event_name')
        origin='codex';step=None;turn=d.get('turn_id')
    payload=dict(op='step35',provider=provider,topic=event,tid=tid,cwd=d.get('cwd'),origin=origin,step=step,turn=turn)
    c=http.client.HTTPConnection('127.0.0.1',int(m[2]),timeout=2)
    try:
        c.request('POST','/api',json.dumps(payload).encode(),{'Origin':m[1],'Authorization':'Bearer '+m[3],'Content-Type':'application/json'})
        resp=c.getresponse()
        if resp.status!=200:return {}
        reply=json.loads(resp.read())
        return reply['value'] if reply['ok'] else {}
    finally:c.close()
if __name__=='__main__':
    try:output=dispatch(Path(sys.argv[1]),sys.argv[2],json.loads(sys.stdin.buffer.read()))
    except Exception:output={}
    print(json.dumps(output,ensure_ascii=True))
