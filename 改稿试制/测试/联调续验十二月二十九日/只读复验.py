"""固定工作台浏览器实测647007。仅读已提交媒体和证据，不启动工作台，不触发制作。"""
from pathlib import Path
import json,hashlib,subprocess,sys,wave,datetime,math
from fractions import Fraction
import numpy as np
from PIL import Image,ImageDraw,ImageFont
out=Path(__file__).resolve().parent
d=out.parents[1]
root=d.parent
if sys.flags.optimize or d!=Path('/Users/本机用户/Desktop/自动化视频与发布/智能视频工作室/改稿试制'):raise RuntimeError("路径或环境不符")
job='任务2e9994d81936eacfbbdb4b07d68f2dc7'
folder=d/'试制任务'/job
def read(f):return json.loads(f.read_bytes())
def sha(f):
    with f.open('rb') as h:return hashlib.file_digest(h,'sha256').hexdigest()
def run(*args):return subprocess.check_output(list(map(str,args)),stdin=subprocess.DEVNULL,timeout=90)
def probe(track,fields):
    z=json.loads(run('/opt/homebrew/bin/ffprobe','-threads','1','-v','error','-select_streams',track,'-show_entries',fields,'-of','json',v))
    return z['streams'][0],z['packets' if track=='a' else 'frames']
def ff(f,*args):
    return run('/opt/homebrew/bin/ffmpeg','-nostdin','-v','error','-xerror','-threads','1','-filter_threads','1','-i',f,*args,'-')
def check(name,condition):
    if not condition:raise ValueError(name)
    checks.append(name)
checks=[]
a=read(folder/'交付.json');v=folder/'成片.mp4'
source=root/'工作台升级/隔离测试/候选草稿/浏览器实测647007/导出稿a02fb794684e44d13612e5f1.json'
p=read(source)
check('从工作台导出稿重算任务号',job==a['任务']=='任务'+hashlib.sha256(json.dumps([p['id'],p['binding'],p['version']],ensure_ascii=False,separators=(',',':')).encode()).hexdigest()[:32])
check('实际导出稿与成片草稿',p==a['草稿']==read(folder/'草稿.json') and p['version']==2 and p['rev']==9 and p['lines'][0]==['北半球迎来夏天，南半球正是冬天。']*2)
check('交付路径及所有附件',str(v.relative_to(root))==a['成片'] and sha(v)==a['摘要'] and a['文件']=={x.name:sha(x) for x in folder.iterdir() if x.name!='交付.json'})
check('不继承评分和事实状态',a['人工总分'] is a['人工评价'] is None and a['发布'] is a['事实已核实'] is a['自动发布'] is a['外发'] is False and a['费用元']==0)
for f in [d/'资料/原件锁.json',root/'工作台升级/程序/后端指纹.json']:
    m=read(f);check(f.name+'逐项比对',all(sha(root/k)==h for k,h in m.items()))
