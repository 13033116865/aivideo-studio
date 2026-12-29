from 公共 import *
import sys,html,shutil
sys.path.append(str(稳定))
import 生产角色 as old
import 成片检查 as qc
from PIL import Image,ImageStat
from 策划 import 方案
from 解析 import 报告
from 取证 import 载入
from 解析 import 研读

chrome=稳定/'制作引擎/node_modules/.remotion/chrome-headless-shell/158.0.8127.2-remotion-v3/mac-arm64/chrome-headless-shell-mac-arm64/chrome-headless-shell'
def 字幕文本(seq):
    return '\n\n'.join(f"{i+1}\n{old.时间(z['startMs'])} --> {old.时间(z['endMs'])}\n{z['text']}" for i,z in enumerate(seq))+'\n'
def 实验(d,snap,s,r):
    folder=d/'素材';folder.mkdir()
    square=s['类型']=='方图'
    src=程序/('方图实验.py' if square else '路径实验.py')
    args=[sys.executable,'-IB',src]+([] if square else [snap/'资料.json'])
    raw=old.执行(args,目录=folder if square else d,超时=16).decode()
    需(len(raw.splitlines())==4 and max(map(len,raw.splitlines()))<=60,'实测输出过长')
    写(d/'标准输出.txt',raw)
    写(d/'复算脚本.txt',src.read_text())
    style='*{box-sizing:border-box}body{margin:0;padding:33px 66px;background:#112a35;color:#fdf2d8;font:43px/1.58 Menlo,monospace}header{font:600 28px Menlo;letter-spacing:3px;color:#68dac4;border-bottom:2px solid #31505a;padding-bottom:17px}pre{margin:20px 0 0;font:inherit}'
    size=min(44,int(2260/max(map(len,raw.splitlines()))))
    tag='PILLOW    /    PIXEL CHECK' if square else 'PYTHON    /    STATIC TRACE'
    写(d/'运行输出.html','<!doctype html><meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="default-src \'none\';style-src \'unsafe-inline\'"><title>本机标准输出</title><style>'+style+f'pre{{font-size:{size}px}}</style><header>'+tag+'　　 ·　　 STDOUT</header><pre>'+html.escape(raw.rstrip())+'</pre>')
    old.执行(['node',程序/'实截.cjs',chrome,d],目录=d,超时=40,日志=d/'实截.log')
    with Image.open(folder/'本机实截.png') as im:需(im.size==(1560,440) and ImageStat.Stat(im.convert('L')).stddev[0]>12,'实截为空')
    return {'脚本':src.name,'脚本摘要':摘要(src.read_bytes()),'标准输出摘要':摘要(raw.encode()),'素材':{p.name:摘要(p.read_bytes()) for p in sorted(folder.iterdir())},'类别':'本机无头浏览器实截标准输出页。非终端窗口、网站或相机实拍。其他画面为自编示意或实验像素结果。'}
