from pathlib import Path
import sys,os,fcntl,argparse,traceback
sys.path.insert(0,str(Path(__file__).resolve().parent))
from 公共 import *
from 取证 import 载入,保存,采集
class 参数(argparse.ArgumentParser):
    def error(self,message):
        raise ValueError('未支持的操作或参数组合，请查阅使用说明。禁止携带凭据。')

def 运行():
    需(os.environ.get('STUDIO_PRIVATE')=='1' and Path.cwd()==根,'请通过运行.command 进入受限环境')
    fd=os.open(根/'隔离缓存/单路锁',os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW)
    try:fcntl.flock(fd,fcntl.LOCK_NB|fcntl.LOCK_EX)
    except BlockingIOError:
        print('已有研读或渲染在处理，单路限制已生效',file=sys.stderr)
        return 2
    d=新建('运行记录','操作')
    try:
        a=参数(allow_abbrev=False)
        a.add_argument('操作',choices=['研读','预览','制作','纠正编码','复核','自检'])
        a.add_argument('对象',nargs='?')
        a.add_argument('--联网',action='store_true')
        a.add_argument('--提交')
        a.add_argument('--入口')
        a.add_argument('--秒数上限',type=int,default=60)
        opts=[x.split('=')[0] for x in sys.argv[1:] if x.startswith('--')]
        需(len(opts)==len(set(opts)),'不接受重复参数')
        v=a.parse_args()
        需(not v.联网 or v.操作=='研读','联网仅适用于研读')
        需(1<=v.秒数上限<=60,'时长预算只允许 1 至 60 秒')
        if v.操作 in ('研读','预览','制作'):
            repo=仓名(v.对象)
            if v.提交 is not None:版本(v.提交)
            if v.入口 is not None:需(re.fullmatch(r'[A-Za-z][A-Za-z0-9_]{0,39}',v.入口),'不支持的函数名')
            if v.联网:
                data=采集(repo,d).抓取(v.提交)
                snap=保存(data)
            else:snap,data=载入(repo,v.提交)
            from 解析 import 研读,报告
            report=研读(data,v.入口)
            写(d/'来源定位.json',{'快照':snap.name,'摘要':report['快照摘要'],'提交':report['提交'],'在线':v.联网,'指定入口':v.入口})
            写(d/'研究.json',report)
            写(d/'研读报告.md',报告(report))
            from 架构 import 架构
            架构(d,report,data)
            print(report['许可'],report['提交'],[(e['函数'],e['行'],e['调用']) for e in report['路径']])
            if v.操作!='研读':
                from 出片 import 制作
                制作(report,snap,v,d)
        else:
            from 验证 import 验证
            验证(v,d)
        写(d/'状态.json',{'完成':True,'操作':v.操作,'时间':时间()})
        print('完成',d.name)
    except SystemExit as e:
        if e.code==0:return 0
        raise
    except BaseException as e:
        写(d/'状态.json',{'完成':False,'时间':时间(),'原因':str(e)[:400]})
        写(d/'异常.txt',traceback.format_exc(limit=6))
        print('停止',str(e)[:400],file=sys.stderr)
        return 2
if __name__=='__main__':sys.exit(运行())
