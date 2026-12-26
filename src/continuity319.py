"""Literal owner controls for a continuing, two-endpoint review in Ask Mesh.

A local command still goes through the same binding and device checks as the
planner. There is no model-supplied duration, destination or instruction.
"""
import re
import unicodedata

from wire import encode, sha

DURATION = re.compile(r'持续|循环|反复|一直|不停|轮流|来回|往返|多轮|无限|不断|每轮|每次|直到|叫停|不限轮|长期|自动往复|反复|反覆|(?:\d+|[一二两三四五六七八九十百]+)轮|until\s+i\s+stop|continuously',re.I)
REVIEW = re.compile(r'评审|审查|审阅|复审|送审|审稿|互审|互评|审改|评改|审|review',re.I)
HALT = r'(?:停止|停下|终止|结束|取消|关闭|停掉|叫停|暂停|别再|不要再|停)'
CUES = re.compile(r'(?:直到|直至|一?直?到)(?:我|用户)(?:说|主动|手动|明确)?(?:叫停|停止|取消|喊停|让你停|通知停止|要求停止|要求停下|停下|停|让你停止)(?:为止)?|我(?:不叫停就不停|叫停为止)|until\s+i\s+stop(?:\s+it)?',re.I)
# Conditions we cannot faithfully honour must not be silently discarded.
UNSAFE = re.compile(r'不[要能准必应想可需让做再用许打]|不[开启发交送同]|不是|别|先不|无需|暂|禁止|否决|推迟|稍后|等我|明天|条件|定时|批准|确认|同意|单次|一次|一遍|(?:\d+|[一二两三四五六七八九十百]+)(?:个)?(?:轮|回合|次|小时|天|分钟)|每天|每周|上限|最多|只|改发|新建|另开|新对话|切换|换成|换到|转到|来自|假如|如果|假设|例如|比如|举例|举个|示例|原话|翻译|转述|引用|解释|请问|是否|想知道|怎么|如何|能否|可否|可不可以|吗|能不能|步骤|模拟|测试一下|演示|草稿|教我|告诉|讨论|[“”「」"？?‘’《》]|https?://|停止|暂停|取消|结束|终止|叫停|停下|等到|直到|否则|而非|unless|\b(?:if|not|never|stop|example|only|could|would|can|should|instead|until)\b',re.I)

def normal(text):
    return unicodedata.normalize('NFKC',text).strip().casefold()

def stripped(text):
    # These are built-in guarantees, not extra recipients or limits.
    return re.sub(r'(?:请)?(?:不要|别|勿|不得|不)打断(?:正在(?:跑|做|进行|运行)的|当前的?|原来的?|已有的?)?(?:研究|任务|工作|对话)?','',normal(text))

def directive(text):
    raw=stripped(text)
    clean=CUES.sub('',raw)
    if UNSAFE.search(clean) or re.search(
            r'不希望|不考虑|不打算|不做|不赞成|不许|不愿|没让|没说|并非|拒绝|反对|勿|如果|要是|是不是|为何|会不会|可不|打个比方|想问|想看|能做到|建议|以下|原文|总结|阅读|分析这|给我看|帮我看|啥意思|怎么回事|能不能|到时|明早|今晚|周[一二三四五六日天]|达到|做到.{0,12}为止|完成为止|满意|成功为止|有结果就|到.{0,12}点|\b(?:why|what|how|whether|explain|don.t|refuse|without|no)\b',clean,re.I):return False
    if not REVIEW.search(clean) or not DURATION.search(raw):return False
    # "持续研究，给 Gemini 看一次" is not unlimited feedback.
    return bool(re.search(r'持续|一直|不停|循环|反复|无限|不断|不限轮|长期|每轮|每次|continuously',clean)
                or CUES.search(raw))

def stop_request(text):
    """Only a direct stop. A start containing '直到我叫停' is never a stop."""
    raw=re.sub(r'[\s。!！,，.]+','',normal(text))
    if CUES.search(raw) or re.search(r'不要停|别停|不要取消|别取消|不能|能否|如何|怎么|如果|是否|[?"？“”「」]|吗|假设|比如|查看|研究任务|停掉研究|停下研究|停止研究',raw):
        return None
    raw=re.sub(r'^(?:麻烦|帮我|请你|请|现在|马上|立刻|立即|先|给我|把|将)+','',raw)
    raw=re.sub(r'(?:吧|了|一下|即可|就好|为止)$','',raw)
    hit=re.fullmatch(HALT+r'(.*)',raw) or re.fullmatch(r'(.+?)'+HALT,raw)
    if not hit:return None
    body=hit.group(1)
    if body and not re.search(r'评审|审查|复审|送审|审阅|互审|互评|循环|自动交接|持续交接|来回审|联审|审稿|多轮审',body):
        return None
    return body

