"""仅调用本专项目录的隔离入口。显式 --恢复验证 会恢复用户指定的本轮演练任务。"""
import argparse,json,sys,subprocess,uuid,hashlib,re,os,fcntl
from pathlib import Path
根=Path(__file__).resolve().parents[1]
if str(根)!="/Users/本机用户/Desktop/自动化视频与发布/智能视频工作室/分类制作/教育教学":sys.exit("目录错误")
os.chdir(根)
for 名 in ["验证记录","生产任务","运行.command","隔离缓存","隔离缓存/制作锁"]:
    if (根/名).resolve()!=根/名:sys.exit("路径重定向")
p=argparse.ArgumentParser(allow_abbrev=False)
p.add_argument("--恢复验证")
p.add_argument("--拒绝验证",action="store_true")
a=p.parse_args()
if not(a.恢复验证 or a.拒绝验证):p.error("选择 --拒绝验证 或 --恢复验证 任务编号")
d=根/"验证记录"/("命令回归"+uuid.uuid4().hex)
d.mkdir()
print(d,flush=True)
表=[]
def 读(p):return json.loads(p.read_text())
def 摘要(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def 断(n,ok,证):
    表.append({"检查":n,"通过":bool(ok),"观察":证})
    (d/"结果.json").write_text(json.dumps(表,ensure_ascii=False,indent=2))
    print(n,bool(ok),flush=True)
    if not ok:sys.exit("未通过 "+n)
def 跑(n,*args,拒因=None):
    r=subprocess.run(["/bin/zsh","运行.command",*args],stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=780,text=True)
    (d/(n+".log")).write_text(r.stdout)
    ok=(r.returncode!=0 and 拒因 in r.stdout) if 拒因 else r.returncode==0
    断(n,ok,{"退出码":r.returncode,"日志":n+".log","摘要":r.stdout[-340:]})
if a.拒绝验证:
    先=set((根/"生产任务").iterdir())
    题="用电子表格计算平均数"
    跑("缺料","--主题",题,拒因="缺少已经核权")
    跑("拒绝越界","--主题",题,"--清单","../样例.json",拒因="只允许已核权")
    跑("拒绝混用","--主题",题,"--演练","--清单","练习资料/核准清单.json",拒因="--清单")
    跑("错误主题","--主题","其他未核权课程","--演练",拒因="目前支持")
    跑("超额","--主题",题,"--演练","--帧数","1441",拒因="帧数超限")
    跑("错误编号","--恢复","../../无效",拒因="编号非法")
    跑("恢复改预算","--恢复","任务"+"a"*32,"--帧数","10",拒因="不允许更改")
    跑("重复主题","--主题",题,"--主题",题,"--演练",拒因="重复参数")
    with (根/"隔离缓存/制作锁").open("a") as f:
        fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        跑("单实例保护","--自检",拒因="已有教育任务")
    断("拒绝时不建生产任务",先==set((根/"生产任务").iterdir()),len(先))
if a.恢复验证:
    号=a.恢复验证
    if not re.fullmatch(r"任务[0-9a-f]{32}",号):sys.exit("编号无效")
    t=根/"生产任务"/号
    if not t.is_dir() or t.resolve()!=t or any(f.is_symlink() for f in t.rglob("*")):sys.exit("路径异常")
    片,=t.glob("??号视频剪辑师第*次/成片.mp4")
    故障=[读(f) for f in t.glob("失败记录*.json")]
    断("演练真实提交后中断",读(t/"01号总导演第1次/版本依据.json")["输入"]["演练"] and any("演练产物已提交" in x["错误"] for x in 故障),[x["错误"] for x in 故障])
    def 状态():
        return {"哈希":摘要(片),"修改纳秒":片.stat().st_mtime_ns,"文件名":片.name,"剪辑次数":len(list(t.glob("??号视频剪辑师第*次")))}
    先=状态()
    跑("原编号恢复","--恢复",号)
    后=读(t/"交付.json")
    断("沿用成片与文件时间",状态()==先 and 先["剪辑次数"]==1,先)
    跑("重复恢复","--恢复",号)
    再=读(t/"交付.json")
    断("检查点与尝试次数不增",再["检查点"]==后["检查点"] and 再["执行记录"]==后["执行记录"] and 状态()==先,再["检查点"])
    跑("复核","--复核",号)
    断("验片和执行记录",all(再["质检"]["检查"].values()) and len(再["执行记录"])==11,再["质检"]["检查"])
(d/"自动化测试报告.md").write_text("# 入口与恢复实测\n\n"+"\n".join(f"- {'通过' if x['通过'] else '失败'}　{x['检查']}" for x in 表)+f"\n\n共 {len(表)} 项。观测值见 [结果](结果.json)。\n")
