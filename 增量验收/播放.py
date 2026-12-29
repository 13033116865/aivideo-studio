"""双流实时虚拟设备播放，不调用系统扬声器。"""
import sys, os, time, subprocess as sp
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from 留证 import 查封
from 原表 import *

def 播放(n,d):
    b=根/'星球动画/制作任务'/n; p=b/'成片.mp4'
    j=读(b/'交付.json')
    需(指(p)==j['摘要'],'播放前摘要')
    cmd=['/opt/homebrew/bin/ffplay','-hide_banner','-loglevel','info','-autoexit','-stats','-threads','2','-sync','video','-noframedrop',str(p.relative_to(根))]
    需(os.environ.get('SDL_VIDEODRIVER')==os.environ.get('SDL_AUDIODRIVER')=='dummy','仅虚拟设备')
    t=time.monotonic()
    c=sp.run(cmd,stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.STDOUT,timeout=55)
    elapsed=round(time.monotonic()-t,3)
    log=c.stdout.decode(errors='replace').replace('\r','\n')
    写(d/'播放日志.txt',log)
    ticks=[(float(a),float(v),int(f)) for a,v,f in re.findall(r'([\d.]+)\s+A-V:\s*([-\d.]+)\s+fd=\s*(\d+)',log)]
    end=max((s[0] for s in ticks),default=0)
    drop=max((s[2] for s in ticks),default=None)
    sec=j['帧数']/24
    ok=c.returncode==0 and 'Video: h264' in log and 'Audio: aac' in log and len(ticks)>sec*5 and sec-.25<=end<=sec+.25 and sec-.3<=elapsed<=sec+5 and drop==0 and 指(p)==j['摘要']
    result=dict(任务=n,时间=时(),命令=cmd,模式='SDL 视频音频均 dummy，视频时钟，禁主动丢帧，非物理设备',摘要=j['摘要'],退出码=c.returncode,片长秒=round(sec,6),播放耗时秒=elapsed,有效状态条数=len(ticks),最后时钟秒=end,最大丢帧计数=drop,通过=ok)
    写(d/'播放结果.json',result)
    print(n,elapsed,end,drop,ok,flush=True)
    return ok
if __name__=='__main__':
    d=本处/'复验记录'/('播放'+datetime.now().strftime('%Y%m%d%H%M%S%f'))
    d.mkdir();print(d.name,flush=True)
    out=[]
    for k,n in [('半径',首号),('公转',查封()['任务'])]:
        (d/k).mkdir();out.append(播放(n,d/k))
    sys.exit(0 if all(out) else 1)
