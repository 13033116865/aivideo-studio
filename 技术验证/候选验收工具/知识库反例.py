"""针对首批三次月球制作的隔离复验。原件只读，故障只注入临时副本。"""
import fcntl
import json
import os
import shutil
import sqlite3
import sys
import tempfile
import uuid
from contextlib import closing
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

工具 = Path(__file__).resolve().parent
项目 = 工具.parents[1]
sys.path.insert(0, str(项目 / "知识库"))
from 核对 import 读, 指纹, 摘要, 受控, 要求, 证据
from 重建 import 扫描, 保存, 核验快照
from 人工评价 import 归类, 核准, 验评, 权重, 确认
from 临时链接 import 临时越界链接

定版 = "任务989dc4a9f8324cd2bb3dfade315f49e2"
初版 = "任务235215acb8e64197b36414d687c51a38"
修订 = "任务649264839e9b4164b3caa27fffb51dc8"
成片码 = "e47c4d84c44f0e33f190e2366a2b99bb1881f622fee9db460854de8e2e319ccb"
样片 = 项目 / "产出视频"
结果 = []
def 验(名, 条件, 观察=""):
    结果.append({"检查":名, "通过":bool(条件), "观察":观察})
    要求(条件, 名)
def 拒(名, 动作, 关键词):
    try:
        动作()
    except (ValueError, FileNotFoundError, FileExistsError) as e:
        验(名, 关键词 in str(e), str(e).split("/") [0][:140])
    else:
        验(名, False, "未拒绝")

