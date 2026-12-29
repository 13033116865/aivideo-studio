"""可独立运行的成片听写比对工具。"""
import argparse
import fcntl
import os
import re
import shutil
import signal
import sys
import time
import uuid
from datetime import datetime
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent))
from 证据 import (索引, 原件, 试制, 星球, 时间, 需, 区, 根, 项目, 程序, 读, 写, 解析, 正规, 指纹,
               对源, 摘要, 属性, 限制, 演练, 新建, 相对, 解码, 读稿, 字幕表, json)
from 听取 import 单路
from 比对 import 分配, 检视, 筛选

版本=摘要(json.dumps({f.name:指纹(f) for f in sorted([根/"运行.command",*程序.glob("*.py"),程序/"原片索引.json"])},
                    sort_keys=True).encode())
起点=time.monotonic()


def 超时(*_):
    raise TimeoutError("单路处理超时，保留现场")


def 限时(n):
    余=限制["总秒数"]-(time.monotonic()-起点)
    需(余>0,"整批时间已用尽")
    signal.setitimer(signal.ITIMER_REAL,min(余,n))


def 获取(k,任务):
    if k in 索引:
        return 原件(k)
    if k=="改稿":
        return 试制(任务)
    需(k=="星球","不支持的专题")
    return 星球(任务)


def 文字(r):
    def esc(t):
        return str(t).replace("|","｜").replace("\n"," ").replace("<","＜").replace(">","＞")
    def 一对(a):
        return " / ".join(f"{t:+}" for t in a) if a else "无"
    s=[f'# {r["专题"]} · '+("隔离反例" if 演练 else "离线听写复核"),"",
       f'任务 `{r["任务"]}` · {r["性质"]} · 仅本人本机私用 · 未作人工判定', "",
       f'音轨为 `{r["实测成片"]}`。全片原文见[未改写转写](原转写.json)，词级时间、规则变化及分镜复听见[逐镜证据](逐镜.json)。',"",
       '第一张表列出外置 SRT 和成片音轨。末列为线索，不能单凭识别结果认定读错或漏读。',"",
       '|镜|画面秒|参考口播或设计字幕|成片听写原文|实际 SRT|疑点与说明|','|---:|---|---|---|---|---|']
    for x in r["镜头"]:
        s.append(f'|{x["镜"]}|{x["起"]/1000:.3f}–{x["止"]/1000:.3f}|{esc(x["参考"])}|{esc(x["识别"] or "无转写")}|{esc(x["实际字幕"]["字"])}|{esc("、".join(x["疑点"]+x["说明"]) or "未触发规则")}|')
    s+=["","## 词差与时间","",
        "时间列均为字幕边界减去对应边界，按开始 / 结束排列，单位毫秒。正值表示字幕更晚。词界可受跨镜停顿影响，声界包含非人声。", "",
        "|镜|参考 → 识别|单镜复听原文|字幕减镜界|字幕减词界|字幕减声界|有效声毫秒|","|---:|---|---|---|---|---|---:|"]
    for x in r["镜头"]:
        dif="、".join((i["参考"] or "∅")+" → "+(i["识别"] or "∅")+("（"+i["同音提示"]+"）" if "同音提示" in i else "") for i in x["差异"])
        单=x["复听"]["原文"] or "无转写" if x["复听"] else "未选"
        s.append(f'|{x["镜"]}|{esc(dif or "无")}|{esc(单)}|{一对(x["字幕减镜界毫秒"])}|{一对(x["字幕减词界毫秒"])}|{一对(x["字幕减声界毫秒"])}|{x["波形"]["有效毫秒"]}|')
    return "\n".join(s)+"\n"


def 切片(raw,m):
    return raw[m["起"]*64:m["止"]*64]


def 对照(x,raw,meta,r,p,引擎=None):
    轴,表=读稿(x,meta["帧数"])
    if 演练:
        表=字幕表((p/"错字偏移.srt").read_text())
    需(len(轴)==len(表),"外置字幕镜数变化")
    需(摘要(raw)==r["音频摘要"]==meta["音频摘要"],"转写未绑定实际音轨")
    词组=分配(raw,r["原转写"],轴)
    rows=[检视(m,s,w,raw) for m,s,w in zip(轴,表,词组,strict=True)]
    for i in 筛选(rows,限制["复听每片上限"]):
        j=i-1
        part=切片(raw,轴[j])
        f=p/("单镜复听"+str(i)+".json")
        if 引擎:
            限时(限制["每次推理秒"])
            y=引擎.识别(part)
            写(f,y)
        else:
            y=读(f)
        需(y["音频摘要"]==摘要(part),"单镜绑定失败")
        rows[j]=检视(轴[j],表[j],词组[j],raw,y)
    return rows


