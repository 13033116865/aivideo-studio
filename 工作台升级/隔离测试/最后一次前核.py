"""仅针对原隔离稿的保护条件，无写入，无出片能力。"""
import sys,json,os,hashlib,subprocess,fcntl,shutil,datetime
from pathlib import Path
here=Path(__file__).resolve().parent
root=here.parents[1]
backend=root/'改稿试制'
sys.path.insert(0,str(here.parent/'程序'))
sys.path.insert(0,str(backend/'程序'))
from 出样 import job_id,encode,Engine,read_bytes
from 核准 import 原件,验稿,版本检查,工作台核对,占用,预算,摘要
assert sys.flags.optimize==0
Engine(None).verify_backend()
t='任务a1fe8856b113a4dcfcd5648a1ac6410e'
r=backend/'运行记录'
assert sorted(p.name for p in (r/t).glob('尝试*'))==['尝试1','尝试2']
assert not (backend/'试制任务'/t).exists() and not (backend/'试制任务'/t).is_symlink()
assert not list((backend/'缓存').iterdir())
f='导出稿277959a32f03b6f7e400208f.json'
src=here/'候选草稿'
a=read_bytes(src/'浏览器实测E9Ej9f'/f)
assert a==read_bytes(src/'浏览器实测OzEqEW'/f)
p=json.loads(a)
assert hashlib.sha256(a).hexdigest()=='277959a32f03b6f7e400208f64dd9a2b8f20934f501d323bf9a562a217c5bca4'
assert job_id(p)==t and a==encode(p)
with (r/'单路锁').open('rb') as lock:
    fcntl.flock(lock,fcntl.LOCK_SH|fcntl.LOCK_NB)
    b,old,_=原件()
    assert 验稿(p,b,old)==[1]
    idx=json.loads(read_bytes(r/('草稿'+摘要([p['id'],b])[:32]+'.json')))
    assert idx['任务']==t and idx['版本']==2 and idx['修订']==9 and idx['复核']==4
    版本检查(p,idx);工作台核对(p)
    free=shutil.disk_usage(backend).free
    预算(占用(),free,245*1024**2)
binaries=subprocess.check_output(['/bin/ps','-Ao','comm=']).decode().splitlines()
n=sum(x.endswith('/chrome-headless-shell') for x in binaries)
print(datetime.datetime.now().astimezone().isoformat(timespec='seconds'),t,'已用 2/3，七字段及原件验证通过，缓存空，锁空闲，剩余 GiB',free//2**30,'在运行的 headless shell 数',n)
assert n==0,'还有其他渲染器，暂不试制'
