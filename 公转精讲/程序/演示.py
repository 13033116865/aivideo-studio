"""本片专属画面。所有进度、经过天数和过线事件只取自同一个时钟。"""
from 编导 import *
from math import pi,tau,sin,cos,exp
from functools import lru_cache
from PIL import Image, ImageDraw, ImageChops, ImageFilter, ImageColor
from 行星 import 深空,球,噪声源
from 画面 import 文,排版,缓
from bisect import bisect_right
算=读(根/'依据/周期复算.json')
V,M=map(float,(算['金星'],算['火星']))
余=M-3*V
配=读(根/'音轨/时间轴.json')
轴=配['镜头']
总=配['总帧']
需([z['字幕'] for z in 轴]==[x[1] for x in 稿] and 总==1747,'本版按分句录音编排，请核对时间轴')
白='#f6f6ee';金='#ffd276';橙='#ff875f';青='#89e5e6';灰='#b8c9d6';暗='#48637b'
X,Y=617,448
内,外=172,301
# 在共同时轴上改变教学播放速度，节点间两颗星始终取相同的 t。
节点=[(368,0.),(418,0.),(595,V),(660,1.075*V),(724,2*V),(816,3*V),(906,3*V+2.5),(991,M),(1051,M)]
def 天数(f):
    if f<=节点[0][0]:return 0.
    for (l,a),(r,b) in zip(节点,节点[1:]):
        if f<=r:
            u=(f-l)/(r-l)
            return a+(b-a)*(.55*u+.45*缓(u))
    return M
def 状态(f):
    t=天数(f)
    return {'帧':f,'地球日':t,'金星圈':t/V,'火星圈':t/M,'亮格':math.floor(t/V+1e-10)}
def 起落(t):return min(1,max(0,t))
def 圈位(x,y,r,u):return (round(x+r*cos(tau*u)),round(y-r*sin(tau*u)))
def 点(d,x,y,r,col):
    d.ellipse((round(x-r),round(y-r),round(x+r),round(y+r)),fill=col)
def 线(d,xy,c,w=2):d.line([round(x) for x in xy],c,w)
def 混(c1,c2,t):
    return tuple(round(a*(1-t)+b*t) for a,b in zip(ImageColor.getrgb(c1),ImageColor.getrgb(c2)))
def 标(im,x,y,t,n=35,c=白,style='粗',a='左',w=1630):
    return 文(im,x,y,str(t),n,c,style,a,w)
@lru_cache(10)
def 光源(r,c,power):
    u=np.arange(-r,r+1,dtype='f')/r
    q=np.hypot(u[None,:],u[:,None])
    return Image.fromarray(np.clip((np.exp(-q*q*6)-.0025)[...,None]*np.float32(ImageColor.getrgb(c))*power,0,255).astype('uint8'))
def 晕(im,x,y,r,c,power=.3):
    a=光源(r,c,power)
    dx,dy=round(x)-r,round(y)-r
    im.paste(ImageChops.add(im.crop((dx,dy,dx+2*r+1,dy+2*r+1)),a),(dx,dy))
def 星芒(im,x,y,r,c):
    晕(im,x,y,70,c,.68)
    d=ImageDraw.Draw(im)
    pts=[]
    for i in range(8):
        a=i*pi/4
        l=r*(.17 if i%2 else 1)
        pts.append((x+l*cos(a),y+l*sin(a)))
    d.polygon(pts,白)
    点(d,x,y,4,白)
@lru_cache(5)
def 日面(r):
    a=np.arange(-r,r,dtype='f')/r
    h=np.hypot(a[None,:],a[:,None])
    n=噪声源(2*r,2*r,399)
    g=np.clip(1-h**3+.13*n(13)+.22*n(r)+.1*n(2*r),0,1)
    rgb=np.float32([255,133,49])+np.float32([0,102,129])*g[...,None]
    return Image.fromarray(rgb.astype('uint8')),Image.fromarray(np.clip((1-h)*r*255,0,255).astype('uint8'))
def 太阳(im,x,y,r,f):
    晕(im,x,y,r*4,'#ff7f23',.61)
    晕(im,x,y,r*2,'#ffcd58',.62)
    pic,mask=日面(r)
    im.paste(pic.rotate(f*.19,resample=Image.Resampling.BILINEAR),(x-r,y-r),mask)
    d=ImageDraw.Draw(im)
    for k in range(18):
        a=20*k+f*.28
        u=r+3+k%4
        d.arc((x-u,y-u,x+u,y+u),a,a+6+k%7,'#ffbb6090',1)
