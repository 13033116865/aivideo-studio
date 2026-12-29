"""智能视频工作室。由启动.command 在项目内隔离运行。"""
import argparse, os, sys, fcntl, sqlite3, json, re, time, hashlib, uuid, traceback, threading, shutil
from pathlib import Path
from typing import TypedDict
from contextlib import closing
from langgraph.graph import StateGraph,START,END
from langgraph.checkpoint.sqlite import SqliteSaver
from 技能装载 import 根,角色顺序,加载
import 生产角色 as 生产
from 生产角色 import 写,短暂故障
from 成片检查 import 质量评估师,复盘

项目=根.parent
产出=项目/"产出视频"
私用="本人私用非商业评估"
class 状态(TypedDict,total=False):
    输入:dict
    选题:dict
    研究:dict
    脚本:dict
    分镜:dict
    视觉:dict
    素材:dict
    动画:dict
    旁白:dict
    剪辑:dict
    质检:dict
    复盘:dict

def 摘要(x):
    return hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True).encode()).hexdigest()

def 指纹(p):
    with p.open('rb') as f:return hashlib.file_digest(f,"sha256").hexdigest()

def 安全(p,界=项目):
    p=Path(p)
    if not p.is_absolute() or not p.is_relative_to(界) or ".." in p.parts or p.resolve()!=p or p.is_symlink() or (p.is_file() and p.stat().st_nlink!=1):
        raise PermissionError("路径越界或不允许的链接")
    return p

def 版本():
    文件=list(根.glob("*.py"))+list(根.glob("*.json"))+list(根.glob("*.txt"))+list(根.glob("*.command"))+list(根.glob("技能库/*/SKILL.md"))
    文件 += [f for f in (根/"制作引擎").iterdir() if f.suffix in (".json",".jsx",".cjs")]
    return 摘要({str(f.relative_to(根)):指纹(安全(f)) for f in 文件})

def 清单(d):
    结果={}
    for f in sorted(d.rglob("*")):
        if "打包" in f.relative_to(d).parts:continue
        安全(f,d)
        if f.is_file():结果[str(f.relative_to(d))]=指纹(f)
    return 结果

def 建图(协议,调度):
    图=StateGraph(状态)
    for 角 in 角色顺序+["复盘"]:
        图.add_node(角,调度(角))
    for a,b in zip([START]+角色顺序[:3],角色顺序[:4]):图.add_edge(a,b)
    for k in ["视觉设计师","素材管理"]:图.add_edge("分镜导演",k)
    for k in ["动画设计师","音频导演"]:图.add_edge(["视觉设计师","素材管理"],k)
    图.add_edge(["动画设计师","音频导演"],"视频剪辑师")
    图.add_edge("视频剪辑师","质量评估师")
    图.add_edge("质量评估师","复盘")
    图.add_edge("复盘",END)
    return 图