c=read(folder/'时间轴.json');n=c['总帧']
check('生产检查与冻结日志',n==1062 and a['质检']['通过'] and len(a['质检']['检查'])==22 and all(a['质检']['检查'].values()) and read(folder/'冻结记录.json')['次数']==0)
video,ticks=probe('v','stream=width,height,time_base,duration_ts,start_time:frame=pts,duration')
au,pk=probe('a','stream=sample_rate,time_base,duration_ts,start_time:packet=pts,duration:packet_side_data=skip_samples')
check('视音频轨起止',all(Fraction(i['time_base'])*i['duration_ts']==Fraction(n,24) and Fraction(i['start_time'])==0 for i in (video,au)))
check('全片逐帧时码',(video['width'],video['height'])==(1920,1080) and len(ticks)==n and all(Fraction(video['time_base'])*x['pts']==Fraction(i,24) and x['duration']*Fraction(video['time_base'])==Fraction(1,24) for i,x in enumerate(ticks)))
check('音频首包及包间连续性',au['sample_rate']=='48000' and au['time_base']=='1/48000' and pk[0]['pts']==-1024 and pk[0]['side_data_list']==[{'skip_samples':1024}] and pk[-1]['pts']+pk[-1]['duration']==n*2000 and all(x['pts']+x['duration']==y['pts'] for x,y in zip(pk,pk[1:])))
def stamp(k):
    t=round(k*1000/24)
    return '00:00:%02d,%03d'%(t//1000,t%1000)
with wave.open(str(folder/'旁白.wav')) as f:pcm=np.frombuffer(f.readframes(f.getnframes()),dtype='<i2')
check('合成波形样本总数',len(pcm)==n*2000)
start=0;lines=[];parts=[];timeline=[]
for i,m in enumerate(c['镜头']):
    samples=np.frombuffer(ff(folder/f'旁白{i+1}.aiff','-ac','1','-ar','48000','-f','f32le'),dtype='<f4')
    ids=np.flatnonzero(abs(samples)>.005)
    s=samples[max(0,ids[0]-2400):ids[-1]+4800]
    count=math.ceil(len(s)/2000)+10+6*(i in (3,7))
    ref=np.zeros(count*2000)
    ref[6000:6000+len(s)]=s*(.68/max(abs(s).max(),.1))
    check(f'第{i+1}镜语音与实际排镜',m['首帧']==start and m['帧数']==count and [m['口播'],m['字幕']['text']]==p['lines'][i] and np.array_equal((ref*32767).astype('<i2'),pcm[start*2000:(start+count)*2000]))
    timeline.append([start,count,len(s)])
    lines.append(f'{i+1}\n{stamp(start)} --> {stamp(start+count)}\n'+p['lines'][i][1])
    parts.append(count);start+=count
check('字幕十镜复算',len(parts)==10 and start==n and (folder/'字幕.srt').read_text()=='\n\n'.join(lines)+'\n')
imgs=np.frombuffer(ff(v,'-an','-vf','crop=1920:96:0:920,scale=960:48:flags=area,format=gray','-threads:v','1','-f','rawvideo'),np.uint8).reshape(n,48,960)
masks=imgs>140
counts=masks.sum(axis=(1,2))
refs=[masks[j+k//2] for j,k,_ in timeline]
similar=np.array([2*(masks&r).sum(axis=(1,2))/(counts+r.sum()) for r in refs])
expect=np.repeat(np.arange(10),parts)
low=float(similar[expect,np.arange(n)].min())
check('逐帧字幕字形与切点',np.array_equal(similar.argmax(axis=0),expect) and low>.85)
sheet=Image.new('RGB',(1660,820),'#081426')
draw=ImageDraw.Draw(sheet);font=ImageFont.truetype('/System/Library/Fonts/Hiragino Sans GB.ttc',22)
draw.text((24,12),'内部试制    /    浏览器新稿    ·    各镜首帧与末帧字幕    ·    帧号从零开始',fill='#ffca6c',font=font)
for i,(j,k,_) in enumerate(timeline):
    for col,t in enumerate((j,j+k-1)):
        x,y=col*830,62+i*75
        draw.text((x+12,y+6),str(t),fill='#c1e1f6',font=font)
        sheet.paste(Image.fromarray(imgs[t]).resize((744,37),Image.Resampling.LANCZOS),(x+75,y))
res={'时间':datetime.datetime.now().astimezone().isoformat(),'任务':job,'摘要':sha(v),'原片摘要':p['binding'][2],'帧数':n,'秒':n/24,'音频包':len(pk),'采样数':len(pcm),'十镜首帧及长度和有效段采样':timeline,'最小字形相似度':low,'通过':checks,'通过数':len(checks),'程序摘要':sha(Path(__file__)),'导出稿摘要':sha(source),'交付清单摘要':sha(folder/'交付.json')}
dest=out/('校验'+datetime.datetime.now().strftime('%Y%m%d日%H%M%S时'));dest.mkdir()
sheet.save(dest/'十镜首末字幕.jpg',quality=96)
(dest/'只读复验.json').write_text(json.dumps(res,ensure_ascii=False,indent=2))
print(dest.name,json.dumps(res,ensure_ascii=False))
