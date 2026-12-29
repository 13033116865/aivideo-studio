"""等距圆柱纹理、正射球面采样与定向光。所有纹理在本机用固定种子生成。"""
from functools import lru_cache
from math import pi, sin, cos, radians
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops

名称 = "水星 金星 地球 火星 木星 土星 天王星 海王星".split()
倾斜 = [-13, 18, -17, 16, -11, -13, 72, 18]
气辉 = [(167,186,224),(255,204,132),(73,169,255),(255,153,100),(255,204,149),
      (255,217,162),(117,231,255),(92,162,255)]
宽,高 = 2048,1024

def 噪声源(w,h,种):
    rng=np.random.default_rng(种)
    def 噪(x,y=None):
        y=y or max(2,round(x*h/w))
        a=rng.standard_normal((y,x),dtype=np.float32)
        # 首尾周期延拓，避免经线接缝
        m=Image.fromarray(np.pad(a,((0,0),(2,2)),mode='wrap'))
        return np.asarray(m.resize((w,h),Image.Resampling.BICUBIC,box=(2,0,x+2,y)))
    return 噪

def 混色(a,b,s):
    return a+(np.float32(b)-a)*np.clip(s,0,1)[...,None]

def 渐变(t,*cols):
    p=np.clip(t,0,.99999)*(len(cols)-1)
    i=p.astype('i')
    c=np.array(cols,np.float32)
    return 混色(c[i],c[i+1],p-i.astype('f'))

def 地貌(x,y,n,m,f):
    # 手绘经纬轮廓只用于辨认大洲，海岸、地形和云层为程序示意。
    陆=Image.new('L',(宽,高))
    d=ImageDraw.Draw(陆)
    for line in [
        '-17,15 -17,21 -5,36 11,37 12,32 20,30 32,31 35,22 43,11 51,12 48,4 41,-2 40,-12 35,-18 35,-25 27,-34 18,-35 11,-19 12,-6 9,3 0,5 -8,4 -12,8',
        '35,31 44,32 49,28 53,24 59,23 54,16 44,12',
        '-9,36 -9,44 -2,44 -5,49 7,54 15,54 25,58 18,61 12,56 5,59 16,68 26,71 36,70 32,65 43,67 53,69 66,68 75,73 102,77 115,73 126,73 156,70 179,66 165,58 161,54 156,50 157,60 139,54 131,43 126,39 121,41 119,34 122,30 116,23 108,21 107,10 104,10 99,14 104,1 99,6 94,17 89,22 83,18 77,8 72,20 65,25 57,26 49,30 39,34 33,36 28,36 24,40 23,37 18,42 14,45 17,39 12,41 8,44 3,42 -1,37',
        '-6,50 1,52 -3,58 -6,58 -3,54','-10,51 -6,52 -6,55 -10,55',
        '49,-12 50,-16 46,-25 44,-23 44,-17','-55,60 -45,60 -20,70 -17,79 -34,84 -64,81 -70,75',
        '-81,9 -72,12 -60,10 -49,1 -35,-6 -40,-18 -48,-26 -57,-37 -68,-55 -74,-50 -71,-36 -70,-21 -80,-6',
        '-166,70 -123,70 -95,75 -80,65 -65,60 -55,51 -75,41 -81,24 -88,30 -98,27 -97,17 -83,12 -79,7 -90,12 -107,20 -124,41 -130,54 -152,61 -163,56',
        '113,-21 124,-14 131,-12 137,-16 143,-11 154,-25 149,-38 137,-34 132,-32 116,-35',
        '96,5 105,0 114,-8 106,-6','108,1 116,7 119,-4 113,-4','130,-3 140,-2 150,-10 135,-6','138,35 144,44 141,35 131,32'
    ]:
        d.polygon([((a+180)*宽/360,(90-b)*高/180) for a,b in
                   (map(float,p.split(',')) for p in line.split())],255)
    i,j=np.indices((高,宽),np.int32)
    land=np.asarray(陆.filter(ImageFilter.GaussianBlur(1.4)))[
        np.clip(i+(m*4+f*1.3).astype('i'),0,高-1),(j+(n*4+f*2.1).astype('i'))%宽]/np.float32(255)
    海=渐变(.37+.11*n+.06*m+.05*f+land*.75,(4,20,55),(9,54,109),(14,102,155),(49,183,182))
    沙=np.exp(-((abs(y)-23+3*n)/10)**2)
    林=渐变(.22+.1*m+.06*f+.11*n+.58*沙+.10*(abs(y)>37),
           (14,53,44),(56,95,62),(137,130,82),(214,166,101),(244,206,153))
    return 混色(海,林,land),land

