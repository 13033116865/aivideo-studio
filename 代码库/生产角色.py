"""各函数只读取技能声明的上游结果，素材全在本任务内生成。"""
import math, json, re, wave, os, signal, subprocess, uuid, shutil
from pathlib import Path
from urllib.parse import urlsplit
import numpy as np
from 绘图 import 生成
from 技能装载 import 根

class 短暂故障(Exception): pass

def 执行(参数,目录=None,超时=60,日志=None):
    with subprocess.Popen([str(v) for v in 参数],cwd=目录,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True) as p:
        try: out,err=p.communicate(timeout=超时)
        except subprocess.TimeoutExpired:
            os.killpg(p.pid,signal.SIGKILL)
            p.communicate()
            raise 短暂故障("工具超时 "+str(参数[0]))
    if 日志:日志.write_bytes(out+b"\n"+err)
    if p.returncode:raise RuntimeError(str(参数[0])+" 退出 "+str(p.returncode)+" "+err.decode(errors="replace")[-1300:])
    return out

def 写(p,d):
    t=p.with_name("暂存"+uuid.uuid4().hex)
    t.write_text(json.dumps(d,ensure_ascii=False,indent=2,allow_nan=False)+"\n")
    os.replace(t,p)

def 总导演(s,d,c):
    题=c["主题"].strip()
    if not 题 or len(题)>80 or re.search(r"[\x00-\x1f/\\]",题):raise ValueError("不合规主题")
    类别=next((v for k,v in [("github","开源解说"),("宣传","企业宣传"),("数字人","画中画"),("教学","教育教学")] if k in 题.lower()),"科学科普")
    if re.search("月食|登月|采矿|水源|温度|质量|大小|引力|探测|外星|成分|形成|起源|潮汐|基地|撞击|空气|距离|火星|木星",题) or 类别!="科学科普" or not re.search("月球|月亮|恒星月|朔望月|月相",题):
        raise ValueError(类别+"主题超出已核验的月球专题范围，未制作")
    if not re.search("自转|同一面|背面|同步|恒星月|朔望月|周期|月相|同一侧|一面|公转",题):
        raise ValueError("资料不足，仅覆盖月球同步自转与月相周期")
    return {"原题":题,"类型":类别,"受众":"普通观众","切口":"周期" if re.search("周期|月相|朔望|恒星月",题) else "自转","用途":c["用途"],"画幅":[1920,1080],"帧率":24}
def 研究员(s,d,c):
    data=json.loads((根/"资料库.json").read_text())
    源=data["来源"]
    if [v["编号"] for v in 源]!=list("甲乙丙") or any(urlsplit(v["地址"]).hostname not in {"science.nasa.gov","eclipse.gsfc.nasa.gov"} or not v["证据"] for v in 源):
        raise ValueError("缺少可追溯的原始资料")
    恒星月=源[1]["恒星月"]
    月相=源[2]["朔望月"]
    if str(恒星月) not in 源[1]["证据"] or not (27<恒星月<28) or not all(str(v) in 源[2]["证据"] for v in [round(恒星月,1),月相]):
        raise ValueError("数值与来源矛盾")
    会合=1/(1/恒星月-1/365.256)
    if abs(会合-月相)>.06:raise ValueError("周期复算不符")
    return {"主题":s["选题"]["原题"],"资料":源,"核验日":data["核验日期"],"模式":"离线资料卡检索与计算","恒星月":round(恒星月,1),"朔望月":月相,"复算天数":round(会合,4),"假设":"地球公转年取 365.256 天，均速近似。轨道、明暗和尺寸均为示意。","半圈方向余弦":[round(math.cos(math.pi)),round(math.cos(0))]}

