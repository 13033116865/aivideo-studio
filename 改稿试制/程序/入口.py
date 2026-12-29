"""单路四季草稿试制。仅标准输入，输出机器协议。"""
import sys,os,tempfile,traceback
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from 核准 import *
def 文件表(d):
    return {str(f.relative_to(d)):指纹(f) for f in sorted(d.rglob('*')) if f.is_file() and f!=d/'交付.json'}
def 结果(d,p,v):
    a=读(d/'交付.json')
    需(a['程序版本']==v,'程序版本不一致，请另存新版本')
    需(all(p[k]==a['草稿'][k] for k in ['id','film','version','binding','lines']),'草稿版本或绑定不符')
    需(a['任务']==d.name and a['成片']==str((d/'成片.mp4').relative_to(项目)) and a['文件']==文件表(d) and
       a['摘要']==指纹(d/'成片.mp4') and a['质检']==读(d/'质检.json') and a['质检']['通过'] is True and
       a['人工总分'] is None and a['事实已核实'] is a['发布'] is False,'试制交付或校验文件已变化，拒绝复用')
    return {k:a[k] for k in ['任务','成片','摘要']}
def 处理(p):
    b,旧,c=原件()
    变动=验稿(p,b,旧);工作台核对(p)
    key=摘要([p['id'],b,p['version']])
    task='任务'+key[:32];dest=正规(产出/task)
    idx=正规(记录/('草稿'+摘要([p['id'],b])[:32]+'.json'))
    old=读(idx) if idx.exists() else None
    版本检查(p,old)
    v=版本()
    latest={'版本':p['version'],'修订':p['rev'],'复核':p['approved'],'正文摘要':摘要(p['lines']),'任务':task}
    if dest.exists():
        r=结果(dest,p,v)
        if latest!=old:写(idx,latest,True)
        return r
    预算(占用(),shutil.disk_usage(根).free,245*1024**2)
    rec=正规(记录/task);rec.mkdir(exist_ok=True)
    attempts=len(list(rec.glob('尝试*')))
    需(attempts<3,'该版本已尝试三次，请核对失败记录')
    需(len(list(产出.glob('任务*')))<20 and len(list(记录.glob('任务*')))<60,'试制任务数已达上限')
    if old and old['版本']<p['version']:
        需(old['正文摘要']!=latest['正文摘要'],'新版本与已提交文案一致')
    写(idx,latest,True)
    logdir=rec/('尝试'+str(attempts+1));logdir.mkdir()
    def log(event,**data):
        with (logdir/'运行.log').open('a') as f:f.write(json.dumps({'时间':现在(),'事件':event,**data},ensure_ascii=False)+'\n')
    log('开始',任务=task,版本=p['version'],修订=p['rev'],改动镜号=变动,已用字节=占用(),费用元=0,单路=True)
    try:
        from 制作 import 声音,画面,验片
        with tempfile.TemporaryDirectory(prefix='试制',dir=缓存) as tmp:
            tmp=Path(tmp);d=tmp/'候选';d.mkdir()
            try:
                cfg=声音(p,c,d,变动)
                log('完成十句旁白',原帧数=c['总帧'],新帧数=cfg['总帧'],镜帧=[m['帧数'] for m in cfg['镜头']])
                工作台核对(p)
                画面(tmp,log)
                checks=验片(p,cfg,d,d)
                log('成片复验',检查=checks['检查'],占用字节=占用())
                需(checks['通过'],'技术复验未通过，本次未交付')
                需(原件()[0]==b and 版本()==v,'原件或程序已变化，未提交')
                工作台核对(p);时限()
                写(d/'草稿.json',p)
                a={'任务':task,'成片':str((dest/'成片.mp4').relative_to(项目)),'摘要':指纹(d/'成片.mp4'),'草稿':p,
                   '时间':现在(),'状态':'内部试制技术通过，改稿待核，待人工视听','用途':'本人本机私用非商业评估',
                   '事实已核实':False,'人工总分':None,'人工评价':None,'发布':False,'自动发布':False,'外发':False,'费用元':0,
                   '原任务':源任务,'原件清单摘要':指纹(根/'资料/原件锁.json'),'原帧数':c['总帧'],'帧数':cfg['总帧'],
                   '重制镜头':变动,'程序版本':v,'质检':checks,'文件':文件表(d)}
                写(d/'交付.json',a)
                预算(占用(),shutil.disk_usage(根).free,0)
                需(not dest.exists(),'目标已存在，未覆盖')
                d.rename(dest)
            finally:
                for name in ('渲染.log','完整解码.log','冻结记录.json','质检.json'):
                    if (d/name).exists():shutil.copyfile(d/name,logdir/name)
        r=结果(dest,p,v)
        log('已提交',耗时秒=round(time.monotonic()-开始,2),摘要=r['摘要'],占用字节=占用())
        return r
    except BaseException as exc:
        log('停止',类别=type(exc).__name__,位置=[f'{Path(t.filename).name}第{t.lineno}行' for t in traceback.extract_tb(exc.__traceback__)][-6:])
        if isinstance(exc,ValueError) and str(exc) in ('时长预算超限','空旁白','帧数超限'):raise 停止(str(exc))
        raise
def 入口():
    需(os.getenv('试制隔离')=='启用' and 根==Path.cwd()==Path('/Users/本机用户/Desktop/自动化视频与发布/智能视频工作室/改稿试制'),'请从指定入口运行')
    for p in (根/'程序',缓存,记录,产出,根/'资料'):正规(p)
    raw=sys.stdin.buffer.read(16385)
    需(0<len(raw)<=16384,'请输入不超过十六千字节的草稿')
    p=解析(raw)
    with 正规(记录/'单路锁').open('a+') as f:
        try:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:raise 停止('本机正在试制，请稍后重试')
        return 处理(p)
def 超时(*_):raise 停止('本机试制超时或中断，未完成部分可重试')
if __name__=='__main__':
    signal.signal(signal.SIGALRM,超时);signal.signal(signal.SIGTERM,超时);signal.alarm(780)
    try:print(json.dumps(入口(),ensure_ascii=False,separators=(',',':')),flush=True)
    except 停止 as e:print(str(e),file=sys.stderr);sys.exit(2)
    except BaseException:print('本机试制未完成，请检查输入、原件或运行记录',file=sys.stderr);sys.exit(3)
