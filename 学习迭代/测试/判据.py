"""独立于候选实现的判据。所有区间来自事前登记，不用候选推导答案。"""
from collections import Counter
def 对照(输入,答案,输出,边界):
    需=set(答案)
    if {t['任务'] for t in 输入}!=需 or len(输入)!=len(需) or set(输出)!=需:
        raise ValueError("样本不等，拒绝比较")
    应=Counter((k,*z) for k,v in 答案.items() for z in v['冻结区间及镜号'])
    实=Counter((k,z['起帧'],z['止帧不含'],z['镜']) for k,v in 输出.items() for z in v)
    保留=sum(t['问题']==答案[t['任务']]['失败项'] and (t['判定']=='真实失败')==bool(答案[t['任务']]['失败项']) for t in 输入)
    通过误判=sum(bool(输出[t['任务']]) for t in 输入 if not 答案[t['任务']]['失败项'])
    完整=sum(1 for k,v in 答案.items() if v['冻结区间及镜号'] and
              sorted(v['冻结区间及镜号'])==sorted([z['起帧'],z['止帧不含'],z['镜']] for z in 输出[k]))
    交界=[[v['起帧'],v['止帧不含'],v['镜']] for v in 边界]==[[24,60,1],[60,96,2]]
    通过=实==应 and 交界 and 保留==len(需) and not 通过误判
    return {"精确命中":sum((实&应).values()),"应定位":sum(应.values()),"遗漏":list((应-实).elements()),"多报":list((实-应).elements()),
            "整片定位完整":完整,"原判定及失败项保留":保留,"通过版误报数":通过误判,"跨镜边界通过":交界,
            "结论":"保留供人工审议" if 通过 else "拒绝","自动启用":False}
