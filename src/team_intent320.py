"""Ask Mesh team grammar. Only the owner's words name participants and duration.

The OpenAI planner is intentionally not part of the start/stop path. Keep the
topic (the part after the colon) opaque, including quoted titles and commands.
"""
import re
import unicodedata

from native import Problem, check

APPS = ('Codex', 'Antigravity', 'DSH', 'ChatGPT', 'Gemini')
NATIVE = APPS[:2]
WEB = APPS[3:]
KEYS = dict(zip(APPS, ('codex','agy','dsh','chatgpt','gemini')))
NAME = r'(?<![a-z0-9_])(?:antigravity|codex|dsh|chatgpt|gemini)(?![a-z0-9_])'
ALL = r'(?:全部|所有|全部的|这)?(?:五|5)\s*(?:个)?(?:端|助手|平台|模型)|全五端|五方'
GO = r'协作|互评|互审|评审|审稿|复审|审阅|审查|联审|研究|合作|协同|组队|会审|一起做|一起跑|讨论|接力|来回审|共同审|一起审|交叉审|轮流审|审[-－]跑|review|(?:审|评|跑)(?=\s*(?:[0-9一二三四五六七八九十两]+\s*轮|直到我|直至我))'
START = r'请你|请|帮我|给我|我希望|我想|我要|麻烦|安排|立即|现在|直接|让|开启|开动|发起|启动|开始|用|叫|把|将|由|组织|运行|组建|跑|拉上|做|邀请|以|先让'
FOREVER = r'持续|一直|不停|反复|无限|不断|不限轮数|每轮|循环|长期|自动往复|直到我|直至我|我叫停为止'
END = r'(?:直到|直至|到)(?:我|用户)(?:主动|手动|明确|说)?(?:叫停|停止|喊停|通知停止|让你停|停下|停)(?:为止)?|我叫停为止|我不叫停就不停|我不喊停就一直跑'
NEGATIVE = (r'不让|不需要|不想|不要|不准|不必|不用|不能|不希望|不打算|不做|不许|不再|别|禁止|取消|撤销|暂停|叫停|结束|停止|不启动|暂时|先不|拒绝|请问|咨询|问一下|如何|怎么|能否|能不能|是否|吗|[?？]|是不是|'
            r'假如|如果|考虑|比如|例如|原话|草稿|转述|示例|举例|翻译|告诉|演示|模拟|准备|等我|确定后|确认|同意|明天|今晚|定时|达到|满足|为止|直到|为啥|为什么|看一下|教我|想知道|小时|分钟|https?://')
COUNT = re.compile(r'([0-9]+|[零一二三四五六七八九十百两]+)(?:个)?(?:轮|回合|遍|次)')
FILES = re.compile(r'(?:带上|附上|交付|提交|拿出|提供|传递|包含|连同|附带|带着|使用)(?:这轮的?|本轮的?)?(?:实际|真实|完整|原始)?(?:文件|原件|成果|原表|报告和原件)|实际文件|实际成果|原件|原表')
STOP = re.compile(r'^(?:请你|请|现在|帮我|直接|立即|给我|把|让)*(?:停止|停下|结束|终止|暂停|取消|叫停|停掉|关闭|停)(.*)$')
LOOK = re.compile(r'^(?:请|帮我|给我|打开|查一下|查看|看看|看一下|看|查询|显示|列出)*(?:我的|当前|正在运行的)?(?:协作组|组队|团队协作|多人协作|小组评审)(?:的)?(?:进展|进度|状态|列表|记录|任务)?[?？]?$')
QUOTED = re.compile(r'「([^「」\n]+)」|《([^《》\n]+)》|“([^“”\n]+)”|"([^"\n]+)"')
PORTRAIT = r'(?:来|当|作为|担任|做|为|负责)?(?:主笔|牵头|主导|写初稿|先写|写稿|起草|主持|主审)|负责研究'
SLOT = r'^\s*(?:(?:里面|里|中的|中|的|对话|会话|聊天|项目|叫做|名为)\s*)*§(\d+)§'
LEADER = re.compile(r'^\s*(?:[,，、]\s*)?(?:由\s*)?(?:'+PORTRAIT+')')
DELIM = re.compile(r'[:：\n]')
SUBJECT = re.compile(r'(?:主题(?:是|为)|课题(?:是|为)|(?:共同|一起|协作)(?:研究|讨论)(?:一下)?|研究一下|讨论一下|一起解决|一起做|围绕|题目(?:是|为)|[，,]\s*(?:研究|讨论)(?!、|，|,|再|并|直到))\s*(.+)$')
TAIL = re.compile(r'(?:[ ,，。]*(?:'+END+'|'+FOREVER+r'|评审|互评|互审|来回|依次|进行|一起|协作|合作|[0-9一二三四五六七八九十两]+\s*轮|吧))+$')

