"""只读四季任务的多画幅批处理。一次只提交一个画幅，提交即检查点。"""
import argparse,tempfile,traceback
from 核准 import *
from 验片 import 分析
from importlib.metadata import version

def 样帧(选择项,模式):
    c=核对()
    需('横屏' not in 选择项,'横屏复用原版，请选择竖屏或方屏试排')
    for k in 选择项:
        预算(占用(),shutil.disk_usage(根).free,180*1024**2)
        d=根/'复核'/(模式+k+新号());d.mkdir()
        print(d,flush=True)
        with tempfile.TemporaryDirectory(dir=根/'缓存',prefix='样帧') as tmp:
            渲染(c,k,模式,Path(tmp),d/'样帧.log')
            for p in Path(tmp).glob('*.*'):p.rename(d/p.name)
        写(d/'版本.json',环境())
def 内容(d):
    return {str(p.relative_to(d)):指纹(安全(p)) for p in sorted(d.rglob('*'))
      if p.is_file() and p!=d/'提交.json'}
def 验证提交(d,k,spec):
    证=读(安全(d/'提交.json'))
    需(证['批次']==spec['批次'] and 证['版本']==spec['版本'] and 证['画幅']==k,'提交版本不匹配')
    需(证['文件']==内容(d),'已提交文件改变，不复用')
    r=读(d/'质检.json')
    需(r['通过'] and r['画幅']==k and 指纹(d/'为什么会有四季.mp4')==r['成片摘要'],'成片摘要或状态异常')
    return r
def 错峰(log):
    需(os.getenv('空闲次数')=='3','缺少启动前错峰记录')
    start=time.monotonic()
    while os.getloadavg()[0]>max(18,(os.cpu_count() or 1)*2.5):
        log('系统负载较高，等待',一分钟负载=round(os.getloadavg()[0],2))
        需(time.monotonic()-start<600,'未到合适时间，保留原编号待恢复')
        time.sleep(15)
    log('启动前连续三次未发现相关进程，单路执行',一分钟负载=round(os.getloadavg()[0],2))
def 写入字幕(c,k,d):
    lines=[]
    for m in c['镜头']:
        sub=m['字幕'].copy()
        if k!='横屏':sub['text']='\n'.join(m['行'])
        lines.append(sub)
    # 只供复核，避免播放器与烧录字幕自动叠加。
    sd=d/'复核资料';sd.mkdir()
    (sd/'仅供校对.srt').write_text(字幕文本(lines))
    写(sd/'字幕.json',lines)
    写(sd/'时间轴.json',{'总帧':1064,'帧率':24,'画幅':尺寸[k],'镜头':[
        {**{key:m[key] for key in ('首帧','帧数','构图','来源','口播')},'字幕':b} for m,b in zip(c['镜头'],lines)]})
    需(all(a['text'].replace('\n','')==m['文案'] for a,m in zip(lines,c['镜头'])),'重排改变原文')
def 批次号(s):
    需(re.fullmatch(r'版[0-9]{8}日[0-9]{6}时[a-f0-9]{8}',s),'恢复编号错误')
    return s
