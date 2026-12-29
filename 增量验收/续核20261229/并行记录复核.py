import sys
from pathlib import Path as P
sys.path.insert(0,str(P(__file__).resolve().parent))
from 核验基础 import *
from collections import Counter
d=P('主题制作')
new=T.parent/'实测202612291602162a9cd7'
earlier=read(T/'逐项结果.json')
later=read(new/'逐项结果.json')
assert len(earlier)==len(later)==271 and all(x['通过'] is True for x in later)
assert read(T/'运行指纹.json')==read(new/'运行指纹.json')
assert read(new/'前快照.json')==read(new/'预检后快照.json')==read(new/'结束快照.json')
distinct=[]
for x,y in zip(earlier,later,strict=True):
    if x!=y:
        assert x['组']==y['组']=='正式分发拦截'
        assert altered(x,y)==['终端'] and x['替身退出码']==y['替身退出码']==37
        norm=lambda msg:re.sub('主题制作/测试/实测[0-9a-f]+/记录/分发[0-9a-f]+.json','记录路径',msg)
        assert norm(x['终端'])==norm(y['终端'])
        distinct.append(x['名'])
assert len(distinct)==20
paths={}
for line in path(d/'交付指纹.sha256').read_text().splitlines():
    h,n=line.split('  ',1)
    assert P(n).name and '..' not in P(n).parts and not P(n).is_absolute()
    assert h==digest(d/n);paths[n]=h
assert '验收报告.md' in paths
v=read(L/'实片复核.json')
assert v['解码退出码']==v['解码错误字节']==0 and v['实际消费']==read(L/'开工核查.json')['预检']
other=read(old/'版本终检20261229160407397865.json')
mine=read(D/'保护区对照.json')
assert list(other['四字段变化'])==mine['历史四字段差异'] and not other['内容变化'] and not other['严格原始状态一致']
prev=read(old/'复用.json')['之后']['源码']
present={str(f):digest(f) for u in ('主题制作','自主选题','星球动画','星球动画/程序','分类制作/统一入口') for f in P(u).iterdir() if f.suffix in ['.command','.py']}
assert present==read(old/'当前入口预检.json')['源码']
change={f:[prev.get(f),present.get(f)] for f in altered(prev,present)}
assert set(change)=={'主题制作/只读核验.py','主题制作/复测.command'}
record={'时间':now(),'说明':'这些新增报告及隔离测试由同期其他工作生成。本轮只重计并检查，不执行其脚本。','主题报告摘要':paths['验收报告.md'],'交付指纹清单摘要':digest(d/'交付指纹.sha256'),'清单相符数':len(paths),'新增回归':str(new),'通过':len(later),'分组':dict(Counter(x['组'] for x in later)),'与原表逐项完全相同':len(later)-len(distinct),'仅拦截终端记录路径不同':len(distinct),'两批运行指纹相同':True,'新增批次三快照相同':True,'新增实片复核与本次消费依据一致':True,'复用时程序文件数':len(prev),'当前同口径程序文件数':len(present),'程序并集差异':change,'新增复测脚本修改时间':datetime.fromtimestamp((d/'复测.command').stat().st_mtime).astimezone().isoformat(),'另组版本终检内容无变化且严格状态不一致':True}
print(record)
write('并行记录核对.json',record)
