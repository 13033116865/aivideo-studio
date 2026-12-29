"""按实际入口的层次从隔离 Python 子进程启动 Node，标准输出为普通文件。仅读取合成参数。"""
from pathlib import Path
import os,subprocess,sys,resource,time,signal,shutil,contextlib,hashlib,datetime
here=Path(__file__).resolve().parent
root=here.parents[1]
backend=root/'改稿试制'
folder=here.parent/'诊'
assert root==Path('/Users/本机用户/Desktop/自动化视频与发布/智能视频工作室')
assert len(bytes(folder))==len(bytes(backend/'缓存'))
if sys.argv[1:]==['子进程']:
    assert os.getcwd()==str(backend) and folder.resolve(strict=True)==folder and os.getenv('TMPDIR')==str(folder)
    raw=sys.stdin.buffer.read(16385)
    import numpy
    sys.path.insert(0,str(backend/'程序'))
    from 核准 import 原件,版本
    import signal,fcntl
    from 核准 import 验稿,工作台核对,解析
    import 制作
    signal.alarm(780)
    b,old,c=原件();v=版本()
    if raw:
        p=解析(raw);验稿(p,b,old);工作台核对(p)
        lock=(folder/'单路锁').open('a+');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        import json,tempfile
        sys.path.insert(0,str(root/'代码库'))
        import 生产角色
        生产角色.执行=制作.运行
        pairs=json.loads((here/'新稿两镜.json').read_text())+p['lines'][2:]
        assert 验稿(dict(p,lines=pairs),b,old)==[1,2]
        tmp=Path(tempfile.mkdtemp(prefix='试制',dir=folder))
        d=tmp/'候选';d.mkdir()
        script=[{'口播':x,'字幕':y} for x,y in pairs]
        a=生产角色.音频导演({'素材':{'发布':False},'脚本':{'句子':script}},d,{'用途':'本人私用非商业评估','最大帧数':1440})
        assert len(list(d.glob('*.aiff')))==10
        print('实测新稿十句 say 与 FFmpeg 完成，镜帧',[m['帧数'] for m in a['时码']], '总帧',a['总帧'])
        (folder/'实测时码.json').write_text(json.dumps(a,ensure_ascii=False))

    print('子进程标准输入字节',len(raw),'环境键',sorted(os.environ.keys()),'工作目录',Path.cwd().name,'普通文件日志')
    log=folder/'读取.log'
    print('入口环境',v['Remotion'], '文件限额',resource.getrlimit(resource.RLIMIT_NOFILE),'进程限额',resource.getrlimit(resource.RLIMIT_NPROC),'栈',resource.getrlimit(resource.RLIMIT_STACK))
    with log.open('xb') as out,subprocess.Popen(['node',here/'同稿合成检查.cjs','2'],stdin=subprocess.DEVNULL,stdout=out,stderr=subprocess.STDOUT,start_new_session=True) as p:
        try:p.wait(timeout=120)
        except subprocess.TimeoutExpired:
            with contextlib.suppress(ProcessLookupError):os.killpg(p.pid,signal.SIGTERM)
            p.wait(timeout=6);raise
    r=log.read_text(errors='replace')
    for l in r.splitlines():
        if any(x in l for x in ('环境','ERROR','Error','成功','开始','failed','Target closed','crash','took','selectComposition','WARNING','FATAL','icu_util','ICU','GPU process')):print(l[:220])
    sys.exit(p.returncode or int(r.count('合成参数读取成功')!=2))
assert sys.argv[1:] in [[],['隔离拒读']]
print(datetime.datetime.now().astimezone().isoformat(timespec='seconds'),'只读测试',sys.argv[1:] or '正常',flush=True)
browser=root/'代码库/制作引擎/node_modules/.remotion/chrome-headless-shell/158.0.8127.2-remotion-v3/mac-arm64/chrome-headless-shell-mac-arm64'
for name,digest in [('chrome-headless-shell','b4fb48ee33315590e84eb03c454c41ed6843d86a370d0defbfdec8b5109abdba'),('icudtl.dat','e1ed8f674bb8449731b79cae956042da59f9ecbd37c8d3f86586a22b4836e5b2')]:
    f=browser/name
    assert f.resolve(strict=True)==f
    with f.open('rb') as fp:assert hashlib.file_digest(fp,'sha256').hexdigest()==digest
    print('本轮起点摘要一致',name,digest,flush=True)
folder.mkdir(mode=0o700)
try:
    assert folder.resolve(strict=True)==folder
    rule='(version 1)(allow default)(deny file-write*)(allow file-write* (subpath "'+str(folder)+'") (literal "/dev/null") (literal "/dev/tty"))(deny network-outbound (remote ip "*:*"))(allow network-outbound (remote ip "localhost:*"))(deny network-outbound (remote ip "localhost:11434") (remote ip "localhost:1234") (remote ip "localhost:8188") (remote ip "localhost:8000"))'
    if sys.argv[1:]==['隔离拒读']:
        rule+='(deny file-read-data (literal "'+str(browser/'icudtl.dat')+'"))'
    env={k:str(folder) for k in ['HOME','TMPDIR','TMP','TEMP','XDG_CACHE_HOME','XDG_CONFIG_HOME','XDG_DATA_HOME']}
    env.update(PATH='/Library/Frameworks/Python.framework/Versions/3.12/lib/python3.12/site-packages/nodejs_wheel/bin:/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin',LANG='zh_CN.UTF-8',PYTHONDONTWRITEBYTECODE='1',UV_THREADPOOL_SIZE='1',OPENBLAS_NUM_THREADS='1',VECLIB_MAXIMUM_THREADS='1',OMP_NUM_THREADS='1',RAYON_NUM_THREADS='1',试制隔离='启用')
    args=['/bin/zsh','-f','-c','set -eu; umask 077; cd -P "$1"; shift; exec "$@"','诊断',backend,'/usr/bin/sandbox-exec','-p',rule,'/usr/bin/env','-i',*[k+'='+v for k,v in env.items()],root/'运行依赖/调度环境/bin/python','-I','-B',here/'入口环境对照.py','子进程']
    t=time.monotonic()
    res=subprocess.run(args,env={'LANG':'zh_CN.UTF-8','PATH':'/usr/bin:/bin:/usr/sbin:/sbin','PYTHONDONTWRITEBYTECODE':'1'},start_new_session=True,input=b'',capture_output=True,cwd=root,timeout=142)
    print((res.stdout+res.stderr).decode(errors='replace').strip())
    print('等长缓存，子进程退出码',res.returncode,'耗时',round(time.monotonic()-t,2))
    sys.exit(res.returncode)
finally:
    if folder.resolve()==folder:shutil.rmtree(folder)