def split_subject(text):
    """Do not read participants, duration, or stop instructions out of a topic."""
    raw=text.strip()
    quoted=QUOTED.sub(lambda m:'_'*len(m[0]),raw)
    sep=DELIM.search(quoted)
    if sep:return raw[:sep.start()],True,raw[sep.end():].strip()
    match=SUBJECT.search(quoted)
    if match:
        after=raw[match.start(1):]
        trail=TAIL.search(after)
        topic=(after[:trail.start()].removesuffix('并') if trail else after).strip(' ,，。')
        if topic and not re.search(r'[吗么嘛呢吧]$|[?？]$',topic) and not re.match(r'^(?:[一两二三四五六七八九十]+|[0-9]+)\s*轮|到我|至我|直到|直至',topic):
            return raw[:match.start(1)]+(' '+trail[0] if trail else ''),True,topic
    return raw,False,''
def norm(text):
    return unicodedata.normalize('NFKC',str(text)).casefold().strip()

def compact(text):
    return re.sub(r'\s+','',norm(text))

def times(s):
    if s.isdecimal():
        check(len(s)<=9 and int(s)>0,'TEAM_COUNT')
        return int(s)
    digits = '零一二三四五六七八九'
    s = s.replace('两','二')
    if len(s)==1 and s in digits[1:]:return digits.index(s)
    m = re.fullmatch('([一二三四五六七八九]?)十([一二三四五六七八九]?)',s)
    check(m,'TEAM_COUNT')
    return digits.index(m[1] or '一')*10 + digits.index(m[2] or '零')

def mode_and_count(s):
    s=s.replace('每一轮','每轮')
    counts = [times(x) for x in COUNT.findall(s)]
    loop = bool(re.search(FOREVER+'|'+END,s))
    check(len(set(counts))<=1 and not (counts and loop),'TEAM_COUNT')
    check(not ('多轮' in s and not (counts or loop)),'TEAM_COUNT')
    chain = bool(re.search('依次|按顺序|串行|接力|轮流|→|->|轮番|顺次',s))
    parallel = bool(re.search('并行|同时|并发|分别',s))
    check(not (chain and parallel),'TEAM_ORDER')
    mode = 'chain' if chain else 'parallel' if parallel else ''
    return mode, (0 if loop else counts[0] if counts else 1)

def aliases(s, groups):
    return [g for g in groups if compact(g['alias']) in compact(s)]

