"""仅接受随工作台核定的六项输入。媒体由内存白名单提供，页面无文件系统接口。"""
from pathlib import Path
from datetime import date, datetime
import os, re, hashlib, json, io, subprocess, signal
from functools import lru_cache
from PIL import Image

HOME = Path(__file__).resolve().parents[1]
ROOT = HOME.parent
BATCH = '批次202612270036487df03a478db1'
BASE = '质量评测/正式记录/' + BATCH + '/'
REPORT = '分类制作/调度核验/记录/复测20261227日003405时496853/自动化测试报告.md'
CAT = {'月球':'科学科普', '四季':'科学科普', '开源解说':'GitHub项目',
       '教育':'教育教学','画中画':'数字人画中画','企业':'企业宣传'}
IDS = dict(zip(CAT, ['989dc4a9','e0c840c6','6146fa69','c023e1a3','2fd2f9ba','6280d2ed']))
MAN = json.loads((HOME/'程序/只读清单.json').read_text())
MEDIA = {}
def need(v, msg='证据不匹配，已停止'):
    if not v: raise ValueError(msg)

def regular(p):
    need(p.is_relative_to(ROOT) and '..' not in p.parts and p.resolve(strict=True)==p
         and p.is_file() and p.stat().st_nlink==1, '不接受路径跳转或非独立文件')
    return p

def read_bytes(p, limit=25*1024**2):
    regular(p)
    with os.fdopen(os.open(p, os.O_RDONLY|os.O_NOFOLLOW),'rb') as f:
        s=os.fstat(f.fileno())
        need(s.st_nlink==1 and s.st_size<=limit)
        b=f.read(limit+1)
        need(len(b)==s.st_size)
        return b

def sha(b):
    return hashlib.sha256(b).hexdigest()

def verified(name):
    want=MAN['指纹'][name]
    b=read_bytes(ROOT/name)
    need(sha(b)==want, '原件有变化，停止读取 '+name)
    return b

def obj(name):
    return json.loads(verified(name))

def now():
    return datetime.now().astimezone().isoformat(timespec='seconds')

def call(entry,args):
    # 清空环境，固定命令和独立进程组。只调用已核对指纹的入口；无 shell 字符串拼接。
    need(entry in ('质量评测/运行.command','分类制作/统一入口/运行.command'))
    prefix = '质量评测/' if entry.startswith('质量') else '分类制作/统一入口/'
    for f in MAN['指纹']:
        if f.startswith(prefix) and '/正式记录/' not in f: verified(f)
    verified(entry)
    env={'PATH':'/usr/bin:/bin:/usr/sbin:/sbin','LANG':'zh_CN.UTF-8','PYTHONDONTWRITEBYTECODE':'1'}
    cmd=['/bin/zsh','-f',entry,*args]
    with subprocess.Popen(cmd,cwd=ROOT,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE,start_new_session=True) as p:
        try: out,err=p.communicate(timeout=45)
        except subprocess.TimeoutExpired:
            os.killpg(p.pid,signal.SIGKILL)
            p.communicate()
            raise ValueError('只读核验超时，已停止')
    return {'command':cmd,'code':p.returncode,'stdout':out.decode().strip()[:3500],
            'stderr':err.decode(errors='replace').strip()[:850],'at':now()}

def check(film):
    require(film['id'])
    args=['--主题',film['topic'],'--类型',film['type']]
    if film['demo']: args+=['--演练']
    args+=['--预检']
    if film['key']=='企业':
        regular(ROOT/'分类制作/企业宣传/缓存/制作锁')
    r=call('分类制作/统一入口/运行.command',args)
    r['ok']=r['code']==0 and '预检通过 · ' in r['stdout'] and '未建任务、未渲染' in r['stdout'] and '生产入口 ' in r['stdout']
    require(film['id'])
    return r

