"""从 4bb1abc 的验证.py 派生，限定只读定版，负例放在候选工具内。"""
import json, sys, time, uuid, sqlite3, os, re, wave, subprocess
from contextlib import closing
from types import SimpleNamespace
from pathlib import Path
from unittest.mock import patch
from copy import deepcopy
from datetime import datetime
from 临时链接 import 临时越界链接
工具=Path(__file__).resolve().parent
sys.path.insert(0,str(工具.parents[1]/"代码库"))
import 工作室 as 核
import 生产角色 as 制
import 成片检查 as 检
from 技能装载 import 加载,角色顺序,根

def 读取(p):return json.loads(p.read_text())
def 参数(**kw):
    r=dict(主题=None,用途=None,恢复=None,步数=None,重试=None,帧数=None,短暂失败=None,中断=None,提交后中断=None)
    return SimpleNamespace(**{**r,**kw})

def 复测(编号):
    if 编号!="任务989dc4a9f8324cd2bb3dfade315f49e2":raise ValueError("编号不合法")
    目录=核.安全(核.产出/编号,核.产出)
    报=读取(目录/"交付.json")
    for 数据 in ("清单.sqlite","检查点.sqlite"):
        核.安全(目录/数据,目录)
        for 后缀 in ("-wal","-journal"):
            旁=核.安全(目录/(数据+后缀),目录)
            if 旁.exists() and 旁.stat().st_size:raise RuntimeError("检测到未合并数据库日志")
    本轮=核.安全(工具/"独立运行"/("复查"+uuid.uuid4().hex))
    本轮.mkdir()
    案例=本轮/"案例"
    界外=本轮/"同级空目录"
    界外.mkdir()
    案例.mkdir()
    用例=[]
    def 验(项,条件,观察=""):
        用例.append({"检查":项,"通过":bool(条件),"观察":str(观察)})
    def 拒(项,函数,错误,提示):
        try:函数()
        except Exception as e:验(项,isinstance(e,错误) and 提示 in str(e),type(e).__name__+" "+str(e)[:130])
        else:验(项,False,"未拦截")
    with closing(sqlite3.connect((目录/"清单.sqlite").as_uri()+"?mode=ro&immutable=1",uri=True)) as db:
        已存=db.execute("SELECT * FROM 结果").fetchall()
        尝试=db.execute("SELECT * FROM 尝试 ORDER BY 序").fetchall()
    with closing(sqlite3.connect((目录/"检查点.sqlite").as_uri()+"?mode=ro&immutable=1",uri=True)) as db:
        点数=db.execute("SELECT count(*) FROM checkpoints WHERE thread_id=?",(编号,)).fetchone()[0]
        点=db.execute("SELECT count(*) FROM checkpoints WHERE thread_id=? AND checkpoint_id=?",(编号,报["检查点"])).fetchone()[0]
    映射={a:目录/c for a,b,c,d,e in 已存}
    值={a:json.loads(d) for a,b,c,d,e in 已存}
    技能=加载()
    验("九项技能动态装载与调用",len(技能)==9 and all(读取(映射[k]/"交接.json")["技能"]==v for k,v in 技能.items()),", ".join(j["name"] for j in 技能.values()))
    验("十个角色和独立复盘",set(映射)==set(角色顺序+["复盘"]),len(映射))
    验("源版本与任务版本一致",报["版本"]==核.版本(),报["版本"])
    验("检查点持久化",点数>=8 and 点==1,点数)
    验("逐件文件指纹",all(核.清单(目录/c)==json.loads(e) for a,b,c,d,e in 已存),sum(len(json.loads(e)) for a,b,c,d,e in 已存))
    验("任务及步骤唯一",len(set(读取(d/"交接.json")["操作编号"] for d in 映射.values()))==len(映射))
    时间={x[1]:x[3:5] for x in 尝试}
    for a,b in [("视觉设计师","素材管理"),("动画设计师","音频导演")]:
        同时=min(时间[a][1],时间[b][1])-max(时间[a][0],时间[b][0])
        验(a+"与"+b+"执行重叠",同时>0,round(同时,5))
    验("剪辑等待双分支",时间["视频剪辑师"][0]>=max(时间["音频导演"][1],时间["动画设计师"][1]))
    结果链={"输入":读取(目录/"任务.json")}
    for 角 in 角色顺序+["复盘"]:
        j=读取(映射[角]/"交接.json");k=j["技能"]
        验(角+"输入与上游逐字段匹配",j["输入"]=={i:结果链[i] for i in k["inputs"].split()})
        结果链[k["output"]]=值[角]
    重试=[x for x in 尝试 if x[1]=="研究员"]
    中断=[x for x in 尝试 if x[1]=="视频剪辑师"]
    验("研究员失败后自动重试",len(重试)==2 and [x[5] for x in 重试]==["失败","成功"])
    验("提交后中断恢复且不重复渲染",len(中断)==1 and 中断[0][5]=="已提交后中断" and bool(list(目录.glob("失败记录*.json"))))
    MP4=核.安全(目录/报["成片"],目录)
    指纹=核.指纹(MP4)
    记录=核.项目/"技术验证"/"运行记录"
    指纹据=[f for f in 记录.glob("*指纹.txt") if 编号 in f.read_text() and 指纹 in f.read_text()]
    验("中断前后成片一致",bool(指纹据),指纹)
    验("Remotion真实渲染",("已完成 01 "+str(报["质检"]["帧数"])) in (映射["视频剪辑师"]/"渲染.log").read_text())
    验("禁止发布与配乐降级",值["素材管理"]["发布"] is False and 值["视频剪辑师"]["音乐"] is None and 报["耗费元"]==0)
    验("不伪造人工总分",报["人工复核"]["人工总分"] is None and sum(报["人工复核"]["权重"])==100)
    验("完整质检报告",报["质检"]==值["质量评估师"] and len(报["质检"]["检查"])>=15 and all(报["质检"]["检查"].values()),报["质检"]["帧数"])
    验("八张抽帧",len(list(映射["质量评估师"].glob("抽帧*.png")))==8)
    验("字幕与镜头一致",读取(映射["视频剪辑师"]/"字幕.json")==[m["字幕"] for m in 值["视频剪辑师"]["时间轴"]])
    with wave.open(str(映射["音频导演"]/"旁白.wav")) as wf:
        验("帧与采样边界一致",wf.getnframes()==报["质检"]["帧数"]*2000)
    验("再次全片解码",subprocess.run(["ffmpeg","-v","error","-nostdin","-xerror","-i",MP4,"-map","0:v:0","-map","0:a:0","-f","null","-"],timeout=90).returncode==0)
    if (记录/"定版试播.log").exists():
        日志=(记录/"定版试播.log").read_text(errors="replace")
        if str(MP4.name) in 日志 and 编号 in 日志:
            时间点=re.findall(r"(\d+\.\d+) A-V:",日志)
            验("FFplay 空设备播放至片尾",bool(时间点) and float(时间点[-1])>=报["质检"]["秒数"]-.3,时间点[-1] if 时间点 else "无统计")
    拒("未授权发布拦截",lambda:制.素材管理({},案例,{"用途":"公开发布"}),PermissionError,"授权")
    拒("素材外部路径拦截",lambda:制.素材管理({},案例,{"用途":核.私用,"外部素材":["外来"]}),PermissionError,"授权")
    拒("越界任务号",lambda:核.运行(参数(恢复="../../")),ValueError,"编号")
    拒("路径越界",lambda:核.安全(案例.parent,案例),PermissionError,"越界")
    with 临时越界链接(案例,界外) as 链:
        拒("链接跳转",lambda:核.安全(链/"虚拟文件",案例),PermissionError,"越界")
    验("正常分支临时链接已移除",not os.path.lexists(链) and 界外.is_dir())
    try:
        with 临时越界链接(案例,界外) as 链:
            raise InterruptedError("主动中断链接用例")
    except InterruptedError:
        验("异常分支临时链接已移除",not os.path.lexists(链) and 界外.is_dir() and not list(界外.iterdir()))
    拒("无关话题拒绝套片",lambda:制.总导演({},案例,{"主题":"月球基地如何选址"}),ValueError,"超出")
    改=deepcopy(结果链);改["研究"]["资料"].pop(1)
    拒("编剧拒绝缺失来源",lambda:制.编剧(改,案例,{}),ValueError,"引用")
    改=deepcopy(结果链);改["脚本"]["句子"].pop()
    拒("分镜拒绝缺句",lambda:制.分镜导演(改,案例,{}),ValueError,"镜头表")
    改=deepcopy(结果链);改["分镜"]["镜头"][0]["文案"]="长"*100
    拒("字幕宽度越界",lambda:制.视觉设计师(改,案例,{}),ValueError,"字幕")
    改["分镜"]["镜头"][4]["止"]=.75
    拒("动画角度异常",lambda:制.动画设计师(改,案例,{}),ValueError,"轨道")
    拒("音频用途拦截",lambda:制.音频导演(结果链,案例,{"用途":"商业"}),PermissionError,"许可")
    拒("剪辑帧预算拦截",lambda:制.视频剪辑师(结果链,案例,{"最大帧数":1}),ValueError,"超限")
    with patch.object(核,"产出",案例):
        拒("累计预算拦截",lambda:核.运行(参数(步数=1)),RuntimeError,"预算耗尽")
        预算任务=next(案例.glob("任务*"))
        拒("重启不能刷新总预算",lambda:核.运行(参数(恢复=预算任务.name)),RuntimeError,"预算耗尽")
        拒("禁止恢复时篡改预算",lambda:核.运行(参数(恢复=预算任务.name,步数=10)),ValueError,"不可修改")
        next(预算任务.glob("*/选题.json")).write_text("{}")
        拒("内容损坏拒绝恢复",lambda:核.运行(参数(恢复=预算任务.name)),ValueError,"产物被改动")
        拒("零重试上限生效",lambda:核.运行(参数(重试=0,短暂失败="研究员")),制.短暂故障,"临时错误")
        另=next(f for f in 案例.glob("任务*") if f!=预算任务)
        拒("重启不能刷新角色重试",lambda:核.运行(参数(恢复=另.name)),RuntimeError,"角色重试耗尽")
    伪=案例/"资料库.json"
    资料=读取(根/"资料库.json");资料["来源"][1]["恒星月"]=29.5
    制.写(伪,资料)
    with patch.object(制,"根",案例):
        拒("研究拒绝错误周期",lambda:制.研究员(结果链,案例,{}),ValueError,"数值")
    坏=案例/"黑场静音.mp4"
    制.执行(["ffmpeg","-nostdin","-v","error","-f","lavfi","-i","color=black:s=320x180:r=24:d=2","-f","lavfi","-i","anullsrc=r=48000:cl=mono:d=2","-c:v","libx264","-c:a","aac",坏])
    负=检.分析(坏,映射["音频导演"]/"旁白.wav",案例,[],48)
    制.写(案例/"负样本检测.json",负)
    验("黑屏静音与缺字幕负例",not 负["通过"] and all(not 负["检查"][k] for k in ["黑场","静音","字幕区域有字","旁白对齐"]),负["媒体统计"])
    复=检.复盘({"剪辑":结果链["剪辑"],"质检":负},案例,{"版本":报["版本"]})
    验("负例写入改进候选且不改稳定技能",len(复["问题"])>0 and not 复["稳定技能自动更新"] and 报["版本"]==核.版本())
    验("月相切口独立选择",制.总导演({},案例,{"主题":"月相周期为什么比公转长","用途":核.私用})["切口"]=="周期")
    总数=len(用例);合格=sum(t["通过"] for t in 用例)
    报告={"生成时间":datetime.now().astimezone().isoformat(),"任务":编号,"通过数":合格,"总数":总数,"成片指纹":指纹,"检查项":用例,"质检":报["质检"],"人工评分":None}
    制.写(案例/"自动测试报告.json",报告)
    文=["# 核心工作流回归测试", "",报告["生成时间"]+" · "+编号,"",f"**{合格}/{总数} 通过**。仅供本人私用评估，未做人工评分。","","|用例|结果|观察|","|---|---|---|"]
    for 项 in 用例:文.append("|"+项["检查"]+"|"+("通过" if 项["通过"] else "失败")+"|"+项["观察"].replace("|","／").replace("\n"," ")+"|")
    (案例/"自动测试报告.md").write_text("\n".join(文)+"\n")
    print(案例,合格,总数)
    for 行 in 用例:
        if not 行["通过"]:print(行)
    return int(合格!=总数)
if __name__=="__main__":sys.exit(复测(sys.argv[1]))
