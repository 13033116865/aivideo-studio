import os,sys,hashlib,json,uuid,re,fcntl,shutil,math,time
from pathlib import Path
from datetime import datetime, date
from contextlib import contextmanager
本区=Path(__file__).resolve().parents[1]
项目=本区.parent
历史=本区/'历史批次'
def 需(x,msg):
    if not x:raise ValueError(msg)
需(本区==Path.cwd() and sys.flags.isolated and sys.dont_write_bytecode and os.getenv("学习隔离")=="启用","请从运行.command进入")
def 文件(p):
    需(p.is_absolute() and p.is_relative_to(项目) and p.resolve(strict=True)==p and p.is_file() and p.stat().st_nlink==1,"拒绝文件跳转或硬链接")
    return p
def 读(p):
    需(文件(p).stat().st_size<=4*2**20,"记录过大")
    def 复查(组):
        需(len(dict(组))==len(组),"重复键")
        return dict(组)
    return json.loads(p.read_text(),object_pairs_hook=复查,parse_constant=lambda _:需(False,"非法数字"))
def 指纹(p):
    with 文件(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def 摘要(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True,ensure_ascii=False,allow_nan=False).encode()).hexdigest()
def 写(p,x):
    需(p.is_relative_to(历史) and p.parent.resolve()==p.parent and not p.is_symlink(),"越界写入")
    s=x if type(x)==str else json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False)+'\n'
    需(len(s.encode())<3*2**20,"输出越限")
    with p.open('x') as f:f.write(s);f.flush();os.fsync(f.fileno())
def 新建(模式):
    需(shutil.disk_usage(本区).free>1024**3,"剩余空间不足")
    p=历史/(模式+datetime.now().strftime("%Y%m%d日%H%M%S时")+uuid.uuid4().hex[:10])
    p.mkdir()
    return p
def 相对(p):return str(p.relative_to(项目))
def 范围(d,f):
    p=d/f
    需(not Path(f).is_absolute() and p.is_relative_to(d) and ".." not in p.parts and p.resolve()==p,"路径越界")
    return p
def 核码(p,v):
    需(指纹(p)==v,"证据指纹不符 "+相对(p))
清册=读(本区/'基准/核准原件.json')
for 名,码 in 清册["核对依赖"].items():核码(范围(项目,名),码)
样本=清册["样本"]
需(len(样本)==len({a["任务"] for a in 样本})==12 and len({a["专题"] for a in 样本})==6 and len({a["分类"] for a in 样本})==5,"核准范围不完整")
sys.path.extend([str(项目/'知识库'),str(项目/'代码库'),str(项目/'质量评测/程序')])
import 核对 as 旧, 重建 as 旧库, 人工评价
def 目录(a):
    需(旧.任务式.fullmatch(a["任务"]) and a in 样本,"未核准编号")
    return 旧.受控(范围(项目,a["区"]+"/"+a["任务"]),True)
def 核原(a):
    d=目录(a)
    for 名,码 in a["指纹"].items():核码(范围(d,名),码)
    return d
def 批准摘要():
    return {p.name:指纹(p) for p in sorted((本区/'基准').glob('*')) if p.is_file()}
def 封存(d):
    记录={p.name:指纹(p) for p in sorted(d.iterdir())}
    写(d/'批次.json',{"编号":d.name,"生成时间":datetime.now().astimezone().isoformat(),"文件":记录,"摘要":摘要(记录),"自动发布":False,"写回稳定版":False})
    print("批次",d.name,摘要(记录))
def 已封(号):
    需(re.fullmatch(r"(基线|重建|撤销|测试|复验)[0-9]{8}日[0-9]{6}时[0-9a-f]{10}",号),"非法批次")
    d=范围(历史,号);r=读(d/'批次.json')
    需(r['编号']==号 and set(r['文件'])|{'批次.json'}=={p.name for p in d.iterdir()} and r['摘要']==摘要(r['文件']),"批次清单异常")
    for 名,码 in r['文件'].items():核码(范围(d,名),码)
    return d
