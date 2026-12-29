from pathlib import Path
import subprocess,sys,os,contextlib,shutil,json,hashlib,time,re
here=Path(__file__).resolve().parent
up=here.parent
root=up.parent
def run():
    assert root==Path('/Users/本机用户/Desktop/自动化视频与发布/智能视频工作室')
    backend=root/'改稿试制'
    def read(f):
        assert f.resolve(strict=True)==f and f.stat().st_nlink==1
        return f.read_bytes()
    orig=read(backend/'运行.command')
    assert hashlib.sha256(orig).hexdigest()=='eac75f09c38705fb60d6f338b7836c52b35b1c77b7bec0590d40290e41151660'
    def rule(s,r):return re.search("^rule='(.*)'$",s.decode(),re.M)[1].replace("'$r'",str(r))
    a=rule(orig,backend)
    b=rule(read(here/'三目录对照.command'),up)
    replace=lambda x:x.replace(str(backend/'缓存'),str(up/'诊')).replace(str(backend/'运行记录'),str(up/'诊记录')).replace(str(backend/'试制任务'),str(up/'诊候选'))
    assert replace(a)==b and len(a.encode())==len(b.encode())
    def env(x,r):return re.search('env -i (.*) "\\$r/../运行依赖/',x.decode())[1].replace('$r',str(r))
    assert replace(env(orig,backend))==env(read(here/'三目录对照.command'),up)
    pid=os.getpid(); chain=[]
    for _ in range(10):
        if pid<=1: break
        r=subprocess.run(['/bin/ps','-p',str(pid),'-o','ppid=,comm='],capture_output=True,text=True)
        if not r.stdout.strip():break
        parent,name=r.stdout.strip().split(maxsplit=1)
        chain.append(Path(name).name if Path(name).name in ['zsh','Python','python','node','python3.12','python3','bash','env'] else '宿主')
        if chain[-1]=='宿主':break
        pid=int(parent)
    print('只列程序名，父进程层级',chain)
    msg=str(chain)+"\n"+f'原规则与诊断规则字节 {len(a.encode())}/{len(b.encode())}，仅等长替换三个目录，环境逐项相同（缓存位置同步替换）'
    with contextlib.ExitStack() as stack:
        for k in ['诊','诊记录','诊候选']:
            p=up/k;p.mkdir(mode=0o700)
            assert p.resolve()==p
            stack.callback(shutil.rmtree,p)
        packet=read(here/'候选草稿/浏览器实测SLELte/导出稿277959a32f03b6f7e400208f.json')
        assert hashlib.sha256(packet).hexdigest()=='277959a32f03b6f7e400208f64dd9a2b8f20934f501d323bf9a562a217c5bca4'
        env={'LANG':'zh_CN.UTF-8','PATH':'/usr/bin:/bin:/usr/sbin:/sbin','PYTHONDONTWRITEBYTECODE':'1'}
        start=time.monotonic()
        with subprocess.Popen(['/bin/zsh','-f','工作台升级/隔离测试/三目录对照.command'],cwd=root,env=env,start_new_session=True,
                              stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE) as cmd:
            out,err=cmd.communicate(packet,timeout=150)
        return cmd.returncode,(msg+'\n').encode()+out+err+f'退出 {cmd.returncode}，耗时 {time.monotonic()-start:.2f} 秒'.encode()
if __name__=='__main__':
    code,b=run();print(b.decode());sys.exit(code)
