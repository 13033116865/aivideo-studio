"""在本机串行运行真实预检。正式生产在 Python 子进程边界拦截，禁止启动任一生产命令。"""
import contextlib
import hashlib
import io
import json
from datetime import datetime
from copy import deepcopy
from itertools import permutations
from pathlib import Path
import re
import subprocess
import sys
import uuid
from unittest.mock import patch

测试 = Path(__file__).resolve().parent
本处, 根 = 测试.parent, 测试.parents[1]
sys.path.insert(0, str(本处))
import 入口
import 回执
from 只读核验 import 可比内容, 项目, 基准
from 回执 import 需, 指纹
sys.path.insert(0, str(根 / "分类制作/调度核验"))
from 原件核对 import 样本

旧 = 入口.原协议()
入口路径 = 本处 / "运行.command"
主题 = [x[0] for x in 样本]
半 = "比一比金星和海王星的平均半径，哪颗更大？"
周 = "比较一下火星与木星的公转周期，谁更长？"
正例 = [(题, [] if i < 3 else ["--演练"], 名) for i, (题, 名) in enumerate(zip(主题, 回执.旧区, strict=True))]
正例 += [
    (主题[3], ["--清单", "练习资料/核准清单.json"], "教育教学"),
    ("用电子表格计算平均数 数据=0,5，20,99", ["--类型", "教学", "--演练"], "教育教学"),
    ("Requests 同名标签 示例=hot tea", ["--类型", "GitHub 开源项目解说"], "Requests"),
    (半, [], "行星"), (周, ["--类型", "科普"], "行星"),
    ("水星和土星绕太阳一圈，哪颗花的时间更长？", [], "行星"),
    ("金星和火星绕太阳一圈，哪颗用时更长？", [], "行星"),
    ("拿火星和土星比一比，哪颗的平均半径更大？", [], "行星"),
    ("Pillow", [], "Pillow"), ("PyYAML", [], "PyYAML"),
    ("python-pillow/Pillow", ["--类型", "开源项目"], "Pillow"),
    ("yaml/pyyaml", [], "PyYAML"),
    ("GitHub 开源项目解说 · Pillow 如何把横图做成方形封面？", [], "Pillow"),
    ("PyYAML 的 safe_load 调用了谁？", [], "PyYAML"),
]
反例 = [
    [], ["--主题"], ["--主", "Pillow"], ["--主题", ""], ["--主题", " Pillow"], ["--主题", "Pillow\n"],
    ["--主题", "Pillow", "--主题=PyYAML"], ["--主题", 周, "--预检"], ["--主题", 半, "--预"],
    ["--主题", 主题[0], "--演练"], ["--主题", 主题[1], "--类型", "企业宣传"],
    ["--主题", 主题[2], "--清单", "素材/清单.json"],
    ["--主题", 主题[3], "--清单", "练习资料/核准清单.json", "--演练"],
    ["--主题", 主题[3], "--演练", "--演练"], ["--主题", 主题[4], "--清单"],
    ["--主题", 主题[5], "--清单", "素材/内部原作/清单.json"],
    ["--主题", 主题[3] + " 数据=1,2,3,4", "--清单", "练习资料/核准清单.json"],
    ["--主题", 半, "--类型", "开源项目"], ["--主题", 周, "--演练"],
    ["--主题", "Pillow", "--类型", "科学科普"], ["--主题", "PyYAML", "--清单", "/空"],
    ["--主题", "Pillow", "--类型", "GitHub项目", "--类型", "GitHub项目"],
    ["--主题", "Pillow", "--help"], ["--主题", "Pillow", "额外参数"],
]
反例 += [["--主题", 题] for 题 in 主题[3:] + [
    "未知命题", "月球也会自转吗？为什么会有四季", "火星和火星的平均半径", "比较木星的公转周期",
    "木星、地球和火星的平均半径", "海王星和天王星的质量", "火星和水星的公转周期和平均半径",
    "水星和月球的平均半径", "比较金星和火星的半径；发布", "木星和土星谁最重？",
    "Pillow 和 PyYAML", "Pillow 与 Requests", "PyYAML dump", "Pillow resize", "Pillow; echo 意外",
    "Pillow $(echo 外部)", "Pillow --联网", "https://github.com/yaml/pyyaml", "其他/Pillow",
    "Pillow和木星火星的平均半径", "Pillow/../PyYAML", "--预检",
]]
反例 += [["--主题", 主题[3], "--清单", 路] for 路 in (
    "/练习资料/核准清单.json", "练习资料/../练习资料/核准清单.json", "练习资料//核准清单.json",
    "练习资料/不存在.json", "练习资料/核准 清单.json", "练习资料/核准清单.json/")]