def match_stop(body,j):
    # Refuse stray words, so a misspelled project never stops the only other one.
    tail=body
    for word in (j['alias'],j['site'],'codex'):
        tail=tail.replace(re.sub(r'\s','',normal(word)),'')
    return not re.sub(r'这次|这个|这条|当前|本次|本轮|这一轮|的|和|与|跟|给|对|之间|持续|自动|双向|交接|互评|互审|来回|评审|审查|复审|送审|审阅|循环|审稿|联审|多轮|任务|吧|了|一下|在|往返|流程|↔|⇄|<->|→','',tail)

def looks_like_stop(text):
    return bool(not CUES.search(normal(text)) and REVIEW.search(text) and re.search(HALT,text))

def short_start(text,rule):
    """Offline grammar for the common pair command. Richer language uses GPT."""
    s=re.sub(r'[\s,.，、。!！]+','',stripped(text))
    if not directive(s):return False
    alias=re.escape(re.sub(r'\s','',normal(rule['alias'])))
    site=re.escape(normal(rule['site']))
    before='(?:我希望|我要|我想|麻烦|帮我|请你|请|现在|立刻|直接|开始|启动|开启|让|把|将|安排|继续|给我|用|使|叫|保持|持续|自动|一直|为)*'
    between='(?:和|与|跟|同|及|交给|发给|送给|交由|给|让|⇄|↔|<->|→)'
    subject='(?:codex的?)?'+alias+'(?:codex|项目|对话|最新|这轮|成果|文件|材料|每轮|每次|新|做出|做完|出来|的)*'
    pair='(?:'+subject+between+site+'|'+site+between+subject+')'
    tokens=set(('之间 两边 双方 进行 开始 自动 持续 不停 一直 不断 反复 循环 来回 往返 双向 交替 多轮 '
                '研究 审查 审核 评审 复审 送审 审阅 互审 互评 审稿 再 继续 接着 推进 做 改 修订 修改 '
                '审完 审 交回 交给 给 回到 反馈给 返回 原对话 原 codex 并 然后 下去 每轮 每次 成果 '
                '数据 新 最新 的 一轮 下一轮 运行 工作 跑起来 跑 任务 不限轮数 无限 为止 吧').split())
    # A user alias can be one of the words in the tail. Tokenize the
    # suffix without exponential backtracking on a long invalid command.
    match=re.match(before+pair,CUES.sub('',s))
    if not match:return False
    suffix=match.string[match.end():]
    tokens.update((normal(rule['alias']).replace(' ',''),normal(rule['site'])))
    return token_sequence(suffix,tokens)

def token_sequence(s,tokens):
    if not s:return False
    reachable={0}
    for pos in range(len(s)):
        if pos in reachable:
            reachable.update(pos+len(tok) for tok in tokens if tok and s.startswith(tok,pos))
    return len(s) in reachable

def identity(series,num):
    return sha(encode(['mesh-review-319',series,num]))[:32]

def completed_answer(work,tid,turn,path):
    """Read the final answer only if both native sources confirm the exact turn.

    A step hook may deliver inside a turn started by another client. That turn
    has no local job event. Never infer completion from an idle window or age.
    """
    import decisions395,history37,native,ownership37
    try:
        # Do not start the read-only client for a stale or interrupted turn.
        marker=ownership37.receipt_marker(path)
        if not marker:return None
        if marker!=('task_complete',turn):return ''
        with native.Pipe('codex',work) as q:
            meta=history37.meta(q,tid)
            if history37.key(meta.get('cwd'))!=history37.key(work) or ownership37.source(meta)!=path:
                return ''
            if (meta.get('status') or {}).get('type')=='active':return None
            data=q.call('thread/turns/list',dict(history37.params(tid,1),itemsView='full'),timeout=30)['data']
        if not data:return None
        last=data[0]
        if (last.get('id')!=turn or last.get('error') or decisions395.last395(tid,last)
                or last.get('status') in ('interrupted','failed')):
            return ''
        if last.get('status')!='completed':return None
        rows=native.final_rows(dict(turns=[last]))
        if rows and rows[-1]['role']=='agent':return rows[-1]['text'].strip()
    except Exception:
        # A missing provider or an incomplete last turn is not a receipt.
        return None
    return ''

def version(manifest,files):
    """Neither renamed copies, manifest order nor a changed filter make new work."""
    hashes=sorted(set(sha(raw) for raw in files.values()))
    return sha(encode(hashes)),sha(files[manifest['report']])

def seal(manifest,files):
    # An identical set of renamed files is not new research, but filenames
    # still matter to the approved disclosure.
    return sha(encode([manifest,[[name,sha(b)] for name,b in files.items()]]))
