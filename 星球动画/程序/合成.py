"""按 48 kHz 原声长度装配，24 帧一秒。逐帧向单个编码器供帧。"""
import json,math,os,subprocess,time,wave
from pathlib import Path
import numpy as np
from 画面 import 镜头组
from 核对 import 需,读数,写

转码=['/opt/homebrew/bin/ffmpeg','-hide_banner','-nostdin','-nostats','-xerror',
    '-filter_threads','1','-filter_complex_threads','1','-threads','1']
def 调用(args,sec=40,log=None):
    r=subprocess.run(list(map(str,args)),capture_output=True,stdin=subprocess.DEVNULL,timeout=sec)
    if log is not None:log.write_bytes(r.stderr)
    if r.returncode:raise RuntimeError(Path(args[0]).name+' 失败 '+r.stderr.decode(errors='replace')[-520:])
    return r.stdout

def 时码(f):
    t=round(f*1000/24)
    return f'{t//3600000:02}:{t//60000%60:02}:{t//1000%60:02},{t%1000:03}'

def 字幕(轴):
    return '\n\n'.join(f"{i+1}\n{时码(p['首帧'])} --> {时码(p['首帧']+p['帧数'])}\n{p['字幕']}" for i,p in enumerate(轴))+'\n'

def 配音(s,d):
    轴=[]
    段=[]
    首=0
    for i,j in enumerate(s['镜头']):
        p=d/f'原声{i+1}.aiff'
        句=读数(j['口播'])
        需(0<len(句)<=55 and not 句.startswith('-'),'读法过长或不合规')
        调用(['/usr/bin/say','-v','Tingting','-r','192','-o',p,句],20)
        a=np.frombuffer(调用(转码+['-v','error','-i',p,'-ac','1','-ar','48000','-f','f32le','-']),'<f4')
        有声=np.flatnonzero(abs(a)>.001)
        需(len(有声)>500 and len(a)<48000*16 and np.isfinite(a).all(),'空旁白、坏音频或单句过长')
        # 仅压缩两端冗余静默，保留原声文件和尾音，不使用视频长度截断音频。
        start=max(0,int(有声[0])-2400)
        stop=min(len(a),int(有声[-1])+4801)
        b=a[start:stop]
        lead=6000
        length=math.ceil((lead+len(b))/2000)+(11 if i+1==len(s['镜头']) else 6)
        count=max(length,math.ceil(len(j['字幕'])*24/8),60)
        需(首+count<=1728,"超过 72 秒制作预算")
        pad=np.zeros(count*2000,np.float32)
        pad[lead:lead+len(b)]=b*(.73/max(.12,float(abs(b).max())))
        尾=count*2000-(lead+int(有声[-1])-start+1)
        段.append(pad)
        轴.append(dict(序=i+1,首帧=首,帧数=count,构图=j['构图'],口播=j['口播'],实读文本=句,字幕=j['字幕'],
                     前留样本=lead+int(有声[0])-start,尾留样本=尾,原声采样数=len(a),保留区间=[start,stop]))
        print('配音',i+1,j['构图'],count,'帧，尾留',round(尾/48),'毫秒',flush=True)
        首+=count
    with wave.open(str(d/'旁白.wav'),'wb') as f:
        f.setparams((1,2,48000,0,'NONE','not compressed'))
        f.writeframes((np.concatenate(段)*32767).round().astype('<i2').tobytes())
    (d/'字幕.srt').write_text(字幕(轴),encoding='utf8')
    写(d/'时间轴.json',{'镜头':轴,'总帧':首,'帧率':24,'声线':'Tingting','语速':192,'音乐':None,'采样率':48000})
    return 轴,首

def 渲染(s,d,轴):
    场=镜头组(s)
    样本数=sum(x['帧数'] for x in 轴)*2000
    需(轴[-1]['尾留样本']>=22000,'末镜尾音缓冲不足')
    cmd=转码+['-n','-f','rawvideo','-pixel_format','rgb24','-video_size','1920x1080','-framerate','24',
        '-i','pipe:0','-i',d/'旁白.wav','-map','0:v:0','-map','1:a:0','-vf',
        'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p',
        '-c:v','libx264','-crf','17','-preset','veryfast','-threads:v','2','-x264-params','lookahead-threads=1',
        '-g','48','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
        '-af',f'loudnorm=I=-17:TP=-2:LRA=9:print_format=summary,aresample=48000,apad=whole_len={样本数},atrim=end_sample={样本数},asetpts=N/SR/TB',
        '-c:a','aac','-threads:a','1','-ar','48000','-b:a','160k','-movflags','+faststart',d/'成片.mp4']
    with (d/'编码.log').open('xb') as err:
        p=subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=err)
        try:
            for i,z in enumerate(轴):
                t=time.monotonic()
                n=z['帧数']
                for f in range(n):
                    frame=场.画(i,f,n)
                    p.stdin.write(frame.tobytes())
                print('完成镜头',i+1,z['构图'],n,'帧，用时',round(time.monotonic()-t,2),'秒',flush=True)
            p.stdin.close()
            需(p.wait(timeout=45)==0,'编码失败，见编码.log')
        finally:
            if p.poll() is None:
                p.kill()
                p.wait()