def 行星(im,i,x,y,r,f,面向=None):
    x,y=round(x),round(y)
    pic,mask=球(('金星','火星')[i],r, (1 if i==0 else -1)*(f*360/2048*(1.8 if r<100 else .92))+33*i)
    col=(金,橙)[i]
    if 面向 is not None:
        # 原球面主光从左上方入射。轨道模型内转向太阳。
        pic=pic.rotate(面向*360+.488*180/pi,resample=Image.Resampling.BICUBIC)
        晕(im,x,y,85,col,.45)
        d=ImageDraw.Draw(im)
        d.ellipse((x-r-4,y-r-4,x+r+4,y+r+4),outline=col,width=2)
    im.paste(pic,(x-r,y-r),mask)
def 弧(d,x,y,r,start,end,c,width=2):
    if end<=start:return
    d.arc((x-r,y-r,x+r,y+r),-end*360,-start*360,c,width)
def 轨道(im,x,y,r,u,c,f,完整=False,大小=32,种=0,偏=0.):
    # 抗锯齿环，轨迹只覆盖正在进行的这一圈。
    S=2
    L=r+24
    a=Image.new('RGBA',(L*2*S,L*2*S))
    d=ImageDraw.Draw(a)
    mid=S*L
    rad=r*S
    d.ellipse((mid-rad,mid-rad,mid+rad,mid+rad),outline='#54718b',width=3)
    amount=u%1
    if abs(amount)<1e-8 and u>.5:amount=1
    for j in range(60):
        e=圈位(mid,mid,rad+7,j/60)
        h=圈位(mid,mid,rad+(20 if j%5==0 else 12),j/60)
        d.line((e,h),fill='#637988' if j%5==0 else '#364a5f',width=3)
    if 完整:弧(d,mid,mid,rad+2,偏,偏+amount,c,6)
    for i in range(18):
        b=偏+u-.13+.13*i/18
        弧(d,mid,mid,rad+5,max(偏,b),b+.009,混('#334256',c,i/18),10)
    a=a.resize((2*L,2*L),Image.Resampling.LANCZOS)
    im.paste(a,(x-L,y-L),a)
    px,py=圈位(x,y,r,u+偏)
    行星(im,种,px,py,大小,f,u+偏)
    return px,py
def 定向(im,x,y,r,f):
    d=ImageDraw.Draw(im)
    for dx in range(76,r+62,15):线(d,(x+dx,y,x+dx+7,y),灰,2)
    for s in [r]:
        d.polygon([(x+s-7,y-51),(x+s+7,y-51),(x+s,y-41)],白)
    星芒(im,x+r+86,y,17+5*sin(f*.075),青)
def 栏(im,title,slug='均速圆轨道示意   /   尺寸非等比'):
    d=ImageDraw.Draw(im)
    d.ellipse((101,64,135,98),outline=金,width=2)
    d.arc((95,71,141,91),5,185,灰,2)
    点(d,130,68,4,金)
    标(im,158,81,title,28,灰)
    标(im,1819,80,slug,25,灰,'常','右')
def 刻字(im,x,y,label,c):
    d=ImageDraw.Draw(im)
    点(d,x,y,6,c)
    标(im,x+23,y,label,31,c)
def 大星(im,名,x,y,r,f):
    晕(im,x,y,462,橙 if 名 else 金,.21)
    行星(im,名,x,y,r,f)
def 星轨纹(im,x,y,rx,ry,角,f):
    a=Image.new('RGBA',(2*rx+10,2*rx+10))
    d=ImageDraw.Draw(a)
    d.ellipse((5,rx+5-ry,rx*2+5,rx+5+ry),outline='#90bcc88d',width=2)
    pos=tau*(f*.0018+.06)
    点(d,rx+5+rx*cos(pos),rx+5+ry*sin(pos),6,白)
    a=a.rotate(角,resample=Image.Resampling.BILINEAR)
    im.paste(a,(x-rx-5,y-rx-5),a)
def 片头(im,f,end=False):
    栏(im,'行星历法   /   金星与火星','NASA  /  JPL     ·     恒星公转周期')
    k=f-1634 if end else f
    u=缓(k/(110 if end else 79))
    x,y=1492-round(51*u),372+round(14*u)
    星轨纹(im,1405,489,470,223,29,k+97)
    大星(im,1,x,y,225,k+74)
    大星(im,0,1177+53*u,607-37*u,243,k+45)
    if not end:
        标(im,130,300,'火星过一年，',99,白)
        标(im,130,461,'金星能过',113,白)
        标(im,130+round(22*(1-u)),617,'几个新年？',137,金)
        标(im,138,798,'从同一刻出发，数一数完整的圈。',35,灰,'常')
    else:
        标(im,128,269,'火星一年，金星过了',59,白)
        标(im,123,435,'三个新年',132,金)
        标(im,134,600,'再加约 13 个地球日',58,白)
        标(im,138,774,'会合预报还需要真实的轨道和位置。',34,灰,'常')
    标(im,1798,864,'星体及间距示意',24,灰,'常','右')
