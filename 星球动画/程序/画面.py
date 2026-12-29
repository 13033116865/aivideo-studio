"""1920×1080，所有位置由镜头帧号驱动，球体投影逐帧更新。"""
from math import pi, sin, cos, radians
from functools import lru_cache
import re
from PIL import ImageFont,Image,ImageDraw
from 行星 import 深空,绘星,名称
from 核对 import 需,取整

白='#f5f7fa'
银='#c2d2e0'
淡='#a3b9cc'
金='#ffc17c'
冰='#7cddf3'
灰线='#355063'
字体目录='/System/Library/Fonts/'
@lru_cache(96)
def 字体(号,型):
    文件,i={'常':('Hiragino Sans GB.ttc',0),'粗':('Hiragino Sans GB.ttc',2),
       '数':('Supplemental/DIN Alternate Bold.ttf',0),'英':('Avenir Next.ttc',2)}[型]
    return ImageFont.truetype(字体目录+文件,号,index=i)

@lru_cache(120)
def 排版(t,号,型,限宽,线):
    需(t!='','空白文案')
    while 号>=21:
        font=字体(号,型)
        a,b,c,d=font.getbbox(t,stroke_width=线)
        if c-a<=限宽:break
        号-=1
    需(号>=21 and (线!=3 or 号>=44),'文案超出版心')
    alpha=Image.new('L',(c-a+4,d-b+4))
    ImageDraw.Draw(alpha).text((2-a,2-b),t,font=font,fill=255,stroke_width=线)
    return alpha

def 文(im,x,y,t,号,颜色=白,型='常',锚='左',限宽=1600,线=0):
    a=排版(t,号,型,限宽,线)
    w,h=a.size
    l=round(x-{'左':0,'中':.5,'右':1}[锚]*w)
    top=round(y-h/2)
    需(66<=l and l+w<=1854 and 32<=top and top+h<=1032,'文字超安全区 '+t)
    if 线:
        im.paste('#030912',(l,top,l+w,top+h),a)
        return 文(im,x,y,t,号,颜色,型,锚,限宽-2*线)
    im.paste(颜色,(l,top,l+w,top+h),a)
    return w

def 显示(n):
    a=format(取整(n),',.2f').rstrip('0').rstrip('.')
    return a
def 缓(t):
    u=min(1,max(0,t))
    return u*u*(3-2*u)

def 分题(s):
    if len(s)<=6:return [s]
    k=next((j for j in range(2,len(s)-1) if s[j:].startswith(('谁','哪个','哪颗','有多','差多','为何','怎么','到底','哪个','哪一','能装','相差','哪个','大多')) and j<=9 and len(s)-j<=9),None)
    if k is None:
        k=round(len(s)/2)
        if s[k] in '星球，？、':k+=1
    return [s[:k].rstrip('，'),s[k:].lstrip('，')]

def 点(d,x,y,r,color):
    d.ellipse((round(x-r),round(y-r),round(x+r),round(y+r)),fill=color)
def 弧(d,x,y,r,start,stop,颜色,粗=1):
    d.arc((x-r,y-r,x+r,y+r),start,stop,颜色,粗)

def 量线(d,x,y,r,角,t,col):
    a=radians(角)
    l=r*(.3+.7*缓(t*2.7))
    ex,ey=x+cos(a)*l,y+sin(a)*l
    for c,w in [('#101b28',6),(col,3)]:
        d.line((x,y,ex,ey),fill=c,width=w)
    for u,v in ((x,y),(ex,ey)):
        点(d,u,v,7,'#0c1420')
        点(d,u,v,4,col)

def 眉(im,d,s,k,j,t):
    # 观测记号和章节刻度
    x,y=126,83
    弧(d,x,y,20,0,360,淡,2)
    d.ellipse((x-30,y-7,x+30,y+7),outline=金,width=2)
    点(d,x+15,y-13,4,金)
    文(im,175,y,'太阳系观测志',30,白,'粗')
    d.line((399,68,399,98),灰线,2)
    文(im,433,y,'平均半径' if s['指标']=='半径' else '恒星公转周期',26,淡)
    count=len(s['镜头'])
    for i in range(count):
        l=1650-45*(count-i)
        d.line((l,y,l+34,y),灰线,4)
        if i<=k:d.line((l,y,l+34*(1 if i<k else t),y),金,4)
    文(im,1814,y,f'{k+1:02}   /   {count:02}',26,银,'英','右')
    对照=j['构图']=='对照'
    if s['指标']=='半径':
        说明='球体半径同比例   ·   间距、纹理与转速为示意' if 对照 else '行星示意   ·   大小、间距与转速不按比例'
    else:
        说明='同一时间内的公转进度   ·   轨道及星体示意' if 对照 else '时间以地球日计   ·   星体与运动为示意'
    文(im,103,872,'数据源   NASA / JPL   行星物理参数表',24,淡)
    文(im,1817,872,说明,24,淡,'常','右')
    d.line((105,911,1815,911),'#22364b',1)
    文(im,960,973,j['字幕'],48,白,'粗','中',1660,3)

