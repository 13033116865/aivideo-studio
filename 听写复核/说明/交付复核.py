"""交付批次回归。只读原件，结果输出到标准输出，不调用 ASR。"""
from pathlib import Path
import ast
import hashlib
import json
import os
import re
import subprocess
import sys
import datetime
import html

根=Path(__file__).resolve().parents[1]
项目=根.parent
旧="批次2026122701252048aaa7c53b"
新="批次202612270127226d0681e487"
负="批次202612270125044926648991"
定位={旧:"标注3533a555",新:"标注75f431a2"}
记录={"开始":datetime.datetime.now().astimezone().isoformat(),"执行":[],"检查":[],"媒体":[],"复算":[]}

def 检(名,ok):
    if not ok:
        raise ValueError(名)
    记录["检查"].append(名)

def 命令(args,code=0,stdin=None):
    r=subprocess.run(args,input=stdin,cwd=项目,capture_output=True,text=True,timeout=60,
         env={"PATH":"/usr/bin:/bin:/opt/homebrew/bin","HOME":str(根/"运行缓存"),
              "TMPDIR":str(根/"运行缓存"),"LANG":"zh_CN.UTF-8"})
    记录["执行"].append({"命令":args,"退出码":r.returncode,"输出":r.stdout[:800],"错误流":r.stderr[:400]})
    if r.returncode!=code:
        raise ValueError(r.stderr[-300:]+r.stdout[-300:])
    return r.stdout

def cli(*args,code=0,标=False):
    return json.loads(命令(["/bin/zsh","-f","听写复核/"+("标注.command" if 标 else "运行.command"),*args],code))

def 读(p):
    return json.loads(p.read_text())

