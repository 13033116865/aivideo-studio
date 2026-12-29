"""只读核对工作室本地任务。以结果清单、磁盘文件和交接关系共同作为证据。"""
import fcntl
import hashlib
import json
import os
import re
import sqlite3
import stat
from contextlib import closing, contextmanager
from pathlib import Path

本库 = Path(__file__).resolve().parent
项目 = 本库.parent
任务式 = re.compile(r"任务[0-9a-f]{32}")
协议 = {
    "总导演": ("输入", "选题"), "研究员": ("选题", "研究"),
    "编剧": ("选题 研究", "脚本"), "分镜导演": ("脚本 研究", "分镜"),
    "视觉设计师": ("分镜", "视觉"), "素材管理": ("分镜", "素材"),
    "动画设计师": ("视觉 素材 分镜", "动画"), "音频导演": ("脚本 素材", "旁白"),
    "视频剪辑师": ("动画 旁白 视觉 素材 研究", "剪辑"),
    "质量评估师": ("剪辑 旁白 研究", "质检"), "复盘": ("质检 剪辑", "复盘"),
}
检查项 = set("流与编码 分辨率与帧率 完整解码计数 声画时长 黑场 突闪筛查 动态画面 字幕时码 字幕区域有字 抽取镜头 静音 响度 真峰 旁白对齐 事实与时间轴".split())

def 要求(条件, 说明):
    if not 条件:
        raise ValueError(说明)

def 受控(p, 目录=False):
    要求(p.is_relative_to(项目) and ".." not in p.parts, "路径越界")
    路径 = 项目
    for 段 in p.relative_to(项目).parts:
        路径 /= 段
        要求(not 路径.is_symlink(), "拒绝符号链接 " + 段)
    信息 = p.lstat()
    if 目录:
        要求(stat.S_ISDIR(信息.st_mode), "非目录 " + p.name)
    else:
        要求(stat.S_ISREG(信息.st_mode) and 信息.st_nlink == 1, "非独立文件 " + p.name)
    return p

def 摘要(x):
    数据 = json.dumps(x, ensure_ascii=False, sort_keys=True, allow_nan=False)
    return hashlib.sha256(数据.encode()).hexdigest()

def 指纹(p):
    with 受控(p).open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def 读(p):
    要求(受控(p).stat().st_size <= 8 * 1024 * 1024, "记录过大")
    return json.loads(p.read_text(encoding="utf-8"))

@contextmanager
def 只读库(p):
    受控(p)
    for 后缀 in ("-wal", "-journal"):
        旁 = p.with_name(p.name + 后缀)
        if os.path.lexists(旁):
            要求(受控(旁).stat().st_size == 0, "未合并数据库日志")
    with closing(sqlite3.connect(p.as_uri() + "?mode=ro&immutable=1", uri=True)) as db:
        db.execute("PRAGMA query_only=ON")
        db.execute("PRAGMA trusted_schema=OFF")
        db.execute("PRAGMA temp_store=MEMORY")
        要求(db.execute("PRAGMA quick_check").fetchall() == [("ok",)], "数据库不完整")
        yield db

def 文件清单(目录):
    # 与生产清单保持一致，临时打包内容不作为任务结果，也不进入索引。
    清单 = {}
    def 走(p):
        for f in 受控(p, True).iterdir():
            要求(not f.is_symlink(), "拒绝产物链接")
            if f.name == "打包":
                受控(f, True)
            elif f.is_dir():
                走(f)
            else:
                清单[str(f.relative_to(目录))] = 指纹(f)
    走(目录)
    return 清单

def 取结果(d, 项):
    格 = 摘要(项)
    with 只读库(d / "清单.sqlite") as db:
        要求(db.execute("SELECT 摘要 FROM 规格").fetchall() == [(格,)], "任务规格摘要不符")
        记录 = [list(v) for v in db.execute("SELECT * FROM 尝试 ORDER BY 序")]
        行 = db.execute("SELECT 角色,输入,目录,内容,文件 FROM 结果").fetchall()
    结果 = {a: (b,c,e,f) for a,b,c,e,f in 行}
    要求(len(行) == len(协议) and 结果.keys() == 协议.keys(), "结果未齐，不能判断成败")
    要求(记录 and all(t[4] is not None and t[5] != "执行中" for t in 记录), "任务未结束")
    状态, 位置, 清单, 技能 = {"输入": 项}, {}, {}, {}
    for 角,(上游,键) in 协议.items():
        参数, 名, 内容, 文件 = 结果[角]
        序,_,次,_,_,结论,_ = next(t for t in reversed(记录) if t[1] == 角)
        要求(结论 in ("成功", "已提交后中断") and 名 == f"{序:02}号{角}第{次}次", "尝试与角色目录不符 " + 角)
        p = 受控(d / 名, True)
        清单[键] = 文件清单(p)
        要求(清单[键] == json.loads(文件), "产物指纹或清单不符 " + 角)
        j = 读(p / "交接.json")
        约 = j["技能"]
        要求(j["任务编号"] == d.name and j["操作编号"] == f"{d.name}-{序}", "操作身份不符")
        要求((约["inputs"], 约["output"]) == (上游, 键), "技能协议不符 " + 角)
        输入 = {k: 状态[k] for k in 上游.split()}
        要求(摘要([格, 输入, 约]) == j["输入摘要"] == 参数 and j["输入"] == 输入, "交接不符 " + 角)
        值 = 读(p / (键 + ".json"))
        要求(摘要(值) == 摘要(json.loads(内容)), "结果与清单不符 " + 角)
        状态[键], 位置[键], 技能[角] = 值, p, [约["name"], 约["version"]]
    return 状态, 位置, 清单, 技能, 记录