def 流程(args):
    v=环境();v['NumPy']=version('numpy')
    c=核对()
    旧=args.恢复 or args.复验
    if 旧:
        需(args.画幅 is None and not args.演练,'恢复或复验只能沿用原清单')
        bid=批次号(旧)
        record=安全(根/'运行记录'/bid)
        需(指纹(record/'任务.json')==(record/'任务摘要.txt').read_text().strip(),'任务清单损坏')
        spec=读(安全(record/'任务.json'))
        需(spec['批次']==bid and spec['版本']==v and spec['任务']==编号 and spec['预算']==上限 and spec['最大尝试']==3 and spec['并发']==1 and
           spec['画幅']==选择(','.join(spec['画幅'])),'版本或规格不一致，请新建批次')
    else:
        需(args.画幅 is not None,'请指定 --画幅，详见 --help')
        ks=选择(args.画幅);bid=新号();record=根/'运行记录'/bid
        spec={'批次':bid,'版本':v,'画幅':ks,'任务':编号,'预算':上限,'创建':时间(),
          '限制':'内部测试，仅本人私用非商业评估。禁止外发、商用或发布。','最大尝试':3,'并发':1}
        record.mkdir();写(record/'任务.json',spec)
        (record/'任务摘要.txt').write_text(指纹(record/'任务.json')+'\n')
        (根/'成片'/bid).mkdir()
    print('批次',bid,flush=True)
    out=安全(根/'成片'/bid)
    trace=record/('复验' if args.复验 else '恢复' if 旧 else '执行')
    trace=trace.with_name(trace.name+新号());trace.mkdir()
    def log(event,**data):
        line=json.dumps({'时间':时间(),'事件':event,**data},ensure_ascii=False)
        print(line,flush=True)
        with (trace/'运行.log').open('a') as f:f.write(line+'\n')
    log('启动',批次=bid,画幅=spec['画幅'],已占用=占用(),可用空间=shutil.disk_usage(根).free)
    try:
        results={}
        for k in spec['画幅']:
            dest=安全(out/k)
            if dest.exists():
                results[k]=验证提交(dest,k,spec)
                log('已提交摘要一致，跳过编码',画幅=k,摘要=results[k]['成片摘要'],修改纳秒=(dest/'为什么会有四季.mp4').stat().st_mtime_ns)
                if args.复验:
                    预算(占用(),shutil.disk_usage(根).free,40*1024**2)
                    check=trace/k;check.mkdir()
                    r=分析(dest/'为什么会有四季.mp4',k,c,check,[] if k=='横屏' else 读(dest/'文字边界.json'))
                    需(r==results[k],'重复检查数据偏移')
                    log('完整解码复验通过',画幅=k)
                continue
            需(not args.复验,'尚未完成，须恢复')
            试=len(list(record.glob('*/'+k+'开始.json')))+1
            需(试<=spec['最大尝试'],'该画幅已达尝试上限，请查异常后新建')
            预留=(48 if k=='横屏' else 235)*1024**2
            预算(占用(),shutil.disk_usage(根).free,预留)
            if k!='横屏':错峰(log)
            需(环境()=={a:b for a,b in v.items() if a!='NumPy'} and 核对()==c,'输入或工具发生改变')
            写(trace/(k+'开始.json'),{'时间':时间(),'尝试':试,'预留':预留})
            log('开始',画幅=k,尝试=试,预留=预留)
            start=time.monotonic()
            with tempfile.TemporaryDirectory(dir=根/'缓存',prefix=k+'合成') as tmp:
                t=Path(tmp);d=t/'待提交';d.mkdir()
                vid=d/'为什么会有四季.mp4'
                if k=='横屏':
                    shutil.copyfile(片,vid)
                    需(指纹(vid)==指纹(片),'复用横屏有误')
                    peak=占用();marks=[]
                else:
                    peak=渲染(c,k,'生产',t,trace/(k+'渲染.log'))
                    (t/'临时.mp4').rename(vid)
                    (t/'文字边界.json').rename(d/'文字边界.json')
                    marks=读(d/'文字边界.json')
                log('准备验片',画幅=k,文件字节=vid.stat().st_size,采样峰值字节=peak)
                写入字幕(c,k,d)
                result=分析(vid,k,c,d,marks)
                需(核对()==c and 环境()=={a:b for a,b in v.items() if a!='NumPy'},'输入或程序改变，禁止提交')
                写(d/'提交.json',{'批次':bid,'版本':v,'画幅':k,'文件':内容(d),'限制':spec['限制'],'时间':时间()})
                需(not dest.exists(),'输出冲突')
                peak=max(peak,占用());预算(peak,shutil.disk_usage(根).free,0)
                d.rename(dest)
            results[k]=验证提交(dest,k,spec)
            log('提交',画幅=k,摘要=result['成片摘要'],修改纳秒=(dest/'为什么会有四季.mp4').stat().st_mtime_ns,
                秒数=round(time.monotonic()-start,2),采样峰值字节=peak,累计字节=占用())
            if args.演练:
                log('按测试参数在首个提交后中断',恢复编号=bid)
                return 75
        if not args.复验 and not (record/'完成.json').exists():
            temp=trace/'汇总.json'
            写(temp,{'批次':bid,'完成时间':时间(),'技术检查':results,'待人工':'全片审看、听审和七维评分','用途':spec['限制']})
            temp.rename(record/'完成.json')
        log('结束',已通过=list(results),占用字节=占用(),输出=str(out))
        return 0
    except BaseException:
        (trace/'失败.log').write_text(traceback.format_exc())
        log('未交付部分保留至最后一次画幅提交',恢复编号=bid)
        raise
def 入口():
    p=argparse.ArgumentParser(description='四季定版 · 仅限本机本人私用非商业评估。画幅以逗号分隔。')
    g=p.add_mutually_exclusive_group(required=True)
    g.add_argument('--画幅',help='新建批次，如 竖屏,方屏 或 16:9,9:16,1:1')
    g.add_argument('--恢复',help='按提交恢复，须同输入同代码')
    g.add_argument('--复验',help='完整复验已完成批次，另存记录')
    g.add_argument('--样帧',help='生成十镜中帧，竖屏或方屏')
    g.add_argument('--双倍样帧',help='仅第247帧，竖屏或方屏原生双倍渲染')
    g.add_argument('--测试',action='store_true',help='运行正负例，不渲染')
    p.add_argument('--演练',action='store_true',help='新建批次在首画幅提交后以 75 退出')
    args=p.parse_args()
    需(not args.演练 or args.画幅,'演练必须新建批次')
    需(os.getenv('多画幅隔离')=='启用' and Path.cwd()==根,'请用运行.command启动')
    with 安全(根/'运行记录/单路锁').open('a+') as f:
        fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if args.测试:
            环境()
            sys.path.insert(0,str(根/'测试'))
            from 自动测试 import 执行
            return 执行()
        if args.样帧 or args.双倍样帧:
            环境()
            样帧(选择(args.样帧 or args.双倍样帧),'样帧' if args.样帧 else '双倍样帧')
            return 0
        return 流程(args)
if __name__=='__main__':
    try:sys.exit(入口())
    except (ValueError,OSError,KeyError,subprocess.SubprocessError) as e:
        print('停止',e,file=sys.stderr)
        sys.exit(2)
