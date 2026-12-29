import os,signal,sys,time,shutil,fcntl,traceback,contextlib
from datetime import datetime
from 核对 import *
from 合成 import 配音,渲染

def 超时(*_):raise TimeoutError('超过单次运行上限')
def 任务(argv):
    需(len(argv)==2,"用法 /bin/zsh -f 星球动画/运行.command --任务 任务加32位小写十六进制")
    mode,name=argv
    if mode=='--任务':
        需(re.fullmatch(r'任务[0-9a-f]{32}',name),'任务名格式不符')
        return 根/'制作任务',name,lambda:读件(根.parent,'自主选题','制作任务',name,'分镜.json')
    if mode=='--自测' and name in ('半径','公转'):
        return 根/'技术验证','自测'+name,lambda:读件(根,'测试数据',name+'.json')
    raise ValueError('仅允许 --任务 或 --自测 半径/公转')

def 导出(d):
    return {'成片':str(d.relative_to(根.parent)/'成片.mp4'),'摘要':指纹(d/'成片.mp4')}

def 程序摘要():
    目录=根/'程序'
    return 摘要(''.join(指纹(目录/x) for x in ('核对.py','行星.py','画面.py','合成.py','质检.py','入口.py')).encode())

def 运行(argv,批,日志):
    base,name,取=任务(argv)
    b=取()
    s=核准(b)
    final=base/name
    code=程序摘要()
    if argv[0]=='--自测' and final.is_dir() and not final.is_symlink():
        d=json.loads(读件(base,name,'交付.json'))
        if d['程序摘要']!=code or d['分镜摘要']!=摘要(b):
            final=base/(name+'版'+code[:8]+摘要(b)[:6])
            name=final.name
    print('输入已核对',name,摘要(b),'程序版本',code,flush=True)
    if final.is_symlink():raise ValueError('目标目录不能是链接')
    if final.exists():
        d=json.loads(读件(base,name,'交付.json'))
        需(d['分镜摘要']==摘要(b) and d['程序摘要']==code and d['技术通过'] is True,'已有成品与输入或程序不同，保留原件，拒绝覆盖')
        需(all(文件 in d['文件'] for 文件 in ('成片.mp4','字幕.srt','时间轴.json','质检.json','完整解码.log')),'已有记录不完整')
        for 文件,sha in d['文件'].items():
            需(Path(文件).name==文件 and 指纹(final/文件)==sha,'已有交付文件变更，拒绝复用')
        r=导出(final)
        需(r['摘要']==d['摘要'] and 取()==b,'摘要不符或输入变化')
        print('复用经校验的原件，未重渲染')
        return r
    需(shutil.disk_usage(base).free>2*1024**3,'可用磁盘不足 2 GiB')
    tmp=根/'隔离缓存'/('待验'+批)
    tmp.mkdir()
    print('临时任务',tmp,'单路制作，技术通过后移入交付目录',flush=True)
    写(tmp/'分镜核对.json',s)
    轴,总=配音(s,tmp)
    渲染(s,tmp,轴)
    from 质检 import 检查
    q=检查(tmp,轴,总)
    需(q['通过'],'技术质检未通过，请查待验目录')
    需(取()==b and 程序摘要()==code,'输入或程序已变化，本次不交付')
    sha=指纹(tmp/'成片.mp4')
    r={'成片':str(final.relative_to(根.parent)/'成片.mp4'),'摘要':sha}
    写(tmp/'交付.json',{**r,'任务':name,'标题':s['标题'],'分镜摘要':摘要(b),'程序摘要':code,'技术通过':True,
        '帧数':总,'时长秒':总/24,'日志':str(日志.relative_to(根.parent)),'时间':datetime.now().astimezone().isoformat(),
        '较大':s['星球'][s['较大序']],'约倍数':s['比值'],'口径':s['口径'],'数据来源':出处,
        '范围':'仅本人本机非商业私用评估。Tingting，无配乐，无发布。','人工验收':'待本人完整视听，未评分',
        '文件':{p.name:指纹(p) for p in sorted(tmp.iterdir())}})
    需(not final.exists() and not final.is_symlink(),'目标已存在')
    tmp.rename(final)
    print('通过质检，交付至',final,flush=True)
    return r

def 主():
    需(os.environ.get('星球隔离')=='启用','请使用 zsh 入口')
    signal.signal(signal.SIGALRM,超时)
    signal.alarm(360)
    批=datetime.now().strftime('%Y%m%d%H%M%S%f')+str(os.getpid())
    日志=根/'运行记录'/('制作'+批+'.log')
    with 日志.open('x',encoding='utf8',buffering=1) as f:
        print('日志',日志,file=sys.stderr)
        with contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            start=time.monotonic()
            print('启动',datetime.now().astimezone().isoformat())
            try:
                fd=os.open(根/'隔离缓存'/'单路锁',os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW)
                try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
                except BlockingIOError:raise RuntimeError('已有制作进行中，请稍后重试') from None
                r=运行(sys.argv[1:],批,日志)
            except Exception as e:
                traceback.print_exc()
                print('制作停止',str(e)[:300],file=sys.__stderr__)
                return 1
            finally:
                print('耗时秒',round(time.monotonic()-start,3))
    print(json.dumps(r,ensure_ascii=False,separators=(',',':')),flush=True)
    return 0
if __name__=='__main__':sys.exit(主())
