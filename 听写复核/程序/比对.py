"""所有文字处理仅在盲听完成后进行。绝不把同音字、专名误识别或数字差异改写回识别结果。"""
import ctypes as c
import ctypes.util
from difflib import SequenceMatcher
from functools import lru_cache
import re
import unicodedata
import numpy as np
from 证据 import 需

icu = c.CDLL(ctypes.util.find_library("icucore"))
icu.utrans_openU.restype=c.c_void_p


@lru_cache(maxsize=4096)
def 转换(s,规则):
    if not s:
        return ""
    e=c.c_int32()
    h=icu.utrans_openU(规则.encode("utf-16le"),len(规则),0,None,0,None,c.byref(e))
    需(h and e.value<=0,"本机 ICU 转换不可用")
    try:
        raw=s.encode("utf-16le")
        b=c.create_string_buffer(max(4096,len(raw)*12))
        b.raw=raw
        n=c.c_int32(len(raw)//2)
        end=c.c_int32(n.value)
        icu.utrans_transUChars(c.c_void_p(h),b,c.byref(n),len(b)//2,0,c.byref(end),c.byref(e))
        需(e.value<=0,"本机 ICU 缓冲不足")
        return b.raw[:2*n.value].decode("utf-16le")
    finally:
        icu.utrans_close(c.c_void_p(h))


数位={s:str(i) for i,s in enumerate("零一二三四五六七八九")}
数位.update({"〇":"0","两":"2"})
单位={"十":10,"百":100,"千":1000,"万":10000}
数字式=re.compile(r"[〇零一二两三四五六七八九十百千萬万]+(?:点[〇零一二三四五六七八九]+)?")
术语式=re.compile(r"(?:requests|average|python|red\s*fox)|[A-Za-z]\s*[0-9二五六]+|地轴|天平动|弧汐|赤道|白昼|北纬|公转|自转|字典|与号|括号|冒号",re.I)


def 数读(m):
    raw=m.group()
    # 不转孤立的“一”或“两”等，避免将“一起”“一面”等普通词语直接写成数字。
    if len(raw)==1:
        before=m.string[max(0,m.start()-3):m.start()]
        after=m.string[m.end():m.end()+3]
        if not (re.match("月|天|分钟|小时|度|倍|秒",after) or re.search(r"[a-z]\s*$|页码$|除以$",before)):
            return raw
    whole,_,frac=raw.partition("点")
    if not any(t in 单位 for t in whole):
        z="".join(数位[i] for i in whole)
    else:
        n=0
        v=None
        last=100000
        for i in whole:
            if i in 单位:
                if last<=单位[i]:
                    return raw
                if i=="万":
                    n=(n+(v or 0) or 1)*10000
                else:
                    n+=(v if v is not None else 1)*单位[i]
                last=单位[i]
                v=None
            elif v is None or v==0:
                v=int(数位[i])
            else:
                return raw
        z=str(n+(v or 0))
    return z+("."+"".join(数位[i] for i in frac) if frac else "")


def 归一(s):
    过程=[]
    def 步(名,x):
        nonlocal s
        if x!=s:
            过程.append({"规则":名,"前":s,"后":x})
            s=x
    步("全半角和大小写",unicodedata.normalize("NFKC",s).casefold())
    步("本机ICU繁转简",转换(s,"Traditional-Simplified"))
    词=术语式.findall(s)
    步("度符号",s.replace("°","度"))
    # 分开数字和“千米”，以免把单位计入数值；只对比较串生效。
    步("中文数字和小数","千米".join(数字式.sub(数读,t) for t in s.split("千米")))
    步("数字分组符号",re.sub(r"(?<=[0-9]),(?=[0-9]{3}(?![0-9]))","",s))
    步("单元格区间符号",re.sub(r"(?<=[0-9]):(?=[a-z])","冒号",s))
    步("保留小数点、符号和文字",re.sub(r"(?<![0-9])\.|\.(?![0-9])|[\s，。！？、；：,!?;:‘’“”\"《》()（）…]","",s))
    return {"结果":s,"变化":过程,"术语原形":词,"数字串":re.findall(r"[0-9]+(?:\.[0-9]+)?",s)}


def 差异(a,b):
    out=[]
    for op,i,j,k,l in SequenceMatcher(None,a,b,autojunk=False).get_opcodes():
        if op=="equal":
            continue
        x,y=a[i:j],b[k:l]
        z={"类":{"insert":"多出","delete":"缺失","replace":"替换"}[op],"参考":x,"识别":y,"参考区间":[i,j],"识别区间":[k,l]}
        if x and y and re.fullmatch(r"[一-龥]+",x+y):
            带调=[转换(t,"Han-Latin") for t in (x,y)]
            z["汉字读音提示"]=带调
            if 带调[0]==带调[1]:
                z["同音提示"]="同音"
            elif 转换(x,"Han-Latin; Latin-ASCII")==转换(y,"Han-Latin; Latin-ASCII"):
                z["同音提示"]="忽略声调相近"
        out.append(z)
    return out


def 分配(raw,r,轴):
    # 只用时间和音频能量处理跨镜词。输出保留原模型起止值，不挪字以贴近参考答案。
    pcm=np.frombuffer(raw,"<f4")
    组=[[] for _ in 轴]
    开始=[m["起"] for m in 轴]
    界=[m["止"] for m in 轴]
    for seg in r["segments"]:
        for j,w in enumerate(seg.get("words",[])):
            l,h=round(w["start"]*1000),round(w["end"]*1000)
            需(h>=l and l>=0,"词时间戳异常")
            clips=[]
            for i,(a,b) in enumerate(zip(开始,界)):
                t,u=max(a,l),min(b,h)
                if u>t:
                    v=pcm[t*16:u*16]
                    clips.append((float(v@v),u-t,i))
            if not clips:
                idx=min(range(len(轴)),key=lambda i:abs(l-(开始[i]+界[i])/2))
            else:
                idx=max(clips)[2]
            组[idx].append({"段":seg["id"],"词":j,"原文":w["word"],"起":l,"止":h,
                          "模型概率":w["probability"],"跨镜能量":{str(z+1):round(v,5) for v,_,z in clips} if len(clips)>1 else {}})
    return 组


def 波形(raw,lo,hi):
    samples=np.frombuffer(raw,"<f4")[lo*16:hi*16]
    需(len(samples)>=160,"音轨不能覆盖镜头")
    frames=samples[:len(samples)//160*160].reshape(-1,160)
    rms=(frames**2).mean(axis=1)
    active=np.flatnonzero(rms>10**(-48/10))
    return {"窗口毫秒":10,"门限dBFS":-48,"有效毫秒":len(active)*10,
          "峰值":round(float(np.max(np.abs(samples))),6),
          "起":lo+int(active[0])*10 if len(active) else None,
          "止":lo+int(active[-1]+1)*10 if len(active) else None}


def 检视(m,sub,词,raw,二听=None):
    t="".join(w["原文"] for w in 词)
    参=m["口播"] or m["设计字幕"]
    a,b,c,d=map(归一,(参,t,m["设计字幕"],sub["字"]))
    dif=差异(a["结果"],b["结果"])
    波=波形(raw,m["起"],m["止"])
    边=[sub["起"]-m["起"],sub["止"]-m["止"]]
    距=[sub["起"]-词[0]["起"],sub["止"]-词[-1]["止"]] if 词 else None
    声=[sub["起"]-波["起"],sub["止"]-波["止"]] if 波["有效毫秒"] else None
    警=[]
    if sub["字"]!=m["设计字幕"]:
        警.append("字幕与时间轴原文不同")
    if max(map(abs,边))>42 or abs(m["设计起"]-m["起"])>42 or abs(m["设计止"]-m["止"])>42:
        警.append("字幕时码偏移")
    if 波["有效毫秒"]<80:
        警.append("近静音，疑似整镜漏读")
    elif not b["结果"]:
        警.append("有声但识别为空，待听")
    if 声 and (声[0]>180 or 声[1]<-180):
        警.append("字幕可能未覆盖有声区")
    if 距 and (距[0]>350 or 距[1]<-350):
        警.append("词时间戳越界，核对停顿")
    if dif and 波["有效毫秒"]>=80 and b["结果"]:
        if a["数字串"]!=b["数字串"]:
            警.append("数字或单元格疑点")
        if all(v.get("同音提示") for v in dif):
            警.append("同音或近音，优先排查识别误差")
        else:
            缺=sum(len(x["参考"]) for x in dif if x["类"]=="缺失")
            if 缺>=3:
                警.append("片段漏读或漏识候选")
            prop=SequenceMatcher(None,a["结果"],b["结果"],autojunk=False).ratio()
            if prop<.4:
                警.append("声文错配候选")
            警.append("口播文本差异" if m["口播"] else "字幕参考差异")
    复=None
    if 二听:
        y=二听["原转写"]["text"]
        n=归一(y)
        复={"原文":y,"规范":n,"与参考差异":差异(a["结果"],n["结果"]),
           "两轮不同":n["结果"]!=b["结果"],"分镜与参考相同":n["结果"]==a["结果"]}
        if 复["两轮不同"]:
            警.append("同模型分段复听结果不同")
    说明=[]
    if not m["口播"]:
        说明.append("没有独立口播稿，仅按设计字幕比对")
    if a["结果"]!=c["结果"]:
        说明.append("口播与显示稿原已不同")
    if any(w["跨镜能量"] for w in 词):
        说明.append("跨镜词按音轨能量分配")
    if 声 and 声[1]>900:
        说明.append("字幕末尾留白较长，可能为思考或停顿")
    if dif and 复 and 复["分镜与参考相同"]:
        说明.append("单镜识别吻合，整片上下文或切分可能影响识别")
    return {**m,"实际字幕":sub,"参考":参,"识别":t,"词证据":词,"波形":波,
          "字幕减镜界毫秒":边,"字幕减词界毫秒":距,"字幕减声界毫秒":声,
          "规范":{"参考":a,"识别":b,"设计字幕":c,"实际字幕":d},"差异":dif,
          "显示稿与识别差异":差异(d["结果"],b["结果"]),"复听":复,"疑点":警,"说明":说明}


def 筛选(rows,上限):
    def 优先(r):
        return (int("数字或单元格疑点" in r["疑点"])*5+int("声文错配候选" in r["疑点"])*5+
            int("片段漏读或漏识候选" in r["疑点"])*3+int(bool(r["规范"]["参考"]["术语原形"]))*2+
            int(len(r["差异"])>1))
    return [r["镜"] for r in sorted(rows,key=优先,reverse=True)
            if r["差异"] and r["波形"]["有效毫秒"]>=80 and r["止"]-r["起"]>=500][:上限]
