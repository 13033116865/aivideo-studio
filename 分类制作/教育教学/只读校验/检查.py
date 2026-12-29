"""校验与生产共用参数解析、授权检查、精确计算及教案约束。不调用生产主函数。"""
import json,os,sys
from pathlib import Path
根=Path(__file__).resolve().parents[1]
if os.environ.get("课堂只读")!="启用" or 根!=Path.cwd():
    sys.exit("请通过校验.command 调用")
sys.path.insert(0,str(根/"程序"))
from 入口 import 参数
from 基础 import 路由, 需
from 教学 import 研究, 教案, 分镜导演, 视觉设计师

def 校验():
    支持={"--主题","--清单","--演练","--字号","--响度","--标注","--帧数"}
    需(all(v.split("=",1)[0] in 支持 for v in sys.argv[1:] if v.startswith("--")),"仅接收新任务的主题、演练或清单及轨道和帧数参数")
    a=参数()
    需(a.主题 is not None,"请提供主题")
    x=路由(a.主题,a.演练,a.清单,a.标注 or "标准",a.字号 or 52,a.响度 or -17)
    研=研究(x)
    镜=分镜导演({"脚本":教案(研),"研究":研},None,{})
    视觉设计师({"分镜":镜},None,{})
    return {"通过":True,"分类":"教育教学","主题":x["原题"],"来源":"原创内部演练" if a.演练 else "已核权内部清单","镜头":len(镜["镜头"]),
            "均值":x["实验"]["均值"],"新均值":x["实验"]["新均值"],"范围":"只核输入、授权、公式、教案和参数范围。未试音或渲染。"}
try:
    print(json.dumps(校验(),ensure_ascii=False))
except (ValueError,PermissionError,OSError) as e:
    print(json.dumps({"通过":False,"原因":str(e)},ensure_ascii=False),file=sys.stderr)
    sys.exit(1)