def 规则(im,f):
    栏(im,'先定一年的起点')
    x,y,r=585,487,311
    u=缓((f-149)/103) if f<271 else 1+(f-271)/97
    定向(im,x,y,r,f)
    轨道(im,x,y,r,u,金,f,True,49,0)
    太阳(im,x,y,74,f)
    标(im,978,417,'远方恒星',28,青,'粗','中')
    if f<149:
        星芒(im,657+round(315*缓((f-81)/66)),487,13,青)
    if f<271:
        标(im,1120,306,'对准同一个方向',61,白)
        标(im,1120,453,'绕日一圈',91,金)
        标(im,1120,601,'记作一年',64,白)
        标(im,1120,740,'起点不计入新年',32,灰,'常')
    else:
        标(im,1120,302,'平均公转周期',69,白)
        标(im,1120,437,'一圈用时',81,金)
        标(im,1120,582,'真实公转有快有慢',39,灰,'常')
        标(im,1120,665,'这里用匀速演示',39,灰,'常')
def 时钟(im,f,t):
    x0,x1=157,1763
    d=ImageDraw.Draw(im)
    y=850
    p=x0+(x1-x0)*t/M
    线(d,(x0,y,x1,y),暗,4)
    for a in range(0,686,10):
        h=x0+(x1-x0)*a/M
        线(d,(h,y+9,h,y+(22 if a%50==0 else 15)),灰 if a%50==0 else 暗,2)
    线(d,(x0,y,p,y),青,5)
    for i,a in enumerate((0,V,2*V,3*V,M)):
        x=x0+(x1-x0)*a/M
        col=(金 if i in (1,2,3) else 白) if t>=a-.00001 else 灰
        线(d,(x,y-12,x,y+11),col,3)
        if i!=4:标(im,x,803,'0' if not i else f'{a:.1f}',30,col,'英','中')
        else:标(im,x,894,'687',30,白,'英','中')
    标(im,x0,894,'地球日',25,灰,'常')
    点(d,p,850,9,青)
    点(d,p,850,4,白)
def 格子(im,f,count):
    d=ImageDraw.Draw(im)
    for j,hit in enumerate((595,724,816)):
        x=1145+184*j
        c=金 if count>j else 暗
        k=起落((f-hit)/23)
        if 0<k<1:晕(im,x+79,438,138,金,.55*sin(pi*k))
        d.rounded_rectangle((x,389,x+158,483),radius=16,fill=c if count>j else '#0a1a2a',outline=c,width=3)
        标(im,x+79,436,f'{j+1:02}',51,'#372413' if count>j else '#708599','数','中')
def 右读(im,f,t):
    count=状态(f)['亮格']
    标(im,1140,222,f'{t:.1f}',100,白,'数')
    标(im,1558,233,'地球日',36,青)
    刻字(im,1156,339,'金星过了几个新年？',金)
    格子(im,f,count)
    刻字(im,1156,572,'火星这一年',橙)
    p=t/M
    d=ImageDraw.Draw(im)
    线(d,(1147,632,1672,632),暗,9)
    线(d,(1147,632,1147+525*p,632),橙,9)
    for j in (1,2):
        h=1147+525*j/3
        线(d,(h,619,h,645),白,2)
    点(d,1147+525*p,632,8,白)
    if count==0:msg='从零出发' if t<.001 else f'已走完 {p:.1%}'
    elif count==1:msg='第一格时，火星走了 32.7%'
    elif count==2:msg='第二格时，火星走了 65.4%'
    else:msg='第三格时，火星走了 98.1%'
    if count:
        mark=1147+525*count*V/M
        线(d,(mark,603,mark,656),金,2)
        d.polygon([(mark-7,665),(mark+7,665),(mark,657)],金)
    标(im,1143,709,msg,37,白,'粗','左',662)
