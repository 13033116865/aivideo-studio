"""单任务只读适配层。固定清单，没有自由路径、网址或未经核准的素材入口。"""
import os,sys,hashlib,json,math,shutil,re,subprocess,time,uuid,fcntl,signal
from pathlib import Path
from datetime import datetime
from fractions import Fraction
from PIL import Image,ImageFont,__version__ as 图像版本

根=Path(__file__).resolve().parents[1]
工程=根.parents[1]
编号='任务e0c840c685374abeb99e084be25d79b3'
任务=工程/'跨主题验证/生产任务'/编号
剪辑=任务/'10号视频剪辑师第1次'
片=剪辑/'成片.mp4'
尺寸={'横屏':(1920,1080),'竖屏':(1080,1920),'方屏':(1080,1080)}
名称={'16:9':'横屏','9:16':'竖屏','1:1':'方屏',**{k:k for k in 尺寸}}
上限=930*1024**2
工具=工程/'代码库/制作引擎/node_modules'
def 需(x,msg):
    if not x:raise ValueError(msg)
def 安全(p,base=根):
    需(p.is_relative_to(base) and p==p.resolve() and not p.is_symlink(),'路径异常或链接 '+str(p))
    if p.is_file():需(p.stat().st_nlink==1,'不接受硬链接 '+str(p))
    return p
def 读(p):return json.loads(p.read_text())
def 写(p,data):
    安全(p)
    with p.open('x') as f:json.dump(data,f,ensure_ascii=False,indent=2)
