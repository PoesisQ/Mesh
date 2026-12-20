"""Versioned conversation outputs, integrity-checked deliveries, bounded text views."""
import os,asyncio,re,io,stat,time,zipfile,contextlib,subprocess
from pathlib import Path,PurePosixPath
from xml.etree import ElementTree as ET
from native import check,Problem
from wire import sha,word,now,uid,encode,b64,un64,FILE_MAX,read_small
import storage35
MAX_DOCS=storage35.MAX
PLAIN={'.md','.txt','.csv','.tsv','.json','.jsonl','.xml','.html','.css','.js','.py','.yaml','.yml','.log','.toml','.rst','.tex','.r','.sql','.ini','.ts','.java','.rs','.c','.cpp','.h','.go','.srt'}
OFFICE={'.docx','.pptx','.xlsx'}
def sensitive(name):
    return bool(re.search(r'(^|[/\\])(?:\.env(?:$|\.)|id_rsa\b|id_ed25519\b|credentials\.json$|auth\.json$|[^/]*\.(?:pem|key|p12|pfx|kdbx)$)',name,re.I))
def textpart(buf):
    if not buf:return ''
    if b'\x00' in buf[:4096]:return ''
    try:return buf.decode('utf-8-sig')
    except UnicodeError:
        try:return buf.decode('gb18030')
        except UnicodeError:return ''
def unzip(raw,suffix,budget):
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        rows=z.infolist()
        # Preview resources are independent from transport. Never unpack an archive to disk.
        preview=48*1024**2
        seen=set();parts=[];unread=[];names=[];remaining=budget;clipped=False
        for ent in rows:
            path=ent.filename.replace('\\','/')
            parts_path=PurePosixPath(path).parts
            check(path and not path.startswith('/') and ':' not in path and '..' not in parts_path and not stat.S_ISLNK(ent.external_attr>>16)
                  and not re.search(r'[\x00-\x1f\u202a-\u202e\u2066-\u2069]',path),'ZIP_INVALID')
            check(path.casefold() not in seen,'DUPLICATE_NAME')
            seen.add(path.casefold())
            if ent.is_dir():continue
            check(not sensitive(path),'PRIVATE_FILE')
            names.append(path[:160])
            if suffix in OFFICE:
                if not re.fullmatch(r'word/document\.xml|ppt/slides/slide\d+\.xml|xl/(?:sharedStrings|worksheets/sheet\d+)\.xml',path):continue
            elif PurePosixPath(path).suffix.lower() not in PLAIN:
                unread.append(path);continue
            if ent.file_size>min(2*1024**2,preview) or remaining<=0 or ent.flag_bits&1 or ent.compress_type not in (zipfile.ZIP_STORED,zipfile.ZIP_DEFLATED):unread.append(path);clipped=True;continue
            preview-=ent.file_size
            item=z.read(ent)
            if suffix in OFFICE:
                check(b'<!DOCTYPE' not in item.upper() and b'<!ENTITY' not in item.upper(),'ZIP_INVALID')
                try:element=ET.fromstring(item)
                except (ET.ParseError,LookupError,ValueError):
                    unread.append(path);clipped=True;continue
                txt=' '.join(element.itertext())
            else:txt=textpart(item)
            if not txt.strip():unread.append(path);continue
            if len(txt)>remaining:clipped=True
            parts.append('【'+path[:160]+'】\n'+txt[:remaining])
            remaining-=len(txt[:remaining])
        if not names:return '','stored',[],[]
        status='partial' if clipped or unread else 'text'
        if not parts:status='stored'
        return '\n'.join(parts),status,names,unread
def describe(name,data,budget):
    suffix=Path(name).suffix.lower();members=[];unread=[]
    if suffix in OFFICE and data.startswith(bytes.fromhex('d0cf11e0a1b11ae1')):
        # Password-protected Office documents can use a compound binary container.
        content,mode='','stored'
    elif suffix=='.zip' or suffix in OFFICE:
        try:content,mode,members,unread=unzip(data,suffix,budget)
        except Problem:raise
        except Exception:raise Problem('ZIP_INVALID')from None
    elif suffix in PLAIN:
        chunk=data[:min(len(data),4*budget+12)]
        content=textpart(chunk)
        mode=('partial' if len(content)>budget or len(chunk)<len(data) else 'text') if content else 'stored'
        content=content[:budget]
    else:content='';mode='stored'
    title='文件 '+name+'，'+str(len(data))+' 字节，SHA256 '+sha(data)
    if members:title+='\n包内目录（前 32 个） '+'、'.join(members[:32])
    if mode=='stored':title+='\n仅收到原件，当前文字接口没有读取正文。'
    if mode=='partial':title+='\n只附部分可读文字，不可把未读取的部分当作已知信息。'
    return dict(mode=mode,members=len(members),skipped=len(unread),characters=len(content)),title+'\n'+content
