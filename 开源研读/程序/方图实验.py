"""本机既有 Pillow 运行自编图形。只在新建作品目录中生成文件。"""
import math,random,sys,os
from pathlib import Path
import PIL
from PIL import Image,ImageDraw,ImageOps,ImageChops
def 海报():
    rng=random.Random(93)
    s=3
    im=Image.new('RGB',(1200*s,600*s))
    d=ImageDraw.Draw(im)
    def poly(points,col):d.polygon([(x*s,y*s) for x,y in points],fill=col)
    def line(points,col,w=2):d.line([(x*s,y*s) for x,y in points],fill=col,width=round(w*s),joint='curve')
    def oval(x,y,a,b,col):d.ellipse(((x-a)*s,(y-b)*s,(x+a)*s,(y+b)*s),fill=col)
    def rect(x,y,w,h,col):d.rectangle((x*s,y*s,(x+w)*s,(y+h)*s),fill=col)
    paper='#fff1c9';red='#e44125';navy='#13304a'
    for y in range(601):
        u=min(1,y/380)
        c=tuple(round(a+(b-a)*u) for a,b in zip((238,113,72),(255,204,137)))
        rect(0,y,1200,1,c)
    oval(664,225,128,128,'#ffefbb')
    for x,y,w in [(275,113,111),(460,260,60),(855,163,68),(940,67,80),(42,270,93)]:
        for X,Y,R in ((.23,0,.21),(.5,-.06,.28),(.75,0,.13)):
            oval(x+w*X,y+w*Y,w*R,w*R*.51,'#ffdaa0')
        rect(x,y,w,7,'#ffdaa0')
    for x,y,w in [(780,112,21),(844,89,14),(806,67,9),(382,200,15),(410,185,10)]:
        line([(x-w,y-4),(x-5,y),(x,y+6),(x+6,y-2),(x+w,y-7)],navy,3)
    for k,c in enumerate(['#df6b53','#b55757','#6f4856','#3e465c']):
        coords=[(x,303+k*28+math.sin(x/74+k)*24+math.sin(x/38+2*k)*10+rng.randint(-6,6)-max(0,abs(x-615)-290)*.22) for x in range(0,1211,11)]
        poly([(0,440),*coords,(1200,440)],c)
    rect(0,385,1200,215,'#198e92')
    for y,c in [(389,'#50b1a3'),(416,'#188687'),(471,'#126a79'),(539,'#105068')]:
        poly([(0,600),*[(x,y+5*math.sin(x/90+y)) for x in range(0,1210,10)],(1200,600)],c)
    for i in range(570):
        x,y=rng.randrange(1200),rng.randrange(389,600)
        w=rng.randint(5,59)
        c=rng.choice(['#ffd596','#f3a062',paper]) if abs(x-650)<rng.randint(28,126) else rng.choice(['#4fa59d','#216f7d','#76bbae','#175767'])
        rect(x,y,w,rng.choice([1,2,3]),c)
    # 左侧热气球
    x=153
    for radius,col in [(85,red),(58,paper),(29,red)]:
        oval(x,144,radius,83,col)
        poly([(x-radius*.92,176),(x-radius*.7,213),(x-radius*.29,245),(x+radius*.29,245),(x+radius*.7,213),(x+radius*.92,176)],col)
    for i in (-1,1):line([(x+i*20,245),(x+i*12,271)],navy,2)
    rect(x-14,269,28,18,navy);rect(x-18,266,36,5,'#f9c783');rect(x-23,242,46,7,navy)
    # 中心帆船
    x=566
    line([(x,274),(x,493)],navy,5)
    poly([(x,283),(x+46,292),(x,300)],red)
    poly([(x+7,308),(x+7,467),(x+99,467)],paper)
    poly([(x-8,342),(x-8,469),(x-86,469)],'#ffb757')
    poly([(x-105,480),(x+115,480),(x+83,508),(x-80,508)],navy)
    rect(x-95,481,199,6,red)
    for i in range(6):rect(x-65+i*9+rng.randint(-15,18),517+i*9,151-i*19,3,'#113d54')
    # 右岸、灯塔及前景
    poly([(800,450),(956,382),(1080,367),(1200,330),(1200,490),(976,470)],navy)
    poly([(917,418),(1010,365),(1200,316),(1200,397),(1140,413),(1065,389)],'#195364')
    x=1056
    for i in range(6):
        y=168+i*37;w=24+i*4
        poly([(x-w,y),(x+w,y),(x+w+4,y+37),(x-w-4,y+37)],paper if i%2==0 else red)
    for y in (191,266,341):rect(x-7,y-12,14,21,navy)
    rect(x-31,121,62,50,navy);rect(x-21,126,42,31,'#ffc458');rect(x-3,122,6,40,navy)
    rect(x-49,163,98,10,navy);line([(x,86),(x,121)],navy,5)
    poly([(x-43,122),(x,90),(x+43,122)],red)
    for x,y in [(68,510),(1157,529),(1194,482),(175,560),(34,466)]:
        for j in range(10):
            a=rng.uniform(-1.3,1.3);r=rng.randrange(22,84)
            poly([(x,y+20),(x+math.sin(a)*r,y-math.cos(a)*r),(x+15,y+48)],navy)
    poly([(0,464),(91,499),(148,547),(230,566),(305,600),(0,600)],navy)
    poly([(925,600),(1050,567),(1200,489),(1200,600)],navy)
    return im.resize((1200,600),Image.Resampling.LANCZOS)
def 实验():
    assert PIL.__version__=='12.3.0'
    src=海报()
    size=(480,480)
    fit=ImageOps.fit(src,size)
    inner=ImageOps.contain(src,size)
    pad=ImageOps.pad(src,size,color="#ffe7b2")
    assert fit.size==pad.size==size and inner.size==(480,240)
    assert ImageChops.difference(fit,src.resize(size,Image.Resampling.BICUBIC,box=(300,0,900,600))).getbbox() is None
    assert ImageChops.difference(pad.crop((0,120,480,360)),inner).getbbox() is None
    assert ImageChops.difference(pad,Image.new('RGB',size,'#ffe7b2')).getbbox()==(0,120,480,360)
    for n,img in [('海湾',src),('裁切',fit),('补边',pad),('缩放',inner)]:
        with open(n+'.png','xb') as out:img.save(out,format='PNG')
    def dim(im):return '%d x %d'%im.size
    print('Pillow '+PIL.__version__+'     input    '+dim(src))
    print('fit        '+dim(fit)+'     crop x = [300, 900)')
    print('contain    '+dim(inner)+'     ratio  = 2 : 1')
    print('pad        '+dim(pad)+'     top / bottom = 120 px')
if __name__=='__main__':
    assert os.environ.get('STUDIO_PRIVATE')=='1' and Path.cwd().parent.parent==Path(__file__).resolve().parents[1]/'作品'
    实验()
