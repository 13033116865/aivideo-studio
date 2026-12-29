"""复用原评测实现，单独检查每一项。无正式批次写入，无方法替换。"""
from pathlib import Path
import sys, fcntl, json
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'质量评测/程序'))
from 流程 import 取批, 查封, 版本, 禁止, 读前次
from 边界 import 读, 需, 基线, 指纹, 区, 验路, 预算, 模拟
from 原件 import 原件

def single(batch,key):
    folder=取批(batch)
    plan=读(folder/'计划.json')
    report=读(folder/'汇总.json')
    需(not 模拟 and report['模拟'] is plan['模拟'] is False and report['批次']==batch and
        report['计划摘要']==指纹(folder/'计划.json') and
        report['评测版本']==plan['评测版本']==版本 and
        plan['专题']==[r['专题'] for r in report['条目']] and len(plan['专题'])==len(基线)
        and set(plan['专题'])==set(基线) and all(report[k]==v for k,v in 禁止.items()),'总表不匹配')
    v=next(r for r in report['条目'] if r['专题']==key)
    x=查封(folder/key)
    需(all(x.get(k)==z for k,z in v.items() if k not in ('结果','封存摘要')) and
        x['状态']=='技术通过待人工' and x['人工总分'] is x['人工评价'] is None and
        x['达标'] is False and x['已返工'] is False, '不接受其他状态')
    with 原件(key,预算(folder/key)) as item:
        _,old,movie=读前次(batch,key,item[0])
        需(old==x and movie==item[1] and item[0]==x['原证据'],'证据发生变化')

if __name__=='__main__':
    results={}
    with 验路(区/'工作锁').open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_SH|fcntl.LOCK_NB)
        for key in 基线:
            try:single(sys.argv[1],key);results[key]=True
            except Exception:results[key]=False
    print(json.dumps(results,ensure_ascii=False))
