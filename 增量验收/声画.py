"""全片顺序解码。独立量测时间戳、字形、双轨时长、带声段和像素。"""
from 原表 import *
import subprocess as sp, wave
from fractions import Fraction as F
import numpy as np
from PIL import Image, ImageFont, ImageDraw

ff=['/opt/homebrew/bin/ffmpeg','-hide_banner','-nostdin','-nostats','-xerror','-threads','2','-filter_threads','1']
probe=['/opt/homebrew/bin/ffprobe','-v','error','-threads','2','-of','json']
def 调(cmd):
    r=sp.run(cmd,capture_output=True,stdin=sp.DEVNULL,timeout=90)
    需(r.returncode==0 and not r.stderr.strip(),'解码或探测异常 '+r.stderr.decode(errors='replace')[-240:])
    return r.stdout
def 媒体(p,d,n):
    j=json.loads(调(probe+['-show_format','-show_streams','-count_frames',p]))
    写(d/'媒体探测.json',j)
    v,a=j['streams']
    需(v['codec_name']=='h264' and v['width']==1920 and v['height']==1080 and v['pix_fmt']=='yuv420p' and F(v['avg_frame_rate'])==F(v['r_frame_rate'])==24,'视频编码或画幅')
    需(int(v['nb_read_frames'])==int(v['nb_frames'])==n and a['codec_name']=='aac' and a['sample_rate']=='48000' and a['channels']==1,'帧数或音频编码')
    需(all(F(s['start_time'])==0 and F(s['time_base'])*s['duration_ts']==F(n,24) for s in [v,a]) and abs(float(j['format']['duration'])-n/24)<.001,'音画起点或长度')
    frames=json.loads(调(probe+['-show_frames','-show_entries','frame=media_type,pts,nb_samples,duration',p]))['frames']
    视频=[x['pts'] for x in frames if x['media_type']=='video']
    音频=[x for x in frames if x['media_type']=='audio']
    需(len(视频)==n and all(F(t)*F(v['time_base'])==F(i,24) for i,t in enumerate(视频)),'视频时间戳空洞')
    cursor=0
    for x in 音频:
        需(x['pts']==cursor,'音频时间戳空洞')
        cursor+=x['nb_samples']
    需(0<=cursor-n*2000<1024,'音频解码样本超出 AAC 一帧')
    写(d/'时间戳.json',dict(视频时基=v['time_base'],视频PTS=视频,音频时基=a['time_base'],音频PTS及样本数=[[x['pts'],x['nb_samples']] for x in 音频]))
    cmd=ff+['-i',p,'-map','0:v:0','-map','0:a:0','-vf','blackdetect=d=0.04:pix_th=0.025:pic_th=0.99,freezedetect=n=-60dB:d=0.6','-af','silencedetect=noise=-45dB:d=1.5,ebur128=peak=true','-fps_mode','passthrough','-progress','pipe:1','-f','null','-']
    r=sp.run(cmd,capture_output=True,stdin=sp.DEVNULL,timeout=90)
    log=r.stderr.decode(errors='replace');progress=r.stdout.decode()
    写(d/'完整解码.log',log+'\n'+progress)
    需(r.returncode==0 and 'progress=end' in progress and int(re.findall(r'^frame=(\d+)',progress,re.M)[-1])==n and re.findall(r'^drop_frames=(\d+)',progress,re.M)[-1]=='0','全片解码')
    lufs=float(re.findall(r'I:\s+(-?[\d.]+) LUFS',log)[-1]); peak=float(re.findall(r'Peak:\s+(-?[\d.]+) dBFS',log)[-1])
    alerts={k:log.count(k+':') for k in ('black_start','freeze_start','silence_start')}
    需(not any(alerts.values()) and -19<=lufs<=-15 and peak<=-1,'黑、冻、静音或响度')
    return dict(画幅='1920×1080',帧率=24,帧数=n,解码退出码=r.returncode,声画时差秒=0,视频秒=v['duration'],音频秒=a['duration'],容器秒=j['format']['duration'],音频采样率=48000,音频帧数=len(音频),有效样本=n*2000,AAC尾部额外样本=cursor-n*2000,响度LUFS=lufs,真峰dBTP=peak,事件=alerts)
def 校字幕(text,axis):
    def ms(t):
        h,m,s,z=map(int,re.split('[:,]',t))
        return ((h*60+m)*60+s)*1000+z
    cues=text.strip().split('\n\n');dev=[];prev=0
    需(len(cues)==len(axis)==6,'条数')
    for i,(line,scene) in enumerate(zip(cues,axis),1):
        m=re.fullmatch(r'(\d+)\n(\d\d:\d\d:\d\d,\d\d\d) --> (\d\d:\d\d:\d\d,\d\d\d)\n([^\n]+)',line)
        需(m and m[1]==str(i) and m[4]==scene['字幕'],'字幕文字')
        t,u=ms(m[2]),ms(m[3]);s=scene['首帧']
        需(t==prev and u>t,'时码不连续')
        dev.extend([abs(t-F(s*1000,24)),abs(u-F((s+scene['帧数'])*1000,24))])
        prev=u
    需(max(dev)<=F(1,2),'时码漂移')
    return round(float(max(dev)),6)
