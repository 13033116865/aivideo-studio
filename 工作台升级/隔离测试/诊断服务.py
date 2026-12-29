"""保持真实工作台和页面。仅在隔离测试中从同一服务进程的线程发起元数据读取，无试制请求。"""
from pathlib import Path
import os,sys,threading,runpy,subprocess,time,re
here=Path(__file__).resolve().parent
base=here.parent
key=os.environ['候选验证编号']
assert re.fullmatch(r'浏览器实测[A-Za-z0-9_-]{6}',key) and sys.argv[1:]==['隔离验证']
folder=here/'候选草稿'/key
assert folder.resolve(strict=True)==folder
def check():
    for _ in range(600):
        if (folder/'读取指令').is_file():break
        time.sleep(.2)
    else:return
    sys.path.insert(0,str(here))
    from 真实链路 import run
    try:code,b=run()
    except Exception as e:code,b=2,('诊断中止 '+type(e).__name__).encode()
    with (folder/'读取结果.txt').open('xb') as f:f.write(b)
    with (folder/'读取结束').open('x') as f:f.write(str(code))
threading.Thread(target=check,daemon=True).start()
runpy.run_path(str(base/'程序/工作台.py'),run_name='__main__')
