"""对照六项生产树和使用的固定证据，跳过依赖、版本控制与其他人的工作目录。"""
from pathlib import Path
import json,hashlib,sys,os,stat
base=Path(__file__).resolve().parents[1]
os.chdir(base.parent)
batch=Path('质量评测/正式记录/批次202612270036487df03a478db1')
areas=['制作工作台','知识库','代码库','分类制作/统一入口','质量评测/程序','质量评测/正式记录/工作锁','分类制作/企业宣传/缓存/制作锁',batch,'交付成果/分类制作','交付成果/跨主题双片','交付成果/首条科普片','跨主题验证/候选程序']
areas+=[Path(v['成片']).parents[1] for v in json.loads((batch/'汇总.json').read_text())['条目']]
def scan(f):
    if f.is_symlink():return
    if f.is_dir():
        for x in f.iterdir():
            if x.name not in ['node_modules','.git']:scan(x)
    elif f.is_file():
        s=f.stat()
        with f.open('rb') as fd:data[str(f)]=[s.st_size,s.st_mtime_ns,hashlib.file_digest(fd,'sha256').hexdigest()]
data={}
for a in areas:scan(Path(a))
p=base/'验证记录'/'原件起始清单.json'
if sys.argv[1:] == ['起始']:
    with p.open('x') as f:json.dump(data,f,ensure_ascii=False,indent=1)
    print('起始文件',len(data))
else:
    old=json.loads(p.read_text())
    diff=sorted(k for k in old.keys()|data.keys() if old.get(k)!=data.get(k))
    print('起始',len(old),'当前',len(data),'变化',len(diff),diff[:10]);sys.exit(bool(diff))