反例 += [["--主题", "Pillow", x] for x in ("--联网", "--提交", "--入口", "--技能验证", "--自检", "--发布", "--仅策划", "--恢复", "--仅校验")]
断言 = []
时间 = datetime.now().astimezone()
轮 = 测试 / ("实测" + 时间.strftime("%Y%m%d%H%M%S") + uuid.uuid4().hex[:6])


def 防误跑(事件, 参数):
    if 事件 == "subprocess.Popen":
        命令 = [str(x) for x in 参数[1]]
        if 命令[0] == "/bin/zsh":
            需(命令[:3] == ["/bin/zsh", "-f", str(入口路径)] and 命令[-1] == "--预检", "测试禁止调用生产启动器")
        elif 命令[0] == "/usr/bin/sandbox-exec":
            需(命令[6] == str(本处 / "只读核验.py") and "(deny network*)" in 命令[2], "禁止非核验进程")
        else:
            需(命令[0] == "/opt/homebrew/bin/ffprobe" or 命令[:4] == [sys.executable, "-I", "-B", "-c"], "测试禁止未知子进程")
    if 事件.startswith(("socket.", "os.exec", "os.system", "os.spawn")):
        raise RuntimeError("禁止通信或运行其他命令")


def 检(组, 名, 条件, **详情):
    断言.append(dict(组=组, 名=名, 通过=bool(条件), **详情))
    if not 条件:
        print("未通过", 组, 名, 详情, file=sys.stderr)


def 拒绝(名, fn):
    try:
        fn()
    except (ValueError, OSError, KeyError, TypeError) as e:
        检("回执拒绝", 名, True, 原因=str(e))
    else:
        检("回执拒绝", 名, False)


def 快照():
    结果 = {}
    区域 = [*dict.fromkeys(回执.旧区.values()), "自主选题/制作任务", "星球动画/制作任务",
          "开源研读/作品", "开源研读/运行记录", "主题制作/记录", "分类制作/统一入口",
          "自主选题/资料快照/定版", "开源研读/资料"]
    for 路 in 区域:
        d = 根 / 路
        表 = []
        def 记(p):
            s = p.lstat()
            表.append((str(p.relative_to(d)), s.st_ino, s.st_mode, s.st_size, s.st_mtime_ns))
            if not p.is_symlink() and p.is_dir() and p.name not in {"打包", "node_modules"}:
                for f in sorted(p.iterdir()):
                    记(f)
        记(d)
        结果[路] = dict(条目=len(表), 一级=sorted(p.name for p in d.iterdir()),
                      元数据摘要=hashlib.sha256(json.dumps(表).encode()).hexdigest())
    return 结果


def 实跑(参数, 名=None):
    命令 = ["/bin/zsh", "-f", str(入口路径), *参数, "--预检"]
    r = subprocess.run(命令, cwd=根, env=旧.环境, stdin=subprocess.DEVNULL, capture_output=True,
                       encoding="utf-8", timeout=125)
    if 名 is not None:
        ok = r.returncode == 0 and "预检通过" in r.stdout and 名 in r.stdout
        if ok and 名 not in 旧.线路:
            data = json.loads(r.stdout.splitlines()[-1])
            if 名 == "行星":
                ok = data["指标"] == ("半径" if "半径" in 参数[1] else "公转周期") and len(data["星球"]) == 2
            else:
                ok = data["入口"] == ("pad" if 名 == "Pillow" else "safe_load")
    else:
        ok = r.returncode in (1, 2) and bool(r.stderr.strip()) and "预检通过" not in r.stdout
    检("预检通过" if 名 else "预检拒绝", 参数, ok, 退出码=r.returncode, 标准输出=r.stdout, 标准错误=r.stderr)


def 星表():
    # 与统一入口同一个证据函数，禁网禁写策略由真实预检覆盖。本处一次解析，串行覆盖八星双向两指标。
    sys.path.insert(0, str(根 / "自主选题"))
    from 策划 import 选案
    from 取证 import 研究, 原件, 提取, 星名
    表 = 提取(原件())
    for 甲, 乙 in permutations(星名, 2):
        for 指, 词 in (("半径", "平均半径"), ("公转周期", "公转周期")):
            题 = f"比较{甲}和{乙}的{词}"
            案 = 选案(题)
            证 = 研究(案["星球"], 案["指标"], 表)
            检("原函数组合", 题, 案["星球"] == [甲, 乙] and 案["指标"] == 指 and float(证["约倍数"]) > 1,
              较大=证["较大"], 约倍数=证["约倍数"])