def 放大(im,f,t):
    d=ImageDraw.Draw(im)
    k=起落((t-3*V)/余)
    标(im,1130,228,'最后一小段' if f<991 else '火星满一年',67,白)
    标(im,1133,338,'放大时间尺   /   地球日',32,青)
    l,r=1138,1744
    y=470
    线(d,(l,y,r,y),暗,5)
    线(d,(l,y,l+(r-l)*k,y),金,6)
    for i in range(14):
        x=l+(r-l)*i/13
        线(d,(x,y-12,x,y+(24 if i in (0,13) else 10)),灰,2)
    点(d,l+(r-l)*k,y,9,白)
    for x,txt in ((l,'674.1'),(r,'687.0')):
        标(im,x,420,txt,34,白,'数','中')
    标(im,l,542,'金星三圈',31,金,'粗','中')
    标(im,r,542,'火星一圈',31,橙,'粗','中')
    标(im,1136,670,'金星又走了 '+f'{max(t-3*V,0):.1f}'+' 天',47,白)
    标(im,1136,748,'第 4 年刚刚开始' if f<991 else '金星 3 圈，再加约 13 天',36,金,'粗')
def 比赛(im,f):
    t=天数(f)
    栏(im,'同一时间，两个进度','匀速圆轨道示意   /   同步变速播放   /   非等比')
    定向(im,X,Y,外,f)
    轨道(im,X,Y,外,t/M,橙,f,True,34,1)
    轨道(im,X,Y,内,t/V,金,f,True,32,0)
    太阳(im,X,Y,61,f)
    for tx,ty,s,c in [(148,277,'火星',橙),(148,378,'金星',金)]:
        刻字(im,tx,ty,s,c)
    时钟(im,f,t)
    if 816<=f<906:
        # 将最后 1.9% 的弧用不断收拢的瞄准线标出。
        tx,ty=圈位(X,Y,外,t/M)
        q=缓((f-816)/89)
        d=ImageDraw.Draw(im)
        r=round(111-62*q)
        for j in range(4):
            d.arc((tx-r,ty-r,tx+r,ty+r),j*90+f*1.4,j*90+f*1.4+49,青,3)
    if f>=991:
        # 火星到站，扫过完整外轨。此时日数留在终点，不虚增计时。
        arc=缓((f-991)/60)
        d=ImageDraw.Draw(im)
        弧(d,X,Y,外+round(12+42*arc),0,1,混(橙,'#203446',arc),3)
        弧(d,X,Y,外+round(7+21*arc),0,1,混(金,'#203446',arc),2)
    if f<906:右读(im,f,t)
    else:放大(im,f,t)
def 计算(im,f):
    栏(im,'把圈数换回时间','数据   NASA / JPL    ·    单位为地球日')
    d=ImageDraw.Draw(im)
    x0,x1=192,1730
    w=(x1-x0)*V/M
    if f<1274:
        标(im,171,217,'一个火星年里，能放下几个金星年？',66,白)
        for y,lab,c in [(410,'金星',金),(591,'火星',橙)]:
            标(im,92,y,lab,31,c)
        for i in range(3):
            l=x0+i*w
            r=x0+(i+1)*w
            d.rounded_rectangle((l+2,367,r-2,453),radius=9,fill='#544327',outline=金,width=2)
            p=起落((f-1052-i*18)/25)
            if p>.05:d.rounded_rectangle((l+2,367,l+2+(w-4)*p,453),radius=9,fill='#ae7d31' if p<.74 else 金)
            标(im,(l+r)/2,410,'224.7',48,'#30220d' if p>.74 else 白,'数','中')
        d.rounded_rectangle((x0,553,x1,629),radius=10,fill=橙)
        标(im,960,591,'687.0',48,'#391e19','数','中')
        for x in (x0+3*w,x1):线(d,(x,343,x,533),青,3)
        星芒(im,x1-14,507,11+4*sin(f*.14),青)
        # 扫过两列时间段，突出末端的余量
        h=起落((f-1122)/123)
        xmark=round(x0+(x1-x0)*h)
        if f>=1122:
            线(d,(x0,666,xmark,666),青,3)
            点(d,xmark,666,7,青)
        if f<1152:
            标(im,960,771,'3 × 224.7 ≈ 674.1 天',75,金,'粗','中')
        else:
            # 直接绘制数学减号，避开中文字体缺失的 U+2212。
            左='687.0'
            右='674.1 ≈ 12.9 天'
            a=排版(左,72,'粗',1050,0).width
            b=排版(右,72,'粗',1050,0).width
            xm=round(960+(a-b)/2)
            标(im,xm-56,744,左,72,白,'粗','右')
            线(d,(xm-25,744,xm+25,744),白,7)
            标(im,xm+56,744,右,72,白,'粗','左')
            标(im,960,853,'约 13 个地球日',49,金,'粗','中')
    else:
        大星(im,0,1432-round(34*缓((f-1274)/96)),473,306,f)
        标(im,144,261,'687 ÷ 224.7 ≈ 3.06 圈',57,白)
        标(im,137,449,'3 个完整的圈',94,金)
        标(im,146,624,'尾数还不够再过一次年',49,白)
        格子位置=ImageDraw.Draw(im)
        for i in range(4):
            x=149+i*178
            格子位置.rounded_rectangle((x,733,x+151,764),radius=8,fill=金 if i<3 else 暗)
            if i==3:格子位置.rectangle((x,733,x+9,764),fill=金)
