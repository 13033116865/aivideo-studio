"""从六份已交付视频按字幕时间选取关键帧，只输出静态对照图与本地记录。"""
from datetime import datetime
from pathlib import Path
import json
import re
import subprocess
import sys
from PIL import Image, ImageDraw, ImageFont, ImageStat

目录 = Path(__file__).resolve().parent
sys.path.insert(0,str(目录))
from 原件核对 import 根, 证据, 指纹

def 字体(n, 粗=False):
    return ImageFont.truetype("/System/Library/Fonts/Hiragino Sans GB.ttc", n, index=int(粗))

def 毫秒(x):
    h,m,s,z = map(int, re.split("[:,]", x))
    return ((h*60 + m)*60 + s)*1000 + z

def 取帧(片, 顺序):
    路径 = 根 / 片["成片"]
    字幕 = 路径.with_name("字幕.srt").read_text("utf-8-sig").strip().split("\n\n")
    记录 = []
    for i in 顺序:
        行 = 字幕[i-1].splitlines()
        起, 止 = map(毫秒, 行[1].split(" --> "))
        记录.append({"镜号":i, "帧号从零":round((起+止)*24/2000), "原字幕":行[2]})
    选择 = "+".join("eq(n\\,%d)"%v["帧号从零"] for v in 记录)
    cmd = ["/opt/homebrew/bin/ffmpeg","-hide_banner","-nostdin","-v","error","-xerror","-filter_threads","1",
           "-protocol_whitelist","file","-f","mov","-threads","1","-i",str(路径),"-an","-map","0:v:0",
           "-vf","select="+选择+",scale=512:288:flags=lanczos","-frames:v","3","-fps_mode","passthrough",
           "-pix_fmt","rgb24","-threads","1","-f","rawvideo","pipe:1"]
    b = subprocess.check_output(cmd,timeout=65)
    size = 512*288*3
    if len(b)!=3*size or 指纹(路径)!=片["成片摘要"]:
        raise ValueError("帧数或成片指纹不符")
    imgs = [Image.frombytes("RGB",(512,288),b[k*size:(k+1)*size]) for k in range(3)]
    if len({im.tobytes() for im in imgs})!=3 or min(ImageStat.Stat(im.convert("L")).stddev[0] for im in imgs)<8:
        raise ValueError("抽帧重复或对比不足")
    return imgs, {"命令":cmd,"主题":片["主题"],"来源":片["成片"],"来源摘要":片["成片摘要"],"选取":记录}

def 制表():
    选 = [(2,5,7),(3,5,7),(3,5,6),(5,6,9),(4,5,6),(1,3,6)]
    题 = ["月球也会自转吗？","为什么会有四季","Python Requests 如何把参数变成网址",
          "用电子表格计算平均数","影子为什么会变长","弧汐光影海报台"]
    注 = ["科学科普    /    稳定版","科学科普    /    跨主题候选","开源项目解说    /    跨主题候选",
          "教育教学    /    内部虚构数据","画中画    /    内部图形讲师","企业宣传    /    内部虚构品牌"]
    图 = Image.new("RGB",(1680,2460),"#f7f6f1")
    画 = ImageDraw.Draw(图)
    墨,浅,青="#122d38","#435963","#006651"
    def 排(x,y,w,文,色=墨,粗=False,对="ls"):
        画.text((x,y),文,font=字体(w,粗),fill=色,anchor=对)
    排(56,53,22,"智能视频工作室     /     第三阶段    ·    统一入口",青,True)
    排(56,129,54,"六条专题样片抽帧",墨,True)
    排(1624,70,23,"本人本机非商业评估    /    禁止发布与外发",青,True,"rs")
    排(1624,123,22,"原片 1920 × 1080    ·    24 帧/秒    ·    每片按字幕取三个时点",浅,False,"rs")
    核 = []
    for i in range(6):
        片 = 证据(i)
        imgs,log = 取帧(片,选[i])
        y = 169+i*371
        画.line((56,y,1624,y),fill="#afbfbd",width=2)
        排(56,y+45,26,f"{i+1:02}",青,True)
        排(120,y+45,30,题[i],墨,True)
        排(1624,y+43,21,注[i]+f'    ·    {片["帧数"]} 帧',浅,False,"rs")
        for j,im in enumerate(imgs):
            图.paste(im,(56+j*528,y+64))
        核.append(log)
    排(56,2428,21,"静帧用于核对题材与画面。完整视听和人工评分待完成。",浅)
    排(1624,2428,21,"审看记录    /    18 帧",青,True,"rs")
    out = 目录/"记录"/datetime.now().strftime("抽帧%Y%m%d日%H%M%S时%f")
    out.mkdir()
    p = out/"六片十八帧.jpg"
    图.save(p,quality=94,subsampling=0)
    with Image.open(p) as im:
        im.verify()
    (out/"抽帧依据.json").write_text(json.dumps({"对照图摘要":指纹(p),"原片复读":核},ensure_ascii=False,indent=2))
    print(p)

if __name__=="__main__":
    if len(sys.argv)!=1 or (目录/"记录").resolve()!=目录/"记录":
        sys.exit("仅允许无参本地抽帧")
    制表()
