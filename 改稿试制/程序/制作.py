"""本地合成和独立解码。在进程内复用已核验生产角色与验片函数。"""
from 核准 import *
from fractions import Fraction
import wave
import numpy as np
def 冻结记录(raw,完整):
    rows=[];cur=None;unmatched=[]
    for line in raw.decode(errors='replace').splitlines():
        if 'lavfi.freezedetect.freeze_' not in line:continue
        match=re.search(r'lavfi\.freezedetect\.freeze_(start|end|duration):\s*(-?[0-9.]+(?:[eE][+-]?\d+)?)',line)
        if not match:unmatched.append(line);continue
        name,val=match.groups();v=float(val)
        if name=='start':
            cur={'起始秒':v,'结束秒':None,'持续秒':None,'状态':'未完结'}
            rows.append(cur)
        elif cur is None:unmatched.append(line)
        elif name=='duration':cur['持续秒']=v
        else:
            cur['结束秒']=v;cur['状态']='已结束'
            if cur['持续秒'] is None:cur['持续秒']=round(v-cur['起始秒'],6)
            cur=None
    return {'检测条件':'freezedetect=n=-60dB:d=2.5','解码完整':完整,'次数':len(rows),'事件':rows,'未匹配行':unmatched}
def 留存(日志,raw,完整):
    if not 日志:return
    正规(日志).write_bytes(raw)
    if 日志.name=='完整解码.log':写(日志.with_name('冻结记录.json'),冻结记录(raw,完整))
def 运行(cmd,目录=None,超时=60,日志=None):
    cmd=list(map(str,cmd));raw=None
    if cmd[0]=='/usr/bin/say':
        # 文案只进标准输入，不打印到命令行。
        raw=(cmd.pop()+'\n').encode()
    elif cmd[0]=='ffmpeg':
        cmd[1:1]=['-threads','1','-filter_threads','1','-filter_complex_threads','1']
        if cmd[-1].endswith('.png'):cmd[-1:-1]=['-threads:v','1']
    elif cmd[0]=='ffprobe':cmd[1:1]=['-threads','1']
    else:raise 停止('不允许调用该工具')
    try:
        r=subprocess.run(cmd,input=raw,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=min(时限(),超时))
    except subprocess.TimeoutExpired as exc:
        留存(日志,(exc.stdout or b'')+b'\n'+(exc.stderr or b''),False)
        raise 停止('本机声音或媒体检查超时')
    留存(日志,r.stdout+b'\n'+r.stderr,r.returncode==0)
    需(r.returncode==0,'本机语音合成失败' if raw else '本机音视频转换或解码失败')
    return r.stdout
def 字幕(镜):
    from 生产角色 import 时间
    return '\n\n'.join(f'{i+1}\n{时间(b["startMs"])} --> {时间(b["endMs"])}\n{b["text"]}' for i,b in enumerate(m['字幕'] for m in 镜))+'\n'
def 声音(p,c,d,变动):
    sys.path.insert(0,str(库))
    import 生产角色 as old
    old.执行=运行
    old.写=写
    script=[{'口播':x,'字幕':y} for x,y in p['lines']]
    a=old.音频导演({'素材':{'发布':False},'脚本':{'句子':script}},d,{'用途':'本人私用非商业评估','最大帧数':1440})
    镜=[];指标=[]
    with wave.open(str(d/'旁白.wav')) as w:
        需((w.getnchannels(),w.getsampwidth(),w.getframerate(),w.getnframes())==(1,2,48000,a['总帧']*2000),'音轨整帧校验失败')
        for i,(旧,新) in enumerate(zip(c['镜头'],a['时码'],strict=True)):
            n=新['帧数']
            data=np.frombuffer(w.readframes(n*2000),dtype='<i2')
            有声=np.flatnonzero(np.abs(data)>165)
            需(24<=n<=288 and len(有声)>500 and 有声[0]>0 and 有声[-1]<len(data)-1,'单镜语音静音或时长超限')
            需(len(新['字幕']['text'])/(n/24)<=10,'字幕相对于语音过长，请缩短')
            指标.append({'镜':i+1,'原首帧':旧['首帧'],'原帧数':旧['帧数'],'新首帧':新['首帧'],'新帧数':n,
               '段采样数':int(len(data)),'有效采样首末':[int(有声[0]),int(有声[-1])],'合成文件摘要':指纹(d/f'旁白{i+1}.aiff')})
            镜.append({**新,'构图':旧['构图'],'节气':旧['节气'],'文案':新['字幕']['text'],
                        '原版参考编号':旧['来源'],'改动':i+1 in 变动,'新稿已核实':False})
    a['实测']=指标
    写(d/'旁白.json',a);写(d/'字幕.json',[m['字幕'] for m in 镜])
    (d/'字幕.srt').write_text(字幕(镜))
    config={k:c[k] for k in ('标题','模板','实验','字号','底色','尺寸','字幕色','字幕底色')}
    config.update({'总帧':a['总帧'],'镜头':镜,'帧率':24,'事实已核实':False,'范围':'本人本机私用非商业评估'})
    写(d/'时间轴.json',config)
    return config
