"""读取固定案例，输出低运动镜头前、中、后与切点的可视对照。"""
import json,subprocess,hashlib
from pathlib import Path
from PIL import Image,ImageFont,ImageDraw
D=Path(__file__).resolve().parents[1]
folder=D/'试制任务/任务ccf51c252df062feb2e490ec3ef90ee0'
def read(n):return json.loads((folder/n).read_bytes())
a=read('交付.json')
v=folder/'成片.mp4'
if v.resolve()!=v or a['摘要']!=hashlib.sha256(v.read_bytes()).hexdigest() or not a['质检']['通过']:
    raise ValueError('案例有变化')
shots=read('时间轴.json')['镜头']
def strip(name,rows,cols):
    w=640;h=360
    img=Image.new('RGB',(w*cols,(h+40)*len(rows)),'#081323')
    draw=ImageDraw.Draw(img)
    font=ImageFont.truetype('/System/Library/Fonts/Hiragino Sans GB.ttc',21)
    picks=[k for row in rows for k in row]
    sel='+'.join('eq(n\\,'+str(k)+')' for k in sorted(set(picks)))
    b=subprocess.check_output(['ffmpeg','-nostdin','-hide_banner','-v','error','-xerror','-threads','1','-filter_threads','1','-i',v,'-an',
        '-vf','select='+sel+',scale=640:360:flags=lanczos','-fps_mode','passthrough','-pix_fmt','rgb24','-threads:v','1','-f','rawvideo','-'],timeout=60)
    fsize=w*h*3
    if len(b)!=len(set(picks))*fsize:raise ValueError('抽帧计数异常')
    images={k:Image.frombytes('RGB',(w,h),b[i*fsize:(i+1)*fsize]) for i,k in enumerate(sorted(set(picks)))}
    for j,k in enumerate(picks):
        x=(j%cols)*w;y=(j//cols)*(h+40)
        which=next(i+1 for i,m in enumerate(shots) if m['首帧']<=k<m['首帧']+m['帧数'])
        label=f'内部复核  /  第 {which} 镜  ·  帧号 {k}  ·  {k/24:.3f} 秒'
        if draw.textlength(label,font=font)>w-56:raise ValueError('复核帧号越界')
        draw.text((x+28,y+4),label,fill='#ffd279',font=font)
        img.paste(images[k],(x,y+38))
    with (D/'测试'/name).open('xb') as f:img.save(f,format='JPEG',quality=95)
strip('三镜运动对照.jpg',[[m['首帧']+round(p*(m['帧数']-1)) for p in (.1,.4,.94)] for m in shots if m['构图'] in ('距离','高度','光束')],3)
strip('切点前后与首尾.jpg',[[0,shots[0]['帧数']-1]]+[[m['首帧']-1,m['首帧']] for m in shots[1:]]+[[a['帧数']-2,a['帧数']-1]],2)
