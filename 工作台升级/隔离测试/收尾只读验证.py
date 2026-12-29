"""只测修复后的固定版本。测试进程均为自建，验证目录和标记留存，不清理。"""
import ast
from datetime import datetime
import hashlib
import json
from pathlib import Path
import secrets
import subprocess
import sys
import stat

base=Path(__file__).resolve().parent
home=base.parent
record=home/'验证记录/收尾只读修复'
target=base/'收尾核查.py'
expected='309fc273f7890c1efbecf6b95760197a8c39542fc3301738428f9b7a99afec9e'
def require(ok):
    if not ok:raise RuntimeError('核对未通过，停止验证')
def digest(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def safe():
    require(target.resolve(strict=True)==target and digest(target)==expected)
def snapshot(folder):
    result={}
    for f in [folder,*sorted(folder.rglob('*'))]:
        s=f.lstat()
        result[str(f.relative_to(folder))]=[s.st_mode,s.st_ino,s.st_size,s.st_mtime_ns,digest(f) if stat.S_ISREG(s.st_mode) else None]
    return result
def run(*args,code=0):
    safe()
    cmd=['/usr/bin/sandbox-exec','-p','(version 1)(allow default)(deny file-write*)(deny network*)(deny signal)',
         sys.executable,'-I','-B',str(target),*args]
    proc=subprocess.run(cmd,cwd=home,stdout=subprocess.PIPE,stderr=subprocess.PIPE,stdin=subprocess.DEVNULL)
    require(proc.returncode==code)
    if code:
        require(not proc.stdout and '只读用法' in proc.stderr.decode())
        return code
    result=json.loads(proc.stdout)
    require(result['模式']=='只读')
    return result['条目']
safe()
tree=ast.parse(target.read_text())
calls={n.func.attr for n in ast.walk(tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute)}
require(calls<={'stat','open','close','S_ISDIR','S_ISLNK','fullmatch','absolute','resolve','dumps','exit'})
key='临时浏览器'+secrets.token_hex(3)
unused='临时浏览器'+secrets.token_hex(3)
require(not (base/unused).exists() and key!=unused)
d=base/key
d.mkdir()
for name in ['配置','缓存']:
    (d/name).mkdir()
    (d/name/'验证样本.txt').write_text('只读状态测试用假目录，保留取证。')
(d/'配置/SingletonLock').symlink_to('虚拟锁标记')
before=snapshot(d)
# 两个自建子进程只进行管道问答。第一个携带测试路径，第二个与目录无关。
program='import sys\nfor line in sys.stdin: print(line.strip(),flush=True)'
children=[]
def ping(child):
    token=secrets.token_hex(8)
    require(child.poll() is None)
    child.stdin.write(token+'\n');child.stdin.flush()
    require(child.stdout.readline().strip()==token and child.poll() is None)
try:
    for args in [['--user-data-dir='+str(d/'配置'),'--disk-cache-dir='+str(d/'缓存')],[]]:
        child=subprocess.Popen([sys.executable,'-I','-B','-c',program,*args],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
        children.append(child)
        ping(child)
    rows=run(key,unused)
    require(rows[0]['状态']==rows[0]['配置']==rows[0]['缓存']=='目录')
    require(rows[0]['锁标记']=='链接（未跟随）' and rows[1]['状态']=='不存在')
    bad=[[],['../'+key],[key,'--清理'],[str(d)],[key]*33]
    for args in bad:run(*args,code=2)
    require(snapshot(d)==before and not (base/unused).exists())
    for child in children:ping(child)
finally:
    for child in children:
        child.stdin.close()
        require(child.wait()==0)
        child.stdout.close()
old=json.loads((record/'修复前证据.json').read_text())
files=old['其他隔离测试与原验证记录']
diff=[]
for name,info in files.items():
    f=home/name
    s=f.stat()
    if [s.st_size,s.st_mtime_ns,s.st_ino,stat.S_IMODE(s.st_mode),digest(f)]!=info:diff.append(name)
require(not diff and stat.S_IMODE(target.stat().st_mode)==old['旧文件信息'][3])
safe()
print(json.dumps(dict(时间=datetime.now().astimezone().isoformat(),旧版摘要=old['原始摘要'],修复摘要=expected,
    核查进程限制='禁止写文件、发信号和联网',只读输出=rows,异常参数拒绝数=len(bad),假目录检查前后相同=snapshot(d)==before,
    假目录保全=before,自建进程数=len(children),自建进程验证='前后均通过随机问答，关闭自建标准输入后两者均自行退出 0',
    他人进程参与=False,已核对原有隔离测试与验证文件=len(files),变化=diff,权限未变=True),ensure_ascii=False,indent=2))
