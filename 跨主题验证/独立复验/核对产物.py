"""对指定的两个既有跨主题任务作只读独立复验。结果按次追加。"""
import os,sys,subprocess,json,uuid,re,sqlite3,hashlib,math,wave
from datetime import datetime
from pathlib import Path
from contextlib import closing
根=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(根/"候选程序"))
from 基础 import 原,技能,角色顺序,读,输出,记录,指纹,摘要,版本,程序,资料区,私用
from 核验 import 研究,成稿,路由
from PIL import Image,ImageStat

def 数据(p):
    原.安全(p,根)
    for 后 in ("-wal","-journal"):
        q=原.安全(p.with_name(p.name+后),根)
        if q.exists() and q.stat().st_size:raise ValueError("数据库日志尚未合并")
    return closing(sqlite3.connect(p.as_uri()+"?mode=ro&immutable=1",uri=True))
def 核对(号):
    if not re.fullmatch("任务[0-9a-f]{32}",号):raise ValueError("非本轮编号")
    d=原.安全(输出/号,输出)
    项=读(d/"任务.json")
    交=读(d/"交付.json")
    Q=交["质检"]
    表=[]
    def 验(名,条件,说明=""):
        表.append({"检查":名,"通过":bool(条件),"观察":说明})
    验("同一题目与生产版本",号==项["编号"]==交["任务"] and 项["版本"]==交["版本"]==版本(),项["版本"])
    验("付费和发布关闭",项["用途"]==私用 and 交["耗费元"]==0 and not any(项[k] for k in ("外部素材","发布","联网","费用上限元")))
    with 数据(d/"清单.sqlite") as db:
        尝试=[list(v) for v in db.execute("SELECT * FROM 尝试 ORDER BY 序")]
        结果=db.execute("SELECT * FROM 结果").fetchall()
        验("任务规格摘要",db.execute("SELECT 摘要 FROM 规格").fetchall()==[(摘要(项),)])
    with 数据(d/"检查点.sqlite") as db:
        点=db.execute("SELECT checkpoint_id FROM checkpoints WHERE thread_id=? order by checkpoint_id",(号,)).fetchall()
        验("最终状态已持久化",len(点)>=8 and 点[-1][0]==交["检查点"],len(点))
    验("十角色及复盘完成",len(结果)==11 and 交["执行记录"]==尝试 and {r[0] for r in 结果}==set(角色顺序+["复盘"]))
    验("总预算",len(尝试)<=项["最多执行"] and sum(v[4]-v[3] for v in 尝试)<项["最大运行秒"] and 交["占用字节"]<项["最大字节"] and Q["帧数"]<=项["最大帧数"],{"次数":len(尝试),"累计工作秒":round(sum(v[4]-v[3] for v in 尝试),3),"字节":交["占用字节"]})
    验("研究员自动重试",[t[5] for t in 尝试 if t[1]=="研究员"]==["失败","成功"])
    验("剪辑只执行一次",[t[5] for t in 尝试 if t[1]=="视频剪辑师"]==["已提交后中断"])
    时间段={v[1]:v[3:5] for v in 尝试}
    for a,b in (("素材管理","视觉设计师"),("音频导演","动画设计师")):
        重合=min(时间段[a][1],时间段[b][1])-max(时间段[a][0],时间段[b][0])
        验(a+"和"+b+"并行",重合>0,round(重合,6))
    验("剪辑汇合",时间段["视频剪辑师"][0]>=max(时间段["动画设计师"][1],时间段["音频导演"][1]))
    索={v[0]:v[1:] for v in 结果}
    映={};链={"输入":项};数=0;技=技能()
    for 角 in 角色顺序+["复盘"]:
        格,名,内容,文件=索[角]
        p=原.安全(d/名,d)
        j=读(p/"交接.json")
        约=j["技能"]; 键=约["output"]
        映[键]=p
        入={k:链[k] for k in 约["inputs"].split()}
        验(角+"输入及输出",j["任务编号"]==号 and j["输入"]==入 and j["输入摘要"]==格==摘要([摘要(项),入,约]) and 读(p/(键+".json"))==json.loads(内容))
        验(角+"文件指纹",原.清单(p)==json.loads(文件),len(json.loads(文件)))
        数+=len(json.loads(文件))
        if 角 in 技:验(角+"候选执行",约==技[角] and 约["revision"]=="1.1.0",约["name"])
        链[键]=json.loads(内容)
    片=映["剪辑"]/"成片.mp4"
    码=指纹(片)
    验("交付指向真实产物",原.安全(d/交["成片"],d)==片 and 交["质检"]==链["质检"] and 交["复盘"]==链["复盘"])
    日志,=[p.parent for p in 记录.glob("中断恢复*/中断时.json") if 读(p)["任务"]==号]
    for 名 in ("中断时","恢复","重复恢复"):
        x=读(日志/(名+".json"))
        验(名+"同件未重写",x["成片摘要"]==码 and x["原始渲染摘要"]==指纹(片.with_name("画面.mp4")) and x["修改纳秒"]==片.stat().st_mtime_ns and x["编号"]==片.stat().st_ino and x.get("退出码",0)==0,码)
    验("已完成重启无节点重跑",not re.search(r"^\d+号",(日志/"重复恢复.log").read_text(),re.M))
    研=研究(链["选题"])
    验("按主题重选资料并复算实验",研==链["研究"] and 成稿(研)==链["脚本"],研["资料摘要"])
    验("来源标识有效",all(set(j["来源"])<=研["事实"].keys() and j["来源"] for j in 链["脚本"]["句子"]))
    剪=链["剪辑"];镜=剪["时间轴"]
    验("模板一致",剪["模板"]==链["选题"]["模板"]==链["分镜"]["模板"]==链["动画"]["模板"],剪["模板"])
    验("无未授权素材",not 链["素材"]["外发"] and not 链["素材"]["发布"] and 剪["音乐"] is None)
    if 剪["模板"]=="参数实验":
        图=映["素材"]/"本地实验.png"
        验("实测截图与轨道素材相同",指纹(图)==指纹(映["素材"]/"纹理/本地实验.png")==链["素材"]["图形"][0]["指纹"])
        验("页面呈现实测标准输出",all(x in (映["素材"]/"截图过程.log").read_text() for x in 研["实验"]["终端"]) and not 研["实验"]["已发送"])
    else:
        行=研["实验"]["观测"]
        样=链["动画"]["验证"]["至日"]
        验("两个至日轴向固定且向阳投影相反",样[0]["北轴"]==样[1]["北轴"] and 样[0]["北轴向阳投影"]>0>样[1]["北轴向阳投影"])
        验("半球与两分日",行[0]["北"]==行[2]["南"] and 行[1]["北"]["昼长"]==12 and 行[0]["南"]["昼长"]<12<行[0]["北"]["昼长"],行)
    验("Remotion完整帧日志","已完成 01 "+str(Q["帧数"]) in (映["剪辑"]/"渲染.log").read_text())
    验("逐条字幕",读(映["剪辑"]/"字幕.json")==[m["字幕"] for m in 镜] and len(镜)==len(Q["抽帧"]))
    srt=(映["剪辑"]/"字幕.srt").read_text().strip().split("\n\n")
    def ms(t):
        h,m,s,z=map(int,re.split("[:,]",t))
        return ((h*60+m)*60+s)*1000+z
    验("SRT 时码与画面文字",len(srt)==len(镜) and all(int(t.splitlines()[0])==i+1 and t.splitlines()[2]==m["文案"] and list(map(ms,t.splitlines()[1].split(" --> ")))==[m["字幕"]["startMs"],m["字幕"]["endMs"]] for i,(t,m) in enumerate(zip(srt,镜))))
    with wave.open(str(映["旁白"]/"旁白.wav")) as wav:
        验("旁白精确到整帧",wav.getnframes()==2000*Q["帧数"] and wav.getframerate()==48000)
    验("质检全部通过",Q["通过"] is True and len(Q["检查"])==16 and all(Q["检查"].values()),Q["检查"])
    验("不代替人工验收",交["人工复核"]["人工总分"] is None and 链["复盘"]["稳定技能自动更新"] is False)
    def 令(*cmd):return subprocess.check_output(cmd,timeout=90,stdin=subprocess.DEVNULL)
    令("ffmpeg","-nostdin","-v","error","-xerror","-i",片,"-map","0:v:0","-map","0:a:0","-f","null","-")
    验("独立全片解码",True)
    戳=json.loads(令("ffprobe","-v","error","-select_streams","v:0","-show_entries","frame=best_effort_timestamp_time","-of","json",片))["frames"]
    偏差=max(abs(float(v["best_effort_timestamp_time"])-i/24) for i,v in enumerate(戳))
    验("逐帧时间戳",len(戳)==Q["帧数"] and 偏差<.00001,偏差)
    样图=[]
    for i,m in enumerate(Q["抽帧"]):
        图=映["质检"]/m["截图"]
        图像数据=令("ffmpeg","-v","error","-nostdin","-ss",str(m["帧"]/24),"-i",片,"-frames:v","1","-f","image2pipe","-c:v","png","-")
        样图.append(图像数据==图.read_bytes() and m["预期字幕"]==镜[i]["文案"])
    验("逐镜复抽与原截图相同",all(样图),len(样图))
    return {"任务":号,"主题":项["主题"],"模板":剪["模板"],"版本":项["版本"],"成片摘要":码,"成片":str(片.relative_to(根)),
        "文件数":数,"复核数":len(表),"通过数":sum(t["通过"] for t in 表),"检查":表,"质检":Q,"恢复记录":str(日志.relative_to(根))}

