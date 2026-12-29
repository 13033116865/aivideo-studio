"""输入只读，输出只追加。基线由生产提交清单与质量评测原件基线交叉核对。"""
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import time
from datetime import date, datetime

程序 = Path(__file__).resolve().parent
根 = 程序.parent
项目 = 根.parent
演练 = os.environ.get("离线分区") == "隔离演练"
区 = 根/("隔离演练" if 演练 else "实测记录")
试制区 = 项目/"改稿试制/试制任务"
限制 = {"总秒数":420, "每次推理秒":75, "媒体秒":90, "单片字节":64*1024**2, "复听每片上限":3,
      "单批字节":48*1024**2,"外部费用元":0,"下载字节":0}
属性 = {"演练":演练, "用途":"本人本机非商业私用", "人工总分":None, "人工评价":None,
      "自动发布":False, "外发":False, "改动原件":False, "写入知识库":False}


def 需(ok, why):
    if not ok:
        raise ValueError(why)


def 时间():
    return datetime.now().astimezone().isoformat(timespec="milliseconds")


def 正规(p,目录=False):
    需(p.is_relative_to(项目) and ".." not in p.parts and p.resolve(strict=True) == p,"拒绝跳转或越界")
    s=p.lstat()
    需(stat.S_ISDIR(s.st_mode) if 目录 else stat.S_ISREG(s.st_mode) and s.st_nlink==1,"非独立文件或目录")
    return p


def 摘要(b):
    return hashlib.sha256(b).hexdigest()


def 指纹(p):
    需(正规(p).stat().st_size <= 限制["单片字节"],"文件过大")
    with p.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def 解析(b):
    def 独键(pairs):
        需(len(dict(pairs)) == len(pairs),"重复字段")
        return dict(pairs)
    return json.loads(b,object_pairs_hook=独键,parse_constant=lambda _:需(False,"非法数字"))


def 读(p):
    需(正规(p).stat().st_size<=4*1024**2,"记录过大")
    return 解析(p.read_bytes())


def 新建(p):
    需(p.is_relative_to(区) and ".." not in p.parts and 正规(p.parent,True),"只允许区内新增")
    p.mkdir()
    return 正规(p,True)


def 写(p,x):
    需(p.is_relative_to(区) and ".." not in p.parts and 正规(p.parent,True),"只允许区内新增")
    s=x if isinstance(x,str) else json.dumps(x,ensure_ascii=False,allow_nan=False,indent=2)+"\n"
    需(len(s.encode())<4*1024**2,"输出超限")
    with p.open("x",encoding="utf-8") as f:
        f.write(s)
        f.flush()
        os.fsync(f.fileno())


def 相对(p):
    return str(p.relative_to(项目))


def 对源(x):
    for n,h in x["指纹"].items():
        需(指纹(项目/n)==h,"原件或证据变化 "+n)


def 原件(k):
    b=索引[k]
    对源(b)
    d=项目/b["目录"]
    a=读(d/"交付.json")
    t=读(d/"任务.json")
    需(a["任务"]==t["编号"]==d.name and a["版本"]==b["版本"]==t["版本"] and
      t["用途"]=="本人私用非商业评估" and t["联网"] is t["发布"] is False and a["质检"]["通过"] is True and
      all(v is True for v in a["质检"]["检查"].values()) and 相对(d/a["成片"])==b["成片"],"原任务或权限异常")
    if k=="画中画":
        r=读(d/"演练输入/依据.json")
        需(a["发布"] is False and a["状态"]=="内部演练，非真人" and r["外发"] is r["商用"] is False and
          date.fromisoformat(r["生效日"])<=date.today()<=date.fromisoformat(r["截止日"]),"画中画授权异常或已过期")
    return {**b,"任务":d.name,"性质":{"画中画":"内部演练，非真人","教育":"虚构数据练习","企业":"虚构品牌演练"}.get(k,"内部样片")}


