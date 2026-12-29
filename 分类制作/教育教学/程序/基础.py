import sys, os, re, json, uuid, hashlib, shutil, fcntl, stat
from pathlib import Path
from importlib.metadata import version
from fractions import Fraction
from decimal import Decimal
from PIL import Image, ImageChops, ImageStat
程序=Path(__file__).resolve().parent
根=程序.parent
库=根.parents[1]/"代码库"
输出=根/"生产任务"
验证=根/"验证记录"
页面=根/"练习资料/阅读练习.html"
sys.path.append(str(库))
import 工作室 as 图
import 生产角色 as 旧
import 成片检查 as 验片
from 生产角色 import 执行, 写, 时间
from 工作室 import 指纹, 摘要, 私用
from 技能装载 import 加载
def 需(ok,msg):
    if not ok: raise ValueError(msg)
def 读(p):
    图.安全(p,根)
    需(p.is_file() and p.stat().st_size<=4*1024**2,"文件不合规")
    def 去重(pairs):
        需(len(pairs)==len(dict(pairs)),"重复字段")
        return dict(pairs)
    return json.loads(p.read_text(),object_pairs_hook=去重)
def 计算(值):
    需(type(值)==list and len(值)==4 and all(type(x)==int and 0<=x<=99 for x in 值),"须提供四个 0 至 99 的整数")
    新=值[-1]+8 if 值[-1]<=91 else 值[-1]-8
    def 均(v):
        f=Fraction(sum(v),len(v))
        return str(Decimal(f.numerator)/Decimal(f.denominator))
    后=值[:3]+[新]
    备=[均(值),均(后),str(Decimal(均(值))+4)]
    k=sum(值)%3
    选=备[k:]+备[:k]
    return {"选项":选,"答案":"ABC"[选.index(均(后))],"数据":值,"新值":新,"总和":sum(值),"均值":均(值),"新总和":sum(后),"新均值":均(后),"变化":"增加" if 新>值[-1] else "减少","公式":"=AVERAGE(B2:B5)"}
def 采集(算,d):
    需(算==计算(算["数据"]),"参数不一致")
    执行(["node",程序/"交互.cjs",d,json.dumps(算,ensure_ascii=False)],目录=程序,超时=45,日志=d/"交互.log")
    实=读(d/"浏览器实测.json")
    镜=实["shots"]
    名=["定位","数据1","数据2","数据3","数据4","选中","函数","范围","公式","初算","重算"]
    需([m["截图"] for m in 镜]==名,"捕获缺步")
    值=list(map(str,算["数据"]))
    for i in range(5):需(镜[i]["data"]==值[:i]+[""]*(4-i),"输入顺序不符")
    需([x["active"] for x in 镜[5:10]]==["B6"]*5 and [x["display"] for x in 镜[5:9]]==["","=AVERAGE(","=AVERAGE(B2:B5",算["公式"]],"演示公式不符")
    for k,v,数 in [(-2,"均值",值),(-1,"新均值",值[:3]+[str(算["新值"])])]:
        需(镜[k]["data"]==数 and 镜[k]["formula"]==算["公式"] and 镜[k]["display"]==算[v],"浏览器与独立分数运算不一致")
    需(实["events"] and all(x["trusted"] for x in 实["events"]) and "检查公式" in 实["拒绝自引用"],"缺少真实事件或错误公式未拒绝")
    文件={}
    for n in 名:
        p=d/"纹理"/(n+".png")
        with Image.open(p) as im: 需(im.size==(1024,656),"截图尺寸不符");im.verify()
        文件[p.name]=指纹(p)
    需(len(set(文件.values()))==len(名),"相邻步骤重复")
    return {"图像":文件,"均值":镜[-2]["display"],"新均值":镜[-1]["display"],"事件":len(实["events"]),"发布":False,"音源":"本人私用系统音，不配乐","范围":实["范围"]}

常题="用电子表格计算平均数"
核准名="练习资料/核准清单.json"
页码="c956e550a075f5257afe6aa34b0a9a004bed824dcf88caca68c6f396f988a357"
单码="e492edc9c64182b48d1a5fce9b3ac4bc4ea022f0abd6e9532a88b392d8543f5b"
def 路由(题,演练,清单,标注="标准",字号=52,响度=-17):
    需(type(题)==str and len(题)<=72 and 题==题.strip(),"主题为空、过长或含首尾空白")
    题式=re.fullmatch(r"(?:用电子表格计算平均数|电子表格求平均数|用电子表格求平均数)(?: 数据=([0-9]{1,2}(?:[,，][0-9]{1,2}){3}))?",题)
    需(题式,"目前支持「用电子表格计算平均数」，演练可追加 数据=12,18,24,26")
    需(type(演练)==bool and not (演练 and 清单 is not None),"演练和清单互斥")
    需(演练 or 清单 is not None,"缺少已经核权的四日练习数据。请提供 --清单 练习资料/核准清单.json，或显式 --演练 使用原创虚构数据。")
    需(标注 in ("标准","简洁") and type(字号)==int and 字号 in (48,52) and type(响度)==int and 响度 in (-17,-19),"轨道参数不在许可范围")
    需(页面.is_file() and 指纹(图.安全(页面,根))==页码,"自制练习页缺失或指纹变化")
    if 演练:
        值=list(map(int,re.split("[,，]",题式[1]))) if 题式[1] else [12,18,24,26]
    else:
        需(清单==核准名 and 题式[1] is None,"只允许已核权的相对路径，不能覆盖清单数据")
        p=图.安全(根/清单,根)
        需(p.is_file() and p.stat().st_size<4096 and 指纹(p)==单码,"清单缺失或内容未经核权")
        data=读(p)
        需(data["用途"]==私用 and data["页面"]=="练习资料/阅读练习.html" and data["课程"]==常题 and data["类型"]=="原创内部练习","用途或来源不符")
        值=data["数据"]
    return {"原题":题,"类型":"教育教学","目标":"用 AVERAGE 求四天的日均阅读时长，预测修改一项的结果","用途":私用,
        "来源":"原创内部测试，虚构数据，无真人或客户","演练":演练,"清单":清单,"清单指纹":None if 演练 else 单码,"练习页指纹":页码,
        "实验":计算(值),"标注":标注,"字号":字号,"响度":响度}
def 重算(x):
    a=路由(x["原题"],x["演练"],x["清单"],x["标注"],x["字号"],x["响度"])
    需(a==x,"原始资料与配置不符")
    return a
def 追溯():
    源=[根/"运行.command",页面]+sorted(p for p in 程序.rglob("*") if p.is_file())
    引擎=库/"制作引擎/node_modules"
    版本={k:读外(引擎/k/"package.json") for k in ("react","remotion","@remotion/bundler","@remotion/renderer","@remotion/captions")}
    return {"版本号":"教学 1.0.1","程序":{str(p.relative_to(根)):指纹(图.安全(p,根)) for p in 源},"基线版本":基线版本(),
        "Python":sys.version.split()[0],"LangGraph":version("langgraph"),"引擎":版本,
        "Node":执行(["node","-v"]).decode().strip(),"FFmpeg":执行(["ffmpeg","-version"]).decode().splitlines()[0],
        "ffprobe":执行(["ffprobe","-version"]).decode().splitlines()[0],"系统":执行(["sw_vers","-productVersion"]).decode().strip()}
def 读外(p):return json.loads(p.read_text())["version"]
基线版本=图.版本
def 新目录(名):
    d=验证/(名+uuid.uuid4().hex)
    d.mkdir()
    print(d,flush=True)
    return d