def 指纹(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def 运行(*cmd):
    return subprocess.check_output([str(a) for a in cmd],timeout=180,stdin=subprocess.DEVNULL)
def 时间():return datetime.now().astimezone().isoformat(timespec='seconds')
def 新号():return datetime.now().strftime('版%Y%m%d日%H%M%S时')+uuid.uuid4().hex[:8]
def 占用():
    total=0
    for d,dirs,files in os.walk(根):
        for name in files+dirs:
            p=Path(d)/name
            try:
                s=p.lstat()
                total+=max(s.st_size,s.st_blocks*512)
            except FileNotFoundError:pass
    return total
def 预算(used,free,reserve):
    需(0<=used and 0<=reserve and used+reserve<上限,'多画幅累计预算不足')
    需(free>reserve+2*1024**3,'卷可用空间不足')
def 选择(s):
    a=s.replace('，',',').split(',')
    需(all(k in 名称 for k in a),'仅限横屏、竖屏、方屏或对应比例')
    b=[名称[k] for k in a]
    需(len(set(b))==len(b),'画幅重复')
    return b
def 授权(t,a,m,q):
    需(t['编号']==a['任务']==编号 and t['版本']==a['版本'] and t['主题']=='为什么会有四季','任务不匹配')
    需(t['用途']=='本人私用非商业评估' and not any(t[k] for k in ['联网','发布','费用上限元','外部素材']),'用途越界')
    需(m['音乐'] is None and m['外发'] is m['发布'] is False and not m['图形'] and '私用非商业评估' in m['授权'],'无素材授权')
    需(a['状态']=='内部技术验收通过，禁止外发' and a['人工复核']['自动发布'] is False and a['质检']==q and
      q['通过'] is True and len(q['检查'])==16 and all(b is True for b in q['检查'].values()),'技术检查未通过')
def 时码(ms):
    s,u=divmod(ms,1000); return f'00:{s//60:02d}:{s%60:02d},{u:03d}'
def 字幕文本(c):
    return '\n\n'.join(f'{i+1}\n{时码(a["startMs"])} --> {时码(a["endMs"])}\n{a["text"]}' for i,a in enumerate(c))+'\n'
def 拆行(text):
    # 四季口播每句有逗号，在分句处换行，保留数字、单位、标点及空格。
    候选=[(text[:i+1],text[i+1:]) for i,x in enumerate(text) if x=='，' and i+1<len(text)]
    需(候选,'无可用分句点')
    字体=ImageFont.truetype('/System/Library/Fonts/Hiragino Sans GB.ttc',64)
    行=min(候选,key=lambda a:max(map(字体.getlength,a)))
    需(max(map(字体.getlength,行))<=904,'字幕安全宽度不足')
    return list(行)
def 校轴(c,sub):
    需(c['模板']=='日照实验' and c['总帧']==1064 and len(c['镜头'])==len(sub)==10,'镜头数或模板异常')
    需([x['构图'] for x in c['镜头']]==['对照','距离','倾角','至日','高度','光束','昼长','至日','二分','总结'],'构图契约不符')
    n=0
    for i,(m,b) in enumerate(zip(c['镜头'],sub)):
        需(m['序']==i and m['首帧']==n and type(m['帧数'])==int and m['帧数']>1,'时间轴有洞或重叠')
        需(m['字幕']==b and b['text']==m['文案'] and abs(b['startMs']-n*1000/24)<.51,'字幕起点或文字异常')
        n+=m['帧数']
        需(abs(b['endMs']-n*1000/24)<.51,'字幕终点异常')
        m['行']=拆行(b['text'])
    需(n==1064,'总帧数不匹配')
    e=c['实验']
    需([m['节气'] for m in c['镜头']]==[0,0,0,0,0,0,0,2,1,0] and e['倾角']==23.4 and e['纬度']==40,'轴向或节气不符')
    for row,dec in zip(e['观测'],[23.4,0,-23.4],strict=True):
        需(row['赤纬']==dec,'赤纬异常')
        for h,lat in [('北',40),('南',-40)]:
            length=24/math.pi*math.acos(-math.tan(math.radians(lat))*math.tan(math.radians(dec)))
            需(abs(length-row[h]['昼长'])<.0051 and abs(90-abs(lat-dec)-row[h]['高度'])<.001,'日照数据异常')
    return c
def 核对():
    需(指纹(安全(根/'资料/输入锁.json'))=='a6a784332fb8e58500a85b38ece3e43b702bdd6977690096b51b1d8417441b30','未核准的输入清单')
    lock=读(安全(根/'资料/输入锁.json'))
    需(len(lock)==12 and lock.get(str(片.relative_to(工程)))=='504c2e1ee54a574a34e01989a8a709e791f2fa8a180e22f371f736a867f46490','输入锁错误')
    for k,v in lock.items():
        p=安全(工程/k,工程)
        需(指纹(p)==v,'只读输入改变 '+k)
    授权(读(任务/'任务.json'),读(任务/'交付.json'),读(任务/'06号素材管理第1次/素材.json'),读(任务/'11号质量评估师第1次/质检.json'))
    sub=读(剪辑/'字幕.json')
    需(字幕文本(sub)==(剪辑/'字幕.srt').read_text(),'字幕文件不符')
    return 校轴(读(剪辑/'时间轴.json'),sub)
def 环境():
    需(根==Path.cwd()==Path('/Users/本机用户/Desktop/自动化视频与发布/智能视频工作室/分类制作/多画幅') and os.getenv('多画幅隔离')=='启用','请使用运行.command')
    for k in ('脚本','缓存','复核','资料','成片','运行记录','测试'):安全(根/k)
    for name in ['脚本','资料','运行记录','成片','复核','测试']:
        for p in (根/name).rglob('*'):安全(p)
    files=[根/'运行.command',根/'资料/输入锁.json',*sorted((根/'脚本').glob('*.*'))]
    return {'程序':{str(p.relative_to(根)):指纹(p) for p in files},'Python':sys.version.split()[0],'Pillow':图像版本,
       'Remotion':读(工具/'remotion/package.json')['version'],'Node':运行('node','-v').decode().strip(),
       'FFmpeg':运行('ffmpeg','-version').decode().splitlines()[0],'FFprobe':运行('ffprobe','-version').decode().splitlines()[0],
       '字体':指纹(Path('/System/Library/Fonts/Hiragino Sans GB.ttc')),'来源':编号,'画幅规格':{k:list(v) for k,v in 尺寸.items()}}
def 渲染(c,k,mode,d,log):
    需(k in ['竖屏','方屏'] and mode in ['生产','样帧','双倍样帧'],'无对应模板')
    写(d/'排版.json',{**c,'高':尺寸[k][1]})
    with log.open('x') as out:
        proc=subprocess.Popen(['node',根/'脚本/逐帧.cjs',d,mode],stdout=out,stderr=subprocess.STDOUT,start_new_session=True)
        peak=0;start=time.monotonic()
        try:
            while proc.poll() is None:
                peak=max(peak,占用())
                预算(peak,shutil.disk_usage(根).free,8*1024**2)
                需(time.monotonic()-start<600,'渲染超时')
                time.sleep(.6)
        finally:
            if proc.poll() is None:
                os.killpg(proc.pid,signal.SIGTERM)
                try:proc.wait(5)
                except subprocess.TimeoutExpired:os.killpg(proc.pid,signal.SIGKILL);proc.wait()
    print(log.read_text()[:460],flush=True)
    需(proc.returncode==0,'渲染失败，参见 '+str(log))
    return peak
