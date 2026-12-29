"""在教育任务空闲时运行，检查命令返回值和全目录落盘差异。只有测试器在比对结束后写入报告。"""
from pathlib import Path
import hashlib,subprocess,json,sys,uuid,os
根=Path(__file__).resolve().parents[1]
if str(根)!="/Users/本机用户/Desktop/自动化视频与发布/智能视频工作室/分类制作/教育教学" or (根/"验证记录").is_symlink():sys.exit("目录异常")
def 快照():
    r={}
    for p in sorted(根.rglob("*")):
        if p.is_symlink():raise ValueError("不支持链接")
        s=p.stat()
        r[str(p.relative_to(根))]=[s.st_mtime_ns,s.st_size]
        if p.is_file():
            with p.open("rb") as f:r[str(p.relative_to(根))].append(hashlib.file_digest(f,"sha256").hexdigest())
    return r
题="用电子表格计算平均数"
测试=[
 ("显式内部演练",0,["--主题",题,"--演练"],"20"),
 ("核准相对路径",0,["--主题",题,"--清单","练习资料/核准清单.json"],"17.75"),
 ("带数据参数",0,["--主题",题+" 数据=0,5,20,99","--演练"],"31"),
 ("缺少素材",1,["--主题",题],"缺少"),
 ("路径上跳",1,["--主题",题,"--清单","../核准清单.json"],"只允许"),
 ("未核准主题",1,["--主题","其他课","--演练"],"目前支持"),
 ("双重来源",2,["--主题",题,"--清单","练习资料/核准清单.json","--演练"],"--清单"),
 ("不开放恢复",1,["--恢复","任务"+"0"*32],"仅接收"),
 ("禁止触发自检",1,["--自检"],"仅接收"),
 ("拒绝改动生产",1,["--主题",题,"--演练","--中断演练","剪辑完成"],"仅接收"),
 ("拒绝帧预算越界",1,["--主题",题,"--演练","--帧数","1441"],"帧数超限")]
前=快照();结果=[]
for 名,码,参,说明 in 测试:
    r=subprocess.run(["/bin/zsh","分类制作/教育教学/校验.command",*参],cwd=根.parents[1],capture_output=True,stdin=subprocess.DEVNULL,timeout=30,text=True)
    符合=r.returncode==码 and (json.loads(r.stdout)["均值"]==说明 if 码==0 else 说明 in r.stderr)
    结果.append({"项目":名,"通过":符合,"退出":r.returncode,"输出":r.stdout.strip(),"错误":r.stderr.strip()})
    print(名,r.returncode,符合,flush=True)
后=快照()
差=sorted(k for k in 前.keys()|后.keys() if 前.get(k)!=后.get(k))
def 摘要(x):return hashlib.sha256(json.dumps(x,sort_keys=True).encode()).hexdigest()
报告={"案例":结果,"比对条目":len(前),"检查范围":"教育教学全目录，含任务、日志、缓存、源文件，比较路径、修改时间、大小和文件 SHA-256；测试器完成比对后另写本报告","前":摘要(前),"后":摘要(后),"差异":差,"通过":not 差 and all(t["通过"] for t in 结果)}
p=根/"验证记录"/("只读回归"+uuid.uuid4().hex+".json")
p.write_text(json.dumps(报告,ensure_ascii=False,indent=2)+"\n")
print(p,"变化文件",差[:3])
sys.exit(0 if 报告["通过"] else 1)
