"""独立于 Remotion 的技术验片。只作技术判断，不冒充人工总分。"""
from 生产角色 import 执行, 写
from PIL import Image
import numpy as np
import json,re,io
from fractions import Fraction

def 音量(log):
    def 末值(式):
        x=re.findall(式,log)
        return float(x[-1]) if x and 'inf' not in x[-1] else None
    return {"综合响度":末值(r"I:\s+(-?[\d.]+) LUFS"),"真峰":末值(r"Peak:\s+(-?[\d.]+) dBFS"),
            "静音秒":[float(x) for x in re.findall(r"silence_duration: ([0-9.]+)",log)],
            "黑场次数":log.count("black_start:"),"冻结次数":log.count("freeze_start:")}

def 分析(源,目标,d,字幕,总):
    结果=json.loads(执行(["ffprobe","-v","error","-count_frames","-show_streams","-show_format","-of","json",源]))
    写(d/"媒体参数.json",结果)
    视频=[t for t in 结果["streams"] if t["codec_type"]=="video"]
    音频=[t for t in 结果["streams"] if t["codec_type"]=="audio"]
    if not 视频 or not 音频:raise ValueError("声画缺轨")
    v,a=视频[0],音频[0]
    基本=["ffmpeg","-nostdin","-nostats","-xerror","-hide_banner","-i",源]
    执行(基本+["-map","0:v:0","-map","0:a:0","-vf","blackdetect=d=0.08:pic_th=0.98:pix_th=0.028,freezedetect=n=-60dB:d=2.5",
           "-af","silencedetect=noise=-48dB:d=0.85,ebur128=peak=true","-f","null","-"],日志=d/"完整解码.log",超时=160)
    值=音量((d/"完整解码.log").read_text(errors="replace"))
    画=np.frombuffer(执行(基本+["-v","error","-an","-vf","scale=320:180:flags=area,format=gray","-f","rawvideo","-"],超时=120),np.uint8).reshape(-1,180,320)
    帧数=len(画)
    if not 帧数 or 帧数>1440:raise ValueError("帧数超限")
    亮度=画.mean(axis=(1,2))
    差=np.diff(亮度)
    闪=(np.where((np.abs(差[:-1])>28)&(差[:-1]*差[1:]<0)&(np.abs(差[1:])>28))[0]+1).tolist()
    黑=np.where((画<9).mean(axis=(1,2))>.98)[0].tolist()
    字区=(画[:,154:168,18:302]>153).sum(axis=(1,2))
    空白=np.where(字区<16)[0].tolist()
    轨=np.frombuffer(执行(基本+["-v","error","-vn","-ar","48000","-ac","1","-f","f32le","-"]),dtype="<f4")
    原=np.frombuffer(执行(["ffmpeg","-v","error","-i",目标,"-f","f32le","-"]),dtype="<f4")
    def 包络(x):
        return np.sqrt((x[:len(x)//960*960].reshape(-1,960)**2).mean(axis=1))
    x,y=包络(轨),包络(原)
    n=min(len(x),len(y))
    相关=float(np.corrcoef(x[:n],y[:n])[0,1]) if n>1 and x.std()>0 and y.std()>0 else 0
    变化=float(np.abs(np.diff(画[:,30:150,:].astype(np.int16),axis=0)).mean()) if 帧数>1 else 0.
    样本=[]
    for i,m in enumerate(字幕):
        位置=m["首帧"]+m["帧数"]//2
        if 位置>=帧数:continue
        文件=d/f"抽帧{i+1}.png"
        执行(["ffmpeg","-nostdin","-v","error","-ss",str(位置/24),"-i",源,"-frames:v","1","-y",文件])
        样本.append({"帧":位置,"截图":文件.name,"预期字幕":m["字幕"]["text"]})
    时长差=abs(float(v["duration"])-float(a["duration"]))
    时码=bool(字幕) and 字幕[0]["首帧"]==0 and all(m["首帧"]+m["帧数"]==b["首帧"] for m,b in zip(字幕,字幕[1:])) and 字幕[-1]["首帧"]+字幕[-1]["帧数"]==总
    时码=时码 and all(abs(m["字幕"]["startMs"]-m["首帧"]*1000/24)<=.51 and abs(m["字幕"]["endMs"]-(m["首帧"]+m["帧数"])*1000/24)<=.51 and m["字幕"]["text"]==m["文案"] for m in 字幕)
    项={
        "流与编码":len(视频)==len(音频)==1 and v["codec_name"]=="h264" and v["pix_fmt"]=="yuv420p" and a["codec_name"]=="aac" and a["sample_rate"]=="48000",
        "分辨率与帧率":(v["width"],v["height"])==(1920,1080) and Fraction(v["avg_frame_rate"])==24,
        "完整解码计数":int(v["nb_read_frames"])==总==帧数,"声画时长":时长差<.045 and abs(float(v["duration"])-总/24)<.045,
        "黑场":not 黑 and not 值["黑场次数"],"突闪筛查":not 闪,"动态画面":变化>.08 and not 值["冻结次数"],
        "字幕时码":时码,"字幕区域有字":not 空白,"抽取镜头":len(样本)==len(字幕)>0,
        "静音":max(值["静音秒"],default=0)<1.65,"响度":值["综合响度"] is not None and -22<=值["综合响度"]<=-13,
        "真峰":值["真峰"] is not None and 值["真峰"]<-.5,"旁白对齐":相关>.87}
    return {"通过":all(项.values()),"检查":项,"帧数":帧数,"秒数":float(v["duration"]),"音画差秒":round(时长差,5),
        "包络相关":round(相关,4),"平均变化":round(变化,4),"黑帧":黑[:20],"疑似闪帧":闪[:20],"字幕缺失帧":空白[:20],
        "媒体统计":值,"抽帧":样本,"人工验收":"待审。区域亮度只筛查字幕存在，需核看文字、口播语义与节奏。未评人工总分。"}

def 质量评估师(s,d,c):
    片=s["剪辑"]
    r=分析(c["取件"]("剪辑","成片.mp4"),c["取件"]("旁白","旁白.wav"),d,片["时间轴"],片["总帧"])
    r["检查"]["事实与时间轴"]=str(s["研究"]["恒星月"]) in 片["时间轴"][5]["字幕"]["text"] and s["旁白"]["总帧"]==r["帧数"]
    r["通过"]=all(r["检查"].values())
    return r

def 复盘(s,d,c):
    q=s["质检"];问题=[名 for 名,通过 in q["检查"].items() if not 通过]
    总结={"状态":"技术通过，待人工审看" if not 问题 else "技术未通过，暂停交付","问题":问题,"版本":c["版本"],
        "指标":{"音画差秒":q["音画差秒"],"包络相关":q["包络相关"],"时长":q["秒数"]},"稳定技能自动更新":False,
        "候选":["复查 "+i+"，以失败样片作负例，重跑对应检查" for i in 问题] or ["抽查半圈对照和最后一帧，复测短黑场与正常定格的区别"],
        "版权":s["剪辑"]["范围"]+"，无授权当日热榜，不带配乐","下一步":"人工审阅、保存意见并在独立候选版执行对照测试。禁止自动发布。"}
    写(d/"候选经验.json",总结)
    return 总结