def 波(f):
    x=调(ff+['-v','error','-i',f,'-map','0:a:0','-ac','1','-ar','48000','-f','f32le','-'])
    return np.frombuffer(x,'<f4')
def 有声(x,th):
    需(np.all(np.isfinite(x)),'非有限数')
    a=np.flatnonzero(np.abs(x)>th)
    需(len(a)>480,'疑似空声轨')
    return int(a[0]),len(x)-1-int(a[-1])
def 相关(a,b):
    def rms(x):return np.sqrt(np.square(x[:len(x)//480*480].reshape(-1,480)).mean(axis=1))
    x,y=rms(a),rms(b)
    m=float(np.corrcoef(x,y)[0,1])
    需(m>.97,'旁白不同步')
    return round(m,6)
def 声轨(b,axis,n):
    mp=波(b/'成片.mp4')
    with wave.open(str(b/'旁白.wav'),'rb') as f:
        需((f.getnchannels(),f.getsampwidth(),f.getframerate(),f.getnframes())==(1,2,48000,2000*n),'母带参数')
        wav=np.frombuffer(f.readframes(n*2000),'<i2').astype('f')/32768
    需(len(wav)<=len(mp)<len(wav)+1024,'解码长度')
    out=[]
    for i,s in enumerate(axis,1):
        a=s['首帧']*2000;end=a+s['帧数']*2000
        x=wav[a:end];y=mp[a:end];raw=波(b/f'原声{i}.aiff')
        lead,tail=有声(raw,.001)
        lo,hi=s['保留区间']
        需(len(raw)==s['原声采样数'] and 0<=lo<=lead and len(raw)-tail<=hi<=len(raw),'原声截断')
        tmp=np.zeros_like(x);offset=s['前留样本']-(lead-lo)
        需(offset>=0 and offset+hi-lo<=len(x) and len(x)-(offset+len(raw)-tail-lo)==s['尾留样本'],'母带拼接')
        tmp[offset:offset+hi-lo]=raw[lo:hi]
        ref=相关(tmp,x);ac=相关(x,y)
        pre,post=有声(y,.004)
        需(pre>=2400 and post>=(19200 if i==6 else 9600),'越界或尾音空间不足')
        out.append(dict(镜=i,原声至母带=ref,母带至成片=ac,头部毫秒=round(pre/48,2),尾部毫秒=round(post/48,2)))
    return out
def 字形(s):
    im=Image.new('L',(1920,104));dr=ImageDraw.Draw(im)
    font=ImageFont.truetype('/System/Library/Fonts/Hiragino Sans GB.ttc',48,index=2)
    a,b,c,d=dr.textbbox((0,0),s,font=font)
    dr.text((round(960-(c-a)/2)-a,round(53-(d-b)/2)-b),s,font=font,fill=245)
    return np.asarray(im.resize((960,52),Image.Resampling.BOX))>125
def 图像(p,axis,d):
    cmd=ff+['-v','error','-i',p,'-an','-vf','scale=960:540:flags=area,format=gray','-fps_mode','passthrough','-threads','1','-f','rawvideo','-']
    means=[];detail=[];mask=[字形(s['字幕']) for s in axis]
    with (d/'逐帧解码.log').open('xb') as log, sp.Popen(cmd,stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=log) as proc:
        try:
            for i,s in enumerate(axis):
                moves=[];sim=[];other=[];prev=None
                for j in range(s['帧数']):
                    buf=proc.stdout.read(960*540)
                    需(len(buf)==960*540,'缺帧')
                    v=np.frombuffer(buf,np.uint8).reshape(540,960);means.append(float(v.mean()))
                    需(float((v<12).mean())<.985,'疑似黑帧')
                    main=v[100:402:2,50:910:2].astype('i2')
                    if prev is not None:moves.append(float(np.abs(main-prev).mean()))
                    prev=main
                    got=v[460:512,:]>125
                    def 比(m):return float(np.count_nonzero(got&m)/max(1,np.count_nonzero(got|m)))
                    sim.append(比(mask[i]))
                    if j==0 and i>0:other.append(比(mask[i-1]))
                    if j==s['帧数']-1 and i<5:other.append(比(mask[i+1]))
                detail.append(dict(镜=i+1,始=s['首帧'],帧=s['帧数'],字幕交并比最低=round(min(sim),5),边界邻字幕交并比最高=round(max(other),5),主体平均差=round(float(np.mean(moves)),5)))
            需(not proc.stdout.read(1) and proc.wait(timeout=10)==0,'多余帧或解码失败')
        finally:
            if proc.poll() is None:proc.kill()
    delta=np.diff(means)
    flash=(np.flatnonzero((np.abs(delta[:-1])>18)&(np.abs(delta[1:])>18)&(delta[:-1]*delta[1:]<0))+1).tolist()
    写(d/'逐镜测量.json',dict(画面=detail,闪帧=flash))
    需(not flash and all(x['字幕交并比最低']>.90 and x['边界邻字幕交并比最高']<.65 and x['主体平均差']>.045 for x in detail),'字幕、运动或突闪异常')
    return detail