def verified(items):
    from desk import file_label
    check(type(items)is list and 1<=len(items)<=MAX_DOCS,'BATCH_LIMIT')
    out=[];total=0;used=set()
    for f in items:
        check(isinstance(f,dict) and isinstance(f.get('body'),str) and type(f.get('size'))is int,'BAD_FILE')
        name=file_label(f.get('name'))
        check(not sensitive(name),'PRIVATE_FILE')
        check(name.casefold() not in used,'DUPLICATE_NAME')
        total+=f['size'];used.add(name.casefold())
        check(0<=f['size']<=storage35.MAX and total<=storage35.MAX and len(f['body'])==4*((f['size']+2)//3),'BATCH_LIMIT')
        buf=un64(f['body']);check(sha(buf)==f.get('sha') and len(buf)==f['size'],'BAD_FILE')
        out.append((name,buf))
    return out
def store(desk,values,kind,cid='',source=''):
    storage35.reserve(desk,sum(len(b)for _,b in values),len(values),max((len(b)for _,b in values),default=0))
    infos=[]
    try:
        for name,content in values:
            k=uid()
            infos.append(dict(id=k,name=name,size=len(content),sha=sha(content),at=now(),direction=kind,
                    device=source or '本机',chat=cid))
            storage35.chunked(desk,infos[-1],content)
    except Exception:
        for f in infos:
            if f.get('count'):
                import transfers
                transfers.clean(desk.root,f)
            else:
                with contextlib.suppress(OSError):(desk.root/(f['id']+'.blob')).unlink()
        raise
    desk.files.update({f['id']:f for f in infos})
    return infos
def intake(desk,items,source):
    if not items:return [],''
    values=verified(items)
    texts=[];views=[]
    for name,buf in values:
        view,part=describe(name,buf,36000//len(values))
        views.append(view);texts.append(part)
    saved=store(desk,values,'in',source=source)
    for f,v in zip(saved,views):f.update(v)
    return saved,'\n\n下列内容摘自随任务送达的附件。按本轮指令使用项目内的原件，权限和接收方由用户的工作台设置决定。\n\n'+'\n\n'.join(texts)
def manifest(items):
    return [{k:f[k] for k in ('name','sha','size','mode','characters','members','skipped') if k in f} for f in items]
def card(f):
    return {k:f[k]for k in ('id','name','version','size','sha','at')if k in f}
def publish(desk,cid,items):
    c=desk.chats.get(cid);check(c,'NOT_FOUND')
    records=c.setdefault('outputs',[])
    values=verified(items)
    fresh=[(name,data) for name,data in values if not any(x['name']==name and x['sha']==sha(data)for x in records)]
    if not fresh:return []
    for name,buf in fresh:
        if Path(name).suffix.lower()=='.zip':describe(name,buf,1)
    files=store(desk,fresh,'output',cid)
    for f in files:
        f.update(version=1+max([i.get('version',0) for i in records if i['name']==f['name']]or[0]))
        records.insert(0,card(f))
    del records[36:]
    c['updated']=now()
    desk.event('output','发布了 '+str(len(files))+' 份成果',chat=cid,note='、'.join(f['name']for f in files))
    desk.save()
    return [card(f) for f in files]
def mailbox(n,cid,enabled,show=False):
    check(word(cid) and cid in n.chats,'NOT_FOUND')
    c=n.chats[cid]
    if not enabled:
        c.pop('intake',None);c.pop('seenOutputs',None);n.save();return ''
    target=n.root/'outcomes'/cid
    check(target.resolve()==target,'FOLDER')
    target.mkdir(parents=True,exist_ok=True)
    check(target.is_dir() and target.resolve()==target,'FOLDER')
    c['intake']=True;n.save()
    if show and os.name=='nt':os.startfile(str(target))
    return str(target)
async def ingest_loop(n):
    pending={}
    while True:
        await asyncio.sleep(3)
        for cid,c in list(n.chats.items()):
            if c.get('intake') is not True:continue
            target=n.root/'outcomes'/cid
            seen=c.setdefault('seenOutputs',{})
            try:
                check(target.resolve()==target,'FOLDER')
                for idx,path in enumerate(target.iterdir()):
                    if path.name.startswith(('.','~'))or sensitive(path.name) or path.is_symlink() or not path.is_file():continue
                    st=path.stat();sig=str((st.st_size,st.st_mtime_ns))
                    if seen.get(path.name)==sig or st.st_size>storage35.single(n):continue
                    if pending.get(path)!=sig:pending[path]=sig;continue
                    data=await asyncio.to_thread(read_small,path,storage35.single(n))
                    st=path.stat()
                    if not c.get('intake') or sig!=str((st.st_size,st.st_mtime_ns)):continue
                    try:
                        publish(n,cid,[dict(name=path.name,size=len(data),sha=sha(data),body=b64(data))])
                    except Problem as e:n.event('refusal','没有发布 '+path.name,reason=str(e))
                    seen[path.name]=sig;n.save()
            except Exception:continue
