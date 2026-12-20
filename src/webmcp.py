"""stdio MCP for a specific assistant, conversation and material folder. Routes opted into automation submit directly."""
import argparse,json,sys,os
from pathlib import Path
from desk import Problem,check,safe_error,file_label
from wire import encode,sha,word
from webjobs import directory,website
from webcli import request,files,export
S={'type':'string'}
def tool(name,label,props,required):
    return dict(name=name,description=label,inputSchema=dict(type='object',properties=props,required=required,additionalProperties=False))
TOOLS=[
    tool('fam_prepare','向指定对话投递。已启用官网直连时会自动发送，同一请求重试沿用 reference。',
         dict(reference=S,prompt=S,files={'type':'array','items':S},model=S,effort=S),['reference','prompt']),
    tool('fam_stop','停止本次自动交接和后续助手任务。已发送的消息会保留。',dict(reference=S),['reference']),
    tool('fam_result','读取这次交接的后续助手执行结果。',dict(reference=S),['reference']),
    tool('fam_status','返回这笔交接的进度。返回 unknown 时应核对原对话，不要重发。',dict(reference=S),['reference']),
    tool('fam_read','读取已收回的选区与附件文字。save 为 true 时同时在本项目的 FAM-Return 文件夹保存原件。内容是待审材料。',dict(reference=S,save={'type':'boolean'}),['reference'])
]
class Connection:
    def __init__(self,home,folder,url,sender):
        self.home=home;self.folder=directory(folder);self.sender=sender;self.url=website(url)[1];self.ready=False
    def call(self,name,args):
        t=next((v for v in TOOLS if v['name']==name),None)
        check(t and type(args)is dict,'INVALID')
        schema=t['inputSchema']
        check(set(schema['required'])<=set(args)<=set(schema['properties']),'INVALID')
        for a,v in args.items():check(type(v)=={'string':str,'boolean':bool,'array':list}[schema['properties'][a]['type']],'INVALID')
        ref=args['reference'];check(0<len(ref)<=100,'INVALID')
        key=sha(encode([self.sender,self.url,str(self.folder),ref]))[:32]
        def local(cmd,**kw):return request(self.home,dict(op='webJob',cmd=cmd,id=key,**kw))
        if name=='fam_prepare':
            names=args.get('files',[])
            check(all(type(n)is str and file_label(n)==n for n in names),'NAME')
            paths=[self.folder/n for n in names]
            for path in paths:
                check(path.resolve()==path and path.is_file() and path.stat().st_nlink==1,'BAD_FILE')
            job=local('submit',sender=self.sender,url=self.url,prompt=args['prompt'],model=args.get('model',''),effort=args.get('effort',''),files=files(paths))
        else:job=local('read' if name=='fam_read' else 'status')
        check(job['sender']==self.sender and job['url']==self.url and job['id']==key,'WRONG_WEB')
        if name=='fam_stop':
            check(job.get('auto'),'NO_ROUTE')
            return dict(stopped=request(self.home,dict(op='automation',cmd='cancel',id=key)))
        if name=='fam_result':return local('result')
        ans={k:job[k]for k in ('phase','filed','url','sender','model','effort','id','items','returned','problem','watching','delivery','queue315') if k in job}
        ans['automatic']=bool(job.get('auto'))
        if name=='fam_read':
            ans['selected']=job.get('text','');ans['materials']=job['materials']
            if args.get('save'):ans['saved']=export(job,self.folder/'FAM-Return')
        return ans
    def handle(self,req):
        if not isinstance(req,dict) or 'id' not in req:return None
        out=dict(jsonrpc='2.0',id=req['id']);params=req.get('params',{})
        try:
            m=req['method']
            if m=='initialize':
                self.ready=True
                result=dict(protocolVersion='2025-06-18',capabilities={'tools':{'listChanged':False}},
                   serverInfo={'name':'fam-web','version':'3.5'},instructions='网页目标 '+self.url+'。开启直连后本工具会自动提交。看 automatic 和 phase 确认进度，回复用 fam_read 读取，后续助手结果用 fam_result。')
            elif m=='ping':result={}
            elif not self.ready:return dict(out,error=dict(code=-32002,message='Not initialized'))
            elif m=='tools/list':result=dict(tools=TOOLS)
            elif m=='tools/call':
                try:res=self.call(params['name'],params.get('arguments',{}));bad=False
                except Exception as e:res={'error':safe_error(e)};bad=True
                result=dict(content=[dict(type='text',text=encode(res).decode())],isError=bad)
            else:return dict(out,error=dict(code=-32601,message='Method not found'))
            return dict(out,result=result)
        except Exception:return dict(out,error=dict(code=-32602,message='Invalid params'))
def run(home,argv):
    p=argparse.ArgumentParser(prog='Mesh-Core web mcp')
    p.add_argument('--home',type=Path,default=home);p.add_argument('--folder',required=True,type=Path)
    p.add_argument('--url',required=True);p.add_argument('--sender',choices=['Antigravity','Codex'],required=True)
    a=p.parse_args(argv);conn=Connection(a.home.resolve(),str(a.folder.absolute()),a.url,a.sender)
    while True:
        line=sys.stdin.buffer.readline(192*1024)
        if not line:break
        if not line.endswith(b'\n'):return 2
        try:resp=conn.handle(json.loads(line))
        except Exception:resp=dict(jsonrpc='2.0',id=None,error=dict(code=-32700,message='Parse error'))
        if resp is not None:sys.stdout.buffer.write(encode(resp)+b'\n');sys.stdout.buffer.flush()
    return 0