@lru_cache(2)
def 纹理(名):
    k=名称.index(名)
    t=噪声源(宽,高,7421+k)
    x=np.linspace(-180,180,宽,endpoint=False,dtype='f')[None,:]
    y=np.linspace(90,-90,高,dtype='f')[:,None]
    n=t(11)+.57*t(23)+.34*t(49)
    m=t(86)+.55*t(170)+.42*t(350)
    f=t(680)+.65*t(1430)
    if 名 in ('木星','土星','金星','海王星','天王星'):
        扰动=t(16,50)+.62*t(42,105)+.42*t(130,195)+.23*t(333,410)+.15*f
        a=y+(.86*扰动+.44*n)*(2.3 if k==1 else .87)
        a+=2*np.sin(np.radians(x*3+y*7)) if k==1 else .24*m
        眼=[]
        for xx,yy,rx,ry in ([(6,-21,13,6),(-31,-30,5,3),(24,15,7,3),(-48,29,5,2.8),(42,-32,5,3)] if k==4 else
                            [(5,-18,13,6)] if k==7 else []):
            u,v=(x-xx)/rx,(y-yy)/ry
            r=np.sqrt(u*u+v*v)+.025*扰动
            theta=3.8*np.exp(-.75*r*r)
            a+=ry*(u*np.sin(theta)+v*(np.cos(theta)-1))*np.exp(-.17*r*r)
            眼.append((u,v,r))
        i=np.clip(((a+90)*20).astype('i'),0,3600)
        rng=np.random.default_rng(k)
        def 带(z):
            q=rng.standard_normal((z,1),dtype=np.float32)
            return np.asarray(Image.fromarray(q).resize((1,3601),Image.Resampling.BICUBIC))[:,0][i]
        p=.12*带(37)+.085*带(109)+.04*带(310)+.027*带(910)+.022*扰动+.018*f
        if k==4:
            棕=sum(np.exp(-((a-l)/s)**4)*v for l,s,v in
                  [(-34,3,.19),(-18,5,.36),(-9,2,.16),(12,4,.45),(24,2,.26),(36,4,.28)])
            q=.81-.22*np.minimum(1,abs(a)/50)-棕+p+.024*m
            rgb=渐变(q,(60,45,49),(145,77,46),(201,144,98),(243,208,158),(252,238,210))
            for j,(u,v,r) in enumerate(眼):
                s=.48+.23*np.sin(r*16+.48*扰动+np.arctan2(v,u)*2)+.13*m
                storm=渐变(s,(151,52,24),(226,108,57),(247,176,113)) if not j else 渐变(s,(193,153,120),(255,232,192))
                rgb=混色(rgb,[255,235,205],(1.27-r)*3)
                rgb=混色(rgb,storm,(1-r)*6)
        elif k==5:
            rgb=渐变(.72+.62*p-.36*abs(a/90)+.05*np.sin(a*.43),
                (72,89,103),(166,145,110),(238,203,147),(255,236,198))
        elif k==1:
            rgb=渐变(.56+.11*n+.65*p+.048*m+.11*np.cos(a*.29),
                   (113,56,22),(207,133,55),(252,210,137),(255,239,192))
        elif k==6:
            rgb=渐变(.45+.27*p+.36*np.abs(y/90)+.048*n,
                   (26,116,151),(108,198,213),(192,242,234))
        else:
            rgb=渐变(.48+.67*p+.06*n+.11*np.cos(a*.25),
                   (6,27,97),(29,82,178),(78,156,226),(183,218,249))
            rgb=混色(rgb,[15,42,121],(1-眼[0][2])*2)
            rgb=混色(rgb,[199,225,255],(扰动-1.6)*.7*np.exp(-((a+26)/3)**2))
    elif k==2:
        rgb,land=地貌(x,y,n,m,f)
        i,j=np.indices((高,宽),np.int32)
        b=t(33,38)+.72*t(76,88)+.54*t(170,157)+.29*t(370,320)+.19*f
        u=j+np.round(13*n+3*m+f+18*np.sin(y*.23)).astype('i')
        v=i+np.round(5*t(22)+1.3*m+.3*f+4*np.sin(x*.24+y*.17)).astype('i')
        c=b[np.clip(v,0,高-1),u%宽]
        云=np.clip((c-.35-.8*np.exp(-((abs(y)-24)/10)**2)+.2*n)*.55,0,.97)
        rgb=混色(rgb*(1-.24*np.roll(云,(3,4),(0,1))[...,None]),[252,254,255],云)
        rgb=混色(rgb,[216,236,245],(abs(y)+3*n+m-67)/6)
    else:
        if k==0:
            rgb=渐变(.54+.09*n+.076*m+.045*f,(66,60,56),(160,153,144),(227,219,196))
        else:
            rgb=渐变(.55+.12*n+.06*m+.04*f,(67,42,36),(162,68,41),(220,116,69),(255,182,116))
            rgb=混色(rgb,[248,231,214],(abs(y)+2*n-74)/5)
        rng=np.random.default_rng(k)
        for _ in range(3200 if k==0 else 550):
            r=int(2+34*rng.random()**5)
            cx,cy=rng.integers(r,宽-r),rng.integers(r,高-r)
            i,j=np.mgrid[-r:r,-r:r]/r
            h=np.sqrt(i*i+j*j)
            z=np.exp(-((h-.68)*8)**2)*(i+j)*.42-.12*(h<.7)+.13*np.exp(-((h-.79)*16)**2)
            rgb[cy-r:cy+r,cx-r:cx+r]*=(1+z[...,None])
    rgb=np.clip(rgb,0,255).astype('uint8')
    # 相邻经度平移时以双幅读取，避免每帧对整幅纹理求模。
    t=np.empty((高,宽*2,4),np.uint8)
    t[:,:宽,:3]=rgb
    t[:,:,3]=255
    t[:,宽:]=t[:,:宽]
    return t.view('uint32').reshape(-1)

