"""只用真实 Chrome 和服务的工作线程发起隔离合成查询，禁止到达试制后端。"""
import sys,runpy,os,subprocess,time,re,threading
from pathlib import Path
here=Path(__file__).resolve().parent
base=here.parent
key=os.environ['候选验证编号']
assert re.fullmatch(r'浏览器实测[A-Za-z0-9_-]{6}',key) and sys.argv[1:]==['隔离验证']
folder=here/'候选草稿'/key
assert folder.resolve(strict=True)==folder
sys.path[:0]=[str(here),str(base/'程序')]
from 出样 import Engine
from 真实链路 import run
def only_metadata(self,data,packet):
    try:
        assert packet==(here/'候选草稿/浏览器实测SLELte/导出稿277959a32f03b6f7e400208f.json').read_bytes()
        code,b=run()
    except Exception as ex:
        code,b=2,('诊断异常 '+type(ex).__name__).encode()
    with (folder/'读取结果.txt').open('xb') as f:f.write(b)
    with self.store.mutex:self.store.active=None
    with (folder/'读取结束').open('x') as f:f.write(str(code))
Engine.run=only_metadata
runpy.run_path(str(base/'程序/工作台.py'),run_name='__main__')
