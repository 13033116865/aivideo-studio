"""创建一条核准清单的限额负例，预算只有一帧。验证真实浏览器输入与旁白后阻断渲染。"""
from pathlib import Path
import json,sys,re,subprocess,uuid
根=Path(__file__).resolve().parents[1]
if str(根)!="/Users/本机用户/Desktop/自动化视频与发布/智能视频工作室/分类制作/教育教学":raise ValueError("工作区错误")
for q in ["运行.command","验证记录","生产任务"]:
    if (根/q).resolve()!=根/q:raise ValueError("路径异常")
d=根/"验证记录"/("限额测试"+uuid.uuid4().hex)
d.mkdir()
print(d,flush=True)
def 执行(*args):
    return subprocess.run(["/bin/zsh","运行.command",*args],cwd=根,text=True,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=100)
r=执行("--主题","用电子表格计算平均数","--清单","练习资料/核准清单.json","--帧数","1","--标注","简洁","--字号","48","--响度","-19")
(d/"限额运行.log").write_text(r.stdout)
号=re.search(r"任务编号 (任务[0-9a-f]{32})",r.stdout)
if not 号:raise ValueError(r.stdout)
t=根/"生产任务"/号[1]
def 读(p):return json.loads(p.read_text())
v=读(next(t.glob("??号素材管理*/素材.json")))
x=读(next(t.glob("01号总导演*/版本依据.json")))["输入"]
失败=读(next(t.glob("失败记录*.json")))
z={"核准清单且未演练":x["清单"]=="练习资料/核准清单.json" and not x["演练"],"分轨选项":(x["标注"],x["字号"],x["响度"])==("简洁",48,-19),
   "浏览器实测":(v["均值"],v["新均值"])==("17.75","19.75"),"旁白实际生成":len(list(t.glob("??号音频导演*/旁白*.aiff")))==11,
   "预算失败":r.returncode!=0 and "预算超限" in 失败["错误"] and 读(t/"任务.json")["最大帧数"]==1,
   "无视频和交付":not list(t.rglob("*.mp4")) and not (t/"交付.json").exists()}
(d/"测试.json").write_text(json.dumps({"任务":t.name,"检查":z,"原因":失败["错误"]},ensure_ascii=False,indent=2))
print(t.name,z)
if not all(z.values()):sys.exit("限额测试不通过")