def 拼图(imgs,p):
    out=Image.new('RGB',(1440,405*((len(imgs)+1)//2)),'#102935')
    for i,img in enumerate(imgs):
        with Image.open(img) as im:out.paste(im.convert('RGB').resize((720,405),Image.Resampling.LANCZOS),(720*(i%2),405*(i//2)))
    out.save(p,quality=94)
def 检验(d,t,report,c):
    res=qc.分析(d/'成片.mp4',d/'旁白.wav',t,c['镜头'],c['总帧'])
    拼图([t/x['截图'] for x in res['抽帧']],t/'分镜总览.jpg')
    proof=读(d/'实验依据.json')
    s=方案(report)
    checks=res['检查']
    checks['实截与全部素材']=all((d/'素材'/f).resolve()==d/'素材'/f and 摘要((d/'素材'/f).read_bytes())==v for f,v in proof['素材'].items()) and 摘要((d/'标准输出.txt').read_bytes())==proof['标准输出摘要']
    checks['脚本与来源']=s==读(d/'脚本.json') and report==读(d/'研究.json') and len(c['镜头'])==len(s['镜头']) and all(all(m[k]==a[k] for k in ('出处','口播','构图','标题')) and m['字幕']['text']==a['字幕'] for m,a in zip(c['镜头'],s['镜头']))
    checks['字幕文件']=(d/'字幕.srt').read_text()==字幕文本([x['字幕'] for x in c['镜头']])
    checks['版面测量']=读(d/'版面.json')['正常'] and '已完成' in (d/'渲染.log').read_text()
    res['通过']=all(checks.values())
    res['成片摘要']=摘要((d/'成片.mp4').read_bytes())
    写(t/'技术质检.json',res)
    print('技术检查',sum(checks.values()),'/',len(checks),res['媒体统计'],res['帧数'],'帧',flush=True)
    需(res['通过'],'技术退回 '+','.join(k for k,v in checks.items() if not v))
    return res
def 制作(r,snap,v,log):
    s=方案(r)
    需(v.秒数上限>=len(s['镜头'])*2,'低于每镜最低阅读预算')
    需(chrome.is_file() and shutil.disk_usage(根).free>2_000_000_000,'缺离线浏览器或可用空间不足')
    _,data=载入(r['仓库'],r['提交'],snap.name)
    需(研读(data,v.入口)==r,'研究记录变化')
    d=新建('作品',v.操作)
    写(log/'任务.json',{'作品':d.name,'快照':snap.name,'摘要':r['快照摘要'],'操作':v.操作,'入口':v.入口})
    写(d/'研究.json',r);写(d/'研读报告.md',报告(r));写(d/'脚本.json',s)
    写(d/'许可全文.txt',data['文件'][r['许可文件']]['文本'])
    proof=实验(d,snap,s,r)
    写(d/'实验依据.json',proof)
    print('输出页已截图',flush=True)
    voice=old.音频导演({'素材':{'发布':False},'脚本':{'句子':s['镜头']}},d,{'用途':'本人私用非商业评估','最大帧数':v.秒数上限*24})
    total=voice['总帧']
    print('旁白',voice['声线'],total,'帧',flush=True)
    seq=[dict(x,文案=x['字幕'])|y for x,y in zip(s['镜头'],voice['时码'],strict=True)]
    c={'总帧':total,'类型':s['类型'],'项目':r['仓库'],'提交':r['提交'][:10],'镜头':seq,'路径':r['路径'],'源行':s.get('源行'),'许可':r['许可'],'模块':len(r['模块']),'题目':s['标题'],'版本':r['元数据']['version'],'快照':snap.name,'入口':v.入口}
    写(d/'时间轴.json',c);subs=[x['字幕'] for x in seq]
    写(d/'字幕.json',subs);写(d/'字幕.srt',字幕文本(subs))
    print('单路渲染',v.操作,flush=True)
    old.执行(['node',程序/'渲染.cjs',d,v.操作,chrome],目录=d,超时=550,日志=d/'渲染.log')
    if v.操作=='预览':
        拼图([d/f'预览{i+1}.png' for i in range(len(seq))],d/'分镜总览.jpg')
        return
    封装(d,r,c,s,snap)

def 封装(d,r,c,s,snap):
    total=c['总帧']
    video=json.loads(old.执行(['ffprobe','-v','error','-select_streams','v:0','-show_streams','-of','json',d/'画面.mp4']))['streams'][0]
    需(video['codec_name']=='h264' and (video['width'],video['height'])==(1920,1080) and int(video['nb_frames'])==total and 1<=total<=1440,'拒绝不支持的中间片')
    if video['pix_fmt']=='yuvj420p' and video['color_range']=='pc' and video['color_space']=='bt470bg':
        encode=['-vf','scale=in_range=full:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,format=yuv420p','-c:v','libx264','-threads:v','2','-preset','veryfast','-crf','15','-color_range','tv','-colorspace','bt709','-pix_fmt','yuv420p']
    else:
        需(video['pix_fmt']=='yuv420p','中间片不是已验证的像素格式')
        encode=['-c:v','copy']
    写(d/'编码依据.json',{'输入':video,'处理':encode})
    print('封装',video['pix_fmt'],'→ yuv420p',flush=True)
    old.执行(['ffmpeg','-nostdin','-v','error','-n','-i',d/'画面.mp4','-i',d/'旁白.wav','-map','0:v:0','-map','1:a:0',*encode,'-c:a','aac','-b:a','160k','-af',f'loudnorm=I=-17:TP=-1.8:LRA=9,aresample=48000,apad=whole_len={total*2000},atrim=end_sample={total*2000},asetpts=N/SR/TB','-ar','48000','-metadata','title='+s['标题']+' · 本人私用','-movflags','+faststart',d/'成片.mp4'],超时=170,日志=d/'封装.log')
    t=d/'验收';t.mkdir()
    check=检验(d,t,r,c)
    写(d/'交付.json',{'作品':d.name,'快照':snap.name,'用途':'本人本机非商业私用','来源摘要':r['快照摘要'],'技术通过':check['通过'],'人工评分':None,'视频':'成片.mp4','视频摘要':check['成片摘要'],'字幕':'字幕.srt','技术证据':'验收/技术质检.json'})

def 纠正(src,log):
    q=读(src/'验收/技术质检.json')
    需([k for k,v in q['检查'].items() if not v]==['流与编码'] and not (src/'交付.json').exists(),'仅支持单一编码错误')
    需(摘要((src/'成片.mp4').read_bytes())==q['成片摘要'],'退回视频已变更')
    c=读(src/'时间轴.json')
    snap,data=载入(c['项目'],标识=c['快照'])
    r=研读(data,c['入口']);s=方案(r)
    需(读(src/'研究.json')==r and 读(src/'脚本.json')==s and c['总帧']==q['帧数'] and c['总帧']<=1440,'非同一快照版本')
    d=新建('作品','制作')
    names='研究.json 脚本.json 实验依据.json 研读报告.md 许可全文.txt 复算脚本.txt 实截.log 运行输出.html 标准输出.txt 时间轴.json 旁白.wav 字幕.json 字幕.srt 版面.json 渲染.log 画面.mp4'.split()
    (d/'素材').mkdir()
    for x in names+['素材/'+f.name for f in (src/'素材').iterdir()]:
        f=src/x
        需(f.is_file() and f.resolve()==f and f.stat().st_size<100_000_000,'不合规的复用文件')
        shutil.copyfile(f,d/x)
    for f in (src/'成片.mp4',d/'画面.mp4'):
        stream=old.执行(['ffmpeg','-nostdin','-v','error','-i',f,'-map','0:v:0','-c','copy','-f','hash','-hash','sha256','-'])
        if f.parent==src:h=stream
        else:需(h==stream,'中间片视频流与退回视频不符')
    link={'来源':src.name,'作品':d.name,'视频流':h.decode().strip(),'原因':'全范围转有限范围，转换矩阵并重新编码，原件未改动'}
    写(d/'返工依据.json',link);写(log/'任务.json',link)
    封装(d,r,c,s,snap)