def 两库复测():
    for 名 in ("Pillow", "PyYAML"):
        _, 证, 命令 = 入口.选择(入口.参数(["--主题", 名], 旧), 旧)
        资料 = 根 / "开源研读/资料"
        原 = 回执.读(资料 / 基准[名] / "资料.json")
        新 = 回执.读(资料 / 证["快照"] / "资料.json")
        def 摘要(x):
            return hashlib.sha256(json.dumps(x, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
        检("同提交复核", 名, 证["基准摘要"] == 项目[名][3] == 摘要(原) and 证["快照摘要"] == 摘要(新)
          and 可比内容(原) == 可比内容(新) and 证["快照"] == max(p.parent.name for p in 资料.glob("快照*/资料.json")
          if 回执.读(p)["仓库"] == 证["仓库"] and 回执.读(p)["提交"] == 证["提交"]), 依据=证, 数组=命令)
        变 = deepcopy(新)
        变["项目"]["时间"] = "2026-12-27T02:05:11+08:00"
        变["访问"][0]["响应摘要"] = 变["项目"]["主页摘要"] = "a"*64
        检("同提交复核", 名+" 模拟再次采集", 摘要(变) != 摘要(新) and 可比内容(原) == 可比内容(变))
        py = next(p for p in 新["文件"] if p.endswith(".py"))
        for 字, 路, 值 in [
            ("许可", ("文件","LICENSE","文本"), "不同许可"), ("代码", ("文件",py,"文本"), "改动"),
            ("固定页", ("文件",py,"固定页"), "非原地址"), ("模块", ("模块清单",), []),
            ("项目编号", ("项目","编号"), 0), ("提交", ("提交",), "0"*40),
            ("包目录", ("包目录",), "替换"), ("文件缺失", ("文件",), {})]:
            变 = deepcopy(新)
            到 = 变
            for k in 路[:-1]:
                到 = 到[k]
            到[路[-1]] = 值
            检("同提交复核", 名 + " 拒绝" + 字, 可比内容(原) != 可比内容(变))


def 分发():
    预期 = {
        "Pillow": ["制作", "python-pillow/Pillow", "--提交", "bdb90fd209a0e2cbbb82f55c7d2edcd22a68ccdc", "--入口", "pad"],
        "PyYAML": ["制作", "yaml/pyyaml", "--提交", "a93e028b5f193cbd80e188f983fa2ff8d30c02f2", "--入口", "safe_load"],
    }
    实际制作, 原启动 = 入口.制作, subprocess.Popen
    for 题, 附, 名 in 正例:
        argv = ["--主题", 题, *附]
        if 名 in 旧.线路:
            目标, 参数 = 旧.本处 / "运行.command", argv
        elif 名 == "行星":
            目标, 参数 = 根 / "自主选题/运行.command", ["--主题", 题]
        else:
            目标, 参数 = 根 / "开源研读/运行.command", 预期[名]
        实参 = []
        def 替身(命令, **kw):
            实参.append(命令)
            需(not kw.get("shell") and kw["cwd"] == 根 and kw["env"] == 旧.环境, "工作目录或环境错误")
            return 原启动([sys.executable, "-I", "-B", "-c", "print('内部隔离测试，未生产'); raise SystemExit(37)"], **kw)
        def 拦截(*args):
            with patch.object(入口, "本处", 轮), patch.object(subprocess, "Popen", 替身):
                return 实际制作(*args)
        出, 错 = io.StringIO(), io.StringIO()
        with patch.object(入口, "制作", 拦截), contextlib.redirect_stdout(出), contextlib.redirect_stderr(错):
            code = 入口.调度(argv)
        检("正式分发拦截", argv, code == 37 and 实参 == [["/bin/zsh", "-f", str(目标), *参数]]
          and all(实参[0]) and "未生产" in 出.getvalue() and "37" in 错.getvalue(),
          实参数组=实参, 替身退出码=code, 终端=出.getvalue()+错.getvalue())


def 核片():
    for i, (题, 路, 帧) in enumerate(样本):
        名 = list(回执.旧区)[i]
        结果 = 回执.核对(名, 题, {"演练": i >= 3}, ["任务编号 " + Path(路).name])
        检("既有成片只读", 题, 结果["帧数"] == 帧, **结果)
    名, 证, _ = 入口.选择(入口.参数(["--主题", 半], 旧), 旧)
    d = 根 / "自主选题/制作任务" / 证["任务"]
    收 = 回执.读(d / "成片验收.json")
    回 = {k: 收[k] for k in ("分镜摘要", "成片", "摘要")}
    回.update(任务=d.name, 分镜=str((d / "分镜.json").relative_to(根)))
    行 = ["处理 " + d.name, json.dumps(回)]
    结果 = 回执.核对(名, 半, 证, 行)
    检("既有成片只读", 半, 结果["SHA256"] == 收["摘要"], **结果)
    with patch.object(入口, "本处", 轮), patch.object(入口, "执行", return_value=(0, [])), contextlib.redirect_stdout(io.StringIO()):
        拒绝("下游返回零但无回执", lambda: 入口.制作(名, 半, 证, ["隔离"], 旧.环境))
    for k, v in (("摘要", "0"*64), ("成片", "../成片.mp4"), ("任务", "任务"+"a"*32), ("分镜摘要", "")):
        拒绝("错误" + k, lambda: 回执.核对(名, 半, 证, [行[0], json.dumps({**回, k:v})]))
    拒绝("少一份行星回执", lambda: 回执.核对(名, 半, 证, 行[:1]))
    拒绝("重复行星回执", lambda: 回执.核对(名, 半, 证, 行 + 行))
    拒绝("只有部分任务号", lambda: 回执.核对("月球", 主题[0], {}, ["任务编号 任务12"]))
    拒绝("旧片题名不符", lambda: 回执.核对("月球", 主题[1], {}, ["任务编号 " + Path(样本[0][1]).name]))
    拒绝("清单与演练错配", lambda: 回执.核对("教育教学", 主题[3], {"演练":False}, ["任务编号 " + Path(样本[3][1]).name]))
    原读 = 回执.读
    for 异常 in ({"通过": False, "检查":{"一项":True}}, {"通过": True, "检查":{}}, {"通过":True, "检查":{"一项":False}}, {}):
        def 异常读取(p):
            data = 原读(p)
            if p.name == "交付.json":
                data["质检"] = {"帧数":823, **异常}
            return data
        with patch.object(回执, "读", 异常读取):
            拒绝("内存中模拟成绩缺失或异常 " + str(异常), lambda: 回执.核对("月球", 主题[0], {}, ["任务编号 " + Path(样本[0][1]).name]))
    for 名 in ("Pillow", "PyYAML"):
        _, 证, _ = 入口.选择(入口.参数(["--主题", 名], 旧), 旧)
        操 = "操作20261227012616c0416b8b"
        作 = "制作2026122701261666e94b9d"
        行 = ["目录 运行记录/" + 操, "目录 作品/" + 作, "完成 " + 操]
        拒绝(名 + " 实际退回作品不可交付", lambda: 回执.核对(名, 名, 证, 行))
        拒绝(名 + " 预览不可交付", lambda: 回执.核对(名, 名, 证, [行[0], 行[1].replace("制作", "预览"), 行[2]]))
        拒绝(名 + " 缺少完成行", lambda: 回执.核对(名, 名, 证, 行[:2]))
        拒绝(名 + " 重复操作编号", lambda: 回执.核对(名, 名, 证, 行 + [行[0]]))


def 新增核对():
    # 独立验收的实片只读核对，严禁恢复或重启制作。
    记录 = [回执.读(本处 / "记录" / f"分发{x}.json") for x in ("20261227013100cda00fa3", "20261227013156b20ae647")]
    题 = "金星和火星绕太阳一圈，哪颗用时更长？"
    名, 证, _ = 入口.选择(入口.参数(["--主题", 题], 旧), 旧)
    d = 根 / "自主选题/制作任务" / 证["任务"]
    收 = 回执.读(d / "成片验收.json")
    回 = {k:收[k] for k in ("分镜摘要", "成片", "摘要")}
    回.update(任务=d.name, 分镜=str((d / "分镜.json").relative_to(根)))
    结果 = 回执.核对(名, 题, 证, ["处理 " + d.name, json.dumps(回)])
    检("既有成片只读", 题, all(x["主题"] == 题 and x["依据"] == 证 and x["下游退出码"] == 0 and
      all(x[k] == v for k,v in 结果.items()) for x in 记录), **结果)

    # 纠正编码是源项目的独立动作。只替换内存中的三份操作头，真实读取交付、研究、质检和 MP4。
    名, 证, _ = 入口.选择(入口.参数(["--主题", "Pillow"], 旧), 旧)
    # 此旧片只对应最初的归档。不能将之后采集的完整摘要写进旧片的模拟回执。
    证 = dict(证, 快照=证["基准快照"], 快照摘要=证["基准摘要"])
    作, 操 = "制作202612270130400b9e1274", "操作2026122701304011b75327"
    行 = ["目录 运行记录/" + 操, "目录 作品/" + 作, "完成 " + 操]
    拒绝("纠正编码不是本次制作", lambda: 回执.核对(名, 名, 证, 行))
    原读 = 回执.读
    头 = {"任务.json":dict(作品=作, 操作="制作", 快照=证["快照"], 摘要=证["快照摘要"], 入口=证["入口"]),
         "状态.json":dict(完成=True, 操作="制作"),
         "来源定位.json":dict(在线=False, 指定入口=证["入口"], 提交=证["提交"], 快照=证["快照"], 摘要=证["快照摘要"])}
    def 模拟(p):
        if p.parent.name == 操:
            return 头[p.name]
        return 原读(p)
    with patch.object(回执, "读", 模拟):
        结果 = 回执.核对(名, 名, 证, 行)
        检("开源操作模拟", "Pillow 真实纠正片，模拟制作操作关联", 结果["帧数"] == 1202, **结果)
        头["来源定位.json"]["在线"] = True
        拒绝("联网来源", lambda: 回执.核对(名, 名, 证, 行))


def 保存(名, 值):
    with (轮 / 名).open("x", encoding="utf-8") as f:
        print(json.dumps(值, ensure_ascii=False, indent=2), file=f)


def 执行():
    sys.addaudithook(防误跑)
    需(本处.name == "主题制作" and 测试.resolve() == 测试 and 测试.is_dir(), "禁止重定向测试路径")
    轮.mkdir()
    (轮 / "记录").mkdir()
    前 = 快照()
    保存("前快照.json", 前)
    try:
        for 题, 附, 名 in 正例:
            实跑(["--主题", 题, *附], 名)
        for a in 反例:
            实跑(a)
        预后 = 快照()
        保存("预检后快照.json", 预后)
        检("保护区", "预检前后", 前 == 预后, 有变动=[k for k in 前 if 前[k] != 预后[k]])
        分发()
        两库复测()
        星表()
        核片()
        新增核对()
        后 = 快照()
        保存("结束快照.json", 后)
        检("保护区", "全部测试前后", 前 == 后, 有变动=[k for k in 前 if 前[k] != 后[k]])
    except Exception as e:
        检("异常", type(e).__name__, False, 原因=str(e))
        raise
    finally:
        保存("逐项结果.json", 断言)
        保存("运行指纹.json", {str(p.relative_to(根)):指纹(p) for p in [
            入口路径, 本处/"入口.py", 本处/"只读核验.py", 本处/"回执.py", Path(__file__).resolve(),
            旧.本处/"运行.command", 旧.本处/"调度.py", 旧.本处/"协议摘要.json",
            根/"自主选题/选题.py", 根/"自主选题/取证.py", 根/"自主选题/策划.py", 根/"自主选题/运行.command",
            根/"开源研读/运行.command", 根/"开源研读/程序/解析.py", 根/"开源研读/程序/取证.py", 根/"开源研读/程序/策划.py"]})
        表 = ["# 主题制作自动复测", "", 时间.isoformat(timespec="seconds"), "",
             "真实预检及既有成片只读复核。正式命令拦截在 Popen，替身退出 37，未做新片、推理或人工评分。",
             "", "|分组|通过|总计|", "|---|---:|---:|"]
        for 组 in dict.fromkeys(x["组"] for x in 断言):
            项 = [x for x in 断言 if x["组"] == 组]
            表.append(f'|{组}|{sum(x["通过"] for x in 项)}|{len(项)}|')
        表.extend(["", "失败条目见逐项结果，快照不一致需先查是否有其他进程并发写入。", "",
                 "[逐项结果](逐项结果.json) · [运行指纹](运行指纹.json) · [前快照](前快照.json) · [预检后](预检后快照.json) · [结束](结束快照.json)"])
        with (轮 / "报告.md").open("x", encoding="utf-8") as f:
            print("\n".join(表), file=f)
        print(轮.relative_to(根), "\n" + "\n".join(表))
    return int(any(not x["通过"] for x in 断言))


if __name__ == "__main__":
    sys.exit(执行())
