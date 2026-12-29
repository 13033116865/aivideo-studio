import io
from 核权 import *
from PIL import ImageStat
def 取源(ctx):
    return {k:规(ctx['输入区']/n,ctx['输入区']) for k,n in ctx['审定']['配置']['文件'].items()}
def 总导演(s,d,c):
    a=c['审定']
    需(s['输入']['清单SHA256']==a['清单SHA256'],'清单版本改变')
    return {'主题':a['配置']['主题'],'用途':私用,'性质':a['配置']['性质'],'布局':a['布局'],'总帧':a['总帧'],'清单SHA256':a['清单SHA256']}
def 研究员(s,d,c):
    a=核验(c['输入区'],c['路径'],s['选题']['主题'],c['演练'])
    需(a==c['审定'],'核权或时码变化')
    return {'授权编号':a['授权']['授权编号'],'来源':a['授权']['文件指纹'],'时码依据':'授权本地 SRT，未用 ASR','主题':s['选题']['主题'],'色检':a['色检'],'媒体':a['媒体']}
def 编剧(s,d,c):
    需(s['研究']['主题']==s['选题']['主题'],'主题不符')
    return {'主题':s['选题']['主题'],'镜头':c['审定']['镜头'],'来源':s['研究']['来源']['字幕']}
def 分镜导演(s,d,c):
    需(s['脚本']['来源']==s['研究']['来源']['字幕'],'字幕来源错误')
    return {**s['脚本'],'总帧':sum(m['帧数'] for m in s['脚本']['镜头']),'布局':c['审定']['布局'],'演练':c['演练']}
def 视觉设计师(s,d,c):
    box=s['分镜']['布局']
    遮挡(box)
    return {'安全区':box,'字幕字号':53,'重点色':'#ffcd73','字幕规则':'主讲画面底缘外，单行实测溢出即停'}
def 素材管理(s,d,c):
    a=c['审定'];cfg=a['配置']
    需(all(指纹(f)==a['授权']['文件指纹'][k] for k,f in 取源(c).items()),'素材被替换')
    return {'色键':cfg['背景'],'讲师位置':cfg['位置'],'音轨':cfg['音轨'],'增益分贝':cfg['增益分贝'],'摘要':a['授权']['文件指纹'],'音乐':None,'发布':False,'外发':False}
def 动画设计师(s,d,c):
    需(s['视觉']['安全区']==s['分镜']['布局'],'版面冲突')
    return {**s['分镜'],'色键':s['素材']['色键'],'帧率':24}
def 音频导演(s,d,c):
    a=s['素材'];src=取源(c);N=c['审定']['总帧']*2000
    active={'主讲':['主讲'],'旁白':['旁白'],'混合':['主讲','旁白']}[a['音轨']]
    args=ff.copy();filters=[]
    for i,k in enumerate(active):
        file=src['讲解' if k=='主讲' else k]
        args+=片源(file)
        filters.append(f"[{i}:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=mono,asetpts=N/SR/TB,volume={a['增益分贝'][k]}dB[p{i}]")
    join=''.join(f'[p{i}]' for i in range(len(active)))
    filters.append(join+f'amix=inputs={len(active)}:duration=longest:normalize=0,apad=whole_len={N},atrim=end_sample={N},asetpts=N/SR/TB[mix]')
    执行(args+['-filter_complex',';'.join(filters),'-map','[mix]','-ar','48000','-c:a','pcm_f32le',d/'旁白.wav'])
    x=np.frombuffer(执行(ff+片源(d/'旁白.wav')+['-f','f32le','-']),dtype='<f4')
    需(len(x)==N and np.isfinite(x).all() and abs(x).max()>.01,'配音缺失或采样数不符')
    return {'激活':active,'增益分贝':a['增益分贝'],'音乐':None,'采样数':N,'混合前母带峰值':float(np.abs(x).max()),'文件摘要':指纹(d/'旁白.wav')}
