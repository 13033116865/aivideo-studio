"""仅向本次子进程额外施加文件读取拒绝，不改真实目录、核验源码和权限。"""
from pathlib import Path
import json,subprocess,sys
up=Path(__file__).resolve().parents[1]
root=up.parent
base=json.loads((up/'程序/只读清单.json').read_text())
batch='批次202612270036487df03a478db1'
f=root/base['专题']['画中画']['脚本']
lock=root/'质量评测/正式记录/工作锁'
assert f.is_file() and lock.is_file()
policy='(version 1)(allow default)(deny network*)(deny file-write*)(allow file-write* (literal "/dev/null"))(deny file-read-data (literal "'+str(f)+'"))'
def check(tool,args):
    cmd=['/usr/bin/sandbox-exec','-p',policy,str(root/'运行依赖/调度环境/bin/python'),'-I','-B',str(tool),*args]
    p=subprocess.run(cmd,env={'评测区':'正式记录','PATH':'/usr/bin:/bin','LANG':'zh_CN.UTF-8'},cwd=root,capture_output=True,timeout=50,stdin=subprocess.DEVNULL)
    out=json.loads(p.stdout)
    print(tool.name,'退出码',p.returncode,json.dumps(out,ensure_ascii=False))
    return p.returncode,out
code,data=check(root/'质量评测/程序/入口.py',['核查',batch])
assert code==2 and data['状态']=='阻断待复核' and '脚本.json' in data['故障']
code,single=check(up/'程序/逐片复核.py',[batch])
assert code==0 and single=={k:k!='画中画' for k in base['专题']}
print('通过 同一文件进程内不可读时，正式全批阻断，独立核验保留其余五片。')
