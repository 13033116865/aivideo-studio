"""针对已交付弧汐演练片的独立复验，读 MP4 原件，不导入生产程序。"""
import json,hashlib,sys,os,subprocess,wave,re,uuid
from pathlib import Path
import numpy as np
from PIL import Image,ImageOps
R=Path(__file__).resolve().parents[1]
assert R==Path.cwd() and os.environ.get("复核隔离")=="启用" and sys.flags.optimize==0
D=R/"复核"/("独立复验"+uuid.uuid4().hex[:10]);D.mkdir()
print(D,flush=True)
T=R/'交付/任务6280d2eda5be47c79f3cf0fc9c2f991f'
E=T/'09号视频剪辑师第1次'
声=T/'08号音频导演第1次'
片=E/'成片.mp4'
S=R/'素材/内部原作'
def 读(p):return json.loads(p.read_text())
def 码(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def 跑(*a):return subprocess.check_output([str(t) for t in a],stdin=subprocess.DEVNULL,timeout=100)
def 解码(*a):return 跑('ffmpeg','-nostdin','-xerror','-v','error','-threads','2','-i',片,*a)
结果=[]
def 断(名,真,据=''):
    结果.append({'检查':名,'通过':bool(真),'实测':据})
    (D/'复验.json').write_text(json.dumps(结果,ensure_ascii=False,indent=2)+'\n')
    assert 真,名+str(据)
def 音样(p):
    with wave.open(str(声/p)) as w:
        assert w.getnchannels()==1 and w.getframerate()==48000 and w.getsampwidth()==2
        return np.frombuffer(w.readframes(w.getnframes()),'<i2').astype('int32')
def 取图(x):return np.asarray(Image.open(x).convert('RGB'),dtype=float)
def 时码(s):
    h,m,v,y=map(int,re.split('[:,]',s))
    return ((h*60+m)*60+v)*1000+y
录=读(T/'交付.json')
首=读(R/'复核/首份交付记录.json')
差=[k for k in 录 if 录[k]!=首[k]]
断('恢复后成片与中断前字节相同',码(片)==(R/'复核/恢复前摘要.txt').read_text().split()[0],码(片))
断('再次恢复未增加角色或改动时间轴',set(差)<={'占用字节'} and len(录['执行记录'])==11 and 录['执行记录'][8][5]=='已提交后中断' and len(list(T.glob('*视频剪辑师*')))==1,差)
断('复核技术交付与费用范围',录['耗费元']==0 and not 录['人工复核']['自动发布'] and all(录['质检']['检查'].values()))
源=读(T/'01号总导演第1次/版本.json')['源文件']
断('运行入口与全部制作源文件一致',all(码(R/n)==v for n,v in 源.items()),len(源))
清=读(S/'清单.json')
权=读(R/'素材/核权登记.json')['素材/内部原作/清单.json']
断('清单、证据、来源、口号及标志',清['性质']==权['性质']=='内部演练' and 清['品牌']==权['品牌'] and 清['品牌']['名称']=='弧汐'
   and 清['品牌']['宣传语']=='把时光，印在山水间。' and 码(S/'清单.json')==权['清单摘要'] and
   all(码(R/q['文件'])==q['摘要'] for q in 清['素材']+权['证明']) and 码(S/'标志.png')==清['品牌']['标志摘要'])
v,a=读(T/'10号质量评估师第1次/媒体参数.json')['streams']
流=json.loads(跑('ffprobe','-v','error','-show_streams','-count_frames','-of','json',片))['streams']
断('重新计帧及重新读声画格式',流==[v,a] and (v['width'],v['height'],v['avg_frame_rate'],v['nb_read_frames'],a['sample_rate'])==(1920,1080,'24/1','480','48000'))
轴=读(E/'时间轴.json')['镜头']
句=[m['文案'] for m in 清['分镜']]+["弧汐，把时光，印在山水间。"]
SRT=(E/'字幕.srt').read_text().strip().split('\n\n')
段=[q.splitlines() for q in SRT]
断('逐段解析 SRT 并与核权原文和实际帧边界比较',len(段)==len(句)==len(轴)==6 and
   all(n==str(i+1) and 文==句[i]==轴[i]['字幕']['text'] and
       [时码(t) for t in 码位.split(' --> ')]==[round(1000*f/24) for f in (轴[i]['首帧'],轴[i]['首帧']+轴[i]['帧数'])]
       for i,(n,码位,文) in enumerate(段)))
人,纸,混=map(音样,('人声.wav','提示音.wav','旁白.wav'))
断('人声及纸声独立轨重混',len(人)==len(纸)==len(混)==960000 and np.max(np.abs(人+纸-混))<=1,int(np.max(np.abs(人+纸-混))))
点=[m['首帧'] for m in 轴]
响=np.flatnonzero(纸)
断('五次纸声都在切点前后 0.1 秒内',all(np.min(abs(响-f*2000))<=50 for f in 点[1:]) and all(np.min(abs(响[:,None]-np.array(点[1:])*2000),axis=1)<4801),点[1:])
声轨=np.frombuffer(解码('-vn','-ar','48000','-ac','1','-f','f32le','-'),dtype='<f4')
相关=[]
for x,y in zip(点,点[1:]+[480]):
    片段=slice(x*2000,y*2000)
    相关.append(round(float(np.corrcoef(声轨[片段],人[片段])[0,1]),4))
断('AAC 完整解码后各镜分别与独立人声比较',min(相关)>.91,相关)
# 直接读取经压缩的片尾 RGB。用原始透明标志重铺底色，不读取渲染用落版图作标志参照。
标=Image.open(S/'标志.png').convert('RGBA').resize((216,216),Image.Resampling.LANCZOS)
样=Image.new('RGB',标.size,清['品牌']['纸色']);样.paste(标,(0,0),标)
原标=np.array(样,dtype='int16')
解=np.frombuffer(解码('-an','-vf','trim=start_frame=402,format=rgb24,crop=216:216:852:185','-fps_mode','passthrough','-f','rawvideo','-'),np.uint8).reshape(-1,216,216,3)
差色=np.abs(解.astype(np.int16)-原标[None,:,:,:]).mean(axis=(1,2,3))
断('标志原图对照全部落版帧的三通道颜色',len(差色)==78 and max(差色)<6,round(float(max(差色)),3))
# 按实际画面几何复原操作页，用日照与山色变化独立识别素材时序。
图序=np.frombuffer(解码('-an','-vf','trim=start_frame=162:end_frame=234,scale=480:270:flags=area,format=rgb24','-fps_mode','passthrough','-f','rawvideo','-'),np.uint8).reshape(72,270,480,3)
图样=[Image.open(S/f'实录{i}.jpg').convert('RGB') for i in range(25)]
比对=[]
for j,im in enumerate(图序):
    比=1.75+.09*j/71
    左=1816-1440*比;上=498-405*比
    框=((228-左)/比,(152-上)/比,(948-左)/比,(660-上)/比)
    待=Image.fromarray(im[38:165,57:237]).resize((42,28))
    误=[float(np.abs(np.asarray(z.resize((42,28),box=框),dtype='int16')-np.asarray(待)).mean()) for z in 图样]
    比对.append(int(np.argmin(误)))
断('72 帧操作画面由清晨向暮色依序展示 25 个实录状态',比对==sorted(比对) and set(比对)==set(range(25)),比对)
# 仅在内存构造坏图，原件不动。
坏=解[0].copy();坏[:]=[246,241,223]
断('遮去真实解码标志时颜色复核会失败',np.abs(坏.astype(np.int16)-原标).mean()>6)
样张=[0,19,77,78,84,161,162,184,233,234,269,323,324,341,401,402,450,479]
选='+'.join('eq(n\\,'+str(f)+')' for f in 样张)
缩=解码('-an','-vf','select='+选+',scale=512:288:flags=area,format=rgb24','-fps_mode','vfr','-f','rawvideo','-')
小图=np.frombuffer(缩,np.uint8).reshape(-1,288,512,3)
拼=Image.new('RGB',(1536,1728))
for j,img in enumerate(小图):拼.paste(Image.fromarray(img),(j%3*512,j//3*288))
拼.save(D/'十八帧切点.jpg',quality=95)
断('片头、切点两侧、尾帧共十八帧',len(小图)==18,样张)
文=['# 独立复验','','只读内部实跑原件。逐镜读取声画、分离音轨和素材清单，另做全片解码与切点抽帧。','',f'{len(结果)}/{len(结果)} 项通过。','','|检查|状态|实测|','|---|---|---|']
文+=['|'+t['检查']+'|通过|'+str(t['实测'])+'|' for t in 结果]
(D/'独立复验.md').write_text('\n'.join(文)+'\n')
print(len(结果),'通过')