def 试制(任务):
    需(re.fullmatch("任务[0-9a-f]{32}",任务),"只接受试制任务全号")
    d=正规(试制区/任务,True)
    a=读(d/"交付.json")
    需(a["任务"]==任务 and a["成片"]==相对(d/"成片.mp4") and a["用途"]=="本人本机私用非商业评估"
      and a["原任务"]==Path(索引["四季"]["目录"]).name and a["费用元"]==0 and
      a["发布"] is a["外发"] is a["自动发布"] is a["事实已核实"] is False and a["人工总分"] is None
      and a["质检"]==读(d/"质检.json") and a["质检"]["通过"] is True and a["质检"]["检查"]
      and all(v is True for v in a["质检"]["检查"].values()),"试制交付条件或用途不符合")
    需(a["摘要"]==a["文件"]["成片.mp4"] and a["草稿"]==读(d/"草稿.json"),"试制绑定异常")
    b={"任务":任务,"成片":a["成片"],"目录":相对(d),"版本":a["程序版本"],"性质":"四季内部改稿，事实待核",
       "指纹":{相对(d/n):a["文件"][n] for n in ["成片.mp4","时间轴.json","字幕.srt","字幕.json","草稿.json","质检.json"]}}
    b["指纹"][相对(d/"交付.json")]=指纹(d/"交付.json")
    对源(b)
    return b


def 星球(任务):
    if 任务 in ("自测半径","自测公转"):
        d=项目/"星球动画/技术验证"/任务
        src=项目/"星球动画/测试数据"/(任务[2:]+".json")
    else:
        需(re.fullmatch("任务[0-9a-f]{32}",任务),"仅允许星球任务全号或指定验证片")
        d=项目/"星球动画/制作任务"/任务
        src=项目/"自主选题/制作任务"/任务/"分镜.json"
    a=读(d/"交付.json")
    q=读(d/"质检.json")
    需(a["任务"]==任务 and a["成片"]==相对(d/"成片.mp4") and a["技术通过"] is q["通过"] is True
      and q["检查"] and all(v is True for v in q["检查"].values()) and
      a["范围"]=="仅本人本机非商业私用评估。Tingting，无配乐，无发布。" and a["人工验收"]=="待本人完整视听，未评分"
      and a["摘要"]==a["文件"]["成片.mp4"] and a["分镜摘要"]==指纹(src),"星球输入、质检或声明异常")
    b={"任务":任务,"成片":a["成片"],"目录":相对(d),"版本":a["程序摘要"],"性质":"内部星球验证片" if 任务.startswith("自测") else "内部星球试制",
       "指纹":{相对(d/n):a["文件"][n] for n in ("成片.mp4","时间轴.json","字幕.srt","质检.json")}}
    b["指纹"].update({相对(src):a["分镜摘要"],相对(d/"交付.json"):指纹(d/"交付.json")})
    对源(b)
    return b


def 媒体命令(cmd):
    r=subprocess.run(cmd,stdin=subprocess.DEVNULL,capture_output=True,timeout=30)
    需(r.returncode==0,"媒体解码异常 "+r.stderr.decode(errors="replace")[-300:])
    return r.stdout


