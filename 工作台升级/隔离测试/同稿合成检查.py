"""隔离还原入口的运行条件，不写任何后端文件，不发起制片。"""
from pathlib import Path
import os,sys,subprocess,tempfile,signal,resource,time,datetime,contextlib
here=Path(__file__).resolve().parent
root=here.parents[1]
backend=root/'改稿试制'
assert root==Path('/Users/本机用户/Desktop/自动化视频与发布/智能视频工作室')
def run(n):
    print('启动',datetime.datetime.now().astimezone().isoformat(timespec='seconds'),'文件限额',resource.getrlimit(resource.RLIMIT_NOFILE),'进程限额',resource.getrlimit(resource.RLIMIT_NPROC), '栈',resource.getrlimit(resource.RLIMIT_STACK),flush=True)
    with tempfile.TemporaryDirectory(prefix='临时参数',dir=here) as folder:
        rule='(version 1)(allow default)(deny file-write*)(allow file-write* (subpath "'+folder+'") (literal "/dev/null") (literal "/dev/tty"))(deny network-outbound (remote ip "*:*"))(allow network-outbound (remote ip "localhost:*"))(deny network-outbound (remote ip "localhost:11434") (remote ip "localhost:1234") (remote ip "localhost:8188") (remote ip "localhost:8000"))'
        env={k:folder for k in ['HOME','TMPDIR','TMP','TEMP','XDG_CACHE_HOME','XDG_CONFIG_HOME','XDG_DATA_HOME']}
        env.update(PATH='/Library/Frameworks/Python.framework/Versions/3.12/lib/python3.12/site-packages/nodejs_wheel/bin:/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin',LANG='zh_CN.UTF-8',PYTHONDONTWRITEBYTECODE='1',UV_THREADPOOL_SIZE='1',OPENBLAS_NUM_THREADS='1',VECLIB_MAXIMUM_THREADS='1',OMP_NUM_THREADS='1',RAYON_NUM_THREADS='1',试制隔离='启用')
        cmd=['/usr/bin/sandbox-exec','-p',rule,'/usr/bin/env','-i',*[k+'='+v for k,v in env.items()],'node',str(here/'同稿合成检查.cjs'),str(n)]
        start=time.monotonic()
        with subprocess.Popen(cmd,env={'LANG':'zh_CN.UTF-8','PATH':'/usr/bin:/bin:/usr/sbin:/sbin','PYTHONDONTWRITEBYTECODE':'1'},cwd=backend,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,start_new_session=True) as runner:
            try:r=runner.communicate(timeout=45+40*n)[0].decode(errors='replace')
            except subprocess.TimeoutExpired:
                with contextlib.suppress(ProcessLookupError):os.killpg(runner.pid,signal.SIGTERM)
                runner.communicate(timeout=5);raise
            for line in r.splitlines():
                if any(k in line for k in ['环境','ERROR','Error','成功','开始','failed','Target closed','crash','took','selectComposition','warning','WARNING','FATAL','icu_util','ICU','GPU process']):print(line[:245])
            print('退出码',runner.returncode,'耗时',round(time.monotonic()-start,2),'秒')
            return runner.returncode or int(r.count('合成参数读取成功')!=n)
if __name__=='__main__':
    assert sys.argv[1:] in [[],['两次']]
    sys.exit(run(2 if sys.argv[1:] else 1))
