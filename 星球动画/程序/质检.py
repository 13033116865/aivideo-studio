"""解码成片后检查实际像素、音轨、时码和响度，抽帧供逐镜目视复核。"""
from fractions import Fraction
import math,re,json,wave
import numpy as np
from PIL import Image
from 合成 import 调用,转码
from 核对 import 需,写
from 画面 import 文,白

def 字幕核查(s,轴,总):
    def 时间(t):
        h,m,q,ms=map(int,re.split('[:,]',t))
        return ((h*60+m)*60+q)*1000+ms
    cues=s.rstrip('\n').split('\n\n')
    if len(cues)!=len(轴) or not 轴:return False
    last=0
    for i,(c,z) in enumerate(zip(cues,轴),1):
        m=re.fullmatch(r'(\d+)\n(\d\d:\d\d:\d\d,\d{3}) --> (\d\d:\d\d:\d\d,\d{3})\n([^\n]+)',c)
        if not m or m[1]!=str(i) or m[4]!=z['字幕']:return False
        a,b=时间(m[2]),时间(m[3])
        if a!=last or b<=a or abs(a-z['首帧']*1000/24)>.51 or abs(b-(z['首帧']+z['帧数'])*1000/24)>.51:return False
        last=b
    return last==round(总*1000/24)

def 音值(log):
    def 值(p):
        a=re.findall(p,log)
        return float(a[-1]) if a and 'inf' not in a[-1] else None
    return {'综合响度LUFS':值(r'I:\s+(-?[\d.]+) LUFS'),'真峰dBTP':值(r'Peak:\s+(-?[\d.]+) dBFS'),
            '静音秒':list(map(float,re.findall(r'silence_duration: ([0-9.]+)',log))),
            '黑场次数':log.count('black_start:'),'冻结次数':log.count('freeze_start:')}