def learn():
    # 只核验候选目录内的结构和文件摘要；不运行迭代代码，不把封存等同本人批准。
    base=ROOT/'学习迭代'
    state={'advice':{},'batches':[],'pending':[]}
    try:
        adv=json.loads(read_bytes(base/'候选规则/复验建议.json',64000))
        state['advice']={k:adv[k] for k in CAT if type(adv.get(k)) is str}
        d=base/'历史批次'
        need(d.resolve(strict=True)==d)
        for a in sorted(d.iterdir()):
            if not re.fullmatch(r'(基线|重建|撤销|测试|复验)\d{8}日\d{6}时[0-9a-f]{10}',a.name): continue
            try:
                rec=json.loads(read_bytes(a/'批次.json',200000))
                files=rec['文件']
                need(rec['编号']==a.name and rec['自动发布'] is False and rec['写回稳定版'] is False)
                need(files and set(files)|{'批次.json'}=={x.name for x in a.iterdir()})
                need(rec['摘要']==sha(json.dumps(files,ensure_ascii=False,sort_keys=True).encode()))
                need(all(sha(read_bytes(a/f,4194304))==v for f,v in files.items()))
                state['batches'].append(a.name)
            except Exception: state['pending'].append(a.name)
    except Exception: state['pending'].append('清单不可用')
    try:
        idx=json.loads(read_bytes(base/'交接索引.json',512000))
        batch=idx['交接']['复验']
        need(re.fullmatch(r'复验[0-9]{8}日[0-9]{6}时[0-9a-f]{10}',batch) and batch in state['batches'])
        need(idx['状态']=='候选待审' and idx['自动启用'] is idx['写回稳定版'] is False)
        need(sha(read_bytes(base/'候选规则/复验建议.json',64000))==idx['交接时文件摘要']['候选规则/复验建议.json'])
        report=json.loads(read_bytes(d/batch/'报告.json'))
        need(report['批次']==batch and report['自动启用'] is False and report['候选']==idx['候选'])
        cases=json.loads(read_bytes(d/batch/'案例.json'))
        for key,i in IDS.items():
            need(any(c['任务'][2:10]==i and c['代表'] and c['专题']==key for c in cases))
        state['archive']=dict(batch=batch,version=report['候选版本'],found=report['候选']['精确命中'],
                              all=report['候选']['应定位'],count=len(cases),
                              cases=[{k:c[k] for k in ('任务','专题','判定','问题','代表')} for c in cases])
    except Exception:
        state['pending'].append('本轮交接尚未核对完成')
    return state

def sources(key,u):
    if key=='月球': return [[v['编号']+' · '+v['标题'],v['结论'],v['证据'],v['地址']] for v in u['资料']]
    if key in ['开源解说','四季']: return [[v['编号'],v['事实'],v['依据'],v['来源']] for v in u['事实'].values()]
    if key=='教育':return [['教学目标',u['选题']['目标'],u['选题']['来源'],' / '.join(u['依据'])]]
    if key=='画中画':return [['时码与授权',u['时码依据'],u['授权编号'],'内部图形讲师 · 凭证 2026-12-27 至 2027-01-26（含当日）']]
    return [[u['核准']['依据'],u['核准']['说明'],u['核准']['范围'],u['清单']]]

def adapt(key,typ,report):
    id=IDS[key]
    row=next(v for v in report['条目'] if v['专题']==key)
    paths=MAN['专题'][key]
    need(row['结果']==BASE+key+'/结果.json')
    r=obj(row['结果'])
    o=r['原证据']
    need(o['任务'][2:10]==id and r['模拟'] is False and r['批次']==BATCH and r['协议']==1)
    need(r['技术通过'] is True and r['达标'] is False and r['人工总分'] is r['人工评价'] is None
         and len(r['权重'])==7 and r['状态']=='技术通过待人工')
    need(r['成片']==row['成片']==paths['成片'] and r['成片摘要']==sha(verified(paths['成片'])))
    docs={n:obj(paths[n]) for n in ['脚本','素材','分镜','时间轴','研究','复盘','质检']}
    need(docs['质检']['检查']==o['原检查'] and all(v is True for v in [*o['原检查'].values(),*r['检查'].values()]))
    script=docs['脚本'].get('句子',docs['脚本'].get('镜头'))
    shots=[]
    start=0
    MEDIA['v/'+id]=paths['成片']
    for i,(s,t,b,photo) in enumerate(zip(script,docs['时间轴']['镜头'],docs['分镜']['镜头'],paths['关键帧'],strict=True)):
        need(start==t['首帧'] and t['帧数']>0)
        text=s.get('口播') or s['文案']
        sub=s['字幕'] if type(s['字幕'])==str else s['字幕']['text']
        title=b.get('标题') or b.get('构图') or b.get('重点')
        need(title and sub and text)
        shots.append(dict(title=title,frame=start,frames=t['帧数'],line=text,caption=sub,
                          refs=s.get('来源',[]),motion=b.get('运动',b.get('章',''))))
        start+=t['帧数']
        MEDIA['p/'+id+'/'+str(i)]=photo
    need(start==r['帧数'])
    return dict(id=id,key=key,type=typ,topic=o['主题'],name='请求参数里的空格去哪了' if key=='开源解说' else o['主题'],
                   nature=o['原片性质'],demo=key in ('教育','画中画','企业'),task=o['任务'],version=o['生产版本'],
                   hash=r['成片摘要'],frames=start,shots=shots,paths={**paths,'结果':row['结果']},
                   research=sources(key,docs['研究']),materials=docs['素材'],recap=docs['复盘'],
                   raw={k:docs[k] for k in ['研究','分镜','脚本']},weights=r['权重'],stats=r['媒体统计'],
                   original=o['原检查'],checks=r['检查'],batch=BATCH,history=REPORT)