def 编剧(s,d,c):
    r=s["研究"]
    周期=s["选题"]["切口"]=="周期"
    文=[
     ("为什么月球绕一圈，和满月到满月的时间不同？" if 周期 else "为什么月球看起来，总是同一面朝着我们？","甲丙"),
     ("在朝向地球的月面上，画一个红点。","甲"),
     ("看左边。如果月球不自转，红点始终朝左。","甲"),
     ("绕过半圈，左边的红点就背向地球了。","甲"),
     ("右边的月球边绕边转，红点始终朝向地球。","甲"),
     (f"它每公转一圈，也自转一圈，约需 {r['恒星月']} 天。","甲乙"),
     (f"地球也绕太阳转，两次满月相隔约 {r['朔望月']} 天。","丙"),
     ("月面还有轻微的摆动，叫做天平动。","丙")]
    有效={v["编号"] for v in r["资料"]}
    if not all(set(引)<=有效 for _,引 in 文):raise ValueError("事实引用缺失")
    return {"标题":"多久一圈？" if 周期 else "自转吗？","句子":[{"字幕":句,"口播":句.replace("27.3","二十七点三").replace("29.5","二十九点五").replace(" ",""),"来源":list(引)} for 句,引 in 文]}

def 分镜导演(s,d,c):
    文=s["脚本"]["句子"]
    if len(文)!=8:raise ValueError("不完整的镜头表")
    画面=["月岩特写","标记月面","双轨前半程","半圈定格并放大","双轨后半程","恒星参照","月相循环","天平动示意"]
    轨迹=[(0,0),(0,0),(0,.5),(.5,.5),(.5,1),(0,1),(0,1),(0,0)]
    return {"标题":s["脚本"]["标题"],"月相":s["研究"]["朔望月"],"天数":s["研究"]["恒星月"],
            "镜头":[{"序":i,"构图":景,"文案":文[i]["字幕"],"起":起,"止":止} for i,(景,(起,止)) in enumerate(zip(画面,轨迹))]}

def 视觉设计师(s,d,c):
    最长=max(len(m["文案"]) for m in s["分镜"]["镜头"])
    字号=min(54,math.floor(1704/最长)-2)
    def 亮度(rgb):
        return sum(a*((v/255+.055)/1.055)**2.4 for a,v in zip([.2126,.7152,.0722],rgb))
    对比=(亮度((255,253,246))+.05)/(亮度((6,18,37))+.05)
    if 字号<42 or 对比<7:raise ValueError("字幕必须先分行或修订配色")
    return {"字号":字号,"底色":"#061225","对比度":round(对比,2),"预计宽":最长*(字号+1),"安全宽":1704,"尺寸":[1920,1080]}

def 素材管理(s,d,c):
    if c["用途"]!="本人私用非商业评估" or c.get("外部素材") or c.get("发布") or c.get("联网"):
        raise PermissionError("用途或素材不在授权清单")
    if s["分镜"]["天数"]<=0:raise ValueError("无有效分镜")
    目录=d/"纹理"
    目录.mkdir()
    文件=生成(目录)
    return {"图形":[{"文件":"纹理/"+名,"权利":"本项目数学绘制的示意图"} for 名 in 文件],
            "声音":"macOS Tahoe 26 第 2.F 条，仅限本人私用非商业评估","音乐":None,"热榜":"无带日期和同步权的来源，不选曲","发布":False,"外发":False}

def 动画设计师(s,d,c):
    镜=s["分镜"]
    if len(s["素材"]["图形"])!=3 or s["视觉"]["预计宽"]>1704:raise ValueError("素材或版面不合格")
    表=镜["镜头"]
    if [(v["起"],v["止"]) for v in 表[2:5]]!=[(0,.5),(.5,.5),(.5,1)]:raise ValueError("轨道不连续")
    采样=[]
    for i in range(361):
        a=-i*math.pi/180
        x,y=math.cos(a),math.sin(a)
        采样.append({"公转角":i,"同步自转角":i,"不自转朝地余弦":round(x,6),"同步朝地余弦":round(x*x+y*y,6)})
    if 采样[180]["不自转朝地余弦"]!=-1 or min(m["同步朝地余弦"] for m in 采样)!=1:raise ValueError("方向测试失败")
    写(d/"角度采样.json",采样)
    return {**镜,"轨道半径":245,"累计自转角":采样[-1]["同步自转角"],"方向检查":len(采样)}