def 画面(tmp,log):
    peak=0;start=time.monotonic()
    with (tmp/'候选/渲染.log').open('xb') as out:
        proc=subprocess.Popen(['node',根/'程序/渲染.cjs',tmp],stdin=subprocess.DEVNULL,stdout=out,stderr=subprocess.STDOUT,start_new_session=True)
        try:
            while proc.poll() is None:
                peak=max(peak,占用())
                预算(peak,shutil.disk_usage(根).free,10*1024**2)
                需(time.monotonic()-start<560 and 时限()>80,'本机渲染超时，未提交')
                time.sleep(.7)
        finally:
            if proc.poll() is None:
                os.killpg(proc.pid,signal.SIGTERM)
                try:proc.wait(4)
                except subprocess.TimeoutExpired:os.killpg(proc.pid,signal.SIGKILL);proc.wait()
    log('画面进程结束',耗时秒=round(time.monotonic()-start,2),采样峰值字节=peak,返回码=proc.returncode)
    需(proc.returncode==0,'画面或版面测量失败，请核对试制记录')
def 验片(p,c,d,e):
    sys.path.insert(0,str(库))
    import 成片检查 as check
    check.执行=运行;check.写=写
    n=c['总帧'];镜=c['镜头'];v=d/'成片.mp4'
    q=check.分析(v,d/'旁白.wav',e,镜,n)
    freeze=读(e/'冻结记录.json')
    需(freeze['解码完整'] and not freeze['未匹配行'] and freeze['次数']==q['媒体统计']['冻结次数'],'冻结检测记录不完整')
    meta=读(e/'媒体参数.json');video,audio=meta['streams']
    ticks=json.loads(运行(['ffprobe','-v','error','-select_streams','v','-show_entries','frame=pts,duration','-of','json',v]))['frames']
    pack=json.loads(运行(['ffprobe','-v','error','-select_streams','a','-show_entries','packet=pts,duration:packet_side_data=skip_samples','-of','json',v]))['packets']
    tb=Fraction(video['time_base'])
    pts=all(tb*f['pts']==Fraction(i,24) and tb*f['duration']==Fraction(1,24) for i,f in enumerate(ticks))
    skip=[s['skip_samples'] for s in pack[0].get('side_data_list',[]) if 'skip_samples' in s] if pack else []
    aud=bool(pack) and pack[0]['pts']==-1024 and skip==[1024] and pack[-1]['pts']+pack[-1]['duration']==n*2000 and all(
        x['pts']+x['duration']==y['pts'] for x,y in zip(pack,pack[1:]))
    写(e/'时间戳.json',{'视频时基':str(tb),'视频':[[t['pts'],t['duration']] for t in ticks],'音频时基':audio['time_base'],'音频首包跳过采样':skip,'音频':[[t['pts'],t['duration']] for t in pack]})
    marks=读(d/'排版.json')
    expected=[m['首帧']+j for m in 镜 for j in [0,m['帧数']//2,m['帧数']-1]]
    thumb=Image.new('RGB',(1200,1690),'#06131c')
    for i in range(10):
        with Image.open(e/f'抽帧{i+1}.png') as im:
            需(im.size==(1920,1080),'抽帧大小错误')
            thumb.paste(im.resize((600,338),Image.Resampling.LANCZOS),(600*(i%2),338*(i//2)))
    thumb.save(e/'十镜总览.jpg',quality=94)
    q['检查'].update({
        '逐帧时间戳':len(ticks)==n and pts,
        '逐包音频时码':aud and audio['time_base']=='1/48000',
        '整帧声画等长':all(Fraction(x['start_time'])==0 and x['duration_ts']*Fraction(x['time_base'])==Fraction(n,24) for x in [video,audio]),
        '方形像素与单声道':video['sample_aspect_ratio']=='1:1' and audio['channels']==1,
        '冻结':q['媒体统计']['冻结次数']==0,
        '字幕为当前稿':[[m['口播'],m['字幕']['text']] for m in 镜]==p['lines'] and (d/'字幕.srt').read_text()==字幕(镜),
        '单行版面安全区':[t['帧'] for t in marks]==expected and all(t['镜']==i//3+1 and t['行数']==1 and 0<t['宽']<=1704 and t['左']>=108 and t['底']<=1010 for i,t in enumerate(marks)),
        '十镜语音与排镜':sum(m['帧数'] for m in 镜)==n and len(镜)==10 and all((d/f'旁白{i+1}.aiff').stat().st_size>1000 for i in range(10))
    })
    q.update({'通过':all(q['检查'].values()),'音频包数':len(pack),'版面样本':len(marks),'最大字幕宽度':max(t['宽'] for t in marks),
       '口播已逐句合成':True,'事实已核实':False,'人工总分':None,'发布':False})
    写(e/'质检.json',q)
    return q