@lru_cache(4)
def 投影(名,R):
    k=名称.index(名)
    w=2*R
    a=np.arange(-R,R,dtype='f')+.5
    x,y=a[None,:]/R,a[:,None]/R
    r=np.sqrt(x*x+y*y)
    z=np.sqrt(np.maximum(0,1-r*r))
    c,s=cos(radians(倾斜[k])),sin(radians(倾斜[k]))
    u=np.arctan2(x*c+y*s,z)
    v=np.arcsin(np.clip(y*c-x*s,-1,1))
    uv=((v/pi+.5)*(高-1)).round().astype('i')*宽*2+((u/(2*pi)+.5)*宽).round().astype('i')
    light=np.clip(-.735*x-.39*y+.545*z,0,1)
    d=.038+.99*light**.74
    edge=1-z
    spec=np.maximum(0,-.416*x-.22*y+.882*z)**(48 if k==2 else 12)
    fog=(edge**2.7*.60+edge**6*.63)*(.14+.86*light**.48)
    if k==0:fog*=.20
    不透明=np.clip((1-r)*R+.5,0,1)
    def 灰(a):return Image.fromarray(np.clip(a*255,0,255).astype('uint8'))
    增益=灰(d).convert('RGB')
    散射=Image.fromarray(np.clip(fog[...,None]*np.float32(气辉[k])+
             spec[...,None]*(74 if k==2 else 13)+np.float32([1,4,12])*(1-light[...,None]),0,255).astype('uint8'))
    return uv,增益,散射,灰(不透明)

