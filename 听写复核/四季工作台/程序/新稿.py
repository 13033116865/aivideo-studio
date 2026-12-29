"""只允许指定工作台交付，使用原试制适配器。首镜和两镜数值做独立音频复听。"""
from pathlib import Path
import fcntl,sys,json,signal,re
本处=Path(__file__).resolve().parent
sys.path[:0]=[str(本处.parents[1]/k) for k in ("程序","标注工具")]
import 入口, 标注
from 证据 import 项目,根,区,演练,正规,读,指纹,摘要,试制,需,对源,解码,读稿,索引,限制

任务="任务2e9994d81936eacfbbdb4b07d68f2dc7"
片码="8ff71197a80a1f1c149c6c4b75f212df03e31895b0caec00c7d90c37279ea285"
交付码="e17a1ea12efebf7ed1f96a039bae6b3ca4bbf3382d60e577e2b8f2de0ca697d2"
计划=[("改稿",任务)]
def 镜选(rows,limit):
    需(len(rows)==10 and limit>=3,"镜数或预算发生变化")
    return [1,3,7]

def 绑定():
    b=试制(任务)
    d=项目/b["目录"]
    需(指纹(d/"交付.json")==交付码 and b["指纹"][b["成片"]]==片码,"交付变动")
    a=读(d/"交付.json")
    g=读(d/"草稿.json")
    old=索引["四季"]
    需(g["binding"][:3]==[a["原任务"],old["版本"],old["指纹"][old["成片"]]] and
       (g["version"],g["rev"],g["id"])==(2,9,"d3f3fff35a90cf6e3") and a["重制镜头"]==[1] and
       len(a["质检"]["检查"])==22 and a["帧数"]==1062 and a["人工评价"] is None,"任务或草稿关联异常")
    _,m=解码(d/"成片.mp4")
    shots,sub=读稿(b,m["帧数"])
    需(len(shots)==10 and m["解码秒"]==44.25 and len(sub)==10,"帧数或解码长度不符")
    对源(b)
    return {"任务":任务,"成片摘要":片码,"音频摘要":m["音频摘要"],"镜头数":len(shots),"秒":m["解码秒"],
             "重制镜头":a["重制镜头"],"复听镜":镜选(shots,限制["复听每片上限"]),"原技术检查":len(a["质检"]["检查"])}

def 防重复(meta):
    for p in 区.glob("*/计划.json"):
        if any(v[1]==任务 for v in 读(p)["计划"]):
            需(not (p.parent/"改稿/原转写.json").exists() and not (p.parent/"封存.json").exists(),"已有转写，禁止重复推理 "+p.parent.name)
    for p in 区.glob("*/*/原转写.json"):
        需(读(p)["音频摘要"]!=meta["音频摘要"],"同一音轨已有转写 "+p.parents[1].name)
    for p in 区.glob("*/*/逐镜.json"):
        需(读(p)["成片摘要"]!=片码,"已有该成片 "+p.parents[1].name)

def 执行(op,key):
    需(not 演练 and sys.flags.isolated and sys.dont_write_bytecode and 本处==根/"四季工作台/程序","限实测入口")
    入口.版本=摘要((入口.版本+指纹(本处/"新稿.py")+指纹(本处/"新稿.command")).encode())
    入口.筛选=镜选
    signal.signal(signal.SIGALRM,入口.超时)
    signal.signal(signal.SIGTERM,入口.超时)
    入口.限时(420)
    if op in ("核查","标注"):
        需(re.fullmatch(r"批次[0-9]{14}[0-9a-f]{10}",key) and 读(区/key/"计划.json")["计划"]==[list(v) for v in 计划],"不是本次工作台批次")
        if op=="标注":return 标注.执行(key)
    with 正规(根/"运行缓存/单路锁").open("rb") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        meta=绑定()
        if op=="核查":return 入口.核查(key)
        需(op in ("预检","识别") and key==任务,"仅限本轮指定任务")
        防重复(meta)
        return meta if op=="预检" else 入口.批处理(计划)
if __name__=='__main__':
    try:
        print(json.dumps(执行(*sys.argv[1:]),ensure_ascii=False,indent=2,allow_nan=False))
    except Exception as e:
        print(json.dumps({"阻断":str(e)[:320],"类型":type(e).__name__},ensure_ascii=False))
        sys.exit(2)