def 画中画参数(a):
    m=next(x for x in a['镜头'] if x['补镜'])
    start=m['首帧'];end=start+m['帧数']
    x,y,w,h=a['布局']['讲师'];bx,by,bw,bh=a['布局']['主画面']
    green=a['色键']=='绿幕'
    def 适配(i,w,h,out,isgreen=False):
        key=',format=rgba,colorkey=0x00ff00:0.25:0.16,despill=green:mix=0.6' if isgreen else ''
        pad='' if isgreen else f',pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:0x112937'
        return f'[{i}:v]setpts=PTS-STARTPTS,fps=24,scale={w}:{h}:force_original_aspect_ratio=decrease:force_divisible_by=2,setsar=1{pad}{key}[{out}]'
    lines=['[0:v]setpts=PTS-STARTPTS,fps=24[base]']
    back='base'
    if not a['演练']:
        lines.extend([适配(3,bw,bh,'main'),f'[base][main]overlay=x={bx}:y={by}:shortest=1[under]'])
        back='under'
    lines.extend([适配(2,bw,bh,'cut'),f'[cut]trim=end_frame={end-start},setpts=PTS-STARTPTS+{start}/24/TB[broll]',
        f"[{back}][broll]overlay=x={bx}:y={by}:eof_action=pass:repeatlast=0:enable='between(n,{start},{end-1})'[screen]",
        适配(1,w,h,'host',green),
        f'[screen][host]overlay=x={x}+({w}-w)/2:y={y}+{h}-h:shortest=1,format=yuv420p[out]'])
    return ';'.join(lines)
def 合成(a,src,master,d,output):
    filters=画中画参数(a)
    (d/'合成滤镜.txt').write_text(filters)
    cmd=ff+片源(d/'主版.mp4')+片源(src['讲解'])+片源(src['补镜'])
    if not a['演练']:cmd+=片源(src['主画面'])
    n=a['总帧']*2000
    cmd+=片源(master)+['-filter_complex',filters,'-map','[out]','-map',('3:a' if a['演练'] else '4:a'),
        '-af',f'loudnorm=I=-17:TP=-2:LRA=8,aresample=48000,apad=whole_len={n},atrim=end_sample={n},asetpts=N/SR/TB',
        '-c:v','libx264','-threads','2','-crf','16','-preset','veryfast','-pix_fmt','yuv420p','-c:a','aac','-b:a','160k','-ar','48000','-movie_timescale','24000',
        '-map_metadata','-1','-metadata','title='+a['主题']+('（内部演练，非真人）' if a['演练'] else '（本人私用）'),'-movflags','+faststart',output]
    执行(cmd,超时=170,日志=d/'合成.log')
def 视频剪辑师(s,d,c):
    a=s['动画'];src=取源(c)
    需(all(指纹(v)==s['素材']['摘要'][k] for k,v in src.items()),'剪辑前素材指纹不符')
    master=c['取件']('旁白','旁白.wav')
    需(指纹(master)==s['旁白']['文件摘要'],'音轨改变')
    写(d/'时间轴.json',a)
    # 浏览器只接收屏上文字和布局，绝不接收真实媒体文件或凭证。
    写(d/'画面参数.json',{k:a[k] for k in ['主题','镜头','布局','总帧','演练']})
    写(d/'字幕.json',[m['字幕'] for m in a['镜头']])
    导出字幕(a['镜头'],d/'字幕.srt')
    (d/'空素材').mkdir()
    执行(['node',根/'程序/画面/渲染.cjs',d],目录=d,超时=280,日志=d/'渲染.log')
    合成(a,src,master,d,d/'成片.mp4')
    return {'文件':'成片.mp4','总帧':a['总帧'],'时间轴':a['镜头'],'布局':a['布局'],'色键':a['色键'],'成片摘要':指纹(d/'成片.mp4'),'范围':私用,'音乐':None}

def 图帧(p,frame,goal=''):
    out=执行(ff+['-ss',str(frame/24)]+片源(p)+['-an','-frames:v','1']+(['-vf',goal] if goal else [])+['-vcodec','png','-f','image2pipe','-'])
    with Image.open(io.BytesIO(out)) as im:return im.convert('RGB')
def 对照图(a,b):
    需(a.size==b.size,'画面比例异常')
    return round(float(np.mean(ImageStat.Stat(ImageChops.difference(a,b)).mean)),4)