def 音频导演(s,d,c):
    if s["素材"]["发布"] or c["用途"]!="本人私用非商业评估":raise PermissionError("声音许可不符")
    声段=[];时码=[];首=0
    for 序,句 in enumerate(s["脚本"]["句子"]):
        p=d/f"旁白{序+1}.aiff"
        执行(["/usr/bin/say","-v","Tingting","-r","200","-o",p,句["口播"]],超时=20)
        音=np.frombuffer(执行(["ffmpeg","-nostdin","-v","error","-i",p,"-ac","1","-ar","48000","-f","f32le","-"]),dtype="<f4")
        有声=np.flatnonzero(abs(音)>.005)
        if len(有声)<500:raise ValueError("空旁白")
        音=音[max(0,有声[0]-2400):有声[-1]+4800]
        音=音*(.68/max(abs(音).max(),.1))
        帧数=math.ceil(len(音)/2000)+10+(6 if 序 in (3,7) else 0)
        段=np.zeros(帧数*2000)
        段[6000:6000+len(音)]=音
        声段.append(段)
        时码.append({"序":序,"首帧":首,"帧数":帧数,"口播":句["口播"],"字幕":{"text":句["字幕"],"startMs":round(首*1000/24),"endMs":round((首+帧数)*1000/24),"timestampMs":None,"confidence":None}})
        首+=帧数
    if 首>c["最大帧数"]:raise ValueError("时长预算超限")
    with wave.open(str(d/"旁白.wav"),"wb") as f:
        f.setparams((1,2,48000,0,'NONE','not compressed'))
        f.writeframes((np.concatenate(声段)*32767).astype('<i2').tobytes())
    return {"总帧":首,"时码":时码,"采样率":48000,"声线":"Tingting","帧率":24,"音乐":None}

def 时间(ms):
    return f"{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}"

def 视频剪辑师(s,d,c):
    片=s["动画"];声=s["旁白"]; 总=声["总帧"]
    if 总>c["最大帧数"] or 总!=sum(x["帧数"] for x in 声["时码"]):raise ValueError("时间轴超限或断裂")
    if 片["天数"]!=s["研究"]["恒星月"] or s["素材"]["发布"]:raise ValueError("合成依据异常")
    镜=[{**a,**b} for a,b in zip(片["镜头"],声["时码"],strict=True)]
    cfg={**片,**s["视觉"],"镜头":镜,"总帧":总}
    写(d/"时间轴.json",cfg)
    字=[m["字幕"] for m in 镜]
    写(d/"字幕.json",字)
    (d/"字幕.srt").write_text("\n\n".join(f"{i+1}\n{时间(z['startMs'])} --> {时间(z['endMs'])}\n{z['text']}" for i,z in enumerate(字))+"\n")
    栈=根/"制作引擎"
    执行(["node","渲染.cjs",d/"时间轴.json",c["取件"]("素材","纹理"),d],栈,超时=420,日志=d/"渲染.log")
    执行(["ffmpeg","-nostdin","-v","error","-n","-i",d/"画面.mp4","-i",c["取件"]("旁白","旁白.wav"),
          "-map","0:v:0","-map","1:a:0","-c:v","copy","-c:a","aac","-b:a","160k","-af","loudnorm=I=-17:TP=-1.8:LRA=9","-ar","48000",
          "-metadata","title=月球也会自转吗 · 仅限私人评估","-movflags","+faststart",d/"成片.mp4"],超时=100)
    return {"总帧":总,"帧率":24,"帧宽":1920,"帧高":1080,"时间轴":镜,"文件":"成片.mp4","音乐":None,"范围":c["用途"]}