if __name__=="__main__":
    if len(sys.argv)!=3 or sys.argv[1]==sys.argv[2]:raise SystemExit("需指定两个不同编号")
    目录=记录/("双片独立复验"+uuid.uuid4().hex)
    原.安全(目录,记录).mkdir()
    print(目录,flush=True)
    报=[核对(k) for k in sys.argv[1:]]
    ok=len({j["模板"] for j in 报})==2 and all(j["复核数"]==j["通过数"] for j in 报)
    总={"时间":datetime.now().astimezone().isoformat(),"通过":ok,"作品":报}
    with (目录/"自动测试报告.json").open("x") as f:json.dump(总,f,ensure_ascii=False,indent=2)
    with (目录/"自动测试报告.md").open("x") as f:
        print("# 双片交叉复验\n\n"+总["时间"]+" · 私人非商业评估 · 无人工评分\n",file=f)
        for j in 报:
            print(f'## {j["主题"]}\n\n[成片](../../{j["成片"]}) · {j["通过数"]}/{j["复核数"]} 项通过 · {j["文件数"]} 份清单文件\n\n成片 SHA-256 为 '+chr(96)+j["成片摘要"]+chr(96)+"。\n\n|检查|结果|\n|---|---|",file=f)
            for i in j["检查"]:print("|"+i["检查"]+"|"+("通过" if i["通过"] else "失败")+"|",file=f)
            print("",file=f)
            print(j["任务"],j["通过数"],j["复核数"],[v["检查"] for v in j["检查"] if not v["通过"]])
    sys.exit(0 if ok else 1)