def 处理(d,k,任务,引擎):
    t=time.monotonic()
    p=新建(d/k)
    x=获取(k,任务)
    写(p/"输入绑定.json",x)
    片=项目/x["成片"]
    if 演练:
        from 反例 import 制作
        片,_=制作(p,x)
    码=指纹(片)
    raw,meta=解码(片)
    写(p/"解码.json",meta)
    限时(限制["每次推理秒"])
    r=引擎.识别(raw)
    写(p/"原转写.json",r)
    rows=对照(x,raw,meta,r,p,引擎)
    需(指纹(片)==码,"推理期间成片发生变化")
    对源(x)
    未落词=r["原转写"]["text"]!="".join(w["word"] for s in r["原转写"]["segments"] for w in s.get("words",[]))
    z={**属性,"专题":k,"任务":x["任务"],"性质":x["性质"],"实测成片":相对(片),"成片摘要":码,
       "音频摘要":meta["音频摘要"],"原转写摘要":指纹(p/"原转写.json"),"词拼接与全文不同":未落词,
       "镜数":len(rows),"差异镜":[v["镜"] for v in rows if v["差异"]],
       "提示镜":[v["镜"] for v in rows if v["疑点"]],"复听镜":[v["镜"] for v in rows if v["复听"]],
       "字幕文字异常镜":[v["镜"] for v in rows if "字幕与时间轴原文不同" in v["疑点"]],
       "字幕时码异常镜":[v["镜"] for v in rows if "字幕时码偏移" in v["疑点"]],
       "近静音镜":[v["镜"] for v in rows if v["波形"]["有效毫秒"]<80],
       "状态":"仅隔离反例" if 演练 else "听写完成待人工复听",
       "正文":相对(p/"逐镜.json"),"报告":相对(p/"逐镜.md"),"整片推理秒":r["推理秒"],
       "处理秒":round(time.monotonic()-t,3)}
    if 演练:
        from 反例 import 断言
        测试=断言(rows)
        写(p/"反例结果.json",{"演练":True,"实际检查":测试})
        z["反例检查"]=测试
    写(p/"逐镜.json",{**z,"镜头":rows})
    写(p/"逐镜.md",文字({**z,"镜头":rows}))
    print(k,"完成",len(rows),"镜，差异镜",z["差异镜"],file=sys.stderr,flush=True)
    return z


def 清单(d):
    out={}
    for p in d.rglob("*"):
        需(not p.is_symlink(),"拒绝链接")
        if p.is_file() and p!=d/"封存.json":
            out[str(p.relative_to(d))]=指纹(p)
        需(len(out)<300,"文件数异常")
    需(sum((d/n).stat().st_size for n in out)<限制["单批字节"],"批次体积越限")
    return out


def 核查(编号):
    需(re.fullmatch("批次[0-9]{14}[0-9a-f]{10}",编号),"批号无效")
    d=正规(区/编号,True)
    seal=读(d/"封存.json")
    需(seal["文件"]==清单(d) and seal["版本"]==版本 and seal["批次"]==编号,"记录不完整、版本不同或封存已变")
    a=读(d/"汇总.json")
    需(a["演练"] is 演练 and a["批次"]==编号 and 0<len(a["条目"])<=6,"分区或计数异常")
    for z in a["条目"]:
        k=z["专题"]
        x=获取(k,z["任务"])
        p=正规(d/k,True)
        需(x==读(p/"输入绑定.json"),"身份异常")
        片=p/"成片.mp4" if 演练 else 项目/x["成片"]
        需(相对(片)==z["实测成片"] and 指纹(片)==z["成片摘要"] and 指纹(p/"原转写.json")==z["原转写摘要"],"成片或转写变动")
        raw,meta=解码(片)
        需(meta["音频摘要"]==z["音频摘要"]==读(p/"解码.json")["音频摘要"],"成片音轨变化")
        rows=对照(x,raw,meta,读(p/"原转写.json"),p)
        需({**z,"镜头":rows}==读(p/"逐镜.json") and z["人工总分"] is None and not z["自动发布"],"逐镜复算不一致")
        if 演练:
            from 反例 import 断言
            需(断言(rows)==z["反例检查"] and all(z["反例检查"].values()),"反例不符合预期")
    return {"批次":编号,"媒体数":len(a["条目"]),"重新解码及比对":True,"重新推理":False,**属性}


