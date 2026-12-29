"""增量保护清单。原清单保留，重用其原扫描范围，另覆盖授权材料、旧任务、真实草稿及两轮失败现场。"""
import runpy,sys,contextlib,io,os,json,hashlib,subprocess
from pathlib import Path
home=Path(__file__).resolve().parents[1]
os.chdir(home.parent)
root=home.parent
assert root==Path('/Users/本机用户/Desktop/自动化视频与发布/智能视频工作室')
out=home/'验证记录/四季续验'
old=json.loads((home/'验证记录/原件起始清单.json').read_text())
paths=set(map(Path,old))
base=json.load(open('质量评测/程序/原件基线.json'))
for k in base:paths.update(map(Path,base[k]['指纹']))
def collect(folder):
    assert not folder.is_symlink()
    if folder.is_dir():
        for q in folder.iterdir():
            if q.name not in ['.git','node_modules']:collect(q)
    elif folder.is_file():paths.add(folder)
for folder in ['代码库','制作工作台','知识库','质量评测/正式记录/批次202612270036487df03a478db1','分类制作/统一入口','跨主题验证/候选程序','质量评测/程序','交付成果/分类制作','交付成果/跨主题双片','交付成果/首条科普片','工作台升级/个人草稿','工作台升级/程序/后端指纹.json','工作台升级/程序/只读清单.json','改稿试制/运行.command','改稿试制/程序','改稿试制/资料','改稿试制/试制任务/任务ccf51c252df062feb2e490ec3ef90ee0','改稿试制/运行记录/任务ccf51c252df062feb2e490ec3ef90ee0','改稿试制/运行记录/草稿2caa6eb23c943e9c4b9b2c80875789b5.json']:
    collect(Path(folder))
for k,v in base.items():collect(Path(v['目录']))
for i in (1,2):collect(Path(f'改稿试制/运行记录/任务a1fe8856b113a4dcfcd5648a1ac6410e/尝试{i}'))
for key in ['浏览器实测OzEqEW','浏览器实测E9Ej9f']:
    for section in ['验证记录','隔离测试/候选草稿']:collect(Path('工作台升级')/section/key)
data={}
for p in sorted(paths):
    assert p.resolve()==root/p and p.is_file(),p
    st=p.stat()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    data[str(p)]=[st.st_size,st.st_mtime_ns,h,st.st_ino,st.st_mode]
for k,v in json.load(open('工作台升级/程序/后端指纹.json')).items():assert data[k][2]==v,k
sample=Path('改稿试制/试制任务/任务ccf51c252df062feb2e490ec3ef90ee0')
a=json.loads((sample/'交付.json').read_text())
assert len(a['质检']['检查'])==22 and all(a['质检']['检查'].values())
assert all(data[str(sample/k)][2]==v for k,v in a['文件'].items())
check=lambda *args:subprocess.check_output(['git','--no-optional-locks','-C','代码库','-c','core.quotepath=false',*args]).decode().strip()
info=dict(提交=check('rev-parse','HEAD'),状态=check('status','--short'),文件=data)
print('Git',info['提交'],info['状态'],'保护文件',len(data),'后端首条',a['摘要'],'内部文件',len(a['文件']))
print('上轮清单',len(old),'原有文件字节变化',sum(old[k][2]!=data[k][2] for k in old),'历史时间变化',[k for k in old if old[k][1]!=data[k][1]])
f=out/'保护起点.json'
if sys.argv[1:]==['起点']:
    with f.open('x') as fp:json.dump(info,fp,ensure_ascii=False,indent=1)
else:
    before=json.loads(f.read_bytes())
    diff=[k for k in sorted(set(before['文件'])|set(data)) if before['文件'].get(k)!=data.get(k)]
    print('相对于续验前变化',len(diff),diff[:10])
    assert before==info
