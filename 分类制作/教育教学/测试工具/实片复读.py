"""按交付成片和原始输入独立核算，对照已烧录字幕变化，另外输出全部操作状态拼图。"""
import hashlib,json,os,sys,re,subprocess,uuid,io
from pathlib import Path
from fractions import Fraction
import numpy as np
from PIL import Image,ImageDraw
根=Path(__file__).resolve().parents[1]
def 检查(ok,理由):
    if not ok:raise ValueError(理由)
检查(len(sys.argv)==2 and re.fullmatch('任务[0-9a-f]{32}',sys.argv[1]),"使用专项任务编号")
t=根/"生产任务"/sys.argv[1]
检查(t.resolve()==t and t.is_dir() and (根/"验证记录").resolve()==根/"验证记录","工作路径不符")
for p in t.rglob("*"):检查(not p.is_symlink(),"任务链接不符")
d=根/"验证记录"/("实片复读"+uuid.uuid4().hex)
d.mkdir()
print(d,flush=True)
def 读(p):return json.loads(p.read_text())
def 摘要(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def 工具(*args):
    return subprocess.check_output(args,timeout=180,stdin=subprocess.DEVNULL)
r=读(t/"交付.json")
片=t/r["成片"]
检查(片.resolve().is_relative_to(t) and 片.name=="成片.mp4","成片路径不符")
依据=读(next(t.glob("01号*/版本依据.json")))
检查(all((根/k).resolve().is_relative_to(根) and 摘要(根/k)==v for k,v in 依据["环境"]["程序"].items()),"版本不符")
实=读(next(t.glob("??号素材管理*/浏览器实测.json")))
表=实["shots"]
输入=依据["输入"]["实验"]
核算={}
for 号,key in [(-2,"均值"),(-1,"新均值")]:
    行=表[号]
    值=[int(x) for x in 行["data"]]
    检查(len(值)==4 and Fraction(sum(值),4)==Fraction(行["display"])==Fraction(输入[key]),"计算失败")
    核算[key]=[值,行["display"]]
检查(输入["选项"].count(输入["新均值"])==1 and 输入["选项"]["ABC".index(输入["答案"])]==输入["新均值"],"答案错误")
轴=读(片.parent/"时间轴.json")
帧=轴["总帧"]
字幕=(片.parent/"字幕.srt").read_text().strip().split("\n\n")
检查(len(字幕)==len(轴["镜头"])==11,"字幕数量")
def 毫秒(x):
    h,m,s,ms=map(int,re.split("[:,]",x))
    return ((h*60+m)*60+s)*1000+ms
抽取=[]
for i,(段,镜) in enumerate(zip(字幕,轴["镜头"])):
    号,时,字=段.splitlines()
    起,终=map(毫秒,时.split(" --> "))
    检查(int(号)==i+1 and 字==镜["文案"] and round(起*24/1000)==镜["首帧"] and round(终*24/1000)==镜["首帧"]+镜["帧数"],"字幕内容或时码错")
    for k,状态 in enumerate(镜["状态"]):
        切点=镜["切换"]+[1]
        抽取.append((镜["首帧"]+round(镜["帧数"]*(切点[k]+切点[k+1])/2),状态))
命令=["ffmpeg","-v","error","-xerror","-threads","2","-i",片,"-an"]
灰=工具(*命令,"-vf","crop=1712:92:104:918,scale=428:23:flags=area,format=gray","-f","rawvideo","-")
字区=np.frombuffer(灰,np.uint8).reshape(-1,23,428)
检查(len(字区)==帧,"帧数不符")
差=np.abs(np.diff(字区.astype(np.int16),axis=0)).mean(axis=(1,2))
断点=(np.flatnonzero(差>3)+1).tolist()
检查(断点==[x["首帧"] for x in 轴["镜头"][1:]],"字幕切换像素与时间轴不一致")
选="+".join(f"eq(n\\,{k})" for k,z in 抽取)
像=工具(*命令,"-vf",f"select={选},crop=1024:656:784:188,scale=512:328:flags=lanczos,format=rgb24","-fps_mode","passthrough","-f","rawvideo","-")
像=np.frombuffer(像,np.uint8).reshape(-1,328,512,3)
检查(len(像)==len(抽取)==13,"操作采样缺失")
拼=Image.new("RGB",(1552,5*354),"#0b2629")
画=ImageDraw.Draw(拼)
for i,((帧号,名),张) in enumerate(zip(抽取,像)):
    x,y=i%3*518,i//3*354
    拼.paste(Image.fromarray(张),(x,y+22))
    画.text((x+4,y+2),f"{i+1:02}    f {帧号:04}    {帧号/24:.3f} s",fill="#9ef3c7",font_size=15)
拼.save(d/"十三状态.jpg",quality=94)
报告={"任务":t.name,"成片":摘要(片),"独立计算":核算,"答案唯一":输入["答案"],"校验字幕条数":len(字幕),"按烧录字幕图像实测变化帧":断点,"实片状态":抽取,"说明":"像素变化检查与 SRT 独立解析，不使用 OCR。"}
(d/"复读记录.json").write_text(json.dumps(报告,indent=2,ensure_ascii=False)+"\n")
print(报告,flush=True)
