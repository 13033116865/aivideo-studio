"""全长解码、时戳、AAC 包、布局证据与字幕像素复核。"""
from 核准 import *
import numpy as np


def 探(p,*args):
    return json.loads(运行('ffprobe','-threads','1','-v','error',*args,'-of','json',p))
def 包表(p):
    return 探(p,'-select_streams','a:0','-show_packets','-show_data_hash','sha256',
             '-show_entries','packet=pts,duration,data_hash')['packets']
def 校包(a,ref):
    需(len(a)==2080 and a==ref,'AAC 包、时码或预卷改变')
    n=-1024
    for b in a:
        需(b['pts']==n and b['duration']>0,'音频时间戳不连续')
        n+=b['duration']
    需(n==2128000 and a[0]['side_data_list'][0]['skip_samples']==1024,'音频终点错误')
def 校帧(v,frames):
    tick=Fraction(v['time_base'])
    需(len(frames)==1064 and all(tick*b['pts']==Fraction(i,24) and tick*b['duration']==Fraction(1,24)
      for i,b in enumerate(frames)),'视频时间戳或时长不连续')
def 校流(m,k):
    需(len(m['streams'])==2,'多余字幕轨或缺少声画')
    v,a=m['streams']
    需(v['codec_name']=='h264' and v['pix_fmt']=='yuv420p' and v['sample_aspect_ratio']=='1:1'
      and (v['width'],v['height'])==尺寸[k] and Fraction(v['avg_frame_rate'])==Fraction(v['r_frame_rate'])==24,'视频规格错误')
    需(a['codec_name']=='aac' and a['sample_rate']=='48000' and a['channels']==1,'音轨规格错误')
    需(all(Fraction(s['start_time'])==0 and s['duration_ts']*Fraction(s['time_base'])==Fraction(1064,24)
        for s in (v,a)) and abs(float(m['format']['duration'])-1064/24)<.001,'声画时长或起点不符')
    return v