@lru_cache(maxsize=64)
def image(name,large):
    with Image.open(io.BytesIO(verified(name))) as src:
        src.thumbnail((1440,810) if large else (400,225),Image.Resampling.LANCZOS)
        out=io.BytesIO()
        src.convert('RGB').save(out,'JPEG',quality=92 if large else 84)
        return out.getvalue()
# 每个源片的复核结果独立保留。权限收紧是单向的，恢复需要重启重新查封。
import stat, threading
from zoneinfo import ZoneInfo
from datetime import timedelta
BLOCKED={}
WATCH={}
TESTDIR=None
FULL={}
PROOFS={}
GATE=threading.RLock()
PIP=IDS['画中画']
SEASON=IDS['四季']
CLOCK=ZoneInfo('Asia/Shanghai')
class Blocked(Exception): pass

def isolate(i,msg='单片材料缺失或校验异常'):
    with GATE:
        if i not in BLOCKED:
            BLOCKED[i]=msg
            image.cache_clear()
            print(now(),'局部停用',msg,flush=True)

PARENTS=set()
def stamp(paths):
    def attr(p):
        t=p.lstat()
        need(stat.S_ISDIR(t.st_mode) or (stat.S_ISREG(t.st_mode) and t.st_nlink==1))
        if stat.S_ISDIR(t.st_mode) and p in PARENTS:return t.st_dev,t.st_ino
        return t.st_dev,t.st_ino,t.st_size,t.st_mtime_ns,t.st_ctime_ns
    return tuple(attr(p) for p in paths)

def watch(k,b):
    d=ROOT/b['目录']
    fixed=[ROOT/n for n in b['指纹']]+[ROOT/BASE/n for n in ['计划.json','汇总.json']]
    for folder in [d,ROOT/BASE/k]:
        need(folder.resolve(strict=True)==folder)
        for a,subs,names in os.walk(folder,followlinks=False):
            if folder==d and '打包' in subs:subs.remove('打包')
            for n in names+subs:
                fixed.append(Path(a)/n)
    fixed.extend([ROOT/n for n in MAN['指纹'] if n.startswith('质量评测/程序/')])
    parents={p for f in fixed for p in f.parents if p!=ROOT and p.is_relative_to(ROOT)}
    PARENTS.update(parents-set(fixed))
    paths=tuple(dict.fromkeys(fixed+list(parents)))
    return paths,stamp(paths)

def dates():
    # 日期来自已核对指纹的原凭证。隔离时钟只能追加限制，不能代替真实日期。
    p,expected,start,expiry=PROOFS[PIP]
    need(sha(read_bytes(p))==expected)
    today=datetime.now(CLOCK).date()
    if not start<=today<=expiry or not start<=date.today()<=expiry:return False
    if TESTDIR and (TESTDIR/'限制日期.txt').exists():
        today=max(today,date.fromisoformat(read_bytes(TESTDIR/'限制日期.txt',16).decode().strip()))
    return start<=today<=expiry

def remaining():
    if PIP not in PROOFS or PIP in BLOCKED:return None
    return max(0,int((datetime.combine(PROOFS[PIP][3]+timedelta(days=1),datetime.min.time(),tzinfo=CLOCK)-datetime.now(CLOCK)).total_seconds()*1000))