def 证据(d):
    要求(任务式.fullmatch(d.name), "非受控任务编号")
    受控(d, True)
    with 受控(d / "任务锁").open("rb") as 锁:
        fcntl.flock(锁, fcntl.LOCK_SH | fcntl.LOCK_NB)
        项 = 读(d / "任务.json")
        要求(项["编号"] == d.name and re.fullmatch("[0-9a-f]{64}", 项["版本"]), "编号或版本不符")
        要求(项["用途"] == "本人私用非商业评估" and 项["发布"] is False and 项["联网"] is False
           and 项["外部素材"] == [] and 项["费用上限元"] == 0, "超出授权范围")
        s, 位, 清, 技, 记录 = 取结果(d, 项)
        q, 复, 片 = s["质检"], s["复盘"], s["剪辑"]
        要求(s["素材"]["发布"] is False and s["素材"]["外发"] is False and 片["音乐"] is None, "素材授权异常")
        要求(片["文件"] == "成片.mp4" and q["帧数"] == 片["总帧"] == s["旁白"]["总帧"], "成片字段不符")
        媒体 = 读(位["质检"] / "媒体参数.json")
        v = next(a for a in 媒体["streams"] if a["codec_type"] == "video")
        电影 = 位["剪辑"] / "成片.mp4"
        要求(int(媒体["format"]["size"]) == 电影.stat().st_size and int(v["nb_read_frames"]) == q["帧数"]
           and float(v["duration"]) == q["秒数"], "媒体记录与成片不符")
        检 = q["检查"]
        要求(检查项 <= 检.keys() and all(type(t) is bool for t in 检.values())
           and q["通过"] is all(检.values()), "质检项目缺失或结论冲突")
        问题 = [k for k,v in 检.items() if not v]
        经验 = 位["复盘"] / "候选经验.json"
        要求(读(经验) == 复 and 复["版本"] == 项["版本"] and 复["问题"] == 问题
           and 复["稳定技能自动更新"] is False and 复["候选"], "候选与复盘不符")
        with 只读库(d / "检查点.sqlite") as db:
            点 = db.execute("SELECT checkpoint_id FROM checkpoints WHERE thread_id=? "
                           "ORDER BY checkpoint_id DESC LIMIT 1", (d.name,)).fetchone()
            要求(点, "缺少任务检查点")
        相对 = lambda p: str(p.relative_to(d))
        交 = d / "交付.json"
        if q["通过"]:
            报 = 读(交)
            要求(报["任务"] == d.name and 报["版本"] == 项["版本"] and 报["成片"] == 相对(电影)
               and 报["状态"] == "内部技术验收通过，禁止外发" and 报["耗费元"] == 0
               and 报["检查点"] == 点[0] and 报["执行记录"] == 记录
               and 摘要(报["质检"]) == 摘要(q) and 报["复盘"] == 复, "交付与任务证据不符")
            要求(报.get("人工复核", {}).get("人工总分") is None
               and 报.get("人工复核", {}).get("自动发布", False) is False, "拒绝任务内自行评分或发布")
            终件, 分类 = 交, "技术通过待人工"
        else:
            要求(not os.path.lexists(交), "失败任务存在矛盾交付")
            终件 = max(p for p in d.iterdir() if re.fullmatch(r"失败记录\d+\.json", p.name))
            败 = 读(终件)
            要求(败["恢复编号"] == d.name and 败["记录"] == 记录
               and 败["错误"] == "成片检查未通过 " + str(检), "缺少最终质检失败证据")
            分类 = "真实失败"
        日志 = 受控(位["质检"] / "完整解码.log").read_text(errors="replace")
        冻结 = re.findall(r"freeze_(start|duration|end): ([\d.]+)", 日志)
        要求(sum(k == "start" for k,_ in 冻结) == q["媒体统计"]["冻结次数"], "冻结记录不符")
        return {
            "任务": d.name, "主题": 项["主题"], "分类": 分类, "用途": 项["用途"],
            "生产版本": 项["版本"], "技能版本": 技, "检查点": 点[0], "任务规格摘要": 摘要(项),
            "成片": 相对(电影), "成片摘要": 清["剪辑"]["成片.mp4"], "帧数": q["帧数"], "秒数": q["秒数"],
            "技术检查": 检, "问题": 问题, "冻结日志秒": 冻结, "媒体统计": q["媒体统计"],
            "质检": 相对(位["质检"] / "质检.json"), "终态证据": 终件.name, "终态摘要": 指纹(终件),
            "候选来源": 相对(经验), "候选摘要": 指纹(经验), "候选经验": 复["候选"],
            "已核文件数": sum(map(len, 清.values())), "清单摘要": 摘要(清),
            "人工评价": None, "稳定技能自动更新": False, "发布": False,
        }
