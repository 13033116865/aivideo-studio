import argparse,sys,fcntl
from 核权 import *
def 启动():
    需(根==Path.cwd() and os.getenv('企业隔离')=='启用','请从 zsh 运行.command 进入')
    p=argparse.ArgumentParser(description='仅限本人本机非商业评估',allow_abbrev=False)
    组=p.add_mutually_exclusive_group(required=True)
    for k in ('主题','恢复'):组.add_argument('--'+k)
    组.add_argument('--自测',action='store_true')
    p.add_argument('--演练',action='store_true')
    p.add_argument('--清单')
    p.add_argument('--仅校验',action='store_true')
    p.add_argument('--限帧',type=int)
    p.add_argument('--演练中断',action='store_true')
    a=p.parse_args()
    for f in 程序.rglob('*'):正规(f,程序)
    if a.主题 is None:需(not (a.演练 or a.清单 is not None or a.仅校验 or a.限帧 is not None or a.演练中断),'不可给已有任务或测试更改选项')
    else:
        需(a.清单 is None or a.清单,"清单不可为空")
        需(a.演练 or not a.演练中断,'中断测试仅用于显式演练')
    with 正规(根/'缓存/制作锁').open('a') as f:
        fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if a.自测:
            sys.path.append(str(根/"测试"))
            from 反例 import 回归
            return 回归()
        if a.恢复:
            需(re.fullmatch('任务[0-9a-f]{32}',a.恢复),'恢复编号不合规')
            项=读(输出/a.恢复/'任务.json')
            元=读(输出/a.恢复/'依据.json')
            a.限帧=项['最大帧数']
            包=选择(项['主题'],元['清单'],元['演练'])
        else:
            包=选择(a.主题,a.清单,a.演练)
            if a.限帧 is None:a.限帧=1200
        需(type(a.限帧)==int and 1<=a.限帧<=1200,'帧数预算越界')
        print('核准',包['包']['性质'],包['包']['主题'],len(包['尺寸']),'份画面，仅限本人私用',flush=True)
        if a.仅校验:return
        from 流程 import 制作
        制作(a,包)
if __name__=='__main__':
    try:启动()
    except Exception as e:
        print("停止",type(e).__name__,str(e),file=sys.stderr)
        sys.exit(2)
