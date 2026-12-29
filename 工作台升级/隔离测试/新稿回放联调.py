"""独立启动升级服务与浏览器。只用匿名管道传递会话，旧任务和旧稿绝不改写。"""
import tempfile,sys,os,shutil,subprocess,fcntl,socket,re
from pathlib import Path
here=Path(__file__).resolve().parent
home=here.parent
root=home.parent
assert root==Path('/Users/本机用户/Desktop/自动化视频与发布/智能视频工作室') and sys.flags.optimize==0
sys.path.insert(0,str(home/'程序'))
from 出样 import Engine
Engine(None).verify_backend()
assert sys.argv[1:]==['回放']
assert len(list((root/'改稿试制/运行记录').glob('任务*')))>=3
with (root/'改稿试制/运行记录/单路锁').open('rb') as f:
    fcntl.flock(f,fcntl.LOCK_SH|fcntl.LOCK_NB)
node=shutil.which('node')
assert node and (home/'验证记录').resolve()==home/'验证记录'
key='浏览器实测'+os.urandom(3).hex()
out=home/'验证记录'/key
print(key,flush=True)
out.mkdir()
draft=here/'候选草稿'/key
assert draft.resolve()==draft
draft.mkdir()
src=here/'候选草稿/浏览器实测647007/项目状态.json'
assert src.resolve(strict=True)==src
shutil.copyfile(src,draft/'项目状态.json')
r,w=os.pipe()
assert r==3
with (out/'服务日志.txt').open('xb') as log:
    cmd=['/bin/zsh','-f','-c',f'exec 3>&{w} {w}>&-; exec /bin/zsh -f 工作台升级/启动升级工作台.command 隔离验证 "$1"','联调',key]
    srv=subprocess.Popen(cmd,stdout=log,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,cwd=root,pass_fds=[w])
    os.close(w)
    try:
        with os.fdopen(r,'rb') as source:
            run=subprocess.run([node,here/'新稿只读回放.cjs',key],stdin=source,cwd=home,timeout=985)
        if run.returncode==0:srv.wait(timeout=8)
    finally:
        if srv.poll() is None:srv.terminate();srv.wait(timeout=910)
s=(out/'服务日志.txt').read_text()
print(s,flush=True)
port=int(re.search('127.0.0.1:([0-9]+)',s)[1])
with socket.socket() as sock:assert sock.connect_ex(('127.0.0.1',port))!=0
with (out/'服务日志.txt').open('a') as f:print('本次服务已停，原监听端口关闭',file=f)
sys.exit(run.returncode or srv.returncode)
