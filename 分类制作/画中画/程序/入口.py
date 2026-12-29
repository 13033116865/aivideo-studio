import os,sys,argparse,fcntl,signal
from pathlib import Path
if Path.cwd()!=Path('/Users/本机用户/Desktop/自动化视频与发布/智能视频工作室/分类制作/画中画') or os.environ.get('画中画隔离')!='启用':raise SystemExit('请在画中画目录用 zsh 运行.command 启动')
sys.path.insert(0,str(Path.cwd()/'程序'))
from 调度 import 运行
from 基础 import 规,根,记录,需
def 启动():
    parser=argparse.ArgumentParser(description='本人私用画中画验证。真实素材需核权，演练为原创图形讲师。',allow_abbrev=False)
    parser.add_argument('--主题')
    parser.add_argument('--清单')
    parser.add_argument('--恢复')
    parser.add_argument('--演练',action='store_true')
    parser.add_argument('--原背景',action='store_true',help='演练生成普通背景视频')
    parser.add_argument('--演练中断',action='store_true',help='剪辑提交后模拟退出')
    opts=parser.parse_args()
    with 规(记录/'生产锁').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        signal.signal(signal.SIGALRM,lambda *args:(_ for _ in ()).throw(TimeoutError('本次运行超时')))
        signal.alarm(840)
        运行(opts)
if __name__=='__main__':
    try:启动()
    except Exception as exc:
        print('停止',type(exc).__name__,str(exc)[:1200],file=sys.stderr)
        sys.exit(2)
