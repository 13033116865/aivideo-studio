from pathlib import Path
import os,subprocess,tempfile,signal
here=Path(__file__).resolve().parent
with tempfile.TemporaryDirectory(prefix='临时参数',dir=here) as folder:
    rule='(version 1)(allow default)(deny file-write*)(allow file-write* (subpath "'+folder+'") (literal "/dev/null") (literal "/dev/tty"))(deny network-outbound (remote ip "*:*"))(allow network-outbound (remote ip "localhost:*"))'
    env={k:folder for k in ['HOME','TMPDIR','TMP','TEMP','XDG_CACHE_HOME','XDG_CONFIG_HOME','XDG_DATA_HOME']}
    env.update(PATH='/Library/Frameworks/Python.framework/Versions/3.12/lib/python3.12/site-packages/nodejs_wheel/bin:/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin',LANG='zh_CN.UTF-8',PYTHONDONTWRITEBYTECODE='1',UV_THREADPOOL_SIZE='1')
    cmd=['/usr/bin/sandbox-exec','-p',rule,'/usr/bin/env','-i',*[k+'='+v for k,v in env.items()],'node',str(here/'读取合成参数.cjs')]
    with subprocess.Popen(cmd,env={'LANG':'zh_CN.UTF-8','PATH':'/usr/bin:/bin'},cwd=here,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,start_new_session=True) as runner:
        try:r=runner.communicate(timeout=65)[0].decode(errors='replace')
        except subprocess.TimeoutExpired:os.killpg(runner.pid,signal.SIGTERM);runner.communicate(timeout=5);raise
        for line in r.splitlines():
            if any(k in line for k in ['ERROR','Error','成功','开始','failed','Target closed','crash','took','selectComposition','warning','WARNING']):print(line[:230])
        raise SystemExit(runner.returncode)
