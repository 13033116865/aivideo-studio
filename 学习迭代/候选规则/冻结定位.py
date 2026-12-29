"""镜头定位 v1.0。只解析脱敏后的镜头时间和历史检测标记，无文件或网络操作。"""
from fractions import Fraction
import re
版本="1.0.0"
def 校(x,错):
    if not x:raise ValueError(错)
def 事件(行,次数,帧率,总):
    校(type(次数)==int and 次数>=0 and len(行)==3*次数,"冻结区间未闭合或与次数不符")
    前=0
    行号=[t["行"] for t in 行]
    校(all(type(x)==int and x>0 for x in 行号) and 行号==sorted(set(行号)),"日志行号错误或重复")
    for i in range(次数):
        组=行[i*3:i*3+3]
        值=[]
        for t,字段 in zip(组,("start","duration","end"),strict=True):
            m=re.fullmatch(r'freeze_'+字段+r': ([0-9]{1,5}(?:\.[0-9]{1,9})?)',t["日志"])
            校(m is not None,"日志顺序或数值错误")
            值.append(Fraction(m[1]))
        起,长,止=值
        校(abs(止-起-长)<=Fraction(2,1000000) and 长>0,"起止与时长不符")
        a,b=[round(x*帧率) for x in (起,止)]
        校(max(abs(起*帧率-a),abs(止*帧率-b))<=Fraction(1,1000),"冻结未落在帧边界")
        校(前<=a<b<=总,"区间越界或重复")
        前=b
        yield a,b,[t['行'] for t in 组]

def 定位(镜头,日志行,冻结次数,总帧,帧率):
    校(type(帧率)==int and 帧率==24 and type(总帧)==int and 0<总帧<=1440 and 0<len(镜头)<=16,"仅接收核验过的 24 帧固定帧率原件")
    前=0
    for i,m in enumerate(镜头,1):
        校(type(m["镜"])==type(m["起"])==int and m["镜"]==i and m["起"]==前 and type(m["止"])==int and m["止"]>前,"分镜重叠或断档")
        前=m["止"]
    校(前==总帧,"分镜不完整")
    结果=[]
    for 号,(始,终,行) in enumerate(事件(日志行,冻结次数,帧率,总帧),1):
        合=0
        for m in 镜头:
            a,b=max(始,m["起"]),min(终,m["止"])
            if a>=b:continue
            合+=b-a
            结果.append({"段":号,"日志行":行,"原区间":[始,终],"镜":m["镜"],"起帧":a,"止帧不含":b,
                "起秒":round(a/帧率,6),"止秒不含":round(b/帧率,6),"重叠帧":b-a,"重叠秒":round((b-a)/帧率,6),"占该镜比例":round((b-a)/(m['止']-m['起']),5),
                "建议抽查帧":sorted(set([max(0,a-1),a,(a+b-1)//2,b-1,min(总帧-1,b)]))})
        校(合==终-始,"未完整覆盖冻结")
    return 结果
