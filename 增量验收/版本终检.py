"""核查已封存文件。将内容保护与严格的原始状态一致性分列，出现差异保留记录。"""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from 留证 import *
from 溯源 import 收片

def 比(a,b):
    return sorted(k for k in a.keys()|b.keys() if a.get(k)!=b.get(k))
def git(*args):
    return sp.check_output(['/usr/bin/git','--no-optional-locks','-C',根/'代码库','-c','core.quotepath=false',*args]).decode().strip()
def main():
    d=本处/'复验记录'
    old=读(d/'验前.json')['版本']
    head=git('rev-parse','HEAD')
    state=git('status','--porcelain','--branch','-uall')
    tracked=git('diff','--name-only','HEAD','--')
    oldfiles=old['文件']
    需(all(not P(s).is_absolute() and '..' not in P(s).parts for s in oldfiles),'异常基线路径')
    current={s:条(根/s) for s in oldfiles if (根/s).is_file()}
    changed=比(oldfiles,current)
    diff={p:dict(原=oldfiles.get(p),今=current.get(p)) for p in changed}
    content=[p for p in changed if p not in current or current[p][:2]!=oldfiles[p][:2]]
    extra=sorted(str(f.relative_to(根)) for s in old['目录'] for f in (根/s).rglob('*') if f.is_file() and str(f.relative_to(根)) not in oldfiles)
    baseline=根/'质量评测/程序/原件基线.json'
    ref=读(baseline)
    groups={k:[sum(指(根/p)==h for p,h in v['指纹'].items()),len(v['指纹'])] for k,v in ref.items()}
    r=查封()
    stages=['预检','生产','复用']
    entries=[读(d/(x+'.json')) for x in stages]
    first,prod,reuse=[x['之后'] for x in entries]
    pre=[读(d/(x+'前.json'))['之前'] for x in stages]
    需(all(y['命令']==['zsh','主题制作/运行.command','--主题',r['题面']]+(['--预检'] if i==0 else []) and y['封存']==锁 and y['退出码']==0 and y['通过'] for i,y in enumerate(entries)),'入口状态')
    需(r['封存时间']<pre[0]['时间']<first['时间']<pre[1]['时间']<prod['时间']<pre[2]['时间']<reuse['时间'] and pre[0]['日志']==first['日志'] and not (pre[0]['目录'] or first['目录'] or pre[1]['目录']),'顺序或预检状态')
    需(entries[1]['分发']!=entries[2]['分发'] and prod['日志']['星球动画/运行记录']==pre[2]['日志']['星球动画/运行记录']==reuse['日志']['星球动画/运行记录'],'复用日志')
    fresh=盘点(reuse['目录'])
    需(prod['任务文件']==pre[2]['任务文件']==reuse['任务文件']==fresh,'盲题任务变动')
    check={}
    for tag,n in [('半径',首号),('公转',r['任务'])]:
        s=收片(n)
        md=读(d/'验片20261227013509934054'/tag/'结果.json')
        play=读(d/'播放20261227013227483057'/tag/'播放结果.json')
        pic=读(d/'抽帧20261227013543496291'/tag/'图解测量.json')
        需(s['成片']==md['摘要']==play['摘要']==pic['摘要'] and s['帧数']==md['媒体']['帧数'] and md['技术复验通过'] and play['通过'],'历史证据与现件不同')
        check[tag]=dict(成片=s['成片'],指纹一致=True,动画程序仍一致=s['动画源码一致'],帧数=s['帧数'])
    same=state==old['状态'] and head==old['提交'] and not tracked and not changed and not extra and 指(baseline)==old['基线']
    intact=not content and all(x==y for x,y in groups.values()) and not tracked and head==old['提交'] and 指(baseline)==old['基线']
    report=dict(时间=时(),提交=head,原状态=old['状态'],当前状态=state,已跟踪差异=tracked,旧文件总数=len(oldfiles),内容变化=content,四字段变化=diff,保护目录新增=extra,六专题核对=groups,盲题复用前后至今四字段一致=len(fresh),双片=check,
                生产中源码差异=比(pre[1]['源码'],prod['源码']),复用中源码差异=比(pre[2]['源码'],reuse['源码']),收尾相对复用源码差异=比(reuse['源码'],源()),内容保护通过=intact,严格原始状态一致=same)
    f=d/('版本终检'+datetime.now().strftime('%Y%m%d%H%M%S%f')+'.json')
    写(f,report);print(f.name,report)
    return 0 if same and intact else (3 if intact else 1)
if __name__=='__main__':sys.exit(main())
