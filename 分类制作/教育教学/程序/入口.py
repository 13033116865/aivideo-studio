import argparse, contextlib, time, traceback
from unittest.mock import patch
from 基础 import *
import 教学

def 参数():
    p=argparse.ArgumentParser(description="教育教学 · 本机本人私用，限原创内部练习",allow_abbrev=False)
    选择=p.add_mutually_exclusive_group(required=True)
    选择.add_argument("--主题")
    选择.add_argument("--恢复",metavar="任务编号")
    选择.add_argument("--自检",action="store_true",help="不生产成片，只检输入、公式与本机交互")
    选择.add_argument("--复核",metavar="任务编号")
    素材=p.add_mutually_exclusive_group()
    素材.add_argument("--演练",action="store_true")
    素材.add_argument("--清单")
    p.add_argument("--标注",choices=["标准","简洁"])
    p.add_argument("--字号",type=int,choices=[48,52])
    p.add_argument("--响度",type=int,choices=[-17,-19])
    p.add_argument("--帧数",type=int)
    p.add_argument("--中断演练",choices=["素材完成","剪辑完成"],help="仅原创模拟任务，单次在所选阶段提交后中断")
    输入=[x.split("=")[0] for x in sys.argv[1:] if x.startswith("--")]
    需(len(输入)==len(set(输入)),"重复参数")
    a=p.parse_args()
    if a.主题 is None:需(len(输入)==1,"恢复、复核、自检不允许更改运行参数")
    if a.中断演练:需(a.演练,"中断仅限显式演练")
    if a.帧数 is not None:需(1<=a.帧数<=1440,"帧数超限，允许 1 至 1440")
    return a

def 工作区(编号):
    需(re.fullmatch("任务[0-9a-f]{32}",编号),"编号非法")
    d=图.安全(输出/编号,输出)
    需(d.is_dir(),"任务不存在")
    for p in d.rglob("*"):
        图.安全(p,d)
        需(p.is_file() or p.is_dir(),"任务存在非普通文件")
    return d

def 复查(d):
    r=读(d/"交付.json")
    需(r["版本"]==版本值 and r["任务"]==d.name,"版本或编号不一致")
    def 取件(字):
        匹配=list(d.glob("??号*第*次/"+字+".json"))
        需(len(匹配)==1,"需要唯一制品 "+字)
        return 匹配[0]
    片=取件("剪辑")
    研=读(取件("研究"))
    需(研==教学.研究(教学.配置),"课程数据不符")
    声=取件("旁白").parent/"旁白.wav"
    素=取件("素材")
    需(图.清单(素.parent/"纹理")==读(素)["图像"]==图.清单(片.parent/"交互对照"),"源图改变")
    输出目录=新目录("成片复查")
    报告=教学.核片(片.parent/"成片.mp4",声,素.parent/"纹理",读(片),研,输出目录)
    需(报告["通过"] and 报告["检查"]==r["质检"]["检查"],"复核失败")
    写(输出目录/"复核.json",{"任务":d.name,"版本":版本值,"成片摘要":指纹(片.parent/"成片.mp4"),"报告":报告})
    print("复查通过",len(报告["检查"]),报告["帧数"],flush=True)

def 协议():
    约=加载()
    for 名,值 in 约.items():
        值["revision"]="教学1.0"
        值["description"]="教育教学 · "+名
        值["tools"]={"研究员":"本地分数计算","编剧":"六章受控教案","动画设计师":"交互截图与帧时间轴","质量评估师":"解码、字幕、逐格对照、分镜运动、章节复查","复盘":"教学复核记录"}.get(名,值["tools"])
    return 约
def 主():
    global 版本值
    a=参数()
    if a.自检:
        from 检验 import 自检
        return 自检()
    if a.恢复 or a.复核:
        d=工作区(a.恢复 or a.复核)
        规格=读(d/"任务.json")
        记录=读(d/"01号总导演第1次/版本依据.json")
        x=重算(记录["输入"])
        需(规格["主题"]==x["原题"],"主题被改变")
    else:
        x=路由(a.主题,a.演练,a.清单,a.标注 if a.标注 else "标准",a.字号 if a.字号 else 52,a.响度 if a.响度 else -17)
    依据={"环境":追溯(),"输入":x}
    教学.版本依据=依据
    教学.配置=x
    版本值=摘要(依据)
    if a.恢复 or a.复核:
        需(规格["版本"]==版本值 and 依据==记录,"程序、依赖或核权材料变化，拒绝跨版本复用")
    if a.复核:return 复查(d)
    a.用途=a.短暂失败=a.中断=a.步数=a.重试=None
    a.提交后中断={"素材完成":"素材管理","剪辑完成":"视频剪辑师"}.get(a.中断演练)
    with patch.multiple(图,产出=输出,生产=教学,版本=lambda:版本值,加载=协议,质量评估师=教学.质量评估师,复盘=教学.复盘):
        图.运行(a)
class 双写:
    def __init__(self,f,log):
        self.f=f;self.log=log
    def write(self,s):
        self.log.write(s);self.log.flush()
        return self.f.write(s)
    def flush(self):self.f.flush()
def 入口():
    需(os.getenv("教学隔离")=="启用" and Path.cwd()==根 and str(根)=="/Users/本机用户/Desktop/自动化视频与发布/智能视频工作室/分类制作/教育教学","必须从隔离入口运行")
    for p in [*程序.rglob("*"),输出,验证,根/"练习资料",根/"隔离缓存"]:图.安全(p,根)
    锁=图.安全(根/"隔离缓存/制作锁",根)
    with 锁.open("a") as f:
        try:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:raise ValueError("已有教育任务，请等待完成")
        需(shutil.disk_usage(根).free>=2*1024**3,"磁盘可用空间不足 2 GiB")
        p=验证/("运行"+str(time.time_ns())+".log")
        with p.open("x") as log,contextlib.redirect_stdout(双写(sys.stdout,log)),contextlib.redirect_stderr(双写(sys.stderr,log)):
            log.write(time.strftime("%F %T %z")+"\n")
            try:主()
            except Exception as e:
                if not isinstance(e,(ValueError,PermissionError)):traceback.print_exc(file=log)
                print(type(e).__name__,str(e),file=sys.stderr)
                print("日志",p.relative_to(根),file=sys.stderr)
                return 1
            print("日志",p.relative_to(根))
if __name__=="__main__":
    try:sys.exit(入口())
    except Exception as e:print(str(e),file=sys.stderr);sys.exit(1)
