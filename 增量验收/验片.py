"""离线重验，限已封存的两个任务，输出到全新批次。"""
import sys,traceback
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from 溯源 import *
from 声画 import *
def 验(n,d):
    dirs=[x+'/制作任务/'+n for x in ('自主选题','星球动画')]
    before=盘点(dirs)
    证=收片(n);写(d/'分镜与来源.json',证)
    b=根/dirs[1];p=b/'成片.mp4';axis=读(b/'时间轴.json')['镜头'];k=证['帧数']
    读数=媒体(p,d,k)
    误差=校字幕((b/'字幕.srt').read_text(),axis)
    声=声轨(b,axis,k);写(d/'声轨对齐.json',声)
    画=图像(p,axis,d)
    需(盘点(dirs)==before,'验片期间任务文件有变')
    r=dict(复验时间=时(),任务=n,摘要=证['成片'],技术复验通过=True,媒体=读数,字幕最大边界误差毫秒=误差,最低字幕交并比=min(x['字幕交并比最低'] for x in 画),最低包络相关=min(x['母带至成片'] for x in 声),任务文件保护数=len(before),人工验收='待本人完整视听，未评分')
    写(d/'结果.json',r);print(r,flush=True)
if __name__=='__main__':
    d=本处/'复验记录'/('验片'+datetime.now().strftime('%Y%m%d%H%M%S%f'));d.mkdir()
    print(d.name,flush=True)
    ok=True
    for k,n in [('半径',首号),('公转',查封()['任务'])]:
        (d/k).mkdir()
        try:验(n,d/k)
        except Exception:
            ok=False
            写(d/k/'异常.txt',traceback.format_exc())
            traceback.print_exc()
    sys.exit(0 if ok else 1)