def 边界(c,k,marks):
    if k=='横屏':
        需(not marks,'横屏不应重新叠字');return
    需(len(marks)==30,'缺少头中尾测量')
    for m in c['镜头']:
        for j,local in enumerate([0,m['帧数']//2,m['帧数']-1]):
            a=marks[m['序']*3+j];tt=a['测量']
            需(a['帧']==m['首帧']+local and [t[0] for t in tt[-2:]]==m['行'],'抽样字幕与源不符')
            需(all(80<=x<X<=1000 and 100<=y<Y<=尺寸[k][1]-100 for _,x,y,X,Y in tt),'文字边界不合格')
            需(''.join(t[0] for t in tt).count(m['文案'])==1,'字幕重复')
            for i,(_,x,y,X,Y) in enumerate(tt):
                for _,u,v,U,V in tt[i+1:]:
                    需(min(X,U)-max(x,u)<=2 or min(Y,V)-max(y,v)<=2,'文字相撞')
def 拼图(目录,k,镜头):
    w=480 if k=='横屏' else 334
    h=round(w*尺寸[k][1]/尺寸[k][0])
    col=2 if k=='横屏' else 5
    for pos,tag in enumerate(('首','中','末')):
        out=Image.new('RGB',((w+4)*col,(h+4)*(10//col)),(63,89,110))
        for i,m in enumerate(镜头):
            j=m['首帧']+[0,m['帧数']//2,m['帧数']-1][pos]
            f=目录/f'抽帧{3*i+pos+1:02}.jpg'
            p=目录/f'第{i+1:02}镜{tag}帧{j:04}.jpg'
            f.rename(p)
            with Image.open(p) as im:
                需(im.size==尺寸[k],'抽帧画幅错误')
                out.paste(im.resize((w,h),Image.Resampling.LANCZOS),((i%col)*(w+4),i//col*(h+4)))
        out.save(目录/f'十镜{tag}帧.jpg',quality=94)
def 分析(p,k,c,d,marks):
    m=探(p,'-show_streams','-show_format')
    v=校流(m,k);写(d/'媒体参数.json',m)
    frames=探(p,'-select_streams','v','-show_entries','frame=pts,duration')['frames']
    校帧(v,frames)
    pack=包表(p);校包(pack,包表(片))
    写(d/'时间戳.json',{'视频时基':v['time_base'],'视频帧':[ [f['pts'],f['duration']] for f in frames],
          '音频时基':'1/48000','音频包':[[b['pts'],b['duration'],b['data_hash']] for b in pack]})
    边界(c,k,marks)
    镜头=c['镜头']
    ids=[m['首帧']+j for m in 镜头 for j in (0,m['帧数']//2,m['帧数']-1)]
    extracts=d/'逐镜抽帧';extracts.mkdir()
    a,b=尺寸[k];w,h=a//4,b//4
    sels='+'.join(f'eq(n,{i})' for i in ids)
    # 在同一次全长解码中导出原尺寸 JPEG 和四分之一尺寸灰度流。
    graph=f"[0:v:0]split=2[one][two];[one]select='{sels}'[shots];[two]scale={w}:{h}:flags=area,format=gray[small]"
    基本=['ffmpeg','-nostdin','-hide_banner','-nostats','-xerror','-n','-threads','1','-filter_threads','1','-filter_complex_threads','1','-i',str(p)]
    cmd=基本+['-filter_complex',graph,'-map','[shots]','-threads:v','1','-q:v','2','-fps_mode','passthrough',str(extracts/'抽帧%02d.jpg'),
      '-map','0:a','-af','silencedetect=noise=-48dB:d=0.85,ebur128=peak=true','-f','null','pipe:2',
      '-map','[small]','-fps_mode','passthrough','-c:v','rawvideo','-threads:v','1','-f','rawvideo','pipe:1']
    lines={'横屏':[(914,1014)],'竖屏':[(1447,1548),(1548,1651)],'方屏':[(806,891),(891,978)]}[k]
    top,bot={'横屏':(151,262),'竖屏':(248,381),'方屏':(168,279)}[k]
    ranges=[(top,bot)]+lines
    minmargin=a; mintext=10**8; minmatch=1; cuts=[]; last=None;means=[];diff=[];run=0;longest=0
    with (d/'完整解码.log').open('xb') as err, subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=err) as pr:
        try:
            for m in 镜头:
                for j in range(m['帧数']):
                    raw=pr.stdout.read(w*h)
                    需(len(raw)==w*h,f'解码提前结束 帧{m["首帧"]+j}')
                    mat=np.frombuffer(raw,np.uint8).reshape(h,w)
                    means.append(float(mat.mean()))
                    需((mat<9).mean()<.98,'出现黑帧')
                    if last is not None:
                        change=np.abs(mat.astype(np.int16)-last).mean()
                        diff.append(float(change))
                        run=run+1 if change<.008 else 0
                        longest=max(longest,run)
                    last=mat
                    masks=[]
                    for y,Y in ranges:
                        mask=mat[y//4:Y//4]>153
                        xs=np.where(mask)[1]
                        需(len(xs)>35,'标题或字幕缺字区')
                        margin=int(min(xs.min(),w-1-xs.max())*4)
                        需(margin>=76,'标题或字幕逼近边缘')
                        minmargin=min(minmargin,margin);mintext=min(mintext,len(xs))
                        masks.append(mask)
                    mask=np.concatenate(masks[1:])
                    if j==0:
                        if m['序']:
                            cuts.append(round(float((mask&ref).sum()/max(1,(mask|ref).sum())),4))
                        ref=mask
                    else:
                        minmatch=min(minmatch,float((mask&ref).sum()/max(1,(mask|ref).sum())))
            需(pr.stdout.read(1)==b'' and pr.wait(timeout=20)==0,'多帧或解码错误')
        finally:
            if pr.poll() is None:pr.kill()
    log=(d/'完整解码.log').read_text(errors='replace')
    def 末值(pattern):return float(re.findall(pattern,log)[-1])
    loud=末值(r'I:\s+(-?[\d.]+) LUFS');peak=末值(r'Peak:\s+(-?[\d.]+) dBFS')
    silent=max([float(x) for x in re.findall(r'silence_duration: ([\d.]+)',log)],default=0)
    需(-22<=loud<=-13 and peak<-.5 and silent<1.65,'音频测量异常')
    需(len(cuts)==9 and max(cuts)<.72 and minmatch>.70,'字幕切换与时间轴不符')
    delta=np.diff(means)
    需(not ((np.abs(delta[:-1])>28)&(delta[:-1]*delta[1:]<0)&(np.abs(delta[1:])>28)).any(),'疑似闪帧')
    需(longest<60 and np.mean(diff)>.08,'画面停滞')
    需(len(list(extracts.glob('*.jpg')))==30,'抽帧数量异常')
    拼图(extracts,k,镜头)
    result={'画幅':k,'尺寸':[a,b],'总帧':len(frames),'帧率':24,'音频包数':len(pack),'秒数':1064/24,'轨道时差秒':0,
      '检查':dict.fromkeys(['声画编码与唯一轨','分辨率与方形像素','轨道时长与零起点','逐帧时戳','逐包时戳与AAC原样保留',
       '全长声画解码','响度真峰与静音','黑帧及突闪','帧间变化','标题及字幕逐帧亮区','字幕镜内稳定和九次切换','头中尾抽帧',
       '原版指纹及单行字幕' if k=='横屏' else '逐镜文字边界与双行唯一字幕'],True),
      '响度LUFS':loud,'真峰dBFS':peak,'最长检出静音秒':silent,'最长近静止连续差分帧数':longest,
      '平均灰度变化':round(float(np.mean(diff)),4),'逐镜首中末帧':ids,'版面测量样本':len(marks),
      '标题字幕最小横边距估计像素':minmargin,'最小亮区像素数':mintext,'镜内字幕最小交并比':round(minmatch,4),
      '九次换句交并比':cuts,'通过':True,'人工全片视听与七维评分':'待人工','外发':False,'输入任务':编号,'成片摘要':指纹(p)}
    写(d/'质检.json',result)
    return result
