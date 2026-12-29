from 演示 import *
import fcntl,signal,shutil
from contextlib import contextmanager
def 试镜():
    d=根/'试镜'/datetime.now().strftime('检查%H%M%S')
    d.mkdir()
    frames=[0,133,226,320,410,522,594,595,649,724,816,890,925,1023,1094,1233,1301,1395,1460,1595,1710]
    m=Image.new('RGB',(3*600,338*7))
    for j,f in enumerate(frames):
        im=画(f)
        m.paste(im.resize((600,338),Image.Resampling.LANCZOS),(600*(j%3),338*(j//3)))
        if f in (0,595,816,925,1023,1233,1460):im.save(d/f'帧{f}.jpg',quality=95)
    m.save(d/'总览.jpg',quality=94)
    from 画面 import 字体
    test=Image.new('RGB',(1200,210),'#081424')
    for i,c in enumerate('±×÷≈'):
        font=字体(72,'粗')
        需(bytes(font.getmask(c))!=bytes(font.getmask(chr(0x10ffff))),'缺少字形 '+c)
        标(test,180+i*205,85,c,72,白,'粗','中')
        标(test,180+i*205,164,'U+'+format(ord(c),'04X'),25,灰,'英','中')
    线(ImageDraw.Draw(test),(974,85,1024,85),白,7)
    标(test,999,164,'手绘减号',25,灰,'粗','中')
    test.save(d/'符号检查.png')
    for z in 轴:
        a=排版(z['字幕'],49,'粗',1662,3)
        需(a.width<=1666 and a.height<=90,'字幕过宽或过高')
    存(d/'试镜信息.json',{'程序':版本(),'帧':frames,'亮格时刻':[状态(f) for f in (418,595,724,816,991)],'完成':True})
    print(d,frames)
def 版本():
    return {p.name:指纹(p) for p in [根/'程序/演示.py',根/'程序/编导.py',根/'音轨/旁白.wav',根/'音轨/时间轴.json',根/'音轨/字幕.srt']}


@contextmanager
def 单路():
    guards=[]
    try:
        lock=根/'记录/单路锁'
        fd=os.open(lock,os.O_RDWR|os.O_CREAT|os.O_NOFOLLOW,0o600)
        guards.append(fd)
        fcntl.flock(fd,fcntl.LOCK_NB|fcntl.LOCK_EX)
        for k in ['开源研读','新仓成片']:
            p=库/k/'隔离缓存/单路锁'
            需(p.is_file() and not p.is_symlink(),'缺已有互斥标记，停止')
            fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW)
            guards.append(fd)
            try:fcntl.flock(fd,fcntl.LOCK_SH|fcntl.LOCK_NB)
            except BlockingIOError:raise RuntimeError(k+'正在运行，未启动本次制作') from None
            log=库/k/'运行记录'
            last=sorted(log.glob('操作*'))[-1]
            需((last/'状态.json').is_file(),k+'仍有未完成操作')
            print(k,last.name,读(last/'状态.json'))
            for st in log.glob('开始渲染*'):
                需(any(q.stat().st_mtime_ns>st.stat().st_mtime_ns for q in log.glob('结束渲染*')),k+'已有开始记录')
        yield
    finally:
        for fd in guards:os.close(fd)
def 监测():
    with 单路():print('两侧均空闲，未启动制作',时间())
def 时限(*args):raise TimeoutError('整片本轮预算到期')
def 制作():
    pre=sorted((根/'试镜').glob('检查*/试镜信息.json'))[-1]
    需(读(pre)['程序']==版本(),'画面或旁白变动，请先复验试镜')
    需(shutil.disk_usage(根).free>2*1024**3,'空间不足')
    with 单路():
        n=len(list((根/'成片').glob('第*次')))+1
        需(n<=2,'整片次数已用完')
        tag='' if n==1 else '第二次'
        d=根/'成片'/f'第{n}次'
        d.mkdir()
        start=time.monotonic()
        存(根/'记录'/('开始渲染'+tag),{'时间':时间(),'次数':n,'状态':'制作','试镜':str(pre.relative_to(根)),'总帧':总})
        print(时间(),'开始渲染',n,总)
        signal.signal(signal.SIGALRM,时限)
        signal.alarm(570)
        ok=False
        try:
            N=总*2000
            cmd=转码+['-n','-f','rawvideo','-pixel_format','rgb24','-video_size','1920x1080','-framerate','24',
                '-i','pipe:0','-i',根/'音轨/旁白.wav','-map','0:v:0','-map','1:a:0',
                '-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-crf','17',
                '-preset','veryfast','-threads:v','2','-x264-params','lookahead-threads=1','-g','48','-colorspace','bt709',
                '-color_primaries','bt709','-color_trc','bt709','-af',f'loudnorm=I=-17:TP=-2:LRA=9:print_format=summary,aresample=48000,apad=whole_len={N},atrim=end_sample={N},asetpts=N/SR/TB',
                '-c:a','aac','-threads:a','1','-ar','48000','-b:a','160k','-movflags','+faststart',
                '-metadata','title=火星过一年，金星能过几个新年？',d/'成片.mp4']
            with (d/'编码.log').open('xb') as err:
                p=subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=err)
                try:
                    for f in range(总):
                        if f in 分点:print(时间(),'第',f,'帧',轴[分点.index(f)]['字幕'],round(time.monotonic()-start,2))
                        p.stdin.write(画(f).tobytes())
                    p.stdin.close()
                    需(p.wait(timeout=20)==0,'编码失败')
                finally:
                    if p.poll() is None:
                        p.kill()
                        p.wait()
            shutil.copyfile(根/'音轨/字幕.srt',d/'字幕.srt')
            存(d/'轨道逐帧.json',[状态(f) for f in range(368,1052)])
            存(d/'制作.json',{'试镜':str(pre.relative_to(根)),'版本':版本(),'帧数':总,'摘要':指纹(d/'成片.mp4'),'编导':'本题定制','音乐':None})
            ok=True
        finally:
            signal.alarm(0)
            info={'时间':时间(),'次数':n,'渲染完成':ok,'用时秒':round(time.monotonic()-start,2),'目录':str(d.relative_to(根))}
            存(根/'记录'/('结束渲染'+tag),info)
            print(info)
if __name__=='__main__':
    需(os.environ.get('公转隔离')=='启用','请由运行.command 启动')
    if sys.argv[1]=='查验':
        from 验收 import 查验
        查验()
    else:{'制作':制作,'监测':监测,'试镜':试镜}[sys.argv[1]]()
