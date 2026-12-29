"""从实际编码文件做解码、像素与波形复查。所有帧号从零开始。"""
from 演示 import *
from 质检 import 音值,对齐,字幕核查
from fractions import Fraction
import shutil
def 探(p,*args):
    return json.loads(调用(['/opt/homebrew/bin/ffprobe','-v','error','-threads','1',*args,'-of','json',p],120))
def 查验():
    d=sorted((根/'成片').glob('第*次'))[-1]
    p=d/'成片.mp4'
    a=读(d/'制作.json')
    需(a['摘要']==指纹(p),'输出摘要变化')
    q=d/datetime.now().strftime('核验%H%M%S')
    q.mkdir()
    print(时间(),q)
    probe=探(p,'-count_frames','-show_streams','-show_format')
    存(q/'媒体参数.json',probe)
    v,s=probe['streams']
    结果={}
    def 检(名,条件):
        结果[名]=bool(条件)
        print('通过' if 条件 else '未通过',名)
    检('画幅与帧率',(v['width'],v['height'])==(1920,1080) and Fraction(v['avg_frame_rate'])==Fraction(v['r_frame_rate'])==24)
    检('编码色彩与音频',v['codec_name']=='h264' and v['pix_fmt']=='yuv420p' and v['color_space']=='bt709' and v['color_range']=='tv' and s['codec_name']=='aac' and s['sample_rate']=='48000' and s['channels']==1)
    secs=[float(x['duration']) for x in [v,s,probe['format']]]
    检('声画与时长',60<=min(secs)<=max(secs)<=75 and max(abs(x-总/24) for x in secs)<.042 and abs(secs[0]-secs[1])<.042)
    base=转码+['-i',p]
    调用(base+['-map','0:v:0','-map','0:a:0','-vf','blackdetect=d=0.08:pic_th=0.98:pix_th=0.028,freezedetect=n=-60dB:d=1',
        '-af','silencedetect=noise=-48dB:d=0.8,ebur128=peak=true','-f','null','-'],150,q/'完整解码.log')
    stats=音值((q/'完整解码.log').read_text(errors='replace'))
    print(stats)
    检('综合响度',stats['综合响度LUFS'] is not None and -19<=stats['综合响度LUFS']<=-15)
    检('真峰',stats['真峰dBTP'] is not None and stats['真峰dBTP']<=-1)
    检('旁白无长静音',max(stats['静音秒'],default=0)<1.5)
    frames=探(p,'-select_streams','v:0','-show_frames','-show_entries','frame=pts_time')['frames']
    pts=max(abs(float(row['pts_time'])-i/24) for i,row in enumerate(frames))
    检('逐帧时间戳',len(frames)==总 and pts<.000002)
    txt=(d/'字幕.srt').read_text()
    subs=探(d/'字幕.srt','-show_packets','-show_entries','packet=pts_time,duration_time')['packets']
    off=max(max(abs(float(c['pts_time'])-z['首帧']/24),abs(float(c['pts_time'])+float(c['duration_time'])-(z['首帧']+z['帧数'])/24)) for c,z in zip(subs,轴,strict=True))
    检('字幕逐句及边界',字幕核查(txt,轴,总) and len(subs)==len(轴)==19 and off<.000501)
    vid=np.frombuffer(调用(base+['-v','error','-an','-vf','scale=320:180:flags=area,format=gray','-threads','1','-f','rawvideo','-'],130),'u1').reshape(-1,180,320)
    检('完整解码计数',int(v['nb_read_frames'])==总==len(vid))
    dark=np.flatnonzero((vid<11).mean(axis=(1,2))>.985).tolist()
    检('无黑帧及黑场',not dark and stats['黑场次数']==0)
    changes=np.diff(vid.mean(axis=(1,2)))
    检('无疑似突闪',not np.any((abs(changes[1:])>25)&(changes[1:]*changes[:-1]<0)&(abs(changes[:-1])>25)))
    pcm=np.frombuffer(调用(base+['-v','error','-vn','-ar','48000','-ac','1','-f','f32le','-']),'<f4')
    with wave.open(str(根/'音轨/旁白.wav'),'rb') as w:
        orig=np.frombuffer(w.readframes(w.getnframes()),'<i2').astype('f')/32768
    检('音轨实解采样长度',len(orig)==2000*总 and abs(len(pcm)-len(orig))<=2048)
    检('无冻结',stats['冻结次数']==0)
    samples=[]
    for z in 轴:
        l=z['首帧']
        r=l+z['帧数']
        part=vid[l:r]
        m=Image.new('RGB',(1920,1080))
        文(m,960,978,z['字幕'],49,白,'粗','中',1662,3)
        bbox=m.getbbox()
        ref=np.asarray(m.convert('L').resize((320,180),Image.Resampling.BOX),dtype='f')[155:171].reshape(-1)
        pix=np.maximum(part[:,155:171].reshape(len(part),-1).astype('f')-10,0)
        匹配=(pix*ref).sum(axis=1)/(np.sqrt((pix*pix).sum(axis=1)*(ref*ref).sum())+1e-5)
        motion=abs(np.diff(part[:,20:150].astype('i2'),axis=0)).mean(axis=(1,2))
        a1,b1=orig[l*2000:r*2000],pcm[l*2000:r*2000]
        voice=np.flatnonzero(abs(b1)>.004)
        samples.append({'序':z['序'],'字幕':z['字幕'],'字幕框':list(bbox),'首帧':l,'末帧':r-1,'最低字幕匹配':round(float(匹配.min()),5),
          '主体平均帧差':round(float(motion.mean()),6),'相邻完全相同帧数':int((motion==0).sum()),'包络相关':round(对齐(a1,b1),6),
          '头留秒':round(float(voice[0])/48000,4),'尾留秒':round(float(len(b1)-voice[-1]-1)/48000,4)})
    检('分句声画对齐',all(x['包络相关']>.85 and x['头留秒']>.04 and x['尾留秒']>.15 for x in samples))
    检('每帧字幕字形',all(x['最低字幕匹配']>.91 for x in samples))
    检('字幕安全边界',all(x['字幕框'][0]>=90 and x['字幕框'][2]<=1830 and x['字幕框'][1]>935 and x['字幕框'][3]<=1028 for x in samples))
    检('各句均有主体运动',all(x['主体平均帧差']>.013 and x['相邻完全相同帧数']<6 for x in samples))
    st=读(d/'轨道逐帧.json')
    sub=[i for i in st if 418<=i['帧']<=991]
    检('共用单调时钟',len(sub)==574 and sub[0]['地球日']==0 and sub[-1]['地球日']==M and all(y['地球日']>x['地球日'] for x,y in zip(sub,sub[1:])) and all(abs(i['金星圈']*V-i['火星圈']*M)<1e-9 for i in sub))
    hits=[b['帧'] for a0,b in zip(sub,sub[1:]) if b['亮格']>a0['亮格']]
    检('三次过线及余数',hits==[595,724,816] and all(abs(st[f-368]['地球日']-V*i)<1e-8 for i,f in enumerate(hits,1)) and 3<M/V<4 and round(M-3*V)==13)
    actual=[]
    for f in range(418,906):
        区=vid[f,66:79]
        lit=[float(区[:,round((1145+j*184+15)/6):round((1145+j*184+44)/6)].mean()) for j in range(3)]
        actual.append(sum(u>140 for u in lit))
    检('实片逐帧亮格',actual==[sum(f>=k for k in hits) for f in range(418,906)])
    print('核验关键帧',时间())
    pic=sorted(set([0,20,125,216,340,418,508,594,595,631,723,724,815,816,878,925,991,1009,1132,1233,1329,1400,1460,1596,1710,1746]+[z['首帧']+z['帧数']//2 for z in 轴]))
    选="select='"+'+'.join('eq(n,'+str(f)+')' for f in pic)+"',format=rgb24"
    cmd=base+['-v','error','-an','-vf',选,'-fps_mode','passthrough','-threads','1','-f','rawvideo','-']
    gallery=[0,216,418,595,724,816,925,991,1132,1233,1329,1460,1596,1710,1746]
    m=Image.new('RGB',(3*640,5*360))
    periods=[(594,595),(723,724),(815,816)]
    xcheck=Image.new('RGB',(1200,3*212))
    crops=[]
    with subprocess.Popen(cmd,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL) as pr:
        for f in pic:
            data=pr.stdout.read(1920*1080*3)
            需(len(data)==1920*1080*3,'抽帧不足')
            im=Image.frombytes('RGB',(1920,1080),data)
            if f in gallery:
                k=gallery.index(f)
                m.paste(im.resize((640,360),Image.Resampling.LANCZOS),(640*(k%3),360*(k//3)))
            if f in [418,595,724,816,925,991,1132,1233,1329,1460,1596]:
                im.save(q/f'实片帧{f}.png',compress_level=2)
            if f in (1132,1233,1329):
                crops.append(im.crop((395,707,1525,818)) if f!=1329 else im.crop((80,198,1210,309)))
            for k,pair in enumerate(periods):
                if f in pair:xcheck.paste(im.crop((1100,306,1700,518)),(pair.index(f)*600,k*212))
        需(pr.wait(timeout=15)==0,'解码选帧失败')
    m.save(q/'十五帧总览.jpg',quality=95)
    xcheck.save(q/'三次亮格对照.png')
    arithmetic=Image.new('RGB',(1130,333))
    for i,c in enumerate(crops):arithmetic.paste(c,(0,i*111))
    arithmetic.save(q/'实片算式.png')
    minus=np.asarray(Image.open(q/'实片帧1233.png').convert('L'))[715:776,732:800]
    rows,cols=np.where(minus>170)
    检('第1233帧手绘减号',len(rows)>300 and np.ptp(rows)<=9 and np.ptp(cols)>=46)
    检('旧件只读检查',all((库/k).stat().st_mtime_ns==v[1] and (库/k).stat().st_size==v[2] and 指纹(库/k)==v[0] for k,v in 算['核验文件'].items()))
    out={'通过':all(结果.values()),'检查':结果,'视频音频容器秒':secs,'总帧':总,'音频采样数':len(pcm),'黑帧':dark,'滤镜':stats,
      '视频时间戳最大偏差秒':pts,'字幕最大边界偏差秒':off,'实际点亮帧':[f+418 for f in range(1,len(actual)) if actual[f]>actual[f-1]],
      '分句':samples,'抽帧':pic,'成片摘要':指纹(p),'完成时间':时间(),'范围':'本题编导定制，无自动泛化或真人听审评分结论'}
    存(q/'质检.json',out)
    print(时间(),结果)
    需(out['通过'],'存在未通过项，核查质检.json')

