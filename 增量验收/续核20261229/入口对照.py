import sys
from pathlib import Path as P
sys.path.insert(0,str(P(__file__).resolve().parent))
from 核验基础 import *
"""仅固定 --预检。新路调用原生禁写禁网子进程；旧路只取月球协议检查。"""
from collections import Counter
from itertools import permutations
xs=read(T/'逐项结果.json')
shape={name:[int(a),int(b)] for name,a,b in re.findall(r'^\|([^|]+)\|(\d+)\|(\d+)\|$',path(T/'报告.md').read_text(),re.M)}
counts={k:[sum(x['通过'] is True for x in xs if x['组']==k),sum(x['组']==k for x in xs)] for k in dict.fromkeys(x['组'] for x in xs)}
assert counts==shape and len(xs)==271 and all(x['通过'] is True for x in xs)
def rows(group):return [x for x in xs if x['组']==group]
assert all(x['退出码']==0 and '预检通过' in x['标准输出'] for x in rows('预检通过'))
assert all(x['退出码'] in [1,2] and '预检通过' not in x['标准输出'] and x['标准错误'] for x in rows('预检拒绝'))
assert all(x['替身退出码']==37 and len(x['实参数组'])==1 for x in rows('正式分发拦截'))
assert all(x['有变动']==[] for x in rows('保护区')) and read(T/'前快照.json')==read(T/'预检后快照.json')==read(T/'结束快照.json')
assert {x['名'] for x in rows('原函数组合')}=={f'比较{a}和{b}的{c}' for a,b in permutations('水星 金星 地球 火星 木星 土星 天王星 海王星'.split(),2) for c in ['平均半径','公转周期']}
fp=read(T/'运行指纹.json');boot=read(L/'开工核查.json')
def changed(items):return [f for f,h in items.items() if not P(f).is_file() or digest(f)!=h]
assert not changed(fp) and not changed(boot['运行指纹'])
protocol=read('分类制作/统一入口/协议摘要.json')
oldpaths={name:{'登记':len(data['文件']),'不同':changed(data['文件'])} for name,data in protocol.items()}
assert not oldpaths['月球']['不同']
lib=P('代码库')
vf=[f for pat in ['*.py','*.json','*.txt','*.command','技能库/*/SKILL.md'] for f in lib.glob(pat)]+[f for f in (lib/'制作引擎').iterdir() if f.suffix in ('.json','.jsx','.cjs')]
hashes={str(f.relative_to(lib)):digest(f) for f in vf}
version=raw(json.dumps(hashes,ensure_ascii=False,sort_keys=True).encode())
moon=read('产出视频/任务989dc4a9f8324cd2bb3dfade315f49e2/交付.json')
dec28=read('测试案例/回归76ec0c786ade4426b09b7874463222fe/自动测试报告.json')
docs=[read(f) for f in sorted((F/'研究协议任务').glob('任务*/验收.json'))]
res={'本次时间':now(),'历史批次':str(T),'原表与逐行统计相等':shape==counts,'各组通过及总数':counts,'历史总数':len(xs),'实际预检退出码':dict(Counter(x['退出码'] for x in rows('预检通过')+rows('预检拒绝'))),'组合全覆盖':112,'拦截替身37':len(rows('正式分发拦截')),'历史三快照相同':True,'历史运行指纹':[len(fp),changed(fp)],'实产开工指纹':[len(boot['运行指纹']),changed(boot['运行指纹'])],'旧路登记':oldpaths,'原报告摘要':{f.name:digest(f) for f in T.glob('*') if f.is_file()},'工作室版本':version,'月球交付版本':moon['版本'],'版本文件数':len(hashes),'版本包含研究协议':any(x.startswith('研究协议/') for x in hashes),'十二月二十八日独立回归':[sum(x['通过'] is True for x in dec28['检查项']),len(dec28['检查项'])],'研究历史':[{k:v[k] for k in ('主题','联网核验','证据核验级别','请求次数')} for v in docs]}
assert version==moon['版本']
before=read(D/'开工清单.json')['文件']
def watch():
    return {str(d):sorted(f.name for f in d.iterdir()) for d in map(P,['主题制作/记录','自主选题/制作任务','星球动画/制作任务','星球动画/运行记录','开源研读/作品','开源研读/运行记录','自主选题/验证记录/研究协议任务'])}
pre=watch()
samples=['比一比金星和海王星的平均半径，哪颗更大？','金星和火星绕太阳一圈，哪颗用时更长？','Pillow','PyYAML','月球也会自转吗？','火星和水星的公转周期和平均半径','PyYAML dump','为什么海水是咸的？']
reports=[]
for i,q in enumerate(samples):
    assert not changed(fp)
    cmd=['/bin/zsh','-f','主题制作/运行.command','--主题',q,'--预检']
    p=sp.run(cmd,capture_output=True,encoding='utf-8',timeout=45,stdin=sp.DEVNULL,env={'PATH':'/usr/bin:/bin:/usr/sbin:/sbin','LANG':'zh_CN.UTF-8','PYTHONDONTWRITEBYTECODE':'1','LANGSMITH_TRACING':'false','TMPDIR':str(D)+'/'})
    rec={'命令':cmd,'退出码':p.returncode,'标准输出':p.stdout,'标准错误':p.stderr}
    orig=[v for v in xs if v['组'] in ['预检通过','预检拒绝'] and v['名']==['--主题',q]]
    rec['与原结果同码同文']=all(rec[k]==orig[0][k] for k in ('退出码','标准输出','标准错误')) if len(orig)==1 else None
    ok=p.returncode==0 and '预检通过' in p.stdout if i<5 else p.returncode in (1,2) and '预检通过' not in p.stdout and bool(p.stderr.strip()) and ('限平均半径' in p.stderr if i!=6 else '主题未支持' in p.stderr)
    if i<4 and ok:
        z=rec['依据']=json.loads(p.stdout.splitlines()[-1])
        if i<2:ok=z['任务']==[A,B][i] and z['约倍数']==['4.07','3.06'][i]
        if i==2:ok=z['入口']=='pad' and z['基准摘要']==read(films['补边']/'交付.json')['来源摘要']
        if i==3:ok=z==boot['预检']
    rec['符合预期']=ok
    reports.append(rec);print(q,p.returncode,rec['与原结果同码同文'],ok,p.stderr.strip()[:140])
res.update(本次预检=reports,预检目录差异=altered(pre,watch()),复测符合预期数=sum(x['符合预期'] for x in reports))
print({k:v for k,v in res.items() if k not in ['本次预检','原报告摘要','研究历史']})
write('回归重计与入口实测.json',res)
