import sys,os,fcntl,time,traceback
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from 公共 import *
from 取证 import 核验,载入,快照,教案
from 策划 import 方案
from types import SimpleNamespace
def 版本指纹():
    return {str(p.relative_to(根)):摘要(p.read_bytes()) for p in sorted([根/'运行.command',*程序.rglob('*'),*根.glob('教案/*.json')]) if p.is_file()}
def 主():
    需(os.environ.get('STUDIO_PRIVATE')=='1' and Path.cwd()==根,'请从隔离入口运行')
    lock=os.open(根/'隔离缓存/单路锁',os.O_RDWR|os.O_CREAT|os.O_NOFOLLOW)
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    log=新建('运行记录','操作');start=time.monotonic()
    ok=False;action='未识别'
    try:
        需(len(sys.argv)==2 and sys.argv[1] in ('核对','预览','制作','复核','测试'),'仅支持指定的离线动作')
        action=sys.argv[1]
        写(log/'调用.txt','/bin/zsh -f 新仓成片/运行.command '+action+'\n'+时间()+'\n')
        r,detail=核验()
        写(log/'资料核验.json',detail)
        写(log/'程序指纹.json',版本指纹())
        s=方案(r)
        写(log/'分镜依据.json',s)
        print('离线复核',r['仓库'],r['提交'],r['许可'],r['快照摘要'],flush=True)
        if action=='测试':
            from 测试 import 测试
            测试(log,r)
        if action in ('预览','制作','复核'):
            from 出片 import 制作,检验
            if action=='复核':
                name=读(根/'运行记录/正式渲染凭据.json')['作品']
                需(re.fullmatch('制作[0-9a-f]{22}',name),'无效作品编号')
                d=根/'作品'/name
                需(d==d.resolve() and 读(d/'交付.json')['视频摘要']==摘要((d/'成片.mp4').read_bytes()),'原片摘要不一致')
                检验(d,log,r,读(d/'时间轴.json'))
            else:
                if action=='制作':
                    需(not (根/'运行记录/正式渲染凭据.json').exists(),'正式渲染已启动过')
                    pre=sorted((根/'运行记录').glob('操作*/试帧凭据.json'))
                    需(pre and 读(pre[-1])==版本指纹(),'须先用当前版本试帧')
                制作(r,快照,SimpleNamespace(入口=教案['入口'],操作=action,秒数上限=60),log)
                if action=='预览':写(log/'试帧凭据.json',版本指纹())
        ok=True
    except Exception as e:
        写(log/'异常.txt',traceback.format_exc())
        print('停止',str(e)[:700])
    finally:
        v={'动作':action,'通过':ok,'结束':时间(),'用时秒':round(time.monotonic()-start,2)}
        写(log/'状态.json',v);print(v,flush=True)
    return 0 if ok else 2
if __name__=='__main__':sys.exit(主())