def 质量评估师(s,d,c):
    import io
    clip=s['剪辑'];ms=clip['时间轴'];N=clip['总帧']
    movie=c['取件']('剪辑','成片.mp4')
    master=c['取件']('旁白','旁白.wav')
    需(指纹(movie)==clip['成片摘要'] and 指纹(master)==s['旁白']['文件摘要'],'上游文件变化')
    q=检.分析(movie,master,d,ms,N)
    ok=q['检查']
    meta=读(d/'媒体参数.json');v,au=meta['streams']
    ok['采样数与画面一致']=Fraction(v['time_base'])*v['duration_ts']==Fraction(au['time_base'])*au['duration_ts']==Fraction(N,24) and s['旁白']['采样数']==2000*N
    stamp=json.loads(执行(['ffprobe','-v','error','-select_streams','v:0','-show_entries','frame=best_effort_timestamp','-of','json',movie]))['frames']
    ok['逐帧时间戳']=len(stamp)==N and all(Fraction(v['time_base'])*int(u['best_effort_timestamp'])==Fraction(i,24) for i,u in enumerate(stamp))
    ok['布局无重叠']=遮挡(clip['布局']) and clip['布局']==c['审定']['布局']
    ok['字幕逐条吻合']=ms==c['审定']['镜头'] and read_sub(c['取件']('剪辑','字幕.srt'),c)==ms
    x,y,w,h=clip['布局']['讲师'];bx,by,bw,bh=clip['布局']['主画面']
    zone=np.frombuffer(执行(ff+片源(movie)+['-an','-vf',f'crop={w}:{h}:{x}:{y},scale=120:160:flags=area,format=rgb24','-f','rawvideo','-']),np.uint8).reshape(-1,160,120,3)
    motion=np.abs(np.diff(zone.astype(np.int16),axis=0)).mean(axis=(1,2,3))
    green=((zone[...,1]>165)&(zone[...,0]<85)&(zone[...,2]<85)).mean(axis=(1,2))
    q['人物检查']={'窗口逐帧平均变化':round(float(motion.mean()),4),'最大残余绿占比':round(float(green.max()),5)}
    ok['讲师窗口有运动']=float(motion.mean())>.08
    ok['绿幕去除或原背景']=clip['色键']=='原背景' or float(green.max())<.015
    m=next(z for z in ms if z['补镜']);l=m['首帧'];r=l+m['帧数']
    src=取源(c);bg=c['取件']('剪辑','主版.mp4') if c['演练'] else src['主画面']
    fit=f'scale={bw}:{bh}:force_original_aspect_ratio=decrease:force_divisible_by=2,pad={bw}:{bh}:(ow-iw)/2:(oh-ih)/2:0x112937'
    err=[]
    for f in [l-1,l,(l+r)//2,r-1,r]:
        shown=图帧(movie,f).crop((bx,by,bx+bw,by+bh))
        if l<=f<r:target=图帧(src['补镜'],f-l,fit)
        elif c['演练']:target=图帧(bg,f).crop((bx,by,bx+bw,by+bh))
        else:target=图帧(bg,f,fit)
        err.append({'帧':f,'应显示':'补镜' if l<=f<r else '主画面','色差均值':对照图(shown,target)})
    q['补镜边界']=err
    ok['补镜进出与还原']=all(v['色差均值']<10 for v in err)
    board=Image.new('RGB',(1280,360*((len(ms)+1)//2)),'#112937')
    detail=[]
    for i,it in enumerate(q['抽帧']):
        with Image.open(d/it['截图']) as im:
            board.paste(im.resize((640,360)),(640*(i%2),360*(i//2)))
            region=np.array(im.convert('RGB').crop((108,904,1812,1008)),dtype=int)
            focus=(region[...,0]>205)&(region[...,1]>120)&(region[...,2]<175)
            detail.append(int(focus.sum()))
    board.save(d/'分镜总览.jpg',quality=94)
    ok['每镜重点字色']=len(detail)==len(ms) and min(detail)>150
    q['重点像素']=detail
    q['通过']=all(ok.values())
    return q
def read_sub(p,c):
    a=c['审定']['配置']
    return 字幕表(p,a['重点'],a['补镜序号'])[0]
def 复盘(s,d,c):
    q=s['质检']
    return {'技术通过':q['通过'],'需复查':[k for k,v in q['检查'].items() if not v],
        '待人工':['声画语义、口型、发音、字幕可读性','边缘溢色、讲师手势和焦点','实拍肖像、声音及授权真实性'],
        '候选经验':'复抽补镜前一帧、首中末帧及退场第一帧。遇见变帧率素材另做对照。','人工评分':None,'更新稳定技能':False}