def 运行(a):
    if a.恢复 and not re.fullmatch(r"任务[0-9a-f]{32}",a.恢复):raise ValueError("任务编号不合法")
    if a.恢复 and (a.主题 or a.步数 is not None or a.帧数 is not None or a.重试 is not None or a.用途):raise ValueError("恢复不可修改原任务预算、主题或授权")
    编号=a.恢复 or "任务"+uuid.uuid4().hex
    工作区=安全(产出/编号,产出)
    if not a.恢复:工作区.mkdir()
    if not 工作区.is_dir():raise ValueError("任务不存在")
    print("任务编号",编号,flush=True)
    文件锁=安全(工作区/"任务锁").open("a")
    fcntl.flock(文件锁,fcntl.LOCK_EX|fcntl.LOCK_NB)
    for f in 工作区.rglob("*"):安全(f,工作区)
    规格=工作区/"任务.json"; 本版=版本()
    if not a.恢复:
        项={"编号":编号,"主题":a.主题 or "月球也会自转吗","用途":a.用途 or 私用,"外部素材":[],"联网":False,"发布":False,"费用上限元":0,
            "最多执行":a.步数 if a.步数 is not None else 22,"最大重试":a.重试 if a.重试 is not None else 2,
            "最大帧数":a.帧数 if a.帧数 is not None else 1440,"最大运行秒":750,"最大字节":950000000,"版本":本版}
        写(规格,项)
    else:项=json.loads(规格.read_text())
    格=摘要(项)
    if 项["版本"]!=本版 or 项["编号"]!=编号:raise ValueError("版本或编号不一致，请另起任务")
    if not (1<=项["最多执行"]<=40 and 0<=项["最大重试"]<=3 and 1<=项["最大帧数"]<=1440):
        raise ValueError("预算越界")
    if 项["用途"]!=私用 or 项["外部素材"] or 项["联网"] or 项["发布"] or 项["费用上限元"]!=0:raise PermissionError("超出私用或版权范围")
    协议=加载()
    协议["总导演"]={"inputs":"输入","output":"选题","name":"总导演","version":"1.0.0","tools":"主题分类与授权预检"}
    协议["素材管理"]={"inputs":"分镜","output":"素材","name":"素材管理","version":"1.0.0","tools":"本地数学绘图与版权检查"}
    if len({v["output"] for v in 协议.values()})!=len(协议):raise ValueError("技能输出字段冲突")
    处理={k:getattr(生产,k) for k in 角色顺序[:-1]}
    处理.update({"质量评估师":质量评估师,"复盘":复盘})
    节点库={v["output"]:k for k,v in 协议.items()}
    库=工作区/"清单.sqlite"
    if a.恢复 and not 库.is_file():raise ValueError("缺少原始尝试清单")
    互斥=threading.RLock()
    def 连接():
        return sqlite3.connect(库,timeout=10)
    with closing(连接()) as db,db:
        if not a.恢复:
            db.executescript("CREATE TABLE 规格(摘要 TEXT); CREATE TABLE 尝试(序 INTEGER PRIMARY KEY,角色 TEXT,次数 INT,开始 REAL,结束 REAL,状态 TEXT,备注 TEXT);CREATE TABLE 结果(角色 TEXT PRIMARY KEY,输入 TEXT,目录 TEXT,内容 TEXT,文件 TEXT);")
            db.execute("INSERT INTO 规格 VALUES(?)",(格,))
        if db.execute("SELECT 摘要 FROM 规格").fetchone()!=(格,):raise ValueError("原任务配置改变，拒绝恢复")
    def 取件(k,n):
        with closing(连接()) as db:
            目录=db.execute("SELECT 目录 FROM 结果 WHERE 角色=?",(节点库[k],)).fetchone()[0]
        return 安全(工作区/目录/n,工作区/目录)
    def 核验(记录):
        角,输入,目录,内容,文件=记录
        p=安全(工作区/目录,工作区)
        if not p.is_dir() or 清单(p)!=json.loads(文件):raise ValueError("产物被改动或缺失，拒绝复用 "+角)
        键=协议[角]["output"]
        原=json.loads(内容)
        if json.loads((p/(键+".json")).read_text())!=原:raise ValueError("结果与记录不符")
        return 原
    def 查询():
        with closing(连接()) as db:
            return db.execute("SELECT * FROM 结果").fetchall(),db.execute("SELECT * FROM 尝试 ORDER BY 序").fetchall()
    def 预算(db):
        次数,用时=db.execute("SELECT count(*),coalesce(sum(coalesce(结束,?)-开始),0) FROM 尝试",(time.time(),)).fetchone()
        if 次数>=项["最多执行"] or 用时>=项["最大运行秒"]:raise RuntimeError("累计执行预算耗尽")
        if shutil.disk_usage(工作区).free<2*1024**3 or sum(f.stat().st_size for f in 工作区.rglob("*") if f.is_file())>=项["最大字节"]:
            raise RuntimeError("磁盘预算不足")
    def 调度(角):
        约=协议[角];键=约["output"]
        def 调用(state):
            s={k:state[k] for k in 约["inputs"].split()}
            参数=摘要([格,s,约])
            with closing(连接()) as db:
                旧=db.execute("SELECT * FROM 结果 WHERE 角色=?",(角,)).fetchone()
                if 旧:
                    if 旧[1]!=参数:raise ValueError("上游结果不同，不得跳过")
                    return {键:核验(旧)}
            while True:
                with 互斥,closing(连接()) as db,db:
                    预算(db)
                    次=db.execute("SELECT count(*) FROM 尝试 WHERE 角色=?",(角,)).fetchone()[0]+1
                    if 次>1+项["最大重试"]:raise RuntimeError("角色重试耗尽 "+角)
                    开始=time.time()
                    号=db.execute("INSERT INTO 尝试(角色,次数,开始,状态) VALUES(?,?,?,?)",(角,次,开始,"执行中")).lastrowid
                名=f"{号:02}号{角}第{次}次";d=安全(工作区/名,工作区);d.mkdir()
                print(名,flush=True)
                try:
                    写(d/"交接.json",{"技能":约,"输入":s,"任务编号":编号,"操作编号":编号+"-"+str(号),"输入摘要":参数})
                    if 次==1 and a.短暂失败==角:raise 短暂故障("演练一次临时错误")
                    if 次==1 and a.中断==角:raise RuntimeError("演练中断，使用原编号跨进程恢复")
                    def 授权读取(k,n):
                        许可={"视频剪辑师":{("素材","纹理"),("旁白","旁白.wav")},"质量评估师":{("剪辑","成片.mp4"),("旁白","旁白.wav")}}
                        if (k,n) not in 许可.get(角,set()):raise PermissionError("未授权的上游文件")
                        return 取件(k,n)
                    值=处理[角](s,d,{**项,"取件":授权读取})
                    if not isinstance(值,dict) or not 值:raise ValueError("未产生有效结构化结果")
                    写(d/(键+".json"),值)
                    文件=清单(d)
                    with 互斥,closing(连接()) as db,db:
                        if sum(f.stat().st_size for f in 工作区.rglob("*") if f.is_file())>项["最大字节"]:raise RuntimeError("磁盘预算超限")
                        if db.execute("SELECT sum(coalesce(结束,?)-开始) FROM 尝试",(time.time(),)).fetchone()[0]>项["最大运行秒"]:raise RuntimeError("运行时预算耗尽")
                        db.execute("INSERT INTO 结果 VALUES(?,?,?,?,?)",(角,参数,名,json.dumps(值,ensure_ascii=False),json.dumps(文件,ensure_ascii=False)))
                        db.execute("UPDATE 尝试 SET 结束=?,状态=?,备注=? WHERE 序=?",(time.time(),"成功",约["name"],号))
                    if a.提交后中断==角 and 次==1:raise InterruptedError("演练产物已提交、检查点尚未提交的中断")
                    return {键:值}
                except Exception as ex:
                    with 互斥,closing(连接()) as db,db:
                        db.execute("UPDATE 尝试 SET 结束=?,状态=?,备注=? WHERE 序=?",(time.time(),"已提交后中断" if isinstance(ex,InterruptedError) else "失败",str(ex),号))
                    if isinstance(ex,短暂故障) and 次<=项["最大重试"]:
                        time.sleep(.15*2**(次-1));continue
                    raise
        return 调用
    cp=工作区/"检查点.sqlite"
    if a.恢复:
        if not cp.exists():raise ValueError("检查点不存在")
        for 记录 in 查询()[0]:核验(记录)
        with closing(连接()) as db,db:
            db.execute("UPDATE 尝试 SET 结束=?,状态=? WHERE 结束 IS NULL",(time.time(),"上次进程中断"))
    配置={"configurable":{"thread_id":编号},"recursion_limit":18,"max_concurrency":2}
    try:
        with SqliteSaver.from_conn_string(str(cp)) as 存储:
            引擎=建图(协议,调度).compile(checkpointer=存储)
            快照=引擎.get_state(配置)
            if a.恢复 and not 快照.values:raise ValueError("检查点无状态")
            if a.恢复 and 快照.values.get("输入")!=项:raise ValueError("检查点任务不匹配")
            if not a.恢复 or 快照.next:
                引擎.invoke(None if a.恢复 else {"输入":项},配置,durability="sync")
            最终=引擎.get_state(配置)
            if 最终.next or "复盘" not in 最终.values:raise ValueError("检查点未完成")
            结果,记录=查询()
            if len(结果)!=11:raise ValueError("角色结果不全")
            for 行 in 结果:
                if 核验(行)!=最终.values[协议[行[0]]["output"]]:raise ValueError("检查点与产物不符")
            q=最终.values["质检"]
            if not q["通过"]:raise ValueError("成片检查未通过 "+str(q["检查"]))
            审核={"待人工确认":["叙事与脚本","视觉表现","镜头和剪辑","信息准确性","旁白和音频","字幕和排版","整体节奏"],"权重":[20,20,15,15,10,10,10],"人工总分":None,"自动发布":False}
            交付={"人工复核":审核,"任务":编号,"状态":"内部技术验收通过，禁止外发","版本":本版,"角色数":10,"技能数":9,"检查点":最终.config["configurable"]["checkpoint_id"],
                  "成片":str(取件("剪辑","成片.mp4").relative_to(工作区)),"质检":q,"复盘":最终.values["复盘"],"执行记录":记录,"耗费元":0,"占用字节":sum(f.stat().st_size for f in 工作区.rglob("*") if f.is_file())}
            写(工作区/"交付.json",交付)
            print(交付["状态"],交付["成片"],q["秒数"],flush=True)
    except Exception as e:
        写(工作区/("失败记录"+str(time.time_ns())+".json"),{"时间":time.time(),"错误":str(e),"记录":查询()[1],"恢复编号":编号})
        raise
    finally:文件锁.close()

if __name__=="__main__":
    p=argparse.ArgumentParser(description="月球科普片个人离线评估")
    for k in ["主题","恢复","用途"]:p.add_argument("--"+k)
    for k in ["步数","重试","帧数"]:p.add_argument("--"+k,type=int)
    for k in ["中断","短暂失败","提交后中断"]:p.add_argument("--"+k,choices=角色顺序+["复盘"])
    a=p.parse_args()
    if os.environ.get("工作室隔离")!="启用":p.error("请从 zsh 代码库/启动.command 进入隔离环境")
    try:运行(a)
    except Exception as e:
        print(type(e).__name__,str(e),file=sys.stderr)
        sys.exit(1)
