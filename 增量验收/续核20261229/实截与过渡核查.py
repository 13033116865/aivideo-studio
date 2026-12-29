import sys
from pathlib import Path as P
sys.path.insert(0,str(P(__file__).resolve().parent))
from 核验基础 import *
from PIL import Image
import numpy as np
def rgb(f):
    with Image.open(path(f)) as src:return np.array(src.convert('RGB'))
results={}
for key,i in [('研读',5),('补边',8)]:
    d=films[key];ref=read(D/(key+'声画.json'))['逐镜'][i-1]
    frame=rgb(ref['原抽帧']);snap=rgb(d/'素材/本机实截.png')
    assert raw(frame.tobytes())==ref['当前RGB摘要'] and snap.shape==(440,1560,3)
    # 跳过左侧高亮与下侧进度条。取原图中实际出现四行字的区域。
    a=frame[323+96:323+426,180+36:180+1524,1]
    b=snap[96:426,36:1524,1]
    before=((a>160)&(b>160)).sum()/((a>160)|(b>160)).sum()
    # 实际中帧是相对 (960,495) 放缩后的图。按画面像素中心反查素材，双线性采样。
    seq=read(d/'时间轴.json')['镜头'][i-1]
    scale=.952+.074*(ref['中帧']-seq['首帧'])/(seq['帧数']-1)
    yy,xx=np.ogrid[419:749,216:1704]
    sx=(xx+.5-960)/scale+960-180-.5
    sy=(yy+.5-495)/scale+495-323-.5
    l=sx.astype(int);t=sy.astype(int);u=sx-l;v=sy-t
    b=sum(snap[t+j,l+h,1]*(v if j else 1-v)*(u if h else 1-u) for h in (0,1) for j in (0,1))
    m,n=(a>160),(b>160)
    iou=float((m&n).sum()/(m|n).sum())
    results[key]=dict(帧=ref['中帧'],原素材=str(d/'素材/本机实截.png'),成片位置=[216,419,1704,749],首次未经缩放交并比=round(float(before),6),画面缩放=scale,依据='开源研读/程序/合成.jsx 和 镜头/追踪.jsx',亮字交并比=round(iou,6),像素相关=round(float(np.corrcoef(a.ravel(),b.ravel())[0,1]),6))
    print(results[key]);assert iou>.95
ids=[619,663,745]
f=films['补边']/'成片.mp4'
cmd=['ffmpeg','-nostdin','-v','error','-xerror','-protocol_whitelist','file','-ss','25','-i',str(f),'-an','-vf','select='+'+'.join('eq(n\\,'+str(i-600)+')' for i in ids),'-frames:v','3','-fps_mode','passthrough','-pix_fmt','rgb24','-f','rawvideo','-']
images=np.frombuffer(sp.check_output(cmd,timeout=25),np.uint8).reshape(3,1080,1920,3)
joined=np.concatenate([x[116:846,932:1810] for x in images],axis=0)
with (D/'补边稳定帧裁区.png').open('xb') as fh:Image.fromarray(joined).save(fh,format='PNG')
results['补边过渡前后']=dict(从上至下帧号=ids,裁区=[932,116,1810,846],摘要=digest(D/'补边稳定帧裁区.png'),成片摘要=digest(f))
print(results)
write('实截与过渡数据.json',results)