def parse(text, devices, groups=(), old=(), selected=''):
    """Return None only for an unrelated intent or an exact legacy pair."""
    head,sep,topic=split_subject(text)
    s = norm(head).strip('.!。！ ')
    c = compact(s)
    if LOOK.fullmatch(c):return {'kind':'list'}
    # A quoted title is only an identifier, never a command or a participant.
    titles = []
    def title(m):
        titles.append(next(i for i in m.groups() if i))
        return ' §'+str(len(titles)-1)+'§ '
    if '§' in s:return dict(kind='deny',error='TEAM_LITERAL')
    s = QUOTED.sub(title,s)
    c = compact(s)
    names = aliases(s,groups)
    stop = STOP.fullmatch(c)
    if stop and not sep and not re.search(r'[:：?？]|不要|举例|示例|怎么|吗|如果|假如|为什么',c):
        return dict(kind='stop',body=stop[1]) if names or not stop[1] or re.search(r'协作|团队|组队|评审|互审|互评|联审|会审|循环|接力|组$',c) else None
    if not sep and not re.search(NEGATIVE,c.replace('停止','')):
        tail=re.fullmatch(r'(?:请你|请|现在|帮我|直接|立即|给我|把|将)*(.*?)(?:停掉|停止|结束掉|终止)(?:吧|了)?',c)
        if tail and re.search('协作|团队|组队|互评|评审|互审|联审|接力',tail[1]) and not re.search(END,c):
            return dict(kind='stop',body=tail[1])
    # "由 DSH 牵头，另外四个端一起审" is meaningful only with a unique lead.
    if len(re.findall(NAME,s))==1 and re.search(r'(?:牵头|主笔|主导|起草|负责研究)',s):
        s=re.sub(r'(?:其余|另外|其他|其它|剩下的)(?:四|4)个?(?:端|助手|平台|模型)','五个端',s)
    five = bool(re.search(ALL,s))
    apps = list(re.finditer(NAME,s,re.I))
    old=list(old)
    registered=aliases(s,old)
    # Old two-party commands keep their existing grants and journal. An
    # explicit third party may name the same project as the lead; the
    # coordinator still checks the original rule and active bookings.
    pinned=None
    if registered and not names and not five and not selected and re.search(GO,s) and (
            len(apps)>=2 and (any(m[0] not in ('codex',norm(registered[0]['site'])) for m in apps)
                              or len(apps)>=3) or (sep and apps)):
        check(len(registered)==1,'TEAM_ALIAS')
        pinned=registered[0]
        alias=norm(pinned['alias'])
        start=s.find(alias)
        check(start>=0 and (not apps or start<apps[0].start()),'TEAM_ALIAS')
        s=s.replace(alias,' Codex ',1)
        apps=list(re.finditer(NAME,s,re.I))
        c=compact(s)
    relevant = names or five or len(apps)>=2 or (selected and apps) or '协作组' in s
    if not relevant:return
    if not re.search(GO,s) and not (names and re.search(START,s)):return
    # Preserve the exact 3.19 grants, including the existing active series.
    if not names and not five and not titles and not sep and not re.search('协作组|组队|接力|串行|并行|新对话|新建',s):
        for r in old:
            literal = {m[0] for m in apps}
            if compact(r['alias']) in c and literal.issubset({'codex',norm(r['site'])}) and not COUNT.search(s):
                return
    stripped = re.sub(r'(?:别|不要|不能|勿|不)打断(?:正在(?:跑|做|进行|运行)的|当前的?|已有的?|原来的?)?(?:研究|任务|对话|工作)?','',re.sub(END,'',s))
    if re.search(NEGATIVE,stripped) or re.search(r'["“”「」《》]',stripped):
        return dict(kind='deny',error='TEAM_LITERAL')
    if not re.match('(?:'+START+')',c) and not re.search('协作组|组队',s) and not (
            sep and (re.match(NAME,s) or re.match(ALL,s))):
        # Queries, examples and suggestions must not silently become external sends.
        return dict(kind='deny',error='TEAM_LITERAL') if re.search(FOREVER,s) else None
    mode,total = mode_and_count(c)
    if names:
        exact=[]
        for g in names:
            remainder=c.replace(compact(g['alias']),'',1)
            remainder=COUNT.sub('',re.sub(END,'',remainder))
            left=re.sub(START+'|'+FOREVER+'|'+GO+r'|协作组|小组|团队|共同|接力|依次|并行|同时|一起|再|持续|自动|顺序|按|按顺序|串行|轮流|来回|往返|跑起来|一轮|一次|的|只|吧|起来|启动|[,.，。!！、]','',remainder)
            if not left:exact.append(g)
        check(len(exact)==1 and not titles,'TEAM_ALIAS')
        return dict(kind='run',group=exact[0]['id'],mode=mode,total=total,topic=topic.strip())
    if not five and not (len(apps)>=2 or (selected and apps)):
        return dict(kind='deny',error='TEAM_MEMBERS')
    all_one_device=five and not apps
    # A repeated provider in a closing role assignment is not a new seat.
    # Reorder the existing seat, preserving its device and conversation.
    named_leader=None
    if not five and len(apps)>2 and not names:
        last=apps[-1]
        gap=s[apps[-2].end():last.start()]
        before=re.search(r'[,、]\s*(?:主笔(?:是|用|选|交给|由)|牵头的是)\s*$',gap)
        after=re.search(r'[,、]\s*(?:由|让)?\s*$',gap)
        role=LEADER.match(s[last.end():])
        if before or (after and role and re.search(GO,s[:last.start()])):
            matches=[i for i,m in enumerate(apps[:-1]) if m[0]==last[0]]
            if matches:
                check(len(matches)==1,'TEAM_ORDER')
                named_leader=matches[0]
                s=s[:apps[-2].end()]+gap[:(before or after).start()]+s[last.end()+(role.end() if role else 0):]
                apps=list(re.finditer(NAME,s,re.I))
    if five:
        check(len(apps)<=1 and len(re.findall(ALL,s))==1,'TEAM_MEMBERS')
        if apps:
            primary=apps[0]
            check(LEADER.match(s[primary.end():]),'TEAM_MEMBERS')
            others='、'.join(a for a in APPS if norm(a)!=primary[0])
            if primary.start()<re.search(ALL,s).start():
                s=re.sub(ALL,'、'+others+' ',s)
            else:
                # "五个端一起评审，DSH 做主笔" and "由 DSH 牵头，五端联审".
                pre=compact(re.sub(ALL,'',s[:primary.start()]))
                check(not re.sub(START+'|'+GO+'|'+FOREVER+r'|一起|并行|依次|同时|[、,]|(?:[0-9一二三四五六七八九十两]+轮)','',pre),'TEAM_HOST')
                s='让 '+primary[0]+'、'+others+' '+LEADER.sub('',s[primary.end():])
        else:s=re.sub(ALL,' Codex、Antigravity、DSH、ChatGPT、Gemini ',s)
        apps=list(re.finditer(NAME,s,re.I))
    seats=[]
    # Device names are resolved before conversation titles. Do not map an
    # unknown device or a typo to the local default.
    hosts={}
    for d in devices:
        for token in ([d['name']] if d['host'] else [d['name'],'本机','本地','这台电脑']):
            if token:hosts.setdefault(compact(token),set()).add(d['host'])
    suffix=s[apps[-1].end():]
    leaders=[] if named_leader is None else [named_leader]
    if len(apps)==2 and re.fullmatch(r'\s*(?:来|负责|帮我)?(?:评审|审阅|复审|审查|审核|审)\s*',
            re.sub(SLOT,'',s[apps[0].end():apps[1].start()])) and re.match(r'\s*的(?:成果|材料|报告|稿子|草稿|初稿|方案|工作)',re.sub(SLOT,'',suffix)):
        leaders.append(1)
    for i,m in enumerate(apps):
        app=next(k for k in APPS if k.casefold()==m[0].casefold())
        between=s[(apps[i-1].end() if i else 0):m.start()]
        next_gap=s[m.end():(apps[i+1].start() if i+1<len(apps) else len(s))]
        quoted = re.match(SLOT,next_gap)
        if i:
            between = re.sub(SLOT,'',between)
        between=LEADER.sub('',between)
        lead=FILES.sub('',compact(between))
        lead=re.sub(r'^(?:'+START+r'|和|与|同|跟|及|还有|再|交给|送给|给|邀请|拉上|以及|在|加上|找|然后|并让|联合|、|,|\+|->|→|↔|&|/|新建|新开|新对话|作为主笔|主笔|负责主笔|牵头|起草|写初稿|主导|来写|写|分别|同时|一起|并行|依次|评审|作为评审|当评审|来|参与|合作|各自|发给|取|把|由|@|的|先|再由|审|回到|交回|改|修改|成果|讨论|联审|协作|组队|组个队|原)+','',lead)
        while lead and lead not in hosts:
            shortened=re.sub(r'(?:上面的|上的|上|里|的|端|电脑|设备|负责|里的|新建|新开|新对话)$','',lead)
            if lead==shortened:break
            lead=shortened
        # Support "电脑B" as a complete registered device label.
        host = ''
        if lead:
            candidates=hosts.get(lead, set())
            check(len(candidates)==1,'TEAM_HOST')
            host=next(iter(candidates))
        elif i and all_one_device:host=seats[0]['host']
        match=titles[int(quoted[1])] if quoted else ''
        if seats and app==seats[0]['app'] and not lead and not match and re.search(r'交回|回到|传回|发回|返回|给回',between):
            continue
        if LEADER.match(re.sub(SLOT,'',next_gap)):leaders.append(len(seats))
        seat=dict(app=app,host=host,match=match)
        if pinned and not lead and not match:
            if not seats:seat['ref']='n:'+pinned['cid']
            elif app==pinned['site']:seat['ref']='w:'+pinned['route']
        seats.append(seat)
    check(sum(bool(p['match']) for p in seats)==len(titles),'TEAM_TITLE')
    check(len(leaders)<2,'TEAM_ORDER')
    if leaders:seats.insert(0,seats.pop(leaders[0]))
    if selected:
        check(not leaders or leaders[0]==0,'TEAM_ORDER')
        if not (seats[0]['app']==selected['app'] and not seats[0]['host'] and not seats[0]['match']):
            seats.insert(0,dict(host='',app=selected['app'],match=''))
        seats[0]['ref']=selected['ref']
    check(len(seats)>=2,'TEAM_MEMBERS')
    last=re.sub(SLOT,'',suffix)
    check(not re.search(r'@|(?:切换|改成|换到|改到|在|到|用).{0,12}(?:电脑|设备|机器|手机)|[a-z]{2,}',re.sub(r'review|mesh','',last)),'TEAM_HOST')
    if not topic.strip() and not any(p.get('ref') or p['match'] for p in seats):
        raise Problem('TEAM_TOPIC')
    if pinned:check(seats[0].get('ref')=='n:'+pinned['cid'],'TEAM_ORDER')
    check(not re.search(r'定时|只让|除外|等到|之后再|下周|每天|月后|先等|不要|别|换成|换到|否则|上限|前提|条件|除非|每隔|等.{0,5}后|分钟|今天|明晚',stripped),'TEAM_LITERAL')
    return dict(kind='run',seats=seats,mode=mode or 'parallel',total=total,legacy=pinned['id'] if pinned else '',
                topic=topic.strip(),files=bool(FILES.search(c)))