def 球(名,r,角):
    R=max(22,int(round(r)))
    uv,g,h,mask=投影(名,R)
    p=纹理(名)[uv+int(round(角*宽/360))%宽].view('uint8').reshape(2*R,2*R,4)
    im=ImageChops.add(ImageChops.multiply(Image.fromarray(p).convert('RGB'),g),h)
    return im,mask

@lru_cache(3)
def 星环(r,前):
    # 土星环的前半部遮住球面，后半部由球面遮住。
    x=np.arange(-2*r,2*r,dtype='f')[None,:]/r
    y=np.arange(-r,r,dtype='f')[:,None]/r
    u=x*.974-y*.225
    v=(y*.974+x*.225)/.278
    z=np.hypot(u,v)
    b=.62+.12*np.sin(z*159)+.13*np.cos(z*68)+.05*np.cos(z*520)
    img=np.empty((*z.shape,4),np.uint8)
    img[:,:,:3]=np.clip(b[...,None]*np.float32([255,234,191]),0,255)
    img[:,:,3]=np.clip((z>=1.17)*(z<1.96)*((v>=0)==前)*
        np.where((z>1.64)&(z<1.70),.1,np.where(z<1.3,.22,.91))*244,0,255)
    return Image.fromarray(img)

def 绘星(底,名,x,y,r,角,环=True):
    r=int(round(r))
    x,y=round(x),round(y)
    有环=环 and 名=='土星'
    if 有环:
        a=星环(r,False)
        底.paste(a,(x-2*r,y-r),a)
    im,mask=球(名,r,角)
    if im.width!=2*r:
        im=im.resize((2*r,2*r),Image.Resampling.LANCZOS)
        mask=mask.resize(im.size,Image.Resampling.LANCZOS)
    底.paste(im,(x-r,y-r),mask)
    if 有环:
        a=星环(r,True)
        底.paste(a,(x-2*r,y-r),a)

def 深空():
    w,h=2160,1210
    rng=np.random.default_rng(389)
    噪=噪声源(w,h,621)
    x=np.linspace(-1,1,w,dtype='f')[None,:]
    y=np.linspace(-1,1,h,dtype='f')[:,None]
    p=噪(6)*.59+噪(13)*.32+噪(25)*.22+噪(55)*.13+噪(134)*.08+噪(277)*.045
    星云=np.exp(-((y+.53*x+.1+p*.24)/.4)**2)*np.maximum(.08,.86+p*.86)
    底=np.float32([3,8,19])+np.exp(-((x-.43)**2+(y+.2)**2)*2)[...,None]*np.float32([6,15,26])
    底+=星云[...,None]*np.float32([9,19,31])+np.exp(-((x+.68)**2+(y-.07)**2)*4)[...,None]*np.float32([11,5,14])
    底*=np.clip(1.31-.69*y*y,.45,1)[...,None]
    底+=rng.standard_normal((h,w,1),dtype='f')*.77
    im=Image.fromarray(np.clip(底,0,255).astype('uint8'))
    d=ImageDraw.Draw(im)
    for _ in range(6200):
        i,j=rng.integers(w),rng.integers(h)
        a=rng.random()**4
        col=tuple(int(q) for q in (np.float32([149,180,218])*(.21+.68*a)))
        d.point((i,j),col)
        if a>.92:
            d.point((i+1,j),tuple(q//2 for q in col))
    for i,j in rng.integers((0,0),(w,h),(62,2)):
        r=int(rng.integers(2,9))
        for z in range(r,0,-1):
            c=tuple(int(q) for q in (np.float32([179,219,255])*min(.99,(1/z)**1.05)))
            d.line((i-z,j,i+z,j),c)
            d.line((i,j-z,i,j+z),c)
    return im