def 解码(p):
    需(正规(p).name=="成片.mp4" and p.stat().st_size<=限制["单片字节"],"拒绝非成片输入")
    args=["-v","error","-protocol_whitelist","file,pipe","-threads","1","-f","mov"]
    probe=["/opt/homebrew/bin/ffprobe",*args,"-show_streams","-show_format","-of","json",str(p)]
    m=解析(媒体命令(probe))
    v,=[u for u in m["streams"] if u["codec_type"]=="video"]
    a,=[u for u in m["streams"] if u["codec_type"]=="audio"]
    sec=float(a["duration"])
    需(1<=sec<=限制["媒体秒"] and a["codec_name"]=="aac" and a["sample_rate"]=="48000" and
      abs(float(v["duration"])-sec)<.045 and float(a["start_time"])==float(v["start_time"])==0 and
      v["avg_frame_rate"]=="24/1","仅支持同步起点、24 fps、单音轨 AAC 的短片")
    cmd=["/opt/homebrew/bin/ffmpeg",*args,"-nostdin","-xerror","-filter_threads","1","-i",str(p),
         "-map","0:a:0","-vn","-sn","-dn","-t",str(sec),"-ac","1","-ar","16000","-f","f32le","-"]
    t=time.monotonic()
    raw=媒体命令(cmd)
    实长=len(raw)/64000
    需(min(abs(实长-sec),abs(实长-float(v["duration"])))<=1.1/16000
      and abs(实长-sec)<.045,"解码采样数既不匹配音轨也不匹配视频")
    return raw,{"命令":cmd,"解码秒":实长,"解码减音轨标称毫秒":round((实长-sec)*1000,3),"探测命令":probe,"音轨秒":sec,"视频秒":float(v["duration"]),
        "帧数":int(v["nb_frames"]),"音轨编号":a["index"],"音频摘要":摘要(raw),"耗时秒":round(time.monotonic()-t,4)}


def 字幕表(s):
    def 毫秒(t):
        h,m,sec,ms=map(int,re.fullmatch(r"(\d\d):([0-5]\d):([0-5]\d),(\d{3})",t).groups())
        return ((h*60+m)*60+sec)*1000+ms
    out=[]
    for i,b in enumerate(re.split(r"\n\s*\n",s.strip())):
        n,t,z=b.split("\n",2)
        l,r=map(毫秒,t.split(" --> "))
        需(n==str(i+1) and z.strip() and r>l and len(z)<250,"字幕格式不符")
        out.append({"起":l,"止":r,"字":z})
    return out


def 读稿(b,帧数):
    d=(项目/b["成片"]).parent
    轴=读(d/"时间轴.json")
    镜=轴["镜头"]
    表=字幕表((d/"字幕.srt").read_text(encoding="utf-8-sig"))
    需(帧数==轴["总帧"] and len(表)==len(镜) and 1<=len(镜)<=25,"镜数或总帧不一致")
    if b["目录"].startswith("星球动画/"):
        需(轴["音乐"] is None and 轴["帧率"]==24,"星球规格不符")
        for m in 镜:
            m["稿面口播"]=m["口播"]
            m["口播"]=m["实读文本"]
            m["字幕"]={"text":m["字幕"],"startMs":round(m["首帧"]*1000/24),
                       "endMs":round((m["首帧"]+m["帧数"])*1000/24)}
    else:
        需(读(d/"字幕.json")==[m["字幕"] for m in 镜],"字幕 JSON 与时间轴不同")
    if "草稿.json" in [Path(n).name for n in b["指纹"]]:
        需(读(d/"草稿.json")["lines"]==[[m["口播"],m["字幕"]["text"]] for m in 镜],"试制版本错配")
    last=0
    行=[]
    for i,m in enumerate(镜):
        lo,hi=m["首帧"],m["首帧"]+m["帧数"]
        需(lo==last and hi>lo and 0<len(m["字幕"]["text"])<=240 and len(m.get("口播",""))<=240,"无效镜头")
        last=hi
        行.append({"镜":i+1,"起":round(lo*1000/24),"止":round(hi*1000/24),"口播":m.get("口播"),"稿面口播":m.get("稿面口播",m.get("口播")),
                "设计字幕":m["字幕"]["text"],"设计起":m["字幕"]["startMs"],"设计止":m["字幕"]["endMs"]})
    需(last==帧数,"时间轴不完整")
    return 行,表


需(根==Path("/Users/本机用户/Desktop/自动化视频与发布/智能视频工作室/听写复核")
  and os.getenv("离线分区")==区.name and os.getenv("HF_HUB_OFFLINE")=="1","仅从本机隔离入口运行")
需(指纹(程序/"原片索引.json")=="1ea6a698f20b0c6dbe49a7550ee367648f1a34863200b55b400115b11e7ff01b","索引变更")
索引=读(程序/"原片索引.json")
