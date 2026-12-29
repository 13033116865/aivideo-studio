import sys
from pathlib import Path as P
sys.path.insert(0,str(P(__file__).resolve().parent))
from 核验基础 import *
from fractions import Fraction
import ast
sys.path.insert(0,str(D.parent))
from 溯源 import 收片,查封
from 对照 import 对照
from 声画 import 校字幕
sys.path.insert(0,str(root/'主题制作'))
from 回执 import 核对
seal=查封()
proof=digest('增量验收/预期封存/盲题.json')
before,after={},{}
for k in ('预检','生产','复用'):
    p=read(old/(k+'前.json'));q=read(old/(k+'.json'))
    assert p['封存']==q['封存']==proof and q['通过'] is True and q['退出码']==0
    assert p['命令']==q['命令']==['zsh','主题制作/运行.command','--主题',seal['题面']]+(['--预检'] if k=='预检' else [])
    before[k]=p['之前'];after[k]=q['之后']
    assert seal['封存时间']<before[k]['时间']<after[k]['时间']
assert after['预检']['时间']<before['生产']['时间']<after['生产']['时间']<before['复用']['时间']
assert all(x['目录']==[] and not x['任务文件'] for x in (before['预检'],after['预检'],before['生产']))
assert all(set(pair)!=set(seal['预期']['星球']) for pair in seal['已有样例和任务'].values())
assert before['预检']['日志']==after['预检']['日志']
a=before['生产']['源码'];b=after['生产']['源码']
delta=altered(a,b)
assert set(delta)=={'自主选题/选题.py','自主选题/复验.py'}
assert after['预检']['源码']==a and before['复用']['源码']==after['复用']['源码']==b
today={k:digest(k) for k in b}
drift=altered(b,today)
assert len(b)==26 and drift==['主题制作/只读核验.py']
late=drift[0]
assert today[late]==read(T/'运行指纹.json')[late]==read(L/'开工核查.json')['运行指纹'][late]
assert b[late]==read(T.parent/'实测2026122701331333ce0d/运行指纹.json')[late]
task=after['生产']['任务文件']
assert len(task)==38 and task==before['复用']['任务文件']==after['复用']['任务文件']==current(task)
assert before['复用']['日志']['星球动画/运行记录']==after['复用']['日志']['星球动画/运行记录']
restore=read(F/'定版两题断网恢复.json')
assert len(restore['任务文件'])==76 and restore['任务文件']==current(restore['任务文件'])
assert len(restore['记录'])==4 and all(v['退出码']==0 and v['程序与任务全部不变'] is True for v in restore['记录'])
assert {k:v[0] for k,v in restore['定版程序'].items()}==b
assert altered(restore['定版程序'],current(restore['定版程序']))==drift
# 用差异文件的定版上下文校对每一块，旧文件只在内存还原。
patch=path(F/'生产窗口逐行差异.txt').read_text().splitlines(keepends=True)
def revert(name):
    s=path(name).read_text().splitlines(keepends=True)
    i=patch.index('+++ 定版/'+name+'\n')+1; j=0; out=[]
    while i<len(patch) and patch[i].startswith('@@'):
        x,y,z,w=map(int,re.match(r'@@ -(\d+),(\d+) \+(\d+),(\d+) @@',patch[i]).groups())
        i+=1;out+=s[j:z-1];j=z-1
        assert len(out)==x-1
        while i<len(patch) and not patch[i].startswith(('@@','--- ')):
            q=patch[i];i+=1
            if q[0]!='-':
                assert q[1:]==s[j]
                j+=1
            if q[0]!='+':out.append(q[1:])
        assert len(out)==x-1+y and j==z-1+w
    src=''.join(out+s[j:])
    assert raw(src.encode())==a[name]
    return src
original={f:revert(f) for f in delta}
def parser(src):
    tree=ast.parse(src)
    tree.body=[v for v in tree.body if not isinstance(v,(ast.ImportFrom,ast.Import))]
    def require(x,why):
        if not x:raise ValueError(why)
    env={'需':require,'星名':'水星 金星 地球 火星 木星 土星 天王星 海王星'.split(),'re':re}
    exec(compile(tree,'离线识别器','exec'),env)
    def parse(q):
        try:return list(env['识别'](q))
        except ValueError as e:return str(e)
    return parse
name='自主选题/选题.py'
prior=parser(original[name]);latest=parser(path(name).read_text())
test=[]
for entry in read(F/'两版只读识别对照.json'):
    q=entry.get('主题',entry.get('演示问法'))
    x,y=prior(q),latest(q)
    assert x==entry.get('生产前识别',entry.get('旧版')) and y==entry.get('定版识别',entry.get('定版'))
    test.append(dict(问法=q,生产前=x,定版=y,相同=x==y))