def 批处理(列表):
    需(shutil.disk_usage(根).free>2*1024**3,"剩余空间不足")
    d=新建(区/("批次"+datetime.now().strftime("%Y%m%d%H%M%S")+uuid.uuid4().hex[:10]))
    print(相对(d),file=sys.stderr,flush=True)
    基本={**属性,"批次":d.name,"协议":1,"版本":版本,"开始":时间(),"计划":列表,"限制":限制}
    写(d/"计划.json",基本)
    items=[]
    try:
        限时(75)
        with 单路(d) as 引擎:
            for k,任务 in 列表:
                限时(75)
                items.append(处理(d,k,任务,引擎))
        r={**基本,"结束":时间(),"调用数":引擎.次数,"总镜数":sum(v["镜数"] for v in items),
           "耗时秒":round(time.monotonic()-起点,3),"条目":items}
        if 演练:
            需(all(items[0]["反例检查"].values()),"负例未全部识别")
        写(d/"汇总.json",r)
        写(d/"封存.json",{"批次":d.name,"版本":版本,"文件":清单(d)})
        return r
    except BaseException as e:
        写(d/"失败.json",{**基本,"错误":type(e).__name__+" "+str(e)[:320],"已完成":[x["专题"] for x in items],
                          "恢复":"保留现场，修复条件后选定专题新开批次，不复用不完整输出"})
        raise


def main():
    p=argparse.ArgumentParser(description="成片离线听写。标准输出 JSON，严禁对外发布。")
    s=p.add_subparsers(dest="命令",required=True)
    s.add_parser("复核",help="读取六条原件或指定专题").add_argument("专题",nargs="?",default="全部")
    s.add_parser("试制",help="改稿试制已提交的完整任务号").add_argument("任务")
    s.add_parser("星球",help="星球动画已提交的完整任务号或自测半径、自测公转").add_argument("任务")
    s.add_parser("反例",help="月球副本的错字幕、延迟、静音及音轨错配")
    for n in ("核查","核查反例"):
        s.add_parser(n,help="从现有转写复算并重读音轨").add_argument("批次")
    a=p.parse_args()
    需(演练==(a.命令 in ("反例","核查反例")),"记录分区异常")
    signal.signal(signal.SIGALRM,超时)
    signal.signal(signal.SIGTERM,超时)
    限时(限制["总秒数"])
    lock=根/"运行缓存/单路锁"
    with os.fdopen(os.open(lock,os.O_RDONLY|os.O_CREAT|os.O_NOFOLLOW,0o600),"rb") as l:
        正规(lock)
        fcntl.flock(l,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if a.命令.startswith("核查"):
            return 核查(a.批次)
        if a.命令=="复核":
            cats=[k for k,b in 索引.items() if a.专题 in ("全部",k,Path(b["目录"]).name[2:10],Path(b["目录"]).name)
                  or (k=="开源解说" and a.专题=="Requests")]
            需(cats,"不支持的原片编号")
            items=[(k,"") for k in cats]
        elif 演练:
            items=[("月球","")]
        else:
            需(re.fullmatch(r"任务[0-9a-f]{32}",a.任务) or (a.命令=="星球" and a.任务 in ("自测半径","自测公转")),"任务名称无效")
            items=[("改稿" if a.命令=="试制" else "星球",a.任务)]
        return 批处理(items)


if __name__=="__main__":
    try:
        result=main()
        code=0
    except (Exception,KeyboardInterrupt) as e:
        result={**属性,"状态":"阻断待查","错误":type(e).__name__+" "+str(e)[:320]}
        code=2
    print(json.dumps(result,ensure_ascii=False,allow_nan=False,indent=2))
    sys.exit(code)
