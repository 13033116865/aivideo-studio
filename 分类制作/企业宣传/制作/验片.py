from 画版 import *
from 声音 import 取波
from PIL import ImageChops

def 栅格(im):
    return np.asarray(im.convert('L').resize((im.width//2,im.height//2),Image.Resampling.BOX),dtype=np.uint8)

def 比对(帧,基,反=False):
    需(帧.shape==基.shape,'参照尺寸不符')
    前=基<160 if 反 else 基>140
    后=帧<160 if 反 else 帧>140
    并=(前|后).sum()
    需(并>70,'检测不到参照字形或图形')
    相交=float((前&后).sum()/并)
    # 独立检测局部字形。仅看整块均值会漏掉标点、单字或隐去标志。
    误差=np.abs(帧.astype('int16')-基)
    落差=float(误差.mean())
    h,w=基.shape
    h-=h%8;w-=w%8
    峰值=float(误差[:h,:w].reshape(h//8,8,w//8,8).mean(axis=(1,3)).max())
    return [相交,落差,峰值]

def 有效(值):
    return 值[0]>.90 and 值[1]<4 and 值[2]<32

def 逐帧(片,轴,包,d):
    # 960 × 540 灰度逐帧流，最多 1200 帧，一次只保留两帧。
    import subprocess,signal,time
    参考=栅格(落版(包['品牌'],根/包['素材'][0]['文件']))
    区域={'标志':(0,125,247,373),'名称':(125,205,0,620),'原文':(210,278,0,620)}
    参数=['ffmpeg','-nostdin','-v','error','-xerror','-threads','2','-i',片,'-an','-vf','scale=960:540:flags=area,format=gray','-f','rawvideo','-']
    统计=[];记录=[];最后=None
    with subprocess.Popen([str(q) for q in 参数],stdout=subprocess.PIPE,stdin=subprocess.DEVNULL,start_new_session=True) as p:
        try:
            for 镜 in 轴["镜头"]:
                样=栅格(字带(镜["文案"]))
                结果={"字幕":[]};变化=[];上帧=None
                if 镜["类型"]=='落版':结果.update({k:[] for k in 区域})
                for i in range(镜['帧数']):
                    raw=p.stdout.read(960*540)
                    需(len(raw)==960*540,'解码短帧')
                    灰=np.frombuffer(raw,np.uint8).reshape(540,960)
                    当前=灰[45:445:3,20:940:3].astype(np.int16)
                    if 上帧 is not None:变化.append(float(np.abs(当前-上帧).mean()))
                    上帧=当前
                    项={"帧":镜['首帧']+i,"字幕":比对(灰[461:505,76:884],样)}
                    if 镜["类型"]=='落版':
                        片尾区=灰[80:368,170:790]
                        for k,(y,v,x,u) in 区域.items():
                            项[k]=比对(片尾区[y:v,x:u],参考[y:v,x:u],True)
                    for k in 结果:结果[k].append(项[k])
                    记录.append(项)
                统计.append({"镜头":镜['类型'],"帧数":镜['帧数'],"平均运动":round(float(np.mean(变化)),4),
                           "有运动占比":round(float(np.mean(np.array(变化)>.06)),4),
                           "分区":{k:{"最低交并比":round(min(x[0] for x in v),4),"最高平均差":round(max(x[1] for x in v),3),
                                     "最高局部差":round(max(x[2] for x in v),3),"异常帧":[镜["首帧"]+j for j,x in enumerate(v) if not 有效(x)]}
                                   for k,v in 结果.items()}})
            需(not p.stdout.read(1) and p.wait(timeout=10)==0,'帧数或解码结果异常')
        finally:
            if p.poll() is None:
                os.killpg(p.pid,signal.SIGKILL)
                p.wait()
    写(d/'逐帧字形.json',记录)
    写(d/'分区复核.json',统计)
    return 统计

def 核片(s,d,c,研究):
    x=s["剪辑"];声=s["旁白"];包=研究['包']
    轴=x["时间轴"];校轴(轴,包)
    片=c['取件']("剪辑","成片.mp4");旁=c["取件"]("旁白","旁白.wav")
    需(指纹(片)==x['成片摘要'] and 研究==s['研究'],'文件或授权依据不符')
    r=检.分析(片,旁,d,轴['镜头'],轴['总帧'])
    统计=逐帧(片,轴,包,d)
    检查=r['检查']
    检查['字幕逐帧']=all(not m["分区"]["字幕"]['异常帧'] for m in 统计)
    检查['片尾标志及原文逐帧']=all(not 统计[-1]['分区'][k]['异常帧'] for k in ('标志','名称','原文'))
    检查['镜内运动']=all(m["平均运动"]>.09 and m['有运动占比']>.52 for m in 统计)
    检查['字幕原文与文件']=x["字幕"]==字幕表(轴) and x['时码文件']==字幕串(轴)
    检查['实测音轨对齐']=声["总帧"]==轴['总帧'] and 声["切点帧"]==[m["首帧"] for m in 轴["镜头"]]
    检查['核权原文及镜头']=all(轴[k]==v for k,v in 编排(包,声).items()) and x['纹理摘要']==摘要(轴['纹理'])
    检查['演练声明']=包["性质"]==轴['性质'] and not x["发布"] and x["费用"]==0
    r.update(通过=all(检查.values()),分镜检查=统计)
    执行(['ffmpeg','-v','error','-nostdin','-ss',str((轴['总帧']-1)/24),'-i',片,'-frames:v','1','-n',d/'末帧.png'])
    图=Image.new("RGB",(1440,405*((len(统计)+1)//2)),'#10262d')
    for i in range(len(统计)):
        with Image.open(d/f'抽帧{i+1}.png') as im:图.paste(im.resize((720,405),Image.Resampling.LANCZOS),(i%2*720,i//2*405))
    图.save(d/'分镜总览.jpg',quality=95)
    r['人工验收']='逐帧比对的是授权文本栅格与解码影像。需人工完整核听口播与节奏、核看分镜、复查权利和发布限制。'
    return r
