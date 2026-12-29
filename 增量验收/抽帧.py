"""在成片上抽首尾、六镜中心及对照镜端点，按实际像素核对示意图。"""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from 溯源 import *
from 声画 import *

def 量图(n,d):
    证=收片(n)
    b=根/'星球动画/制作任务'/n
    axis=读(b/'时间轴.json')['镜头']
    centers=[s['首帧']+s['帧数']//2 for s in axis]
    l=axis[3]['首帧'];r=axis[4]['首帧']-1
    ids=sorted([0,证['帧数']-1,l,r]+centers)
    expr='select='+'+'.join('eq(n\\,'+str(i)+')' for i in ids)
    buf=调(ff+['-v','error','-i',b/'成片.mp4','-an','-vf',expr,'-fps_mode','passthrough','-threads','1','-pix_fmt','rgb24','-f','rawvideo','-'])
    arr=np.frombuffer(buf,np.uint8).reshape(len(ids),1080,1920,3)
    raw=dict(zip(ids,arr));allpics=Image.new('RGB',(1440,405*5))
    for i,j in enumerate(ids):
        im=Image.fromarray(raw[j])
        allpics.paste(im.resize((720,405),Image.Resampling.LANCZOS),(i%2*720,i//2*405))
        if j in [l,r,centers[3],centers[4]]:
            im.crop((96,208,1824,846)).save(d/f'图解帧{j}.png')
    allpics.save(d/'顺序抽帧.jpg',quality=94)
    ratio=float(证['原表']['原比值'])
    lens=[]
    for y in (371,641):
        # 只取线段上下两侧的竖直端标，避免把移动白点当作终点。
        band=raw[centers[4]][y-13:y-7,1161:1800].mean(axis=2)
        xs=np.where((band>130).sum(axis=0)>=4)[0]
        需(len(xs)>0,'未找到长短条端标')
        lens.append(float(np.median(xs)))
    obs=dict(时间=时(),任务=n,摘要=证['成片'],帧号=ids,中心帧=centers,对照首尾=[l,r],基准长短比=ratio,比值镜长度像素=lens,测量比=lens[0]/lens[1])
    写(d/'图解测量.json',obs)
    需(abs(lens[0]-627)<2 and abs(lens[1]-627/ratio)<2,'图示长度与数值不相称')
    from 对照 import 对照
    写(d/'对照复核.json',对照(d,d.name,证))
    print(obs)
if __name__=='__main__':
    d=本处/'复验记录'/('抽帧'+datetime.now().strftime('%Y%m%d%H%M%S%f'));d.mkdir()
    print(d.name,flush=True)
    for k,n in [('半径',首号),('公转',查封()['任务'])]:
        (d/k).mkdir();量图(n,d/k)
