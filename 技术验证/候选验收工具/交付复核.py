"""从集中交付副本重新解码、抽帧、比字幕并与原件逐一核对，仅写独立运行记录。"""
import hashlib
import json
import os
import re
import subprocess
import sys
import uuid
from datetime import datetime
from pathlib import Path
from PIL import Image, ImageChops, ImageStat

工具 = Path(__file__).resolve().parent
项目 = 工具.parents[1]
sys.path.insert(0, str(项目 / "知识库"))
from 核对 import 要求, 受控, 指纹, 读, 证据

任务 = "任务989dc4a9f8324cd2bb3dfade315f49e2"
指纹值 = "e47c4d84c44f0e33f190e2366a2b99bb1881f622fee9db460854de8e2e319ccb"
目录 = 受控(项目 / "交付成果" / "首条科普片", True)
定版 = 受控(目录 / "月球也会自转吗（定版）.mp4")
清单 = 读(目录 / "原件对照.json")

def 耗时命令(命令):
    return subprocess.check_output(命令, timeout=100, stdin=subprocess.DEVNULL)

def 毫秒(t):
    h,m,s,v = map(int,re.split("[:,]",t))
    return ((h*60+m)*60+s)*1000+v

def 复核():
    本片 = 证据(项目 / "产出视频" / 任务)
    要求(清单["任务"] == 任务 and 清单["生产版本"] == 本片["生产版本"], "任务版本冲突")
    要求(指纹(定版) == 指纹值 == 本片["成片摘要"], "定版摘要不符")
    项 = 清单["明细"]
    要求(清单["副本总数"] == len(项) == len({k["副本"] for k in 项}) == 20, "副本不完整")
    名单 = 受控(目录 / "副本校验.sha256").read_text().splitlines()
    要求(名单 == [k["SHA256"]+"  "+k["副本"] for k in 项], "两份清单冲突")
    for k in 项:
        原 = 受控(项目 / k["项目内原件"])
        副 = 受控(目录 / k["副本"])
        要求(副.is_relative_to(目录) and not 原.is_relative_to(目录) and not 原.samefile(副), "不是独立副本")
        要求(指纹(原) == k["SHA256"] == 指纹(副) and 原.stat().st_size == 副.stat().st_size == k["字节"], "文件不符 " + k["副本"])
    for p in 目录.rglob("*"):
        要求(not p.is_symlink(), "交付区不允许链接")
        受控(p, p.is_dir())
    要求(list(目录.rglob("*.mp4")) == [定版], "混入其他版本")
    报 = 目录 / "自动化报告"
    质 = 读(报 / "成片质检.json")
    for 名,数 in [("原自动测试报告",54),("独立复验报告",56)]:
        r = 读(报 / (名 + ".json"))
        要求(r["任务"] == 任务 and r["成片指纹"] == 指纹值 and r["质检"] == 质
            and r["通过数"] == r["总数"] == 数 and r["人工评分"] is None, "回归报告不符")
    探 = json.loads(耗时命令(["ffprobe","-v","error","-count_frames","-of","json","-show_streams",定版]))
    v,a = 探["streams"]
    要求(v["codec_name"]=="h264" and a["codec_name"]=="aac" and a["sample_rate"]=="48000"
        and [v["width"],v["height"],v["avg_frame_rate"]]==[1920,1080,"24/1"]
        and int(v["nb_read_frames"])==823==质["帧数"] and float(v["duration"])==质["秒数"],"探测参数不符")
    耗时命令(["ffmpeg","-v","error","-xerror","-nostdin","-i",定版,"-map","0:v:0","-map","0:a:0","-f","null","-"])
    句 = 读(目录 / "字幕与时间轴/定版字幕.json")
    镜 = 读(目录 / "字幕与时间轴/定版时间轴.json")["镜头"]
    srt = 受控(目录 / "定版字幕.srt").read_text().strip().split("\n\n")
    要求(len(srt)==len(句)==len(镜)==len(质["抽帧"])==8, "字幕条数不符")
    总览 = Image.open(目录 / "定版八镜总览.jpg").convert("RGB")
    要求(总览.size == (1080,1216), "总览尺寸有变")
    图证 = []
    for i,(行,字,景,图) in enumerate(zip(srt,句,镜,质["抽帧"])):
        序,时间,文 = 行.strip().splitlines()
        要求(int(序)==i+1 and 文==字["text"]==图["预期字幕"]==景["文案"] and 景["字幕"]==字
            and list(map(毫秒, 时间.split(" --> ")))==[字["startMs"],字["endMs"]], "字幕时码或文字不符")
        帧 = 图["帧"]
        文件 = 受控(目录 / "定版抽帧" / f"第{i+1:02}镜第{帧:03}帧.png")
        数据 = 耗时命令(["ffmpeg","-nostdin","-v","error","-ss",str(帧/24),"-i",定版,"-frames:v","1","-f","image2pipe","-c:v","png","-"])
        要求(数据 == 文件.read_bytes(), "重新抽帧不一致")
        x,y = i%2*540, i//2*304
        原图 = Image.open(文件).convert("RGB").resize((540,304))
        格子 = 总览.crop((x,y,x+540,y+304))
        误差 = max(ImageStat.Stat(ImageChops.difference(原图, 格子)).mean)
        要求(误差 < 6, "预览拼图对应格差异过大")
        图证.append({"帧":帧,"重新抽取与副本字节一致":True,"字幕及时码一致":True,
                    "摘要":hashlib.sha256(数据).hexdigest(),"拼图单通道最大平均绝对差":round(误差,4)})
    return {"复核时间":datetime.now().astimezone().isoformat(),"任务":任务,"成片摘要":指纹值,
            "原件与独立副本逐件一致":len(项),"副本总字节":sum(v["字节"] for v in 项),
            "硬链接与符号链接":0,"视频文件数":1,"视频帧数":int(v["nb_read_frames"]),
            "视频秒数":float(v["duration"]),"声画完整解码通过":True,"复抽证据":图证,
            "总览核对":"按两列四行缩放，逐格 RGB 单通道平均绝对差均小于 6，满量程 255。",
            "人工总分":None,"公开发布":False}

if __name__ == "__main__":
    结果 = 复核()
    记录 = 受控(工具 / "独立运行", True) / ("交付复核"+uuid.uuid4().hex+".json")
    with 记录.open("x", encoding="utf-8") as f:
        json.dump(结果,f,ensure_ascii=False,indent=2)
    print(记录, 结果["原件与独立副本逐件一致"],len(结果["复抽证据"]),结果["视频帧数"])
