"""从项目根目录以 -I -B 调用。只新增本目录内文件，拒绝覆盖。"""
import sys,os,json,hashlib,re,subprocess as sp
from datetime import datetime
from pathlib import Path as P
D=P(__file__).resolve().parent
root=P.cwd()
assert __debug__ and D==root/'增量验收/续核20261229' and D.resolve()==D
old=P('增量验收/复验记录')
T=P('主题制作/测试/实测2026122701353614a67a')
L=P('主题制作/实产核验')
F=P('自主选题/验证记录')
O=P('开源研读')
R=O/'运行记录'
V=O/'作品'
A,B=['任务'+s for s in ('2297fea233d2f00af47e484cbd9860f5','7bd4d45b0ba560aeb09d409b421805b6')]
films={'半径':P('星球动画/制作任务')/A,'公转':P('星球动画/制作任务')/B,'补边':V/'制作202612270130400b9e1274','研读':V/'制作202612270136226bea8572'}
def path(f):
    p=P(f)
    assert p.resolve()==p.absolute() and p.resolve().is_relative_to(root) and p.is_file(),p
    return p
def uniq(pairs):
    assert len(dict(pairs))==len(pairs)
    return dict(pairs)
def read(f):return json.loads(path(f).read_bytes(),object_pairs_hook=uniq)
def digest(f):
    with path(f).open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
def raw(b):return hashlib.sha256(b).hexdigest()
def write(name,obj):
    p=D/name
    assert p.resolve().parent==D and not p.is_symlink()
    with p.open('x',encoding='utf-8') as s:
        s.write((obj if isinstance(obj,str) else json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False))+'\n')
def now():return datetime.now().astimezone().isoformat(timespec='seconds')
def info(p):
    s=path(p).stat()
    return [digest(p),s.st_size,s.st_mtime_ns,s.st_ino]
def altered(a,b):return sorted(k for k in set(a)|set(b) if a.get(k)!=b.get(k))
def current(files):return {f:info(f) if P(f).is_file() else None for f in sorted(files)}
def repo(*args):
    return sp.check_output(['/usr/bin/git','--no-optional-locks','-C','代码库','-c','core.fsmonitor=false','-c','core.quotePath=false',*args]).decode().strip()
if __name__=='__main__':
    stage,=sys.argv[1:];assert stage in ('开始','收尾')
    base=read(old/'验前.json')['版本']
    files=set(base['文件'])
    paths=base['目录']+['增量验收','主题制作','开源研读/资料','开源研读/程序','开源研读/运行记录','星球动画/制作任务','自主选题/制作任务','自主选题/验证记录','星球动画/运行记录','代码库/研究协议','分类制作/统一入口','测试案例/回归76ec0c786ade4426b09b7874463222fe','开源研读/作品/制作2026122701261666e94b9d',str(films['补边']),str(films['研读'])]
    files.update(['质量评测/程序/原件基线.json','开源研读/运行.command'])
    for d in paths:
        for f in P(d).rglob('*'):
            if not f.absolute().is_relative_to(D) and f.is_file() and not f.is_symlink():files.add(str(f))
    for d in ['自主选题','星球动画','星球动画/程序']:
        files.update(str(f) for f in P(d).iterdir() if f.suffix in ('.py','.command'))
    git={'提交':repo('rev-parse','HEAD'),'状态':repo('status','--porcelain','--branch','-uall'),'已跟踪差异':repo('diff','--no-ext-diff','HEAD','--name-only')}
    records=current(files)
    data={'采集':now(),'Git':git,'文件数':len(records),'字段':['SHA256','字节','修改时间纳秒','文件编号'],'文件':records}
    if stage=='开始':
        write('开工清单.json',data)
        print(data['采集'],git,len(records))
    else:
        earlier=read(D/'开工清单.json')
        diff=altered(earlier['文件'],records)
        git['前后一致']=earlier['Git']==git
        initial=base['文件']
        m={k:records.get(k) for k in initial}
        delta=altered(initial,m)
        quality=read('质量评测/程序/原件基线.json')
        report={'开始':earlier['采集'],'结束':now(),'Git':git,'本轮开工':earlier['文件数'],'本轮收尾':len(records),'本轮差异':diff,'历史文件':len(initial),'历史四字段差异':delta,'历史内容差异':[k for k in delta if not m[k] or initial[k][:2]!=m[k][:2]],'新增研究协议':{k:v for k,v in records.items() if k.startswith('代码库/研究协议/')},'历史状态':base['状态'],'旧终检要求仍满足':git['状态']==base['状态'] and git['提交']==base['提交'] and not delta,'原件基线摘要一致':digest('质量评测/程序/原件基线.json')==base['基线'],'六组原件':{k:[len(v['指纹']),sum(records[f][0]==h for f,h in v['指纹'].items())] for k,v in quality.items()}}
        write('保护区对照.json',report)
        print(str(report)[:1500])