def 色标(im,d,x,y,文字,col):
    d.line((x,y,x+45,y),col,4)
    文(im,x+65,y,文字,32,col,'粗','左',605)

def 读数行(im,x,y,v,unit,颜色,限=530):
    w=文(im,x,y,显示(v),117,颜色,'数','左',限)
    文(im,x+w+20,y+18,unit,38,银,'常')

def 刻度(d,x,y,r,t,反=False):
    a=125 if 反 else -55
    for b in range(0,91,3):
        theta=radians(a+b+11*t)
        e,f=cos(theta),sin(theta)
        L=13 if b%15==0 else 5
        d.line((x+e*r,y+f*r,x+e*(r+L),y+f*(r+L)),淡 if L==13 else 灰线,2)
    弧(d,x,y,r-6,a+11*t,a+70+11*t,灰线,2)

class 镜头组:
    def __init__(self,s):
        self.s=s
        self.幕=深空()
    def 画(self,k,f,n):
        s=self.s
        星=s['星球']
        值=s['数值']
        单=s['单位']
        大=s['较大序']
        小=1-大
        半=s['指标']=='半径'
        项='平均半径' if 半 else '公转周期'
        比=s['比值']
        j=s['镜头'][k]
        构=j['构图']
        t=f/(n-1)
        q=缓(t)
        dx=round(88*t+18*k)
        dy=round(36+32*sin(t*1.7+.33*k))
        im=self.幕.crop((dx,dy,dx+1920,dy+1080))
        d=ImageDraw.Draw(im)
        def 天体(i,x,y,r,环=True):
            名=星[i]
            margin=2 if 名=='土星' and 环 else 1
            需(x-margin*r>=68 and x+margin*r<=1852 and y-r>=122 and y+r<=835,'球面超出镜头')
            角=(29 if 名=='地球' else 12 if 名=='木星' else 2)+(1 if 名 in ('天王星','金星') else -1)*(f-(n-1)*.5)*360/2048*(2 if 构=='结论' else 1)
            绘星(im,名,x,y,r,角,环)
        if 构=='设问':
            x=136+round(18*q)
            色标(im,d,x,266,'以平均半径比较' if 半 else '用地球日计时',金)
            行=分题(s['标题'])
            for i,z in enumerate(行):
                文(im,x,451+(i-(len(行)-1)/2)*134,z,112,白 if i==0 else 冰,'粗','左',775)
            文(im,x,668,'把行星看作一个体积相同的球' if 半 else '相对恒星，绕太阳一周需要多久？',34,银,'常','左',748)
            # 一前一后沿对角线相向移动，保持两颗球的轮廓分离
            ax=1302-45*q
            ay=414-18*q
            bx=1650+20*q
            by=674+18*q
            ra=157 if 星[大]=='土星' else 270
            rb=83 if 星[小]=='土星' else 119
            刻度(d,ax,ay,ra+24,t,True)
            天体(大,ax,ay,ra)
            天体(小,bx,by,rb)
            文(im,ax,ay+ra+57,星[大],32,金,'粗','中')
            文(im,bx,by-rb-48,星[小],32,冰,'粗','中')
        elif 构 in ('单看甲','单看乙'):
            i=int(构=='单看乙')
            col=金 if i==大 else 冰
            x=round((532+24*q) if i else (1388-24*q))
            y=480+round(8*sin(t*pi))
            r=211 if 星[i]=='土星' else 321
            l=1054 if i else 165
            刻度(d,x,y,r+26,t,bool(i))
            天体(i,x,y,r)
            if 半:
                量线(d,x,y,r,-37 if i else -142,t,白)
            else:
                弧(d,x,y,r+13,-90,-90+360*t,col,3)
                点(d,x+(r+13)*sin(2*pi*t),y-(r+13)*cos(2*pi*t),6,col)
            色标(im,d,l,248,('再看'+星[i]) if j['标题'].startswith('换个看') else j['标题'],col)
            文(im,l,388,星[i],125,白,'粗')
            文(im,l,525,项,36,银)
            读数行(im,l,636,值[i],单,col)
        elif 构=='对照':
            文(im,960,182,j['标题'],51,白,'粗','中',1370)
            for i in range(2):
                x,y=round(541+838*i+(-1 if i else 1)*24*q),474
                col=金 if i==大 else 冰
                if 半:
                    # 在构图容许的半径内选像素取整后比值误差最小的一组。
                    R=min(range(206,225),key=lambda a:abs(a/round(a*值[小]/值[大])-值[大]/值[小]))
                    r=round(R*值[i]/值[大])
                    弧(d,x,y,r+14,0,360,灰线,1)
                    # 两把等长标尺共用同一零点偏移和刻度，亮线严格表示半径。
                    z起=round(x-R/2)
                    z终=z起+R
                    for n格 in range(21):
                        xx=round(z起+R*n格/20)
                        d.line((xx,808,xx,808+(12 if n格%5==0 else 6)),淡,2)
                    d.line((z起,805,z终,805),灰线,2)
                    d.line((z起,805,z起+r,805),col,4)
                    点(d,z起+r,805,4,col)
                    if r<140:
                        d.line((x,y+r+33,x,682),灰线,1)
                        点(d,x,684,3,col)
                    天体(i,x,y,r,False)
                    if r>=45:量线(d,x,y,r,-35,t,白)
                else:
                    # 相同经过时间，快者恰转一圈，慢者的角位移严格按周期反比。
                    a=2*pi*t*值[小]/值[i]
                    r=165
                    弧(d,x,y,r,0,360,灰线,2)
                    if t>0:弧(d,x,y,r,-90-a*180/pi,-90,col,4)
                    for rad,c in [(36,'#583b26'),(30,'#9e622d'),(26,'#f3ab40'),(22,'#ffde7a'),(17,'#fff0bf')]:
                        点(d,x,y,rad,c)
                    天体(i,x-r*sin(a),y-r*cos(a),42,False)
                文(im,x,753,星[i]+'   '+显示(值[i])+' '+单,42,col,'粗','中',650)
            文(im,960,397,星[大]+' ÷ '+星[小],30,银,'粗','中')
            文(im,960,475,'≈ '+比,62,白,'粗','中',276)
            文(im,960,549,项+'之比（倍）',25,银,'常','中')
            if 半:文(im,960,806,'同一标尺量半径',26,银,'常','中')
            if not 半:文(im,960,667,'经过 '+显示(t*值[小])+' 天',25,淡,'常','中')
        elif 构=='比值':
            色标(im,d,153,260,项+'之比',金)
            文(im,153,388,星[大]+' ÷ '+星[小],68,白,'粗','左',700)
            a=文(im,152,565,比,166,金,'数','左',548)
            文(im,176+a,595,'倍',55,金,'粗')
            文(im,153,710,显示(值[大])+' ÷ '+显示(值[小])+'   ≈   '+比,34,银,'常','左',754)
            for row,i in enumerate((大,小)):
                y=343+row*270
                col=金 if row==0 else 冰
                天体(i,1025,y,85,False)
                文(im,1159,y-36,星[i]+'   '+显示(值[i])+' '+单,36,白,'粗','左',637)
                # 对于极端周期比，始终显示真实长度，不为可见性人为加长短杆。
                w=627*值[i]/值[大]
                d.line((1161,y+28,1788,y+28),灰线,2)
                d.line((1161,y+28,1161+w,y+28),col,9)
                d.line((1161+w,y+13,1161+w,y+43),col,2)
                点(d,1161+t*w,y+28,5,白)
            文(im,1159,742,'线长正比于'+项,26,银)
        else:
            色标(im,d,146,254,'比较结果   /   '+项,金)
            赢家=星[大]+('更大' if 半 else '的一年更长')
            文(im,144,411,赢家,109,白,'粗','左',840)
            文(im,148,584,项+'约为'+星[小]+'的',45,银,'粗')
            w=文(im,147,703,比,106,金,'数')
            文(im,170+w,721,'倍',45,金,'粗')
            x=1435-26*q
            r=199 if 星[大]=='土星' else 317
            刻度(d,x,470,r+29,t)
            天体(大,x,470,r)
        眉(im,d,s,k,j,t)
        return im

