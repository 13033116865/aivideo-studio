"""仅用本地数学噪声、球面法线和凹坑绘制天体，无外部纹理。"""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

def 生成(目录):
    随机 = np.random.default_rng(37204)
    def 噪声(w, h, n):
        a = 随机.normal(size=(max(2,int(n*h/w)),n)).astype("float32")
        return np.asarray(Image.fromarray(a).resize((w,h),Image.Resampling.BICUBIC))
    def 色(a):
        return np.array(a,dtype=np.float32)
    def 保存(名,a):
        Image.fromarray(np.clip(a,0,255).astype("uint8")).save(目录 / (名+".png"),compress_level=3)

    w,h=1920,1080
    y,x=np.mgrid[0:h,0:w].astype('float32')
    星云=sum(噪声(w,h,n)*v for n,v in [(6,.35),(18,.22),(44,.14),(130,.08),(670,.035)])
    雾=np.exp(-((x-w*.71)**2+(y-h*.44)**2)/560000)*np.maximum(.1,1+星云)
    布=色([5,13,30])+雾[...,None]*色([15,29,52])+随机.normal(0,1.9,(h,w,1))
    原图=Image.fromarray(np.clip(布,0,255).astype('uint8'))
    画=ImageDraw.Draw(原图,"RGBA")
    for i in range(1600):
        a,b=随机.integers([0,0],[w,h])
        r=随机.choice([0,1,2],p=[.7,.285,.015])
        画.ellipse((a-r,b-r,a+r+1,b+r+1),fill=(183,219,255,int(随机.integers(30,170))))
    原图.save(目录/"星野.png")
    n=968
    y,x=np.mgrid[-1:1:complex(n),-1:1:complex(n)].astype("float32")
    z=np.sqrt(np.maximum(0,1-x*x-y*y))
    罩=np.minimum(1,z*100.)
    def 球(名,像):
        保存(名,np.dstack([像,罩*255]))
    # 地形高度由多尺度噪声和球面陨坑构成，方向标记与纹理一起转动。
    纹=sum(噪声(n,n,i)*v for i,v in [(8,.62),(18,.27),(40,.15),(95,.12),(320,.07),(968,.05)])
    海=np.clip((纹-.1)*2,0,1)
    细=噪声(n,n,n)
    高=细*.11+噪声(n,n,240)*.16+噪声(n,n,70)*.14
    for i in range(870):
        a,b=随机.uniform(-.98,.98,2)
        if a*a+b*b>.98:continue
        r=随机.uniform(.04,.135) if i<18 else .004+随机.power(.42)*.028
        方=(slice(max(0,int((b+1-r*1.6)*n/2)),int((b+1+r*1.6)*n/2)+1),
           slice(max(0,int((a+1-r*1.6)*n/2)),int((a+1+r*1.6)*n/2)+1))
        距=np.sqrt((x[方]-a)**2+(y[方]-b)**2)/r
        高[方]+=min(8,r*120)*(.7*np.exp(-((距-.92)/.14)**2)-.85*np.clip(1-距**3,0,1))
    dy,dx=np.gradient(高)
    明暗=np.clip(.36+.68*z-.19*x-.21*y+.27*dx+.36*dy+细*.049-.28*海,.19,1.15)
    月=明暗[...,None]*色([228,216,190]) + (1-z)[...,None]*色([2,11,24])
    球("月岩",月)
    海洋=色([23,84,155])+(z+.28*纹)[...,None]*色([10,65,67])
    陆=np.clip((纹+.2*np.sin(5*y+3*x)-.16)*9,0,1)[...,None]
    地=海洋*(1-陆)+(色([58,150,135])+(纹*.6)[...,None]*色([90,54,6]))*陆
    云=np.clip((噪声(n,n,12)*.55+噪声(n,n,60)*.19+纹*.28-.09)*.95,0,.78)
    云=np.roll(云,50,axis=0)
    地=地*(1-云[...,None])+云[...,None]*色([210,242,241])
    地=地*np.clip(.35+z*.72-y*.2-x*.26,.17,1.1)[...,None]+(1-z)[...,None]**4*色([35,143,187])
    球("地球",地)
    return ["星野.png","月岩.png","地球.png"]
