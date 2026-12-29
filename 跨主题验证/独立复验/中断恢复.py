"""每次启动两条独立进程。仅恢复本轮新建并且已经提交剪辑结果的任务。"""
import subprocess, json, hashlib, sys, uuid, re, os
from datetime import datetime
from pathlib import Path

根=Path(__file__).resolve().parents[1]
if 根!=Path.cwd() or str(根)!="/Users/本机用户/Desktop/自动化视频与发布/智能视频工作室/跨主题验证":raise RuntimeError("需要指定独立工作区")
def 指(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def 要求(值,说明):
    if not 值:raise RuntimeError(说明)
def 运行(题):
    d=根/"运行记录"/("中断恢复"+uuid.uuid4().hex)
    要求(d.resolve()==d,"链接越界")
    d.mkdir()
    print(d,题,flush=True)
    def 启动(阶段,参数):
        with (d/(阶段+".log")).open("x") as f:
            码=subprocess.run(["zsh","运行.command",*参数],stdout=f,stderr=subprocess.STDOUT,timeout=820).returncode
        文=(d/(阶段+".log")).read_text()
        print(阶段,码,文[-500:],flush=True)
        return 码,文
    已有=set((根/"生产任务").iterdir())
    码,文=启动("首次制作",["--主题",题,"--短暂失败","研究员","--提交后中断","视频剪辑师"])
    要求(码!=0 and "演练产物已提交" in 文,"首轮未抵达演练中断点")
    号=re.search(r"任务编号 (任务[0-9a-f]{32})",文)[1]
    任务=根/"生产任务"/号
    要求(任务 not in 已有 and 任务.resolve()==任务 and not (任务/"交付.json").exists(),"不能接管既有任务")
    源,=任务.glob("*号视频剪辑师第1次/成片.mp4")
    def 状态():
        return {"成片摘要":指(源),"修改纳秒":源.stat().st_mtime_ns,"编号":源.stat().st_ino,"原始渲染摘要":指(源.with_name("画面.mp4"))}
    def 存(名,v):
        with (d/名).open("x") as f:json.dump(v,f,ensure_ascii=False,indent=2)
    前=状态()
    存("中断时.json",{"任务":号,"主题":题,**前})
    print(号,前,flush=True)
    for 步 in ("恢复","重复恢复"):
        码,文=启动(步,["--恢复",号])
        后=状态()
        存(步+".json",{"时间":datetime.now().astimezone().isoformat(),"任务":号,"退出码":码,"成片未重写":前==后,**后})
        要求(前==后 and 码==0 and (任务/"交付.json").is_file(),"恢复失败或发生重写")
    print("完成",号,flush=True)
if __name__=="__main__":运行(sys.argv[1])