def 检验(临时):
    片库, 小库 = 临时 / "来源", 临时 / "模拟知识库"
    片库.mkdir()
    小库.mkdir()
    片 = 证据(样片 / 定版)
    错 = 证据(样片 / 初版)
    二 = 证据(样片 / 修订)
    验("首轮真失败有终态与冻结证据", 错["分类"]=="真实失败" and 错["问题"]==["动态画面"]
       and ("duration","4.083333") in 错["冻结日志秒"], 错["终态证据"])
    验("兼容早期缺人工字段的交付", "人工复核" not in 读(样片 / 修订 / "交付.json")
       and 二["分类"]=="技术通过待人工" and 二["帧数"]==816)
    验("已恢复演练不误判为生产失败", any((样片 / 定版).glob("失败记录*.json"))
       and 片["分类"]=="技术通过待人工" and 片["成片摘要"]==成片码)
    验("按三版各自清单复核", len({x["生产版本"] for x in [片,错,二]})==3
       and sum(x["已核文件数"] for x in [片,错,二])==156)
    (片库 / "任务不合规").mkdir()
    (片库 / "任务不合规" / 定版).mkdir()
    验("不递归扫描非任务目录", not any(扫描(片库, 小库).values()))
    无效 = 片库 / ("任务" + "0"*32)
    旁 = 临时 / "空目录"
    旁.mkdir()
    # 专用工具以同级目录为目标，在退出或异常时通过 finally 校验身份并解除。
    with 临时越界链接(片库, 旁) as 链:
        拒("不跟随链接", lambda:受控(链, True), "拒绝符号链接")
    验("反例链接清理且目标不动", not os.path.lexists(链) and 旁.is_dir())
    无效.mkdir()
    异 = 扫描(片库, 小库)
    验("空任务隔离", len(异["隔离待查"])==1 and sum(map(len, 异.values()))==1)
    无效.rmdir()
    d = 片库 / 定版
    shutil.copytree(样片 / 定版, d, symlinks=True, ignore=shutil.ignore_patterns("打包","*-wal","*-shm"))
    验("独立副本与定版结果一致", 证据(d)==片)
    def 隔离(名称, 字样):
        r = 扫描(片库, 小库)
        观察 = r["隔离待查"][0]["原因"] if r["隔离待查"] else ""
        验(名称, sum(map(len, r.values()))==1 and 字样 in 观察, 观察.replace(str(临时), "独立副本"))
    with (d / "任务锁").open("rb") as 锁:
        fcntl.flock(锁, fcntl.LOCK_EX|fcntl.LOCK_NB)
        隔离("占用中跳过", "任务锁被占用")
    for 路径,名,替代,提示 in [
        ("任务.json","规格被改",{**读(d/"任务.json"),"主题":"注入错误主题"},"任务规格"),
        ("交付.json","冒用其他成片",{**读(d/"交付.json"),"成片":"../错误.mp4"},"交付与任务"),
        ("交付.json","伪造满分不升级",{**读(d/"交付.json"),"人工复核":{"人工总分":100}},"任务内自行评分"),
        ("交付.json","中断日志不能代替交付",None,"FileNotFoundError"),
        (片["候选来源"],"候选被改",{},"产物指纹"),
        (片["质检"],"伪造技术报告",{"通过":True},"产物指纹")]:
        p = d / 路径
        原 = p.read_bytes()
        try:
            if 替代 is None:
                p.unlink()
            else:
                p.write_text(json.dumps(替代, ensure_ascii=False))
            隔离(名,提示)
        finally:
            p.write_bytes(原)
    with (d / 片["成片"]).open("r+b") as f:
        字 = f.read(1)
        try:
            f.seek(0)
            f.write(bytes([字[0]^1]))
            f.flush()
            隔离("成片同长度改一字节","产物指纹")
        finally:
            f.seek(0)
            f.write(字)
    with closing(sqlite3.connect(d/"清单.sqlite")) as db:
        try:
            本值 = db.execute("SELECT 输入 FROM 结果 WHERE 角色='编剧'").fetchone()[0]
            db.execute("UPDATE 结果 SET 输入='错误' WHERE 角色='编剧'")
            db.commit()
            隔离("数据库上游摘要错误", "交接不符")
        finally:
            db.execute("UPDATE 结果 SET 输入=? WHERE 角色='编剧'", (本值,))
            db.commit()
    伪档 = 小库 / "待审材料"
    伪档.mkdir()
    (伪档 / (定版 + ".json")).write_text('{"结论":"优秀","总分":100}')
    r = 扫描(片库, 小库)
    验("单独 JSON 或未核准材料不能升级", len(r["技术通过待人工"])==1 and not r["优秀"])
    # 仅在内存构造故意无效的字段，不生成有效批准、不登记任何人工评价。
    模拟 = {k:片[k] for k in ("任务", "成片摘要", "生产版本")}
    模拟.update(审片人="反例", 声明=确认, 评语="无效测试", 审片时间=datetime.now().astimezone().isoformat(),
              分项={k:0 for k in 权重}, 总分=0, 结论="优秀")
    拒("低分优秀声明无效",lambda:验评(模拟,片),"85")
    拒("错片评价无效",lambda:验评({**模拟,"成片摘要":"0"*64},片),"成片")
    拒("分数越界无效",lambda:验评({**模拟,"分项":{**模拟["分项"],"旁白和音频":11}},片),"范围")
    拒("分项加总不符",lambda:验评({**模拟,"总分":100},片),"总分")
    拒("无听审声明无效",lambda:验评({**模拟,"声明":""},片),"听审")
    拒("技术失败不能升级",lambda:验评(模拟,错),"技术通过")
    with patch.object(sys.stdin,"isatty",return_value=False):
        拒("程序不得批量核准",lambda:核准(定版),"交互终端")
    目录 = 小库 / "人工核准"
    目录.mkdir()
    (目录 / (定版 + "核准" + "0"*64 + ".json")).write_text(json.dumps({"评价摘要":"1"*64}))
    隔离("伪造核准凭据","回执不符")
    一 = 保存(r, 小库)
    原散列 = {p.name:指纹(p) for p in 一.iterdir()}
    二次 = 保存(r, 小库)
    验("相同来源重建保留旧版", 一!=二次 and {p.name:指纹(p) for p in 一.iterdir()}==原散列
        and 核验快照(一,r)["内容摘要"] == 核验快照(二次,r)["内容摘要"])
    (二次/"优秀.json").write_text('[{"伪造":true}]')
    拒("篡改已建快照被检出",lambda:核验快照(二次,r),"快照内容不符")
    验("测试未改变定版原件", 证据(样片 / 定版)==片)

def 主程序():
    运行 = 受控(工具 / "独立运行", True)
    记录 = 运行 / ("知识库反例" + uuid.uuid4().hex)
    记录.mkdir()
    try:
        with tempfile.TemporaryDirectory(prefix="独立副本", dir=记录) as 临时:
            检验(Path(临时))
        验("独立副本及临时链接无残留", not list(记录.iterdir()))
    finally:
        报 = {"生成时间":datetime.now().astimezone().isoformat(), "定版":定版, "成片摘要":成片码,
             "通过数":sum(v["通过"] for v in 结果),"总数":len(结果),"正常结束":sys.exc_info()[0] is None,
             "仅独立副本注入故障":True, "检查项":结果}
        with (记录/"反例报告.json").open("x", encoding="utf-8") as f:
            json.dump(报,f,ensure_ascii=False,indent=2)
        print(记录,报["通过数"],报["总数"],报["正常结束"])

if __name__=="__main__":
    主程序()
