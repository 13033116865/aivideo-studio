import os, sys, json, math, re, hashlib, uuid, subprocess, shutil
from pathlib import Path
from datetime import date, datetime
from importlib.metadata import version as 发行版本

程序=Path(__file__).resolve().parent
根=程序.parent
稳定=根.parent/"代码库"
资料区=根/"验收资料"
输出=根/"生产任务"
记录=根/"运行记录"
节点=稳定/"制作引擎/node_modules"
浏览器=节点/".remotion/chrome-headless-shell/158.0.8127.2-remotion-v3/mac-arm64/chrome-headless-shell-mac-arm64/chrome-headless-shell"
sys.path.append(str(稳定))
import 工作室 as 原
import 生产角色 as 旧
import 成片检查 as 检
from 技能装载 import 加载,角色顺序
from 生产角色 import 写,执行,时间
from 工作室 import 指纹,摘要,私用

def 需(x,原因):
    if not x:raise ValueError(原因)

def 读(p):
    p=原.安全(p,根)
    需(p.stat().st_size<4*1024*1024,"输入文件过大")
    def 唯一(项):
        需(len(dict(项))==len(项),"重复字段")
        return dict(项)
    return json.loads(p.read_text(),object_pairs_hook=唯一)

def 技能():
    基=加载()
    候=加载(程序/"技能库")
    for 角,约 in 候.items():
        需(all(基[角][k]==约[k] for k in ("name","role","inputs","output")) and 约["revision"]=="1.1.0","技能协议不匹配")
    return 候

def 新记录(名):
    d=记录/(名+uuid.uuid4().hex)
    d.mkdir()
    return d

def 环境():
    需(os.environ.get("候选隔离")=="启用" and 根==Path.cwd(),"请用运行.command启动")
    需(根==Path("/Users/本机用户/Desktop/自动化视频与发布/智能视频工作室/跨主题验证"),"工作区越界")
    for p in (程序,输出,记录,资料区,程序/"技能库",程序/"画面"):
        需(p.is_dir() and p.resolve()==p,"目录不合规")
    for p in 程序.rglob("*"):原.安全(p,程序)
    return {"Python":sys.version.split()[0],"LangGraph":发行版本("langgraph"),"Requests":发行版本("requests"),
            "Remotion":json.loads((节点/"remotion/package.json").read_text())["version"],
            "FFmpeg":执行(["ffmpeg","-version"]).decode().splitlines()[0],"Node":执行(["node","--version"]).decode().strip()}

原版本=原.版本
def 版本():
    文件={str(p.relative_to(根)):指纹(原.安全(p,根)) for p in sorted(程序.rglob("*")) if p.is_file()}
    for p in [根/"运行.command",资料区/"开源项目.json",资料区/"四季科普.json",资料区/"核验依据/来源摘录.json"]:
        if p.is_file():文件[str(p.relative_to(根))]=指纹(原.安全(p,根))
    return 摘要([原版本(),文件,发行版本("requests"),发行版本("langgraph")])
