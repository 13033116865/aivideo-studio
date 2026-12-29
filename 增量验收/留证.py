"""只写验收区。采集版本和任务状态，逐步调用项目根原生入口。"""
import sys, subprocess as sp, os, time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from 原表 import *
封=本处/'预期封存/盲题.json'
锁='75edf555e5d9656992c6af290462f973fbcf3418520c2b27bb2af07d2c359603'
def 查封():
    需(指(封)==锁 and 封.with_suffix('.sha256').read_text().split()[0]==锁,'封存变化')
    r=读(封)
    需(任务(r['题面'])==r['任务'] and 复算(r['预期']['星球'],'公转周期')==r['预期'],'封存复算未通过')
    return r
def 条(p):
    st=p.stat()
    return [指(p),st.st_size,st.st_mtime_ns,st.st_ino]
def 盘点(dirs):
    out={}
    for path in dirs:
        p=根/path
        需(p.is_dir() and p.resolve()==p,'目录缺失或链接 '+path)
        for f in sorted(p.rglob('*')):
            需(not f.is_symlink(),'有重定向')
            if f.is_file():out[str(f.relative_to(根))]=条(f)
    return out
def 源():
    return {str(p.relative_to(根)):指(p) for d in ['主题制作','自主选题','星球动画','星球动画/程序','分类制作/统一入口'] for p in sorted((根/d).iterdir()) if p.suffix in ('.command','.py')}
def 版本():
    def git(*a):return sp.check_output(['/usr/bin/git','--no-optional-locks','-C',根/'代码库',*a]).decode().strip()
    head=git('rev-parse','HEAD')
    state=git('status','--porcelain','--branch','-uall')
    需(head=='4bb1abcafb830aaf55acab6aed01d60cb37fcf98' and state=='## main','稳定版变动')
    paths=['产出视频','跨主题验证/生产任务','分类制作/画中画/生产任务','分类制作/教育教学/生产任务','分类制作/企业宣传/交付','分类制作/多画幅/成片','交付成果','知识库','自主选题/制作任务/'+首号,'星球动画/制作任务/'+首号,'自主选题/资料快照/定版']
    files=盘点(paths)
    for s in git('ls-files','-z').strip('\0').split('\0'):
        files['代码库/'+s]=条(根/'代码库'/s)
    p=根/'质量评测/程序/原件基线.json'
    base=读(p)
    for x in base.values():
        for f,h in x['指纹'].items():
            if f not in files:files[f]=条(根/f)
            需(files[f][0]==h,'旧交付指纹不符 '+f)
    return dict(提交=head,状态=state,基线=指(p),原件核对={k:len(v['指纹']) for k,v in base.items()},目录=paths,文件=files)
def 切面(n):
    dirs=[d+'/制作任务/'+n for d in ['自主选题','星球动画'] if (根/d/'制作任务'/n).exists()]
    return dict(时间=时(),目录=dirs,任务文件=盘点(dirs),源码=源(),日志={d:sorted(p.name for p in (根/d).iterdir()) for d in ['星球动画/运行记录','主题制作/记录','自主选题/制作任务','星球动画/制作任务']})
def 执行(步):
    需(P.cwd()==根,'须从项目根运行')
    r=查封(); n=r['任务']; e=r['预期']
    d=本处/'复验记录'
    if 步=='基线':
        a=版本();写(d/'验前.json',dict(时间=时(),版本=a));print(a['状态'],len(a['文件']),a['原件核对']);return
    if 步=='终检':
        a=版本(); b=读(d/'验前.json')['版本']
        delta=[s for s in set(a['文件'])|set(b['文件']) if a['文件'].get(s)!=b['文件'].get(s)]
        x=dict(时间=时(),一致=a==b,变动=delta,文件数=len(a['文件']),提交=a['提交'],状态=a['状态'],基线=a['原件核对'])
        写(d/'验后.json',x);print(x);需(a==b,'保护区变动');return
    需(步 in ['预检','生产','复用'],'步骤错误')
    需((d/'验前.json').is_file(),'先记录基线')
    if 步!='预检':
        prev=读(d/('预检.json' if 步=='生产' else '生产.json'))
        需(prev['通过'] and prev['封存']==锁,'上一步未通过')
    before=切面(n)
    if 步=='复用':需(before['任务文件']==prev['之后']['任务文件'] and len(before['目录'])==2,'复用前已变动')
    else:需(not before['目录'],'已非全新')
    cmd=['zsh','主题制作/运行.command','--主题',r['题面']]+(['--预检'] if 步=='预检' else [])
    写(d/(步+'前.json'),dict(封存=锁,命令=cmd,之前=before))
    t=time.monotonic()
    c=sp.run(cmd,cwd=根,stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.STDOUT,text=True,encoding='utf8',errors='replace')
    elapsed=round(time.monotonic()-t,3)
    after=切面(n)
    # 仅保存用户入口的回执、步骤状态和本地错误，绝不抄录模型请求或原始响应。
    lines=[s for s in c.stdout.splitlines() if s.startswith(('预检通过','处理 ','分发记录 ','动画端日志 ','停止','原入口退出','复核','核对成片','编导第','核验程序','只读检查超时','接收同名')) or s.startswith(('{"任务":','{"线路":','{"成片":'))]
    info=dict(封存=锁,命令=cmd,退出码=c.returncode,耗时秒=elapsed,回显=lines,之后=after,源码一致=before['源码']==after['源码'],通过=False)
    try:
        需(c.returncode==0,'入口失败')
        if 步=='预检':
            obj=json.loads(c.stdout.splitlines()[-1])
            需(obj['任务']==n and obj['快照']==定版 and obj['单位']=='天' and all(obj[k]==e[k] for k in ('星球','较大','指标','约倍数')) and not after['目录'] and after['日志']==before['日志'],'预检偏差或有写入')
        else:
            path,=[s.split(' ',1)[1] for s in lines if s.startswith('分发记录 ')]
            需(re.fullmatch('主题制作/记录/分发[0-9a-f]+.json',path) and P(path).name not in before['日志']['主题制作/记录'],'非新增分发记录')
            o=读(根/path); info.update(分发=path,分发摘要=指(根/path))
            片=根/'星球动画/制作任务'/n/'成片.mp4'
            需(o['状态']=='技术核对通过' and o['主题']==r['题面'] and o['依据']['任务']==n and o['下游退出码']==0 and 片.is_file(),'分发状态')
            需(读(片.parent/'交付.json')['摘要']==指(片),'成片摘要')
            if 步=='复用':
                需(before['任务文件']==after['任务文件'] and before['日志']['星球动画/运行记录']==after['日志']['星球动画/运行记录'] and '不调用模型' in c.stdout and '复用已验收原件' in c.stdout,'复用证据不足')
        info['通过']=True
    finally:
        写(d/(步+'.json'),info)
        print(步,c.returncode,elapsed,info['通过'],info['源码一致'],len(after['任务文件']),*lines,sep='\n')
if __name__=='__main__':执行(sys.argv[1])