def require(i):
    if type(i) is not str or i not in WATCH or i in BLOCKED:raise Blocked()
    try:
        if i==PIP and not dates():
            isolate(i,'画中画凭证不在有效期')
            raise Blocked()
        paths,mark=WATCH[i]
        need(stamp(paths)==mark)
        if TESTDIR and i==IDS['教育'] and (TESTDIR/'核验副本').is_dir():
            # 真实文件仍须通过。测试副本只可额外造成拒绝。
            need(sha(read_bytes(TESTDIR/'核验副本/脚本.json'))==MAN['指纹'][MAN['专题']['教育']['脚本']])
    except Blocked:raise
    except Exception:
        isolate(i)
        raise Blocked()
    if i in BLOCKED:raise Blocked()

def available(f):
    try:require(f['id']);return True
    except Blocked:return False

def load(test):
    global TESTDIR,FULL
    need(ROOT==Path('/Users/本机用户/Desktop/自动化视频与发布/智能视频工作室'))
    if test:
        key=os.getenv('候选验证编号','')
        need(re.fullmatch(r'(试排|浏览器实测)[A-Za-z0-9_-]{6}',key))
        TESTDIR=HOME/'隔离测试/候选草稿'/key
        need(TESTDIR.is_dir() and TESTDIR.resolve(strict=True)==TESTDIR)
    regular(ROOT/'质量评测/正式记录/工作锁')
    plan=obj(BASE+'计划.json')
    report=obj(BASE+'汇总.json')
    need(report['批次']==BATCH and report['模拟'] is False and plan['模拟'] is False and
         plan['专题']==[i['专题'] for i in report['条目']] and set(plan['专题'])==set(CAT))
    need('232/232' in verified(REPORT).decode().splitlines()[0])
    base=obj('质量评测/程序/原件基线.json')
    for k,i in IDS.items():
        try:
            b=base[k]
            if i==PIP:
                p=ROOT/b['目录']/'演练输入/依据.json'
                h=b['指纹'][str(p.relative_to(ROOT))]
                raw=read_bytes(p)
                need(sha(raw)==h)
                lic=json.loads(raw)
                PROOFS[i]=(p,h,date.fromisoformat(lic['生效日']),date.fromisoformat(lic['截止日']))
            WATCH[i]=watch(k,b)
            require(i)
        except Exception:isolate(i)
    # 原正式核验照常调用，不注入测试条件，不把部分成功包装成正式通过。
    q=call('质量评测/运行.command',['核查',BATCH])
    try:
        cert=json.loads(q['stdout'])
        ok=q['code']==0 and cert['批次']==BATCH and cert['模拟'] is False and cert['记录数']==6 and cert['完整性核查'] is True
    except Exception:ok=False
    FULL=dict(ok=ok,code=q['code'],at=q['at'],batch=BATCH)
    print(now(),'原始正式全批核查',BATCH,'退出码',q['code'],'完整通过',ok,flush=True)
    policy='(version 1)(allow default)(deny file-write*)(allow file-write* (literal "/dev/null"))(deny network*)'
    z=subprocess.run(['/usr/bin/sandbox-exec','-p',policy,str(ROOT/'运行依赖/调度环境/bin/python'),
                      '-I','-B',str(regular(HOME/'程序/逐片复核.py')),BATCH],stdin=subprocess.DEVNULL,
                     capture_output=True,timeout=60,env={'评测区':'正式记录','LANG':'zh_CN.UTF-8','PATH':'/usr/bin:/bin'})
    need(z.returncode==0,'单片复核工具异常')
    checks=json.loads(z.stdout)
    films={}
    for k,i in IDS.items():
        try:
            require(i)
            need(checks[k] is True)
            f=adapt(k,CAT[k],report)
            require(i)
            films[i]=f
        except Exception:isolate(i)
    print(now(),'独立只读复核可用',len(films),'停用',len(BLOCKED),flush=True)
    return films

def filtered_learning(films):
    state=learn()
    keys={f['key'] for f in films.values()}
    state['advice']={k:v for k,v in state['advice'].items() if k in keys}
    if 'archive' in state:
        a=state['archive']
        a['cases']=[x for x in a['cases'] if x['专题'] in keys]
    return state
