"""在已抽出的成片像素测标尺与轨迹。无需导入动画程序。"""
from 原表 import *
import numpy as np
from PIL import Image

def 量标尺(x):
    lines=[]
    for lo,hi in [(270,610),(1060,1500)]:
        row=np.flatnonzero(x[597,lo:hi].mean(axis=1)>135)
        cap=np.flatnonzero(x[593,lo:hi].mean(axis=1)>130)
        需(len(row)>20 and len(cap)>0,'标尺不可读')
        lines.append(float(np.median(cap)-row.min()))
    return lines
def 量角度(x):
    out=[]
    for lo,hi in [(190,700),(1030,1538)]:
        y=x[22:510,lo:hi];a,b,c=y.transpose(2,0,1)
        yy,xx=np.ogrid[:len(y),:y.shape[1]]
        # 日轮中心来自暖色内环。剔除彩色轨道，用左上受光轮廓加 42 像素示意球半径估计球心。
        sy,sx=np.where((a>241)&(b>183)&(b<245)&(c<157)&(yy>155)&(yy<315)&(xx>185)&(xx<325))
        需(len(sy)>100,'无日轮中心')
        Y,X=np.median(sy),np.median(sx)
        r=np.hypot(X-xx,Y-yy)
        py,px=np.where((a-b>12)&(a>75)&(b-c>6)&(r>117)&(r<212)&(abs(r-164)>5))
        需(len(px)>300,'无行星受光面')
        u,v=np.median(px),np.median(py)
        ok=(px-u)**2+(py-v)**2<57**2
        cx,cy=px[ok].min()+42,py[ok].min()+42
        需(abs(np.hypot(X-cx,Y-cy)-165)<4,'轨迹半径偏离')
        out.append(round(float(np.degrees(np.arctan2(X-cx,Y-cy))%360),3))
    return out
def 对照(d,k,证):
    m=读(d/'图解测量.json')
    需(m['摘要']==证['成片'] and m['任务']==证['任务'],'抽帧归属不符')
    ratio=float(证['原表']['原比值'])
    result=[]
    for i,n in enumerate([m['对照首尾'][0],m['中心帧'][3],m['对照首尾'][1]]):
        f=d/f'图解帧{n}.png'
        with Image.open(f) as im:x=np.asarray(im,dtype=float)
        if k=='半径':
            lengths=量标尺(x);r=lengths[1]/lengths[0]
            需(abs(r/ratio-1)<.02,'半径比不符')
            result.append(dict(帧=n,像素=lengths,实测比=r,预期比=ratio,图指纹=指(f)))
        else:
            angles=量角度(x);expected=[180*i,round(180*i/ratio,3)]
            dev=[round(abs((a-b+180)%360-180),3) for a,b in zip(angles,expected)]
            需(max(dev)<=2,'对照镜运动进度不符')
            result.append(dict(帧=n,从正上逆时针角度=angles,预期角度=expected,环形偏差度=dev,图指纹=指(f)))
    需(abs(m['测量比']/ratio-1)<.02,'长度比偏离')
    return result
