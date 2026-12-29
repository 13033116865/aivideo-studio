"""只检查附加规则与拟接入的任务格式，不调用模型。"""
import json
import sys
import fcntl
from pathlib import Path
from datetime import datetime

根=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(根/"标注工具"))
from 标注 import 比较串,单位等值,词位
from 证据 import 正规,项目,对源,读稿,试制,解码,需,读,属性

def 检查():
    def 比(a,b):
        return 单位等值(比较串(a)["结果"],比较串(b)["结果"])
    out={**属性,"检查时间":datetime.now().astimezone().isoformat(),"调用推理":False}
    tests={
        "六千零五十二千米与米等值":比("六千零五十二千米","6,052,000米"),
        "错一千米保留":not 比("六千零五十二千米","6,053,000米"),
        "缺三个零保留":not 比("6052千米","6052米"),
        "星名不能被换算掩盖":not 比("金星6052千米","今星6,052,000米"),
        "相差百分之一保留":not 比("四点零七倍","4.08倍"),
        "同音字不自动替换":比较串("今星")["结果"]=="今星",
        "保留一起":比较串("一起")["结果"]=="一起",
        "单个数字定位":词位([{"原文":"B","起":100,"止":240},{"原文":"6，","起":240,"止":370}])==[{"原文":"B6","起":100,"止":370}]
    }
    需(all(tests.values()),str(tests))
    out["规则"]=tests
    x=试制("任务ccf51c252df062feb2e490ec3ef90ee0")
    raw,meta=解码(项目/x["成片"])
    轴,表=读稿(x,meta["帧数"])
    需(len(轴)==len(表)==10 and len(raw)>0,"格式不符")
    对源(x)
    out["只读预检"]={"任务":x["任务"],"成片":x["成片"],"指纹":x["指纹"],"镜数":len(轴),"解码":meta,
        "说明":"只校验交付、解码及读取时间轴。未转写、未评价声音。"}
    return out

if __name__=="__main__":
    with 正规(根/"运行缓存/单路锁").open("rb") as f:
        fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        print(json.dumps(检查(),ensure_ascii=False,indent=2))
