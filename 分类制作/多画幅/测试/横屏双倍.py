"""原横版合成的单帧 4K 探针。与批量任务使用同一把排他锁。"""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'脚本'))
from 核准 import *
import tempfile
需(len(sys.argv)==1 and os.getenv('多画幅隔离')=='启用','仅允许无参数测试')
with 安全(根/'运行记录/单路锁').open('a+') as f:
    fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
    v=环境();核对()
    预算(占用(),shutil.disk_usage(根).free,180*1024**2)
    dep=工程/'跨主题验证/候选程序/画面/项目镜.jsx'
    需(指纹(安全(dep,工程))=='acc942901d3293742d7e20485e0c84c4f00e91266c42ec332d5bb953a1ae8eb9','上游合成依赖改变')
    d=根/'复核'/('双倍样帧横屏'+新号());d.mkdir()
    with tempfile.TemporaryDirectory(dir=根/'缓存',prefix='横屏样帧') as tmp:
        w=Path(tmp)
        with (d/'样帧.log').open('xb') as log:
            subprocess.run(['node',根/'测试/横屏双倍.cjs',w],stdout=log,stderr=subprocess.STDOUT,timeout=125,check=True)
        p=w/'样帧247.png'
        with Image.open(p) as im:
            需(im.size==(3840,2160) and im.format=='PNG','样帧尺寸有误')
            im.verify()
        核对()
        p.rename(d/p.name)
    写(d/'版本.json',{'来源':v,'第247帧':指纹(d/p.name),'原生像素':[3840,2160],'用途':'内部测试，仅限本人私用非商业评估',
        '脚本':{x.name:指纹(x) for x in Path(__file__).parent.glob('横屏双倍.*')}})
    print(d/p.name)