def 正午(im,f):
    栏(im,'别把年和日混在一起','从北侧俯看   /   太阳日示意   /   非等比')
    x,y=562,498
    晕(im,x,y,462,金,.2)
    pic,mask=球('金星',294,60+f*.18)
    im.paste(pic.rotate(207.96,resample=Image.Resampling.BICUBIC),(x-294,y-294),mask)
    day=缓((f-1425)/82)
    u=day
    d=ImageDraw.Draw(im)
    # 以太阳方向为参考，在旋转示意盘上跟踪同一地点。
    arm=344
    弧(d,x,y,arm,0,1,'#49677d',3)
    弧(d,x,y,arm,1-u,1,金,5)
    for off in range(0,115,14):线(d,(x+297+off,y,x+303+off,y),白,2)
    太阳(im,1040,y,56,f)
    tx,ty=圈位(x,y,arm,-u)
    晕(im,tx,ty,65,青,.65)
    点(d,tx,ty,13,青)
    点(d,tx,ty,6,白)
    if f<1424:
        标(im,1205,321,'约 13 天',88,金)
        标(im,1207,491,'用地球日计时',56,白)
        标(im,1210,644,'一天按 24 小时计',36,灰,'常')
    else:
        标(im,1200,292,'金星太阳日',72,白)
        标(im,1200,421,'同一地点',44,青)
        标(im,1200,555,'正午到下一次正午',53,金,'粗','左',609)
        标(im,1200,690,'蓝点标记同一地点',32,灰,'常')
def 起点(im,f):
    栏(im,'换个起点，再看一次','假设位置   /   匀速圆轨道示意')
    k=max(0,(f-1522)/112)
    t=k*130
    定向(im,X,Y,外,f)
    轨道(im,X,Y,外,t/M,橙,f,True,37,1,.38)
    轨道(im,X,Y,内,t/V,金,f,True,33,0)
    太阳(im,X,Y,63,f)
    for r,u,col in [(外,.38,橙),(内,0,金)]:
        x,y=圈位(X,Y,r,u)
        ImageDraw.Draw(im).ellipse((x-15,y-15,x+15,y+15),outline=col,width=3)
    标(im,1130,288,'同一时刻',78,白)
    标(im,1130,439,'不同起点',89,青)
    标(im,1130,602,'周期告诉我们要走多久',40,白)
    标(im,1130,688,'起点决定当时在哪里',40,灰,'常')
@lru_cache(1)
def 幕():return 深空()
def 背景(f):
    # 星野持续微移，另加少量渐隐变化的近处星光。
    x=round(116+103*sin(f*.0028-.6))
    y=round(58+51*sin(f*.0039))
    im=幕().crop((x,y,x+1920,y+1080))
    d=ImageDraw.Draw(im)
    for j in range(26):
        i=(147*j-97-f*.16)%1920
        h=130+(j*177)%670
        点(d,i,h,1.4,混('#283e55','#d6ecf9',.5+.5*sin(j*5.3+f*.06)))
    return im
场表=[(0,片头),(81,规则),(368,比赛),(1052,计算),(1370,正午),(1522,起点),(1634,lambda im,f:片头(im,f,True))]
分点=[z['首帧'] for z in 轴]
def 画(f):
    im=背景(f)
    n=bisect_right([a for a,_ in 场表],f)-1
    l,scene=场表[n]
    scene(im,f)
    if n and f-l<7:
        old=背景(f)
        场表[n-1][1](old,l-1)
        im=Image.blend(old,im,缓((f-l+1)/8))
    d=ImageDraw.Draw(im)
    线(d,(104,926,1816,926),'#2a4051',1)
    线(d,(104,926,104+1712*(f+1)/总,926),金,2)
    z=轴[bisect_right(分点,f)-1]
    文(im,960,978,z['字幕'],49,白,'粗','中',1662,3)
    return im