assert all(x['相同'] for x in test[:2]) and sum(not x['相同'] for x in test)==2
def clock(f):return datetime.fromtimestamp(path(f).stat().st_mtime).astimezone().isoformat(timespec='microseconds')
shifts={f:dict(生产前=a[f],还原字节=len(original[f].encode()),定版=b[f],定版字节=P(f).stat().st_size,修改时间=clock(f)) for f in delta}
z=P('自主选题/制作任务')/B
timepoints={k:clock(z/k) for k in ['选题.json','研究.json','编导第1次输入.json','编导第1次驳回.json','编导第2次输入.json','动画第1次调用.json','成片验收.json']}
proofs={}
check=read(D/'回归重计与入口实测.json')['本次预检']
for i,k in enumerate(('半径','公转')):
    d=films[k];n=d.name; g=P('自主选题/制作任务')/n
    v=old/'验片20261227013509934054'/k; pic=old/'抽帧20261227013543496291'/k
    meta=收片(n); result=read(v/'结果.json')
    assert meta==read(v/'分镜与来源.json') and meta['动画源码一致'] and result['技术复验通过']
    geom=对照(pic,k,meta)
    assert geom==read(pic/'对照复核.json')
    samples=read(pic/'图解测量.json')
    assert samples['摘要']==meta['成片']==result['摘要']==digest(d/'成片.mp4')
    tt=read(v/'时间戳.json');frames=meta['帧数']
    assert len(tt['视频PTS'])==frames and all(x*Fraction(tt['视频时基'])==Fraction(j,24) for j,x in enumerate(tt['视频PTS']))
    u=0
    for pos,q in tt['音频PTS及样本数']:
        assert pos==u and q>0
        u+=q
    assert Fraction(tt['音频时基'])==Fraction(1,48000) and u==frames*2000
    log=path(v/'完整解码.log').read_text()
    assert log.strip().endswith('progress=end') and int(re.findall(r'^frame=(\d+)',log,re.M)[-1])==frames
    assert re.findall(r'^drop_frames=(\d+)',log,re.M)[-1]=='0' and result['媒体']['解码退出码']==0
    play=read(old/'播放20261227013227483057'/k/'播放结果.json')
    assert play['通过'] and play['退出码']==0 and play['摘要']==meta['成片']
    err=校字幕((d/'字幕.srt').read_text(),read(d/'时间轴.json')['镜头'])
    assert err==result['字幕最大边界误差毫秒']
    lines=[path(F/'半径首次接收.log').read_text().splitlines()] if not i else [read(old/(j+'.json'))['回显'] for j in ('生产','复用')]
    receipts=[]
    for seq in lines:
        outcome=核对('行星',meta['题面'],check[i]['依据'],[x for x in seq if x.startswith(('处理 ','{"任务":'))])
        assert outcome['SHA256']==result['摘要'] and outcome['帧数']==frames
        if i:
            rec=read(next(s.split(' ',1)[1] for s in seq if s.startswith('分发记录 ')))
            assert rec['状态']=='技术核对通过' and rec['下游退出码']==0 and rec['依据']==check[i]['依据'] and all(rec[w]==outcome[w] for w in outcome)
        receipts.append(outcome)
    for row in restore['记录']:
        val=json.loads(row['标准输出'][-1])
        if val['任务']==n:assert val['摘要']==meta['成片'] and val['分镜摘要']==meta['分镜摘要']
    proofs[k]=dict(复算与交接=meta,完整解码证据=str(v/'完整解码.log'),复用技术测量=result,逐帧时间戳数=frames,音轨连续样本数=u,字幕误差毫秒=err,图解测量=samples,重测原图=geom,原件摘要={str(f):digest(f) for f in [*v.glob('*'),*pic.glob('*'),g/'成片验收.json',d/'交付.json',d/'质检.json',d/'字幕.srt']},虚拟播放丢帧=play['最大丢帧计数'],原输出复核=receipts)
print(shifts,timepoints,len(task),[(k,v['逐帧时间戳数']) for k,v in proofs.items()])
write('两题盲测与版本.json',dict(时间=now(),盲题封存=proof,封存时间=seal['封存时间'],列入历史组合记录=len(seal['已有样例和任务']),正式前无同号任务=True,生产前=before['生产']['时间'],生产后=after['生产']['时间'],生产期间改变=shifts,事件修改时刻=timepoints,恢复时程序核合数=len(b),当前对生产后程序核合数=len(b)-len(drift),当前与生产后完全一致=today==b,生产结束后变化={late:dict(生产结束=b[late],当前=today[late],修改时间=clock(late),匹配批次=str(T),首次整组一致断言='未通过，保留分期差异')},两版重测=test,复用原件四字段一致数=len(task),恢复证据任务文件数=len(restore['任务文件']),历史恢复成功次数=len(restore['记录']),全程同版可证明=False,逐题=proofs))