def 包络(a):
    b=a[:len(a)//960*960].reshape(-1,960)
    return np.sqrt((b*b).mean(axis=1))
def 对齐(a,b):
    x,y=包络(a),包络(b)
    n=min(len(x),len(y))
    return float(np.corrcoef(x[:n],y[:n])[0,1]) if n>2 and x.std() and y.std() else 0.

def 检查(d,轴,总):
    p=d/'成片.mp4'
    probe=json.loads(调用(['/opt/homebrew/bin/ffprobe','-v','error','-threads','1','-count_frames','-show_format','-show_streams','-of','json',p],90))
    写(d/'媒体参数.json',probe)
    streams=probe['streams']
    需(len(streams)==2 and [z["codec_type"] for z in streams]==['video','audio'],'缺轨或意外的媒体轨')
    v,a=streams
    tv,ta,tf=[float(t['duration']) for t in (v,a,probe['format'])]
    base=转码+['-i',p]
    # 逐帧完整解码，保留独立滤镜与原始日志。灰度采样在内存里按镜逐段比对。
    调用(base+['-map','0:v:0','-map','0:a:0',
        '-vf','blackdetect=d=0.08:pic_th=0.98:pix_th=0.028,freezedetect=n=-60dB:d=1.0',
        '-af','silencedetect=noise=-48dB:d=0.8,ebur128=peak=true','-f','null','-'],120,d/'完整解码.log')
    音=音值((d/'完整解码.log').read_text(errors='replace'))
    画=np.frombuffer(调用(base+['-v','error','-an','-vf','scale=320:180:flags=area,format=gray','-threads','1','-f','rawvideo','-'],100),np.uint8).reshape(-1,180,320)
    轨=np.frombuffer(调用(base+['-v','error','-vn','-ac','1','-ar','48000','-f','f32le','-']),'<f4')
    with wave.open(str(d/'旁白.wav'),'rb') as f:
        需(f.getnchannels()==1 and f.getframerate()==48000 and f.getsampwidth()==2,'原旁白格式不符')
        原=np.frombuffer(f.readframes(f.getnframes()),'<i2').astype('f')/32768
    亮度=画.mean(axis=(1,2))
    闪=np.diff(亮度)
    闪帧=(np.flatnonzero((abs(闪[1:])>25)&(闪[1:]*闪[:-1]<0)&(abs(闪[:-1])>25))+1).tolist()
    黑帧=np.flatnonzero((画<11).mean(axis=(1,2))>.985).tolist()
    细节=[]
    样张=Image.new('RGB',(1440,405*math.ceil(len(轴)/2)))
    for i,z in enumerate(轴):
        l=z['首帧']
        r=l+z['帧数']
        part=画[l:r]
        需(len(part)>1,'视频未覆盖字幕')
        动=float(abs(np.diff(part[:,35:134].astype('i2'),axis=0)).mean())
        # 用同字体生成预期字形，和每个已压缩视频帧底部亮度向量作余弦相似度检测。
        参考=Image.new('RGB',(1920,1080))
        文(参考,960,973,z['字幕'],48,白,'粗','中',1660,3)
        ref=np.asarray(参考.convert('L').resize((320,180),Image.Resampling.BOX),dtype='f')[154:170].reshape(-1)
        pixels=np.maximum(part[:,154:170].reshape(len(part),-1).astype('f')-10,0)
        匹配=(pixels*ref).sum(axis=1)/(np.sqrt((pixels*pixels).sum(axis=1)*(ref*ref).sum())+1e-5)
        x,y=原[l*2000:r*2000],轨[l*2000:r*2000]
        非静音=np.flatnonzero(abs(y)>.004)
        尾秒=(len(y)-int(非静音[-1])-1)/48000 if len(非静音) else 0
        m=l+z['帧数']//2
        img=d/f'抽帧{i+1}.png'
        调用(转码+['-v','error','-ss',str(m/24),'-i',p,'-an','-frames:v','1','-threads','1','-n',img])
        with Image.open(img) as t:
            样张.paste(t.resize((720,405),Image.Resampling.LANCZOS),(720*(i%2),405*(i//2)))
        细节.append({'构图':z['构图'],'抽帧':m,'文件':img.name,'帧数':len(part),'最低字幕相似度':round(float(匹配.min()),5),
                    '画面主体帧间平均亮度差':round(动,5),'包络相关':round(对齐(x,y),5),'尾部留白秒':round(尾秒,4)})
    样张.save(d/'逐镜检查.jpg',quality=94)
    for f,name in [(0,'首帧'),(总-1,'末帧')]:
        调用(转码+['-v','error','-ss',str(f/24),'-i',p,'-an','-frames:v','1','-threads','1','-n',d/(name+'.png')])
    项={
      '编码与采样':v['codec_name']=='h264' and v['pix_fmt']=='yuv420p' and a['codec_name']=='aac' and a['sample_rate']=='48000' and a['channels']==1,
      '画幅与帧率':(v['width'],v['height'])==(1920,1080) and Fraction(v['avg_frame_rate'])==Fraction(v['r_frame_rate'])==24,
      '解码帧数':len(画)==int(v['nb_read_frames'])==总,
      '声画时长':max(abs(t-总/24) for t in (tv,ta,tf))<.043 and abs(tv-ta)<.043 and abs(len(轨)-len(原))<=2048 and len(原)==总*2000,
      '黑场':not 黑帧 and 音['黑场次数']==0,
      '动态与冻结':音['冻结次数']==0 and all(z['画面主体帧间平均亮度差']>.045 for z in 细节),
      '突闪':not 闪帧,
      '字幕时码与文本':字幕核查((d/'字幕.srt').read_text(),轴,总),
      '逐帧字幕字形':all(z['最低字幕相似度']>.88 for z in 细节),
      '逐镜旁白包络':all(z['包络相关']>.85 for z in 细节),
      '口播尾留':all(z['尾部留白秒']>=.19 for z in 细节),
      '长静音':max(音['静音秒'],default=0)<1.65,
      '综合响度':音['综合响度LUFS'] is not None and -19<=音['综合响度LUFS']<=-15,
      '真峰':音['真峰dBTP'] is not None and 音['真峰dBTP']<=-1,
      '抽帧完整':len(细节)==len(轴)>0 and all((d/(a+'.png')).is_file() for a in ('首帧','末帧'))}
    q={'通过':all(项.values()),'检查':项,'解码帧数':len(画),'视频秒':tv,'音频秒':ta,'容器秒':tf,'声画差秒':round(abs(tv-ta),6),
       '音量及检测':音,'黑帧':黑帧[:30],'疑似闪帧':闪帧[:30],'逐镜检查':细节,'限制':'波形、亮度与时码为自动筛查，未替代人工听审或科学内容评审。'}
    写(d/'质检.json',q)
    print('技术检查',项,'时长',tv,'秒',音,flush=True)
    return q
