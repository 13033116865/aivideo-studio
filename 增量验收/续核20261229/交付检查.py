import sys
from pathlib import Path as P
sys.path.insert(0,str(P(__file__).resolve().parent))
from 核验基础 import *
from collections import Counter
sources=[D/'独立验收报告.md',root/L/'独立验收与恢复.md',root/'主题制作/验收报告.md']
n={}
for f in sources:
    s=path(f).read_text()
    links=re.findall(r'\]\(([^)]+)\)',s)
    bad=[u for u in links if not (f.parent/u).resolve().is_relative_to(root) or not (f.parent/u).exists()]
    assert not bad and '§' not in s and '271' in s,(f,bad)
    n[str(f.relative_to(root))]=dict(摘要=digest(f),有效本地链接=len(links))
assert '(验收报告.md)' in path('主题制作/使用说明.md').read_text()
def shasum(directory,manifest,count):
    cmd=['/usr/bin/shasum','-a','256','-c',manifest]
    a=sp.run(cmd,cwd=directory,capture_output=True,encoding='utf-8')
    assert a.returncode==0 and len(a.stdout.splitlines())==count and all(x.endswith(': OK') for x in a.stdout.splitlines()),(a.stderr,a.stdout)
    return count
result={'报告':n,'四片关联原件':shasum(root,'增量验收/续核20261229/四片及关联原件.sha256',24),'主题制作指纹':shasum(root/'主题制作','交付指纹.sha256',29)}
base=read(D/'开工清单.json')
result['最终复查原开工清单数']=len(base['文件'])
result['开工已有文件变化']=altered(base['文件'],current(base['文件']))
result['Git与开工一致']=repo('status','--porcelain','--branch','-uall')==base['Git']['状态'] and repo('rev-parse','HEAD')==base['Git']['提交']
result['新增独立文件']=[str(f.relative_to(root)) for f in sorted(D.iterdir())]+[str(L/'独立验收与恢复.md'),str((D/'交付检查.json').relative_to(root))]
result['检查时间']=now()
assert digest('主题制作/验收报告.md')==read(D/'并行记录核对.json')['主题报告摘要']
print({k:v for k,v in result.items() if k!='新增独立文件'})
assert not result['开工已有文件变化'] and result['Git与开工一致']
write('交付检查.json',result)