def 摘要(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()

def 流摘要(p):
    return 命令(["/opt/homebrew/bin/ffmpeg","-nostdin","-v","error","-protocol_whitelist","file,pipe","-threads","1",
                "-f","mov","-i",str(p),"-map","0:v:0","-c:v","copy","-f","hash","-hash","sha256","-"]).strip()

def 实测(n,数,镜):
    d=根/("隔离演练" if n==负 else "实测记录")/n
    a=读(d/"汇总.json")
    h=cli("核查反例" if n==负 else "核查",n)
    检(n+" 重新解码及复算",h["重新解码及比对"] and not h["重新推理"] and h["媒体数"]==数 and a["总镜数"]==镜)
    g=读(d/"引擎.json")
    检(n+" 单路盲听参数",g["仅音频输入"] and not g["允许下载"] and g["单路"] and
      g["参数"]["initial_prompt"] is None and not g["参数"]["condition_on_previous_text"] and g["参数"]["word_timestamps"])
    次=[]
    for z in a["条目"]:
        k=z["专题"]
        p=d/k
        m=读(p/"逐镜.json")
        片=项目/z["实测成片"]
        r=读(p/"原转写.json")
        解=读(p/"解码.json")
        检(k+" 原片绑定",摘要(片)==z["成片摘要"] and 摘要(p/"原转写.json")==z["原转写摘要"] and
          解["音频摘要"]==r["音频摘要"]==z["音频摘要"] and r["样本数"]==round(解["解码秒"]*16000))
        检(k+" 审核权限",z["人工评价"] is z["人工总分"] is None and not any(z[t] for t in
          ("自动发布","外发","改动原件","写入知识库")) and z["演练"]==(n==负))
        原词=[(s["id"],j,w["word"],round(w["start"]*1000),round(w["end"]*1000))
           for s in r["原转写"]["segments"] for j,w in enumerate(s["words"])]
        行=m["镜头"]
        复词=[(w["段"],w["词"],w["原文"],w["起"],w["止"]) for x in 行 for w in x["词证据"]]
        检(k+" 逐词和时间无丢失或重复",原词==复词 and "".join(x["识别"] for x in 行)==r["原转写"]["text"])
        次.extend([r["序号"]]+[读(p/f"单镜复听{i}.json")["序号"] for i in z["复听镜"]])
        记录["媒体"].append({"批次":n,"专题":k,"演练":z["演练"],"成片":z["实测成片"],"成片摘要":z["成片摘要"],
          "音轨秒":解["解码秒"],"镜数":len(行),"词条":len(原词),"初筛字差镜":z["差异镜"],"单镜":z["复听镜"],
          "词界超出提示镜":[x["镜"] for x in 行 if "词时间戳越界，核对停顿" in x["疑点"]],
          "声界超出提示镜":[x["镜"] for x in 行 if "字幕可能未覆盖有声区" in x["疑点"]]})
        if n!=负:
            检(k+" 各镜 SRT 原字和毫秒对齐，无整镜近静音",
              all(x["字幕减镜界毫秒"]==[0,0] and x["实际字幕"]["字"]==x["设计字幕"] and x["波形"]["有效毫秒"]>=80 for x in 行))
        else:
            检("四处注入与十项规则",len(z["反例检查"])==14 and all(z["反例检查"].values()))
            检("第三镜空转写及实测静音",行[2]["识别"]=="" and 行[2]["波形"]["有效毫秒"]==0)
            检("第四镜确实复现第一镜口播",行[3]["识别"]==行[0]["识别"]!=行[3]["参考"])
    检(n+" 推理序列连续",sorted(次)==list(range(1,a["调用数"]+1)))
    return a

def 标注(n,a):
    p=根/"标注记录"/(n+定位[n])
    receipt=读(p/"完成.json")
    q=读(p/"标注.json")
    检(n+" 标注绑定",q["源封存摘要"]==摘要(根/"实测记录"/n/"封存.json") and
      q["标注程序"]==摘要(根/"标注工具/标注.py") and q["入口摘要"]==摘要(根/"标注.command") and
      all(摘要(p/k)==v for k,v in receipt["文件"].items()))
    page=(p/"回听.html").read_text()
    检(n+" 仅本机媒体",not re.search("https?://|fetch\\(|XMLHttpRequest",page) and "media-src file:" in page)
    script=re.search("<script>(.*?)</script>",page,re.S)[1]
    命令(["/Library/Frameworks/Python.framework/Versions/3.12/bin/node","--check","-"],stdin=script)
    buttons=re.findall('data-file="([^"]+)" data-start="([0-9]+)" data-stop="([0-9]+)"',page)
    检(n+" 逐镜按钮链接、时间及脚本语法",[(str((p/html.unescape(f)).resolve(strict=True)),int(l),int(h)) for f,l,h in buttons]==
        [(str(项目/t["实测成片"]),*m["镜界"]) for t in q["条目"] for m in t["镜头"]])
    for t,z in zip(q["条目"],a["条目"],strict=True):
        r=读(项目/z["正文"])
        检(t["专题"]+" 原文不改写",all(m["原文"]["整片"]==u["识别"] and m["原文"]["外置字幕"]==u["实际字幕"]["字"]
               and (not u["复听"] or m["原文"]["单镜"]==u["复听"]["原文"]) for m,u in zip(t["镜头"],r["镜头"],strict=True)))
    return {t["专题"]:t for t in q["条目"]}

def 主():
    for p in (根/"运行.command",根/"标注.command"):
        命令(["/bin/zsh","-f","-n",str(p)])
    for p in 根.glob("*/*.py"):
        ast.parse(p.read_text())
    检("两入口和所有脚本语法",True)
    a,b,c=实测(旧,6,50),实测(新,1,6),实测(负,1,8)
    原,反=a["条目"][0],c["条目"][0]
    检("反例视频流不变且音轨改变",流摘要(项目/原["实测成片"])==流摘要(项目/反["实测成片"]) and 原["音频摘要"]!=反["音频摘要"])
    for args in [("复核","无效"),("星球","../任务"),("试制","../任务"),("核查",负),("核查反例",旧),("核查","../目录")]:
        检("拒绝 "+" ".join(args),cli(*args,code=2)["状态"]=="阻断待查")
    检("演练禁止加入标注",bool(cli(负,code=2,标=True)["错误"]))
    s=标注(旧,a)
    检("月球画字形与页码数位",not s["月球"]["镜头"][1]["整片字差"] and
       s["开源解说"]["镜头"][2]["规范"]["整片"]["数字串"]==["2"])
    检("教育疑点不消除",[x["镜"] for x in s["教育"]["镜头"] if "数字或单位有差异，优先回听" in x["复核说明"]]==[2,3,5])
    t=标注(新,b)["星球"]
    f=t["镜头"]
    src=t["星球依据"]
    检("研究文件和分镜身份",摘要(项目/src["研究"])==src["研究摘要"] and 摘要(项目/src["路径"])==src["摘要"])
    检("六镜稿面与 SRT",all(x["原文"]["分镜口播"]==x["原文"]["口播参考"] and x["原文"]["分镜字幕"]==x["原文"]["外置字幕"] for x in f))
    检("星名原序列及单镜今星",all(x["整片星名序列相同"] for x in f) and f[1]["星名及疑似异写"]["单镜"]==["今星"] and
        sum(len(x["星名及疑似异写"]["整片"]) for x in f)==7)
    检("数字仅单位表述变化",t["仅单位写法镜"]==[2,3] and src["约整千米"]==["6052","24622"] and src["比值取两位"]=="4.07"
      and [x["镜"] for x in src["数值复算"]]==[2,3,5] and all(all(x["按单位比较"].values()) for x in src["数值复算"]))
    检("第4镜两轮异写留存","齿字亮" in f[3]["原文"]["整片"] and "尺字亮" in f[3]["原文"]["单镜"])
    记录["复算"]=src
    记录["完成"]=datetime.datetime.now().astimezone().isoformat()

if __name__=="__main__":
    try:
        主()
    except Exception as e:
        记录["错误"]=str(e)
        raise
    finally:
        记录["通过数"]=len(记录["检查"])
        print(json.dumps(记录,ensure_ascii=False,indent=2))
